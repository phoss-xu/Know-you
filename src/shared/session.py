from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from src.shared.base import ProtocolModel
from src.shared.messages import AgentMessage


class SessionStartEntry(ProtocolModel):
    type: Literal["session"] = "session"
    version: Literal[1] = 1
    id: str
    timestamp: str
    cwd: str


class MessageEntry(ProtocolModel):
    type: Literal["message"] = "message"
    id: str
    parent_id: str | None
    timestamp: str
    message: AgentMessage


class CompactionEntry(ProtocolModel):
    type: Literal["compaction"] = "compaction"
    id: str
    parent_id: str | None
    timestamp: str
    summary: str
    first_kept_entry_id: str
    tokens_before: int


SessionEntry = Annotated[
    SessionStartEntry | MessageEntry | CompactionEntry,
    Field(discriminator="type"),
]

SESSION_ENTRY_ADAPTER: TypeAdapter[SessionEntry] = TypeAdapter(SessionEntry)
