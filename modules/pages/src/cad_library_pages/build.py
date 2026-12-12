"""Build the library site without executing CAD or library code."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tomllib

from .api_reference import prepare_api_reference
from .cheatsheet import prepare_cheatsheet
from .documentation import prepare_documentation
from .guides import prepare_guides
from .homepage import prepare_homepage
from .implementation_reference import prepare_implementation_reference
from .landing import prepare_landing
from .models import prepare_models
from .verification_special import prepare_verification_special


def configure_checkout_repository(source_root: Path, repository: str) -> None:
    """Set the live repository identity in a disposable Pages checkout.

    Both the Python model manifest and Hugo read this TOML setting.
    Historical branches keep their original source revisions.
    """
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError(f"invalid repository identity: {repository!r}")
    config = source_root / "site/config/_default/hugo.toml"
    content = config.read_text(encoding="utf-8")
    previous = tomllib.loads(content).get("params", {}).get("cadSourceRepository")
    if not isinstance(previous, str) or not previous:
        raise ValueError(f"missing params.cadSourceRepository: {config}")
    if previous != repository:
        updated, count = re.subn(
            r'^([ \t]*cadSourceRepository[ \t]*=[ \t]*)"[^"\r\n]+"([ \t]*(?:#[^\r\n]*)?) source_root: Path, destination: Path, base_url: str, build_scope: Path | None = None, experimental: bool = False):
    source_root = source_root.resolve()
    destination = destination.resolve()
    if build_scope is not None:
        build_scope = build_scope.resolve()
    with tempfile.TemporaryDirectory(prefix="cad-hugo-") as tmp:
        source = Path(tmp) / "site"
        shutil.copytree(source_root / "site", source)
        environment = []
        if experimental:
            config = source / "config/experimental/params.toml"
            config.parent.mkdir(parents=True, exist_ok=True)
            config.write_text(
                '[banner]\nkey = "experimental"\nmessage = "Experimental development — not a stable release."\n',
                encoding="utf-8",
            )
            environment = ["--environment", "experimental"]
        landing = prepare_landing(source_root, source)
        prepare_homepage(source_root, source, context=landing)
        prepare_documentation(source_root, source)
        prepare_api_reference(source_root, source)
        prepare_implementation_reference(source_root, source)
        prepare_guides(source_root, source)
        prepare_cheatsheet(source_root, source)
        prepare_models(source_root, source, build_scope)
        prepare_verification_special(source_root, source, build_scope)
        subprocess.run(
            [
                "hugo",
                "--source", str(source),
                "--destination", str(destination),
                "--baseURL", base_url,
                "--minify",
                *environment,
            ],
            check=True,
        )
    if not (destination / "index.html").is_file():
        raise RuntimeError(f"Hugo did not produce index.html: {destination}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--build-scope", type=Path)
    parser.add_argument("--experimental", action="store_true")
    args = parser.parse_args()
    build(
        source_root=args.source_root,
        destination=args.destination,
        base_url=args.base_url,
        build_scope=args.build_scope,
        experimental=args.experimental,
    )


if __name__ == "__main__":
    main()
,
            lambda match: f'{match[1]}"{repository}"{match[2]}',
            content,
            flags=re.MULTILINE,
        )
        if count != 1 or tomllib.loads(updated)["params"]["cadSourceRepository"] != repository:
            raise ValueError(f"cannot update repository identity: {config}")
        config.write_text(updated, encoding="utf-8")

    # An old guide links to the pre-migration path in the current repository.
    # This is live navigation, not a historical source or evidence reference.
    guide = source_root / "site/source/guide/verification.html"
    if guide.is_file():
        html = guide.read_text(encoding="utf-8")
        old = f'https://github.com/{previous}/blob/main/scpf/docs/architecture.md'
        new = f'https://github.com/{repository}/blob/main/docs/architecture.md'
        updated = html.replace(f'href="{old}"', f'href="{new}"')
        if updated != html:
            guide.write_text(updated, encoding="utf-8")


def build(*, source_root: Path, destination: Path, base_url: str, build_scope: Path | None = None, experimental: bool = False):
    source_root = source_root.resolve()
    destination = destination.resolve()
    if build_scope is not None:
        build_scope = build_scope.resolve()
    with tempfile.TemporaryDirectory(prefix="cad-hugo-") as tmp:
        source = Path(tmp) / "site"
        shutil.copytree(source_root / "site", source)
        environment = []
        if experimental:
            config = source / "config/experimental/params.toml"
            config.parent.mkdir(parents=True, exist_ok=True)
            config.write_text(
                '[banner]\nkey = "experimental"\nmessage = "Experimental development — not a stable release."\n',
                encoding="utf-8",
            )
            environment = ["--environment", "experimental"]
        landing = prepare_landing(source_root, source)
        prepare_homepage(source_root, source, context=landing)
        prepare_documentation(source_root, source)
        prepare_api_reference(source_root, source)
        prepare_implementation_reference(source_root, source)
        prepare_guides(source_root, source)
        prepare_cheatsheet(source_root, source)
        prepare_models(source_root, source, build_scope)
        prepare_verification_special(source_root, source, build_scope)
        subprocess.run(
            [
                "hugo",
                "--source", str(source),
                "--destination", str(destination),
                "--baseURL", base_url,
                "--minify",
                *environment,
            ],
            check=True,
        )
    if not (destination / "index.html").is_file():
        raise RuntimeError(f"Hugo did not produce index.html: {destination}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--build-scope", type=Path)
    parser.add_argument("--experimental", action="store_true")
    args = parser.parse_args()
    build(
        source_root=args.source_root,
        destination=args.destination,
        base_url=args.base_url,
        build_scope=args.build_scope,
        experimental=args.experimental,
    )


if __name__ == "__main__":
    main()
