import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal

from src.server.agent.message import text
from src.shared.messages import JsonObject, ToolCallContent, ToolResultMessage
from src.utils.time import now_timestamp


@dataclass(frozen=True, kw_only=True)
class AllowDecision:
    action: Literal["allow"] = "allow"
    reason: str | None = None


@dataclass(frozen=True, kw_only=True)
class BlockDecision:
    action: Literal["block"] = "block"
    reason: str


@dataclass(frozen=True, kw_only=True)
class RewriteDecision:
    action: Literal["rewrite"] = "rewrite"
    args: JsonObject
    reason: str | None = None


type ToolDecision = AllowDecision | BlockDecision | RewriteDecision

type BeforeToolCall = Callable[
    [ToolCallContent], Awaitable[ToolDecision] | ToolDecision
]


async def decide_tool_call(
    tool_call: ToolCallContent,
    before_tool_call: BeforeToolCall | None,
) -> ToolDecision:
    if before_tool_call is None:
        return AllowDecision()
    decision = before_tool_call(tool_call)
    if inspect.isawaitable(decision):
        return await decision
    return decision


def create_blocked_tool_result(
    tool_call: ToolCallContent, reason: str
) -> ToolResultMessage:
    return ToolResultMessage(
        tool_call_id=tool_call.id,
        tool_name=tool_call.name,
        content=[text(f"Tool call blocked: {reason}")],
        details={"blocked": True, "reason": reason},
        is_error=True,
        timestamp=now_timestamp(),
    )
