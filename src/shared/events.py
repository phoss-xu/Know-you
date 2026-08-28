from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from src.shared.base import ProtocolModel
from src.shared.messages import (
    AgentMessage,
    AssistantMessage,
    JsonObject,
    ToolDefinition,
    ToolResult,
    ToolResultMessage,
)
from src.shared.session import SessionEntry


class AgentStartEvent(ProtocolModel):
    type: Literal["agent_start"] = "agent_start"


class AgentEndEvent(ProtocolModel):
    type: Literal["agent_end"] = "agent_end"
    messages: list[AgentMessage]


class TurnStartEvent(ProtocolModel):
    type: Literal["turn_start"] = "turn_start"
    turn: int


class TurnEndEvent(ProtocolModel):
    type: Literal["turn_end"] = "turn_end"
    turn: int
    message: AssistantMessage
    tool_results: list[ToolResultMessage]


class MessageStartEvent(ProtocolModel):
    type: Literal["message_start"] = "message_start"
    message: AgentMessage


class MessageUpdateEvent(ProtocolModel):
    type: Literal["message_update"] = "message_update"
    message: AssistantMessage
    delta: str


class MessageEndEvent(ProtocolModel):
    type: Literal["message_end"] = "message_end"
    message: AgentMessage


class ToolExecutionStartEvent(ProtocolModel):
    type: Literal["tool_execution_start"] = "tool_execution_start"
    tool_call_id: str
    tool_name: str
    args: JsonObject


class ToolExecutionEndEvent(ProtocolModel):
    type: Literal["tool_execution_end"] = "tool_execution_end"
    tool_call_id: str
    tool_name: str
    result: ToolResult
    is_error: bool


class ToolPermissionEvent(ProtocolModel):
    type: Literal["tool_permission"] = "tool_permission"
    tool_call_id: str
    tool_name: str
    action: Literal["allow", "block", "rewrite"]
    original_args: JsonObject
    args: JsonObject
    reason: str | None = None


class BranchSwitchEvent(ProtocolModel):
    type: Literal["branch_switch"] = "branch_switch"
    leaf_id: str


class CompactionEvent(ProtocolModel):
    type: Literal["compaction"] = "compaction"
    summary: str
    tokens_before: int
    first_kept_entry_id: str


AgentEvent = Annotated[
    AgentStartEvent
    | AgentEndEvent
    | TurnStartEvent
    | TurnEndEvent
    | MessageStartEvent
    | MessageUpdateEvent
    | MessageEndEvent
    | ToolExecutionStartEvent
    | ToolExecutionEndEvent
    | ToolPermissionEvent
    | BranchSwitchEvent
    | CompactionEvent,
    Field(discriminator="type"),
]


class SessionResponse(ProtocolModel):
    session_id: str
    leaf_id: str | None
    messages: list[AgentMessage]
    events: list[AgentEvent]
    tools: list[ToolDefinition]
    entries: list[SessionEntry]


class CreateRunResponse(ProtocolModel):
    run_id: str


class RunDoneEvent(ProtocolModel):
    type: Literal["run_done"] = "run_done"
    session: SessionResponse


class RunErrorEvent(ProtocolModel):
    type: Literal["run_error"] = "run_error"
    error: str
    session: SessionResponse


RunStreamEvent = Annotated[
    AgentStartEvent
    | AgentEndEvent
    | TurnStartEvent
    | TurnEndEvent
    | MessageStartEvent
    | MessageUpdateEvent
    | MessageEndEvent
    | ToolExecutionStartEvent
    | ToolExecutionEndEvent
    | ToolPermissionEvent
    | BranchSwitchEvent
    | CompactionEvent
    | RunDoneEvent
    | RunErrorEvent,
    Field(discriminator="type"),
]

AGENT_EVENT_ADAPTER: TypeAdapter[AgentEvent] = TypeAdapter(AgentEvent)
RUN_STREAM_ADAPTER: TypeAdapter[RunStreamEvent] = TypeAdapter(RunStreamEvent)

