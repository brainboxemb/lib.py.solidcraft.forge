"""Execute experimental Forge Mitcad command documents through mitcad-cli MCP."""

from __future__ import annotations

import json
from math import isfinite, sqrt
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Any


PROTOCOL = "2025-11-25"


class MitcadHeadlessError(RuntimeError):
    """Native Mitcad MCP execution failed."""


def _validate_commands(commands: Any, *, context: str) -> list[dict[str, Any]]:
    if not isinstance(commands, list) or not commands:
        raise MitcadHeadlessError(f"{context} has no commands")
    for index, command in enumerate(commands):
        if not isinstance(command, dict):
            raise MitcadHeadlessError(
                f"{context} command {index} is not an object"
            )
        name = command.get("cmd")
        if not isinstance(name, str) or not name:
            raise MitcadHeadlessError(
                f"{context} command {index} has no cmd"
            )
    return commands


def _validate_replay(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise MitcadHeadlessError("Mitcad replay must be an array")
    for index, stage in enumerate(value):
        if not isinstance(stage, dict):
            raise MitcadHeadlessError(
                f"Mitcad replay stage {index} is not an object"
            )
        binding = stage.get("bind_single_body")
        if not isinstance(binding, str) or not binding:
            raise MitcadHeadlessError(
                f"Mitcad replay stage {index} has no bind_single_body"
            )
        face_binding = stage.get("bind_face")
        if face_binding is not None:
            if not isinstance(face_binding, dict):
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face binding must be an object"
                )
            if (
                not isinstance(face_binding.get("name"), str)
                or not face_binding["name"]
                or not isinstance(face_binding.get("body"), str)
                or not face_binding["body"]
            ):
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face binding requires name and body"
                )
            face_query = face_binding.get("face")
            if not isinstance(face_query, dict) or not face_query:
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face binding has invalid face query"
                )

        boundary = stage.get("bind_face_boundary_edges")
        if boundary is not None:
            if not isinstance(boundary, dict):
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face-boundary binding "
                    "must be an object"
                )
            if not isinstance(boundary.get("name"), str) or not boundary["name"]:
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face-boundary binding "
                    "has no name"
                )
            if not isinstance(boundary.get("body"), str) or not boundary["body"]:
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face-boundary binding "
                    "has no body binding"
                )
            face = boundary.get("face")
            faces = boundary.get("faces")
            if (face is None) == (faces is None):
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face-boundary binding "
                    "requires exactly one of face or faces"
                )
            if face is not None and (not isinstance(face, dict) or not face):
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face-boundary binding "
                    "has invalid face query"
                )
            if faces is not None and (
                not isinstance(faces, list)
                or not faces
                or any(not isinstance(item, dict) or not item for item in faces)
            ):
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} face-boundary binding "
                    "has invalid faces queries"
                )
            face_name = boundary.get("face_name")
            if face_name is not None:
                if (
                    not isinstance(face_name, str)
                    or not face_name
                    or face is None
                ):
                    raise MitcadHeadlessError(
                        f"Mitcad replay stage {index} face-boundary binding "
                        "face_name requires one named single-face query"
                    )
        parallel = stage.get("bind_parallel_edges")
        if parallel is not None:
            if not isinstance(parallel, dict):
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} parallel-edge binding "
                    "must be an object"
                )
            if (
                not isinstance(parallel.get("name"), str)
                or not parallel["name"]
                or not isinstance(parallel.get("body"), str)
                or not parallel["body"]
            ):
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} parallel-edge binding "
                    "requires name and body"
                )
            if parallel.get("axis") not in {"X", "Y", "Z"}:
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} parallel-edge binding "
                    "axis must be X, Y or Z"
                )
            expected = parallel.get("expected")
            if type(expected) is not int or expected <= 0:
                raise MitcadHeadlessError(
                    f"Mitcad replay stage {index} parallel-edge binding "
                    "expected must be a positive integer"
                )
        _validate_commands(
            stage.get("commands"),
            context=f"Mitcad replay stage {index}",
        )
    return value


def validate_document(document: Any) -> list[dict[str, Any]]:
    if not isinstance(document, dict):
        raise MitcadHeadlessError("Mitcad command document must be an object")
    if document.get("format") != "scpf-mitcad":
        raise MitcadHeadlessError("not an scpf-mitcad command document")
    if document.get("version") != 1:
        raise MitcadHeadlessError(
            f"unsupported scpf-mitcad version: {document.get('version')!r}"
        )
    if document.get("backend") != "mitcad":
        raise MitcadHeadlessError("Mitcad command document has wrong backend")

    commands = _validate_commands(
        document.get("commands"),
        context="Mitcad command document",
    )
    _validate_replay(document.get("replay"))
    return commands


class _Session:
    def __init__(self, executable: str, workspace: Path):
        try:
            self.process = subprocess.Popen(
                [executable, "mcp", "--workspace", str(workspace)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            )
        except OSError as exc:
            raise MitcadHeadlessError(
                f"cannot start Mitcad MCP server: {exc}"
            ) from exc
        self.next_id = 0

    def __enter__(self):
        if self.process.stdin is None or self.process.stdout is None:
            raise MitcadHeadlessError("Mitcad MCP pipes were not created")
        self.initialize()
        return self

    def __exit__(self, *_):
        if self.process.stdin is not None:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=15)
        if self.process.stdout is not None:
            self.process.stdout.close()
        if self.process.stderr is not None:
            self.process.stderr.close()

    def _send(self, value: dict[str, Any]) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write(
            json.dumps(value, separators=(",", ":")) + "\n"
        )
        self.process.stdin.flush()

    def request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.next_id += 1
        request: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self.next_id,
            "method": method,
        }
        if params is not None:
            request["params"] = params
        self._send(request)

        assert self.process.stdout is not None
        line = self.process.stdout.readline()
        if not line:
            stderr = ""
            if self.process.stderr is not None:
                stderr = self.process.stderr.read()
            raise MitcadHeadlessError(
                "Mitcad MCP closed before replying"
                + (f": {stderr.strip()}" if stderr.strip() else "")
            )
        try:
            response = json.loads(line)
        except json.JSONDecodeError as exc:
            raise MitcadHeadlessError(
                f"Mitcad MCP returned non-JSON output: {line!r}"
            ) from exc
        if response.get("id") != self.next_id:
            raise MitcadHeadlessError("Mitcad MCP response id mismatch")
        if "error" in response:
            raise MitcadHeadlessError(
                f"Mitcad MCP {method} failed: {response['error']}"
            )
        result = response.get("result")
        if not isinstance(result, dict):
            raise MitcadHeadlessError(
                f"Mitcad MCP {method} returned no result object"
            )
        return result

    def notify(self, method: str) -> None:
        self._send({"jsonrpc": "2.0", "method": method})

    def initialize(self) -> None:
        result = self.request(
            "initialize",
            {
                "protocolVersion": PROTOCOL,
                "capabilities": {},
                "clientInfo": {
                    "name": "forge-mitcad-backend",
                    "version": "1",
                },
            },
        )
        if result.get("protocolVersion") != PROTOCOL:
            raise MitcadHeadlessError(
                "unexpected Mitcad MCP protocol: "
                + str(result.get("protocolVersion"))
            )
        self.notify("notifications/initialized")

    def tool(
        self,
        name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        result = self.request(
            "tools/call",
            {"name": name, "arguments": arguments},
        )
        structured = result.get("structuredContent")
        if not isinstance(structured, dict):
            raise MitcadHeadlessError(
                f"Mitcad tool {name} returned no structuredContent"
            )
        if result.get("isError"):
            message = structured.get("error") or structured
            raise MitcadHeadlessError(
                f"Mitcad tool {name} failed: {message}"
            )

        content = result.get("content")
        if isinstance(content, list) and content:
            first = content[0]
            text = first.get("text") if isinstance(first, dict) else None
            if isinstance(text, str):
                try:
                    textual = json.loads(text)
                except json.JSONDecodeError:
                    textual = None
                if textual is not None and textual != structured:
                    raise MitcadHeadlessError(
                        f"Mitcad tool {name} text/structured result mismatch"
                    )
        return structured


def _bind_values(value: Any, bindings: dict[str, Any]) -> Any:
    if isinstance(value, dict):
        if set(value) == {"$mitcad_bind"}:
            name = value["$mitcad_bind"]
            if not isinstance(name, str) or name not in bindings:
                raise MitcadHeadlessError(
                    f"unknown Mitcad replay binding: {name!r}"
                )
            return bindings[name]
        return {
            key: _bind_values(item, bindings)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_bind_values(item, bindings) for item in value]
    return value


def _body_query(session: _Session, handle: str) -> list[dict[str, Any]]:
    reply = session.tool(
        "model_query",
        {
            "document": handle,
            "query": {
                "query": "bodies",
                "properties": True,
            },
        },
    )
    bodies = reply.get("result")
    if not isinstance(bodies, list):
        raise MitcadHeadlessError(
            "Mitcad bodies query returned no body list"
        )
    return bodies


def _query(
    session: _Session,
    handle: str,
    query: dict[str, Any],
) -> Any:
    reply = session.tool(
        "model_query",
        {
            "document": handle,
            "query": query,
        },
    )
    if "result" not in reply:
        raise MitcadHeadlessError(
            f"Mitcad query {query.get('query')!r} returned no result"
        )
    return reply["result"]


def _edge_faces(name: str) -> tuple[str, str] | None:
    """Parse Mitcad's native E{faceA|faceB} topology name.

    This mirrors Mitcad v0.70.0's own edge_faces parser: the separator is the
    top-level bar, not bars nested in feature-name arguments.
    """
    if not name.startswith("E{"):
        return None
    close = name.rfind("}")
    if close < 2:
        return None
    inner = name[2:close]
    depth = 0
    for index, char in enumerate(inner):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "|" and depth == 0:
            return inner[:index], inner[index + 1 :]
    return None


def _same_face_name(left: str, right: str) -> bool:
    """Treat Mitcad split-face #k names as the same native face family."""
    return left.split("#", 1)[0] == right.split("#", 1)[0]


def _resolve_face_name(
    session: _Session,
    handle: str,
    *,
    body_uid: str,
    face_query: dict[str, Any],
) -> str:
    """Resolve exactly one semantic face query to one native topology name."""
    faces_result = _query(
        session,
        handle,
        {
            "query": "faces",
            "body": body_uid,
            **face_query,
        },
    )
    if not isinstance(faces_result, dict):
        raise MitcadHeadlessError(
            "Mitcad filtered faces query returned no page object"
        )
    faces = faces_result.get("faces")
    total = faces_result.get("total")
    if total != 1 or not isinstance(faces, list) or len(faces) != 1:
        raise MitcadHeadlessError(
            "Mitcad face binding requires exactly one native "
            f"face, got total={total!r}"
        )
    names = faces[0].get("names") if isinstance(faces[0], dict) else None
    if not isinstance(names, list) or not names or not all(
        isinstance(name, str) and name for name in names
    ):
        raise MitcadHeadlessError(
            "Mitcad selected face has no native topology names"
        )
    return min(names, key=lambda name: (len(name), name))


def _resolve_face_boundary(
    session: _Session,
    handle: str,
    *,
    body_uid: str,
    face_query: dict[str, Any],
) -> tuple[list[str], str]:
    """Resolve one semantic face to its boundary edges and one native face name."""
    faces_result = _query(
        session,
        handle,
        {
            "query": "faces",
            "body": body_uid,
            **face_query,
        },
    )
    if not isinstance(faces_result, dict):
        raise MitcadHeadlessError(
            "Mitcad filtered faces query returned no page object"
        )
    faces = faces_result.get("faces")
    total = faces_result.get("total")
    if total != 1 or not isinstance(faces, list) or len(faces) != 1:
        raise MitcadHeadlessError(
            "Mitcad face-boundary binding requires exactly one native "
            f"face, got total={total!r}"
        )
    names = faces[0].get("names") if isinstance(faces[0], dict) else None
    if not isinstance(names, list) or not names or not all(
        isinstance(name, str) and name for name in names
    ):
        raise MitcadHeadlessError(
            "Mitcad selected face has no native topology names"
        )

    edges_result = _query(
        session,
        handle,
        {
            "query": "edges",
            "body": body_uid,
        },
    )
    if not isinstance(edges_result, list):
        raise MitcadHeadlessError(
            "Mitcad edges query returned no edge list"
        )

    boundary: list[str] = []
    for row in edges_result:
        edge_name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(edge_name, str) or not edge_name:
            continue
        adjacent = _edge_faces(edge_name)
        if adjacent is None:
            continue
        if any(
            _same_face_name(face_name, own)
            for face_name in names
            for own in adjacent
        ):
            boundary.append(edge_name)

    if not boundary:
        raise MitcadHeadlessError(
            "Mitcad selected face has no native boundary edges"
        )

    # Any topology name returned for this exact queried face is a valid native
    # reference. Choose deterministically; the name remains backend transport.
    native_face = min(names, key=lambda name: (len(name), name))
    return boundary, native_face


def _bind_face_boundary_edges(
    session: _Session,
    handle: str,
    *,
    body_uid: str,
    face_query: dict[str, Any],
) -> list[str]:
    """Resolve one Forge face-boundary intent through Mitcad native topology."""
    edges, _native_face = _resolve_face_boundary(
        session,
        handle,
        body_uid=body_uid,
        face_query=face_query,
    )
    return edges


def _bind_parallel_edges(
    session: _Session,
    handle: str,
    *,
    body_uid: str,
    axis: str,
    expected: int,
) -> list[str]:
    """Resolve semantic principal straight edges from native edge geometry."""
    if axis not in {"X", "Y", "Z"}:
        raise MitcadHeadlessError(
            f"unsupported Mitcad parallel-edge axis: {axis!r}"
        )
    result = _query(
        session,
        handle,
        {
            "query": "edges",
            "body": body_uid,
            "geometry": True,
        },
    )
    if not isinstance(result, list):
        raise MitcadHeadlessError(
            "Mitcad parallel-edge query returned no edge list"
        )

    axis_index = {"X": 0, "Y": 1, "Z": 2}[axis]
    selected: list[str] = []
    seen = set()
    for row in result:
        if not isinstance(row, dict) or row.get("curve") != "line":
            continue
        name = row.get("name")
        start = row.get("start")
        end = row.get("end")
        if (
            not isinstance(name, str)
            or not name
            or not isinstance(start, list)
            or not isinstance(end, list)
            or len(start) != 3
            or len(end) != 3
            or any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                for value in [*start, *end]
            )
        ):
            continue

        vector = [end[i] - start[i] for i in range(3)]
        length = sqrt(sum(value * value for value in vector))
        if length <= 1e-9:
            continue
        transverse = sqrt(
            sum(
                value * value
                for index, value in enumerate(vector)
                if index != axis_index
            )
        )
        tolerance = max(1e-8, length * 1e-8)
        if (
            abs(vector[axis_index]) <= tolerance
            or transverse > tolerance
        ):
            continue
        if name not in seen:
            seen.add(name)
            selected.append(name)

    if len(selected) != expected:
        raise MitcadHeadlessError(
            "Mitcad parallel-edge binding requires exactly "
            f"{expected} native {axis}-parallel line edges, got "
            f"{len(selected)}"
        )
    return sorted(selected)


def _apply_commands(
    session: _Session,
    handle: str,
    commands: list[dict[str, Any]],
) -> dict[str, Any]:
    applied = session.tool(
        "model_command",
        {
            "document": handle,
            "command": commands,
            "timeline": "none",
        },
    )
    if applied.get("applied") is not True:
        raise MitcadHeadlessError(
            "Mitcad model_command did not report applied=true"
        )
    failed = applied.get("failed_features", [])
    if failed:
        raise MitcadHeadlessError(
            f"Mitcad model has failed features: {failed!r}"
        )
    return applied


def _export_format(path: Path) -> str:
    suffix = path.suffix.lower().lstrip(".")
    aliases = {
        "stp": "step",
        "step": "step",
        "stl": "stl",
        "obj": "obj",
        "3mf": "3mf",
        "gltf": "gltf",
        "glb": "glb",
    }
    try:
        return aliases[suffix]
    except KeyError as exc:
        raise MitcadHeadlessError(
            f"unsupported Mitcad export suffix: {path.suffix or '<none>'}"
        ) from exc


def run_saved_configuration(
    source: str | Path,
    configuration: str,
    *,
    save: str | Path | None = None,
    export: str | Path | None = None,
    executable: str = "mitcad-cli",
    work_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Reopen one saved Mitcad design and apply a native configuration row.

    This is qualification infrastructure: Forge Python/model authoring is not
    re-evaluated. The source design is copied into the MCP workspace, opened
    natively, changed through apply_configuration, saved again and optionally
    exported for independent geometry evidence.
    """
    source_path = Path(source).resolve()
    if not source_path.is_file():
        raise MitcadHeadlessError(
            f"saved Mitcad design does not exist: {source_path}"
        )
    if not isinstance(configuration, str) or not configuration.strip():
        raise MitcadHeadlessError(
            "saved Mitcad configuration name must be non-empty text"
        )

    save_path = Path(save).resolve() if save is not None else source_path
    save_path.parent.mkdir(parents=True, exist_ok=True)
    export_path = Path(export).resolve() if export is not None else None
    if export_path is not None:
        export_path.parent.mkdir(parents=True, exist_ok=True)

    owned = None
    if work_dir is None:
        owned = tempfile.TemporaryDirectory(prefix="scpf-mitcad-reopen-")
        workspace = Path(owned.name).resolve()
    else:
        workspace = Path(work_dir).resolve()
        workspace.mkdir(parents=True, exist_ok=True)

    native_input_name = "forge-input.mitcad"
    native_output_name = "forge-output.mitcad"
    native_input = workspace / native_input_name
    native_output = workspace / native_output_name
    shutil.copy2(source_path, native_input)

    native_export_name = None
    native_export = None
    if export_path is not None:
        native_export_name = "forge-output" + export_path.suffix.lower()
        native_export = workspace / native_export_name

    try:
        with _Session(executable, workspace) as session:
            opened = session.tool(
                "document_open",
                {"path": native_input_name},
            )
            handle = opened.get("document")
            if not isinstance(handle, str) or not handle:
                raise MitcadHeadlessError(
                    "Mitcad document_open returned no document handle"
                )

            command_result = _apply_commands(
                session,
                handle,
                [{"cmd": "apply_configuration", "name": configuration}],
            )
            bodies = _body_query(session, handle)

            session.tool(
                "document_save",
                {
                    "document": handle,
                    "path": native_output_name,
                    "overwrite": True,
                },
            )

            export_reply = None
            if export_path is not None:
                assert native_export_name is not None
                export_reply = session.tool(
                    "model_export",
                    {
                        "document": handle,
                        "path": native_export_name,
                        "format": _export_format(export_path),
                        "overwrite": True,
                    },
                )

            session.tool(
                "document_close",
                {
                    "document": handle,
                    "discard": False,
                },
            )

        if not native_output.is_file():
            raise MitcadHeadlessError(
                "Mitcad reported save success after configuration but wrote no .mitcad file"
            )
        shutil.copy2(native_output, save_path)

        if export_path is not None:
            assert native_export is not None
            if not native_export.is_file():
                raise MitcadHeadlessError(
                    "Mitcad reported configuration export success but wrote no export file"
                )
            shutil.copy2(native_export, export_path)

        return {
            "completed": 1,
            "configuration": configuration,
            "bodies": bodies,
            "command_result": command_result,
            "export_result": export_reply,
        }
    finally:
        if owned is not None:
            owned.cleanup()


def run_document(
    document: dict[str, Any],
    *,
    save: str | Path,
    export: str | Path | None = None,
    executable: str = "mitcad-cli",
    work_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Execute one experimental command document through native Mitcad MCP.

    The MCP workspace owns all native writes. Requested output paths are copied
    out only after Mitcad reports successful save/export operations.
    """

    commands = validate_document(document)
    replay = _validate_replay(document.get("replay"))
    save = Path(save).resolve()
    save.parent.mkdir(parents=True, exist_ok=True)
    export_path = Path(export).resolve() if export is not None else None
    if export_path is not None:
        export_path.parent.mkdir(parents=True, exist_ok=True)

    owned = None
    if work_dir is None:
        owned = tempfile.TemporaryDirectory(prefix="scpf-mitcad-")
        workspace = Path(owned.name).resolve()
    else:
        workspace = Path(work_dir).resolve()
        workspace.mkdir(parents=True, exist_ok=True)

    native_save_name = "forge-output.mitcad"
    native_save = workspace / native_save_name
    native_export_name = None
    native_export = None
    if export_path is not None:
        native_export_name = "forge-output" + export_path.suffix.lower()
        native_export = workspace / native_export_name

    try:
        with _Session(executable, workspace) as session:
            created = session.tool("document_create", {})
            handle = created.get("document")
            if not isinstance(handle, str) or not handle:
                raise MitcadHeadlessError(
                    "Mitcad document_create returned no document handle"
                )

            command_results = [_apply_commands(session, handle, commands)]
            completed = len(commands)
            bindings: dict[str, Any] = {}

            for index, stage in enumerate(replay):
                bodies_before = _body_query(session, handle)
                if len(bodies_before) != 1:
                    raise MitcadHeadlessError(
                        "Mitcad replay stage "
                        f"{index} requires exactly one body, got "
                        f"{len(bodies_before)}"
                    )
                body_uid = bodies_before[0].get("uid")
                if not isinstance(body_uid, str) or not body_uid:
                    raise MitcadHeadlessError(
                        f"Mitcad replay stage {index} body has no uid"
                    )
                bindings[stage["bind_single_body"]] = body_uid

                face_binding = stage.get("bind_face")
                if face_binding is not None:
                    source_binding = face_binding["body"]
                    source_body = bindings.get(source_binding)
                    if not isinstance(source_body, str) or not source_body:
                        raise MitcadHeadlessError(
                            "Mitcad face binding refers to unknown "
                            f"body binding: {source_binding!r}"
                        )
                    bindings[face_binding["name"]] = _resolve_face_name(
                        session,
                        handle,
                        body_uid=source_body,
                        face_query=face_binding["face"],
                    )

                boundary = stage.get("bind_face_boundary_edges")
                if boundary is not None:
                    source_binding = boundary["body"]
                    source_body = bindings.get(source_binding)
                    if not isinstance(source_body, str) or not source_body:
                        raise MitcadHeadlessError(
                            "Mitcad face-boundary binding refers to unknown "
                            f"body binding: {source_binding!r}"
                        )
                    face_queries = (
                        [boundary["face"]]
                        if "face" in boundary
                        else boundary["faces"]
                    )
                    combined_edges = []
                    seen_edges = set()
                    selected_face_name = None
                    for face_query in face_queries:
                        edges, native_face = _resolve_face_boundary(
                            session,
                            handle,
                            body_uid=source_body,
                            face_query=face_query,
                        )
                        if boundary.get("face_name") is not None:
                            selected_face_name = native_face
                        for edge in edges:
                            if edge not in seen_edges:
                                seen_edges.add(edge)
                                combined_edges.append(edge)
                    if not combined_edges:
                        raise MitcadHeadlessError(
                            "Mitcad face-boundary binding resolved no edges"
                        )
                    bindings[boundary["name"]] = combined_edges
                    face_name_binding = boundary.get("face_name")
                    if face_name_binding is not None:
                        if not isinstance(selected_face_name, str):
                            raise MitcadHeadlessError(
                                "Mitcad face-boundary binding resolved no reference face"
                            )
                        bindings[face_name_binding] = selected_face_name

                parallel = stage.get("bind_parallel_edges")
                if parallel is not None:
                    source_binding = parallel["body"]
                    source_body = bindings.get(source_binding)
                    if not isinstance(source_body, str) or not source_body:
                        raise MitcadHeadlessError(
                            "Mitcad parallel-edge binding refers to unknown "
                            f"body binding: {source_binding!r}"
                        )
                    bindings[parallel["name"]] = _bind_parallel_edges(
                        session,
                        handle,
                        body_uid=source_body,
                        axis=parallel["axis"],
                        expected=parallel["expected"],
                    )

                stage_commands = _bind_values(
                    stage["commands"],
                    bindings,
                )
                command_results.append(
                    _apply_commands(session, handle, stage_commands)
                )
                completed += len(stage_commands)

            bodies = _body_query(session, handle)

            session.tool(
                "document_save",
                {
                    "document": handle,
                    "path": native_save_name,
                    "overwrite": True,
                },
            )

            export_reply = None
            if export_path is not None:
                assert native_export_name is not None
                export_reply = session.tool(
                    "model_export",
                    {
                        "document": handle,
                        "path": native_export_name,
                        "format": _export_format(export_path),
                        "overwrite": True,
                    },
                )

            session.tool(
                "document_close",
                {
                    "document": handle,
                    "discard": False,
                },
            )

        if not native_save.is_file():
            raise MitcadHeadlessError(
                "Mitcad reported save success but wrote no .mitcad file"
            )
        shutil.copy2(native_save, save)

        if export_path is not None:
            assert native_export is not None
            if not native_export.is_file():
                raise MitcadHeadlessError(
                    "Mitcad reported export success but wrote no export file"
                )
            shutil.copy2(native_export, export_path)

        return {
            "completed": completed,
            "bodies": bodies,
            "command_result": command_results[-1],
            "command_results": command_results,
            "bindings": bindings,
            "export_result": export_reply,
        }
    finally:
        if owned is not None:
            owned.cleanup()


__all__ = [
    "MitcadHeadlessError",
    "PROTOCOL",
    "run_document",
    "run_saved_configuration",
    "validate_document",
]
