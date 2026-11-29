"""Static implementation-provenance extraction for the generated API reference."""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import shlex

from .landing import tested_solidcraft_version


_DIRECTIVE = re.compile(r"^@scpf\.([a-z_]+)\s+(.+?)\s*$")
_ALLOWED_STRATEGIES = {
    "native",
    "composed",
    "transport",
    "unsupported",
    "compatibility",
}


@dataclass(frozen=True)
class ImplementationRecord:
    """One code-owned public API to semantic IR to backend implementation link."""

    api: str
    ir: str
    backend: str
    strategy: str
    command: str | None
    requires: tuple[str, ...]
    reason: str
    source: str
    symbol: str
    line: int


def _doc_directives(docstring: str | None) -> dict[str, str]:
    if not docstring:
        return {}
    found: dict[str, str] = {}
    for raw in docstring.splitlines():
        line = raw.strip()
        match = _DIRECTIVE.match(line)
        if match is None:
            continue
        key, value = match.groups()
        if key in found:
            raise ValueError(f"duplicate @scpf.{key} directive")
        found[key] = value.strip()
    return found


def _parse_command(value: str | None) -> tuple[str | None, tuple[str, ...]]:
    if value is None:
        return None, ()
    tokens = shlex.split(value)
    if not tokens:
        raise ValueError("@scpf.command requires a backend command id")
    command = tokens[0]
    requires: tuple[str, ...] = ()
    for token in tokens[1:]:
        if not token.startswith("requires="):
            raise ValueError(
                "@scpf.command only supports requires=<capability,...> metadata"
            )
        raw = token.split("=", 1)[1]
        requires = tuple(item.strip() for item in raw.split(",") if item.strip())
        if not requires:
            raise ValueError("@scpf.command requires= must not be empty")
    return command, requires


def _local_ir_names(node) -> set[str]:
    """Return typed names referenced by annotations or executable body."""
    found: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name):
            found.add(child.id)
    return found


def _emitted_command_parameters(node) -> dict[str, set[str]]:
    """Return literal _command ids and keyword parameters emitted by one lowering."""
    found: dict[str, set[str]] = {}
    for child in ast.walk(node):
        if not isinstance(child, ast.Call) or not child.args:
            continue
        function = child.func
        if not isinstance(function, ast.Name) or function.id != "_command":
            continue
        command = child.args[0]
        if not isinstance(command, ast.Constant) or not isinstance(command.value, str):
            continue
        found.setdefault(command.value, set()).update(
            keyword.arg
            for keyword in child.keywords
            if keyword.arg is not None
        )
    return found


def _record_from_node(path: Path, package: Path, node) -> ImplementationRecord | None:
    directives = _doc_directives(ast.get_docstring(node, clean=True))
    if not directives:
        return None

    allowed = {"api", "ir", "backend", "strategy", "command", "reason"}
    unknown = sorted(set(directives) - allowed)
    if unknown:
        raise ValueError(
            f"{path}: unsupported implementation directive(s): {', '.join(unknown)}"
        )

    required = ("api", "ir", "backend", "strategy", "reason")
    missing = [key for key in required if not directives.get(key)]
    if missing:
        raise ValueError(
            f"{path}:{getattr(node, 'lineno', '?')}: missing implementation "
            f"directive(s): {', '.join(missing)}"
        )

    strategy = directives["strategy"]
    if strategy not in _ALLOWED_STRATEGIES:
        raise ValueError(f"unsupported @scpf.strategy {strategy!r}")

    command, requires = _parse_command(directives.get("command"))
    if strategy == "native" and command is None:
        raise ValueError("native implementation provenance requires @scpf.command")
    if strategy == "unsupported" and command is not None:
        raise ValueError("unsupported implementation provenance cannot name a command")
    if directives["ir"] not in _local_ir_names(node):
        raise ValueError(
            f"{path}:{getattr(node, 'lineno', '?')}: @scpf.ir "
            f"{directives['ir']!r} is not referenced by the marked lowering"
        )
    emitted = _emitted_command_parameters(node)
    if command is not None and command not in emitted:
        raise ValueError(
            f"{path}:{getattr(node, 'lineno', '?')}: @scpf.command "
            f"{command!r} is not emitted by the marked lowering"
        )
    local_missing = [
        item for item in requires
        if command is not None and item not in emitted.get(command, set())
    ]
    if local_missing:
        raise ValueError(
            f"{path}:{getattr(node, 'lineno', '?')}: marked command "
            f"{command!r} does not pass required parameter(s): "
            + ", ".join(local_missing)
        )

    return ImplementationRecord(
        api=directives["api"],
        ir=directives["ir"],
        backend=directives["backend"],
        strategy=strategy,
        command=command,
        requires=requires,
        reason=directives["reason"],
        source=str(path.relative_to(package.parent.parent.parent)),
        symbol=getattr(node, "name", "<module>"),
        line=int(getattr(node, "lineno", 0)),
    )


def collect_implementation_records(source_root: Path) -> list[ImplementationRecord]:
    """Collect @scpf.* implementation markers without importing Forge."""
    package = source_root / "cadlib" / "src" / "scpf"
    if not package.is_dir():
        return []

    records: list[ImplementationRecord] = []
    for path in sorted(package.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
            ):
                continue
            record = _record_from_node(path, package, node)
            if record is not None:
                records.append(record)
    return sorted(
        records,
        key=lambda row: (row.api, row.backend, row.ir, row.source, row.line),
    )


def _reviewed_api_names(source_root: Path) -> set[str]:
    path = source_root / "site" / "source" / "api-reference.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for row in manifest["references"]:
        names.add(row["name"])
        if row.get("kind") == "group":
            names.update(item["name"] for item in row.get("members", ()))
        names.update(row.get("aliases", ()))
    return names


def _semantic_ir_names(source_root: Path) -> set[str]:
    root = source_root / "cadlib" / "src" / "scpf" / "ir"
    names: set[str] = set()
    for path in sorted(root.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        names.update(
            node.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef)
        )
    return names


def _solidcraft_registry(source_root: Path) -> tuple[str, dict[str, dict]]:
    version = tested_solidcraft_version(source_root)
    path = (
        source_root
        / "docs"
        / "reference"
        / "solidcraft"
        / version
        / "commands.json"
    )
    if not path.is_file():
        raise ValueError(
            f"missing canonical SolidCraft {version} command reference: {path}"
        )
    rows = json.loads(path.read_text(encoding="utf-8"))
    return version, {row["id"]: row for row in rows}


def _command_has_capability(row: dict, capability: str) -> bool:
    params = str(row.get("params", ""))
    return re.search(
        rf"(?<![A-Za-z0-9_.]){re.escape(capability)}\??\s*:",
        params,
    ) is not None


def implementation_reference(source_root: Path) -> dict:
    """Validate code-owned provenance and return one generated reference model."""
    records = collect_implementation_records(source_root)
    if not records:
        return {
            "schema": 1,
            "solidcraft_version": None,
            "entries": [],
        }

    reviewed = _reviewed_api_names(source_root)
    ir_names = _semantic_ir_names(source_root)
    solidcraft_version, solidcraft_commands = _solidcraft_registry(source_root)

    entries = []
    keys: set[tuple[str, str, str]] = set()
    for record in records:
        if record.api not in reviewed:
            raise ValueError(
                f"{record.source}:{record.line}: unknown reviewed API {record.api!r}"
            )
        if record.ir not in ir_names:
            raise ValueError(
                f"{record.source}:{record.line}: unknown semantic IR {record.ir!r}"
            )
        if record.backend not in {"solidcraft", "mitcad"}:
            raise ValueError(
                f"{record.source}:{record.line}: unsupported backend {record.backend!r}"
            )

        key = (record.api, record.ir, record.backend)
        if key in keys:
            raise ValueError(
                "duplicate implementation provenance for "
                f"{record.api} / {record.ir} / {record.backend}"
            )
        keys.add(key)

        row = asdict(record)
        row["requires"] = list(record.requires)
        if record.backend == "solidcraft" and record.command is not None:
            command = solidcraft_commands.get(record.command)
            if command is None:
                raise ValueError(
                    f"{record.source}:{record.line}: SolidCraft {solidcraft_version} "
                    f"has no command {record.command!r}"
                )
            missing = [
                item
                for item in record.requires
                if not _command_has_capability(command, item)
            ]
            if missing:
                raise ValueError(
                    f"{record.source}:{record.line}: SolidCraft {solidcraft_version} "
                    f"{record.command} lacks required capability/parameter "
                    + ", ".join(missing)
                )
            row["backend_reference"] = {
                "version": solidcraft_version,
                "path": (
                    f"docs/reference/solidcraft/{solidcraft_version}/commands.json"
                ),
            }
        entries.append(row)

    return {
        "schema": 1,
        "solidcraft_version": solidcraft_version,
        "entries": entries,
    }


def _render(reference: dict) -> str:
    lines = [
        "---",
        'title: "API implementation map"',
        "---",
        "",
        "Generated from code-local @scpf.* implementation markers.",
        "",
        f"Qualified SolidCraft reference: {reference['solidcraft_version']}.",
        "",
        "| Public API | Semantic IR | Backend | Strategy | Native command | Source |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in reference["entries"]:
        native = row["command"] or "—"
        if row["requires"]:
            native += " (" + ", ".join(row["requires"]) + ")"
        source = f"{row['source']}:{row['line']}"
        lines.append(
            f"| {row['api']} | {row['ir']} | {row['backend']} | "
            f"{row['strategy']} | {native} | {source} |"
        )
        lines.append("")
        lines.append(f"**{row['api']} / {row['backend']}:** {row['reason']}")
        lines.append("")

    dependencies: dict[tuple[str, str], list[dict]] = {}
    for row in reference["entries"]:
        if row["command"] is None:
            continue
        dependencies.setdefault(
            (row["backend"], row["command"]),
            [],
        ).append(row)

    lines += ["## Backend dependencies", ""]
    for (backend, command), rows in sorted(dependencies.items()):
        lines += [f"### {backend}: {command}", ""]
        for row in rows:
            requirement = (
                " requires " + ", ".join(row["requires"])
                if row["requires"]
                else ""
            )
            lines.append(
                f"- {row['api']} -> {row['ir']}{requirement} "
                f"({row['source']}:{row['line']})"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def prepare_implementation_reference(source_root: Path, site: Path) -> dict:
    """Validate and project the code-owned implementation map into Pages."""
    reference = implementation_reference(source_root)
    if not reference["entries"]:
        return reference

    root = site / "content" / "reference" / "implementation"
    root.mkdir(parents=True, exist_ok=True)
    (root / "index.md").write_text(_render(reference), encoding="utf-8")

    static = site / "static" / "reference"
    static.mkdir(parents=True, exist_ok=True)
    (static / "implementation.json").write_text(
        json.dumps(reference, indent=2) + "\n",
        encoding="utf-8",
    )
    return reference
