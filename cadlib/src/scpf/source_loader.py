"""Trusted model-source parsing and local import isolation.

This module owns source-root selection, implicit-return rewriting and the
temporary import sandbox used while executing one trusted SCPF model file.
Backend selection and compilation remain owned by scpf.runner.
"""

import ast
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import sys


@dataclass(frozen=True)
class _PreparedModelSource:
    path: Path
    syntax: ast.Module
    last: ast.Expr
    name: str
    definition: ast.FunctionDef | ast.ClassDef | None
    model_classes: dict[str, ast.ClassDef]

def _implicit_shape(body):
    """Turn a trailing expression into an implicit return.

    This is a deliberate SCPF model convention; do not rewrite nested
    helper methods or unrelated Python functions. Explicit return stays
    valid. A last assignment alone is not treated as a CAD result.
    """
    if body and isinstance(body[-1], ast.Expr):
        body[-1] = ast.copy_location(ast.Return(value=body[-1].value), body[-1])


def _model_local_import_names(path: Path) -> set[str]:
    """Return top-level Python import names owned beside one model.py."""

    names: set[str] = set()
    for entry in path.parent.iterdir():
        if entry == path or entry.name == "__pycache__":
            continue
        if entry.is_file():
            if (
                entry.suffix == ".py"
                and entry.stem != "__init__"
                and entry.stem.isidentifier()
            ):
                names.add(entry.stem)
            continue
        if (
            entry.is_dir()
            and entry.name.isidentifier()
            and any(child.suffix == ".py" for child in entry.rglob("*.py"))
        ):
            names.add(entry.name)
    return names


def _model_local_modules(names: set[str]) -> dict[str, object]:
    """Return currently loaded modules shadowed by model-local import names."""

    return {
        name: module
        for name, module in tuple(sys.modules.items())
        if name.partition(".")[0] in names
    }


@contextmanager
def _model_import_context(path: Path):
    """Make project-local component imports available for a model script.

    A script in `<project>/models/<slug>/scpf/model.py` may import
    `models.components.*`. This must work whether the user runs SCPF from
    the repository root or from the script's own directory.

    Only the execution of this trusted script receives these import paths.
    Imports owned beside model.py are isolated for this execution so two model
    roots may use the same local package names. The broader project root stays
    shared for imports such as models.components.*. Restore sys.path and the
    caller's pre-existing local-name modules afterwards; do not require
    user-set PYTHONPATH.
    """
    local_root = path.parent
    roots = [local_root]
    for ancestor in path.parents:
        if ancestor.name == "models":
            roots.append(ancestor.parent)
            break

    local_names = _model_local_import_names(path)
    original_modules = _model_local_modules(local_names)
    for module_name in original_modules:
        sys.modules.pop(module_name, None)

    original = sys.path[:]
    original_dont_write_bytecode = sys.dont_write_bytecode
    try:
        # Model projects often split parts and assemblies over small Python
        # modules. Keep those source trees clean: imported model modules are
        # transient build input and do not need adjacent __pycache__ files.
        sys.dont_write_bytecode = True
        for root in reversed(roots):
            folder = str(root)
            if folder in sys.path:
                sys.path.remove(folder)
            sys.path.insert(0, folder)
        yield
    finally:
        # Imports owned beside model.py are private to this run. Remove modules
        # loaded from that local namespace, then restore anything the caller
        # had loaded under the same name before run_script().
        for module_name in tuple(sys.modules):
            if module_name.partition(".")[0] in local_names:
                sys.modules.pop(module_name, None)
        sys.modules.update(original_modules)
        sys.path[:] = original
        sys.dont_write_bytecode = original_dont_write_bytecode


def _prepare_model_source(path: str | Path) -> _PreparedModelSource:
    """Parse one trusted model file and select exactly one root call."""
    path = Path(path).resolve()
    syntax = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    explicit_root = (
        bool(syntax.body)
        and isinstance(syntax.body[-1], ast.Expr)
        and isinstance(syntax.body[-1].value, ast.Call)
        and isinstance(syntax.body[-1].value.func, ast.Name)
    )

    if explicit_root:
        last = syntax.body.pop()
        name = last.value.func.id
    else:
        candidates = []
        for item in syntax.body:
            if not isinstance(item, ast.ClassDef) or item.name.startswith("_"):
                continue
            if any(
                isinstance(member, ast.FunctionDef) and member.name == "build"
                for member in item.body
            ):
                candidates.append(item)

        if len(candidates) != 1:
            names = ", ".join(item.name for item in candidates) or "none"
            raise SyntaxError(
                "SCPF needs an explicit final model call unless the file "
                "defines exactly one public class with build(); "
                f"candidates: {names}"
            )

        name = candidates[0].name
        last = ast.Expr(
            value=ast.Call(
                func=ast.Name(id=name, ctx=ast.Load()),
                args=[],
                keywords=[],
            )
        )
        ast.fix_missing_locations(last)

    definitions = {
        item.name: item
        for item in syntax.body
        if isinstance(item, (ast.FunctionDef, ast.ClassDef))
    }
    definition = definitions.get(name)

    if isinstance(definition, ast.FunctionDef):
        _implicit_shape(definition.body)

    model_classes = {}
    for item in syntax.body:
        if not isinstance(item, ast.ClassDef):
            continue
        build_method = next(
            (
                member
                for member in item.body
                if isinstance(member, ast.FunctionDef)
                and member.name == "build"
            ),
            None,
        )
        if build_method is not None:
            _implicit_shape(build_method.body)
            model_classes[item.name] = item

    ast.fix_missing_locations(syntax)
    return _PreparedModelSource(
        path=path,
        syntax=syntax,
        last=last,
        name=name,
        definition=definition,
        model_classes=model_classes,
    )
