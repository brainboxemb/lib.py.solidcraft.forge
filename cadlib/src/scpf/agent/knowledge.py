"""Own release-matched Forge authoring knowledge for agent consumers.

Inputs: packaged reviewed API metadata, topics and Forge modeling skill resources.
Outputs: bounded discovery/read and exact API lookup tied to the installed Forge release.
Lifecycle: Active agent-knowledge owner; transport/workspace policy belongs to the MCP host.
"""
from __future__ import annotations

import hashlib
import inspect
import json
from importlib import import_module, resources

from ..version import package_version


SCHEMA_VERSION = 1
_RESOURCE_PACKAGE = "scpf.agent"
_RESOURCE_ROOT = "resources"


class KnowledgeError(ValueError):
    """Requested agent knowledge is unknown or inconsistent with this release."""


def _resource(path: str):
    if (
        not isinstance(path, str)
        or not path
        or path.startswith("/")
        or "\\" in path
        or any(part in {"", ".", ".."} for part in path.split("/"))
    ):
        raise KnowledgeError("invalid agent knowledge path")
    return resources.files(_RESOURCE_PACKAGE).joinpath(_RESOURCE_ROOT, *path.split("/"))


def _load_json(path: str) -> dict:
    try:
        return json.loads(_resource(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        raise KnowledgeError(f"invalid packaged agent knowledge: {path}") from exc


def _index_data() -> dict:
    return _load_json("index.json")


def _api_data() -> dict:
    return _load_json("api.json")


def _allowed_documents() -> set[str]:
    data = _index_data()
    return {
        data["skill"]["path"],
        *(row["path"] for row in data["topics"]),
    }


def index() -> dict:
    """Return compact discovery information for the installed Forge release."""
    data = _index_data()
    return {
        "schema": SCHEMA_VERSION,
        "forge_version": package_version(),
        "skill": data["skill"],
        "topics": data["topics"],
        "api": {
            "index": "api_index",
            "lookup": "api_lookup",
        },
    }


def read(path: str) -> dict:
    """Read one Forge-owned skill or focused authoring topic."""
    if path not in _allowed_documents():
        raise KnowledgeError("unknown agent knowledge document; call index()")
    content = _resource(path).read_text(encoding="utf-8")
    return {
        "schema": SCHEMA_VERSION,
        "forge_version": package_version(),
        "path": path,
        "content": content,
    }


def _api_module():
    return import_module("scpf")


def _concepts() -> dict:
    return _api_data()["concepts"]


def _resolve_root(name: str):
    concepts = _concepts()
    if name in concepts:
        row = concepts[name]
        return getattr(import_module(row["module"]), row["object"])
    api = _api_module()
    if name not in api.__all__:
        raise KnowledgeError(f"unknown public Forge root: {name}")
    return getattr(api, name)


def _resolve(name: str):
    parts = name.split(".")
    if len(parts) == 1:
        return _resolve_root(parts[0])
    if len(parts) != 2:
        raise KnowledgeError("agent API lookup supports one public member level")
    owner = _resolve_root(parts[0])
    member = parts[1]
    if member.startswith("_") or not hasattr(owner, member):
        raise KnowledgeError(f"unknown public Forge member: {name}")
    return getattr(owner, member)


def _signature(obj) -> str | None:
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return None


def _reference_rows() -> list[dict]:
    return _api_data()["references"]


def _group_member(name: str) -> dict | None:
    for group in _reference_rows():
        if group["kind"] != "group":
            continue
        for member in group.get("members", ()):
            if member["name"] == name:
                return {
                    "kind": "group-member",
                    "name": name,
                    "summary": member.get("summary", ""),
                    "topic": group["topic"],
                    "group": group["name"],
                }
    return None


def _enum_member(name: str) -> dict | None:
    if "." not in name:
        return None
    owner, member = name.split(".", 1)
    for row in _reference_rows():
        if row.get("kind") != "enum" or row["name"] != owner:
            continue
        for item in row.get("members", ()):
            if item["name"] == member:
                return {
                    "kind": "enum-member",
                    "name": name,
                    "summary": f"{member} member of {owner}.",
                    "topic": row["topic"],
                    "value": item.get("value"),
                }
    return None


def _alias_record(name: str) -> dict | None:
    for row in _reference_rows():
        aliases = row.get("aliases", ())
        if name not in aliases:
            continue
        member = next(
            (item for item in row.get("members", ()) if item["name"] == name),
            None,
        )
        return {
            "kind": "alias",
            "name": name,
            "summary": f"Top-level alias for {row['name']}.{name}.",
            "topic": row["topic"],
            "alias_of": f"{row['name']}.{name}",
            "value": None if member is None else member.get("value"),
        }
    return None


def _record(name: str) -> dict:
    for row in _reference_rows():
        if row["name"] == name:
            return dict(row)
    for finder in (_group_member, _enum_member, _alias_record):
        row = finder(name)
        if row is not None:
            return row
    if name in _concepts():
        row = _concepts()[name]
        return {
            "kind": "concept",
            "name": name,
            "summary": row["summary"],
            "topic": row["topic"],
        }
    raise KnowledgeError("unknown reviewed Forge API name; call api_index()")


def _members_for(name: str) -> list[str]:
    prefix = name + "."
    return sorted(
        row["name"][len(prefix):]
        for row in _reference_rows()
        if row["kind"] != "group" and row["name"].startswith(prefix)
    )


def _validate_record(row: dict) -> tuple[str, str | None]:
    kind = row["kind"]
    name = row["name"]
    if kind == "group":
        return name, None
    if kind == "concept":
        _resolve_root(name)
        return name, None
    obj = _resolve(name)
    if kind == "enum":
        for member in row.get("members", ()):
            if not hasattr(obj, member["name"]):
                raise KnowledgeError(
                    f"agent API registry member missing from implementation: "
                    f"{name}.{member['name']}"
                )
    return name, _signature(obj)


def api_index() -> dict:
    """Return bounded discovery for the reviewed public authoring surface."""
    api = _api_module()
    data = _api_data()
    entries = []
    fingerprint_rows = []

    for row in data["references"]:
        name, signature = _validate_record(row)
        entry = {
            "name": name,
            "kind": row["kind"],
            "topic": row["topic"],
        }
        if row["kind"] == "group":
            entry["members"] = [item["name"] for item in row.get("members", ())]
            for member in row.get("members", ()):
                obj = _resolve(member["name"])
                member_signature = _signature(obj)
                entries.append({
                    "name": member["name"],
                    "kind": "group-member",
                    "topic": row["topic"],
                    "group": row["name"],
                })
                fingerprint_rows.append((member["name"], member_signature))
        else:
            members = _members_for(name)
            if members:
                entry["members"] = members
            fingerprint_rows.append((name, signature))
        entries.append(entry)

    for name, row in sorted(data["concepts"].items()):
        _resolve_root(name)
        entries.append({
            "name": name,
            "kind": "concept",
            "topic": row["topic"],
            "members": _members_for(name),
        })
        fingerprint_rows.append((name, None))

    for row in data["references"]:
        for alias in row.get("aliases", ()):
            _resolve(alias)
            fingerprint_rows.append((alias, _signature(_resolve(alias))))

    fingerprint = hashlib.sha256(
        json.dumps(
            sorted(fingerprint_rows),
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()

    return {
        "schema": SCHEMA_VERSION,
        "forge_version": package_version(),
        "fingerprint": fingerprint,
        "exports": list(api.__all__),
        "concepts": sorted(data["concepts"]),
        "entries": sorted(entries, key=lambda row: row["name"]),
    }


def api_lookup(name: str) -> dict:
    """Return one reviewed public API contract with an exact live signature."""
    row = _record(name)
    result = {
        "schema": SCHEMA_VERSION,
        "forge_version": package_version(),
        "name": name,
        "kind": row["kind"],
        "topic": row.get("topic"),
        "summary": row.get("summary", ""),
    }
    for key in ("use_when", "limits", "parameters", "members", "aliases",
                "group", "alias_of", "value"):
        if key in row:
            result[key] = row[key]

    if row["kind"] == "group":
        result["signature"] = None
        return result
    if row["kind"] == "concept":
        _resolve_root(name)
        result["signature"] = None
        result["members"] = _members_for(name)
        return result

    obj = _resolve(name)
    result["signature"] = _signature(obj)
    members = _members_for(name)
    if members and "members" not in result:
        result["members"] = members
    return result
