from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from src.server.agent.message import text
from src.shared.messages import JsonObject, ToolDefinition, ToolResult

type ToolExecutor = Callable[[JsonObject], Awaitable[ToolResult]]


def resolve_inside_workspace(workspace_root: str, raw: str) -> str:
    root = Path(workspace_root).resolve()
    incoming = Path(raw)
    target = incoming.resolve() if incoming.is_absolute() else (root / incoming).resolve()

    try:
        relative = target.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Path escapes workspace: {raw}") from error

    if relative == Path(".") and ".." in raw:
        raise ValueError(f"Path escapes workspace: {raw}")

    return str(target)


@dataclass(frozen=True)
class RegisteredTool:
    name: str
    description: str
    parameters: JsonObject
    execute: ToolExecutor


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, tool: RegisteredTool) -> None:
        self._tools[tool.name] = tool

    def definitions(self) -> list[ToolDefinition]:
        return [
            ToolDefinition(
                name=tool.name,
                description=tool.description,
                parameters=tool.parameters,
            )
            for tool in self._tools.values()
        ]

    async def execute(self, name: str, args: JsonObject) -> ToolResult:
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Tool not found: {name}")
        return await tool.execute(args)


def create_tool_registry(workspace_root: str) -> ToolRegistry:
    root = str(Path(workspace_root).resolve())
    registry = ToolRegistry()
    registry.register(
        RegisteredTool(
            name="list_files",
            description="List files inside the safe teaching workspace.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative directory path under workspace.",
                    },
                },
            },
            execute=_list_files_tool(root),
        )
    )
    registry.register(
        RegisteredTool(
            name="read_file",
            description="Read a UTF-8 text file inside the safe teaching workspace.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative file path under workspace.",
                    },
                },
                "required": ["path"],
            },
            execute=_read_file_tool(root),
        )
    )
    registry.register(
        RegisteredTool(
            name="write_note",
            description="Write a markdown note under workspace/notes.",
            parameters={
                "type": "object",
                "properties": {
                    "fileName": {
                        "type": "string",
                        "description": "Markdown file name.",
                    },
                    "content": {"type": "string", "description": "Note body."},
                },
                "required": ["fileName", "content"],
            },
            execute=_write_note_tool(root),
        )
    )
    return registry


def _list_files_tool(workspace_root: str) -> ToolExecutor:
    async def execute(args: JsonObject) -> ToolResult:
        directory = resolve_inside_workspace(
            workspace_root, _string_arg(args.get("path"), ".")
        )
        entries = _list_files(Path(directory), Path(workspace_root))
        body = "\n".join(entries) if entries else "(empty)"
        return ToolResult(content=[text(body)], details={"entries": entries})

    return execute


def _read_file_tool(workspace_root: str) -> ToolExecutor:
    async def execute(args: JsonObject) -> ToolResult:
        file_path = resolve_inside_workspace(
            workspace_root, _string_arg(args.get("path"), "")
        )
        content = Path(file_path).read_text(encoding="utf-8")
        relative = str(Path(file_path).relative_to(workspace_root))
        return ToolResult(
            content=[text(_truncate(content, 1800))],
            details={"path": relative},
        )

    return execute


def _write_note_tool(workspace_root: str) -> ToolExecutor:
    async def execute(args: JsonObject) -> ToolResult:
        file_name = (
            _string_arg(args.get("fileName"), "note.md")
            .replace("/", "-")
            .replace("\\", "-")
        )
        note_path = resolve_inside_workspace(workspace_root, f"notes/{file_name}")
        path = Path(note_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{_string_arg(args.get('content'), '')}\n", encoding="utf-8")
        relative = str(path.relative_to(workspace_root))
        return ToolResult(content=[text(relative)], details={"path": relative})

    return execute


def _string_arg(value: object, fallback: str) -> str:
    if isinstance(value, str) and value.strip():
        return value
    return fallback


def _list_files(directory: Path, workspace_root: Path) -> list[str]:
    results: list[str] = []
    for entry in directory.iterdir():
        if entry.name.startswith("."):
            continue
        relative = str(entry.relative_to(workspace_root))
        if entry.is_dir():
            results.append(f"{relative}/")
            results.extend(_list_files(entry, workspace_root))
        else:
            results.append(relative)
    return sorted(results)


def _truncate(value: str, max_chars: int) -> str:
    if len(value) <= max_chars:
        return value
    return f"{value[:max_chars]}\n... [truncated {len(value) - max_chars} chars]"
