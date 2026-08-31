from collections.abc import Callable
from dataclasses import dataclass

from src.server.agent.message import create_assistant_message, text
from src.server.agent.model import CompleteInput, TeachingModel
from src.server.agent.permission import (
    BeforeToolCall,
    create_blocked_tool_result,
    decide_tool_call,
)
from src.server.agent.tools import ToolRegistry
from src.shared.events import (
    AgentEndEvent,
    AgentEvent,
    AgentStartEvent,
    MessageEndEvent,
    MessageStartEvent,
    MessageUpdateEvent,
    ToolExecutionEndEvent,
    ToolExecutionStartEvent,
    ToolPermissionEvent,
    TurnEndEvent,
    TurnStartEvent,
)
from src.shared.messages import (
    AgentMessage,
    ToolCallContent,
    ToolDefinition,
    ToolResult,
    ToolResultMessage,
)
from src.utils.time import now_timestamp


@dataclass
class LoopResult:
    new_messages: list[AgentMessage]
    events: list[AgentEvent]


async def run_agent_loop(
    *,
    system_prompt: str,
    messages: list[AgentMessage],
    tools: list[ToolDefinition],
    model: TeachingModel,
    tool_registry: ToolRegistry,
    max_turns: int = 6,
    before_tool_call: BeforeToolCall | None = None,
    on_event: Callable[[AgentEvent], None] | None = None,
) -> LoopResult:
    events: list[AgentEvent] = []

    def emit(event: AgentEvent) -> None:
        events.append(event)
        if on_event is not None:
            on_event(event)

    context = list(messages)
    new_messages: list[AgentMessage] = []
    emit(AgentStartEvent())

    for turn in range(1, max_turns + 1):
        emit(TurnStartEvent(turn=turn))
        assistant = await model.complete(
            CompleteInput(system_prompt=system_prompt, messages=context, tools=tools)
        )
        context.append(assistant)
        new_messages.append(assistant)
        _emit_message_lifecycle(assistant, emit)

        if assistant.stop_reason in ("error", "aborted"):
            emit(TurnEndEvent(turn=turn, message=assistant, tool_results=[]))
            emit(AgentEndEvent(messages=new_messages))
            return LoopResult(new_messages, events)

        tool_calls = [block for block in assistant.content if block.type == "toolCall"]
        if not tool_calls:
            emit(TurnEndEvent(turn=turn, message=assistant, tool_results=[]))
            emit(AgentEndEvent(messages=new_messages))
            return LoopResult(new_messages, events)

        tool_results: list[ToolResultMessage] = []
        for tool_call in tool_calls:
            decision = await decide_tool_call(tool_call, before_tool_call)
            if decision.action != "allow":
                emit(
                    ToolPermissionEvent(
                        tool_call_id=tool_call.id,
                        tool_name=tool_call.name,
                        action=decision.action,
                        reason=decision.reason,
                        original_args=tool_call.arguments,
                        args=(
                            decision.args
                            if decision.action == "rewrite"
                            else tool_call.arguments
                        ),
                    )
                )

            if decision.action == "block":
                blocked = create_blocked_tool_result(tool_call, decision.reason)
                tool_results.append(blocked)
                context.append(blocked)
                new_messages.append(blocked)
                _emit_message_lifecycle(blocked, emit)
                continue

            executable = (
                tool_call.model_copy(update={"arguments": decision.args})
                if decision.action == "rewrite"
                else tool_call
            )
            emit(
                ToolExecutionStartEvent(
                    tool_call_id=executable.id,
                    tool_name=executable.name,
                    args=executable.arguments,
                )
            )
            tool_result = await _execute_tool_call(executable, tool_registry)
            tool_results.append(tool_result)
            context.append(tool_result)
            new_messages.append(tool_result)
            emit(
                ToolExecutionEndEvent(
                    tool_call_id=executable.id,
                    tool_name=executable.name,
                    result=ToolResult(
                        content=tool_result.content, details=tool_result.details
                    ),
                    is_error=tool_result.is_error,
                )
            )
            _emit_message_lifecycle(tool_result, emit)

        emit(TurnEndEvent(turn=turn, message=assistant, tool_results=tool_results))

    guardrail = create_assistant_message(
        [text(f"教学版 Agent 已达到最大轮次 {max_turns}，为避免无限循环已停止。")],
        "error",
        "max_turns_exceeded",
    )
    new_messages.append(guardrail)
    _emit_message_lifecycle(guardrail, emit)
    emit(AgentEndEvent(messages=new_messages))
    return LoopResult(new_messages, events)


async def _execute_tool_call(
    tool_call: ToolCallContent, tool_registry: ToolRegistry
) -> ToolResultMessage:
    try:
        result = await tool_registry.execute(tool_call.name, tool_call.arguments)
        return ToolResultMessage(
            tool_call_id=tool_call.id,
            tool_name=tool_call.name,
            content=result.content,
            details=result.details,
            is_error=False,
            timestamp=now_timestamp(),
        )
    except Exception as error:
        return ToolResultMessage(
            tool_call_id=tool_call.id,
            tool_name=tool_call.name,
            content=[text(str(error))],
            is_error=True,
            timestamp=now_timestamp(),
        )


def _emit_message_lifecycle(
    message: AgentMessage, emit: Callable[[AgentEvent], None]
) -> None:
    emit(MessageStartEvent(message=message))
    if message.role == "assistant":
        for block in message.content:
            if block.type == "text":
                emit(MessageUpdateEvent(message=message, delta=block.text))
    emit(MessageEndEvent(message=message))
