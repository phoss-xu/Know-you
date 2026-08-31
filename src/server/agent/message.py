from typing import Literal

from src.shared.messages import (
    AgentMessage,
    AssistantMessage,
    ContentPart,
    TextContent,
    Usage,
    UserMessage,
)
from src.utils.time import now_timestamp

type StopReason = Literal["stop", "toolUse", "error", "aborted"]


def text(value: str) -> TextContent:
    return TextContent(text=value)


def create_user_message(value: str) -> UserMessage:
    return UserMessage(content=[text(value)], timestamp=now_timestamp())


def create_assistant_message(
    content: list[ContentPart],
    stop_reason: StopReason = "stop",
    error_message: str | None = None,
) -> AssistantMessage:
    return AssistantMessage(
        content=content,
        stop_reason=stop_reason,
        usage=Usage(input=0, output=0, total_tokens=0),
        timestamp=now_timestamp(),
        error_message=error_message,
    )


def message_text(message: AgentMessage) -> str:
    return "\n".join(block.text for block in message.content if block.type == "text")
