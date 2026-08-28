from typing import Annotated, Any, Literal

from pydantic import Field

from src.shared.base import ProtocolModel

type JsonObject = dict[str, Any]


class TextContent(ProtocolModel):
    type: Literal["text"] = "text"
    text: str


class ToolCallContent(ProtocolModel):
    type: Literal["toolCall"] = "toolCall"
    id: str
    name: str
    arguments: JsonObject


ContentPart = Annotated[
    TextContent | ToolCallContent,
    Field(discriminator="type"),
]


class Usage(ProtocolModel):
    input: int
    output: int
    total_tokens: int


class UserMessage(ProtocolModel):
    role: Literal["user"] = "user"
    content: list[TextContent]
    timestamp: int


class AssistantMessage(ProtocolModel):
    role: Literal["assistant"] = "assistant"
    content: list[ContentPart]
    stop_reason: Literal["stop", "toolUse", "error", "aborted"]
    usage: Usage
    timestamp: int
    error_message: str | None = None


class ToolResultMessage(ProtocolModel):
    role: Literal["toolResult"] = "toolResult"
    tool_call_id: str
    tool_name: str
    content: list[TextContent]
    details: Any = None
    is_error: bool
    timestamp: int


AgentMessage = Annotated[
    UserMessage | AssistantMessage | ToolResultMessage,
    Field(discriminator="role"),
]


class ToolDefinition(ProtocolModel):
    name: str
    description: str
    parameters: JsonObject


class ToolResult(ProtocolModel):
    content: list[TextContent]
    details: Any = None
    terminate: bool | None = None
