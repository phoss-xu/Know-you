from typing import Protocol

from src.shared.base import ProtocolModel
from src.shared.messages import AgentMessage, AssistantMessage, ToolDefinition


class CompleteInput(ProtocolModel):
    system_prompt: str
    messages: list[AgentMessage]
    tools: list[ToolDefinition]


class TeachingModel(Protocol):
    async def complete(self, payload: CompleteInput) -> AssistantMessage: ...
