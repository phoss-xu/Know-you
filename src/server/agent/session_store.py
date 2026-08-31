import json
from pathlib import Path

from src.server.agent.session_context import (
    build_context as context_from_path,
    estimate_tokens,
    summarize_entries,
)
from src.shared.messages import AgentMessage
from src.shared.session import (
    SESSION_ENTRY_ADAPTER,
    CompactionEntry,
    MessageEntry,
    SessionEntry,
    SessionStartEntry,
)
from src.utils.time import now_iso

_SESSION_ID = "teaching-session"


class JsonlSessionStore:
    def __init__(self, file_path: str, cwd: str) -> None:
        self._file_path = Path(file_path)
        self._cwd = cwd
        self._entries: list[SessionEntry] = []
        self._by_id: dict[str, SessionEntry] = {}
        self._leaf_id: str | None = None
        self._counter = 0
        self._load_or_create()

    def get_session_id(self) -> str:
        return _SESSION_ID

    def get_entries(self) -> list[SessionEntry]:
        return list(self._entries)

    def get_leaf_id(self) -> str | None:
        return self._leaf_id

    def switch_leaf(self, leaf_id: str) -> None:
        if leaf_id not in self._by_id:
            raise ValueError(f"Unknown session entry: {leaf_id}")
        self._leaf_id = leaf_id

    async def reset(self) -> None:
        if self._file_path.exists():
            self._file_path.unlink()
        self._entries.clear()
        self._by_id.clear()
        self._leaf_id = None
        self._counter = 0
        self._write_header()

    async def append_message(self, message: AgentMessage) -> str:
        entry_id = self._next_id()
        entry = MessageEntry(
            id=entry_id,
            parent_id=self._leaf_id,
            timestamp=now_iso(),
            message=message,
        )
        await self._append_entry(entry)
        self._leaf_id = entry_id
        return entry_id

    async def compact_if_needed(
        self, max_approx_tokens: int, keep_recent_messages: int
    ) -> CompactionEntry | None:
        tokens_before = estimate_tokens(self.build_context())
        if tokens_before <= max_approx_tokens:
            return None

        message_entries = [entry for entry in self._path_to_leaf() if entry.type == "message"]
        kept = message_entries[-keep_recent_messages:]
        summarized = message_entries[:-keep_recent_messages]
        if not kept:
            return None

        return await self._append_compaction_entry(
            summarize_entries(summarized),
            kept[0].id,
            tokens_before,
        )

    def build_context(self) -> list[AgentMessage]:
        return context_from_path(self._path_to_leaf())

    def _load_or_create(self) -> None:
        if not self._file_path.exists():
            self._write_header()
            return

        lines = [
            line for line in self._file_path.read_text(encoding="utf-8").split("\n") if line
        ]
        for line in lines:
            entry = SESSION_ENTRY_ADAPTER.validate_json(line)
            self._entries.append(entry)
            if entry.type != "session":
                self._by_id[entry.id] = entry
                self._leaf_id = entry.id
                self._counter = max(self._counter, _entry_number(entry.id))

        if not any(entry.type == "session" for entry in self._entries):
            self._entries.clear()
            self._by_id.clear()
            self._leaf_id = None
            self._counter = 0
            self._write_header()

    def _write_header(self) -> None:
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        header = SessionStartEntry(id=_SESSION_ID, timestamp=now_iso(), cwd=self._cwd)
        self._entries.append(header)
        self._file_path.write_text(f"{_to_jsonl(header)}\n", encoding="utf-8")

    async def _append_compaction_entry(
        self, summary: str, first_kept_entry_id: str, tokens_before: int
    ) -> CompactionEntry:
        entry = CompactionEntry(
            id=self._next_id(),
            parent_id=self._leaf_id,
            timestamp=now_iso(),
            summary=summary,
            first_kept_entry_id=first_kept_entry_id,
            tokens_before=tokens_before,
        )
        await self._append_entry(entry)
        self._leaf_id = entry.id
        return entry

    async def _append_entry(self, entry: SessionEntry) -> None:
        self._entries.append(entry)
        if entry.type != "session":
            self._by_id[entry.id] = entry
        with self._file_path.open("a", encoding="utf-8") as file:
            file.write(f"{_to_jsonl(entry)}\n")

    def _path_to_leaf(self) -> list[SessionEntry]:
        if self._leaf_id is None:
            return []
        path: list[SessionEntry] = []
        current = self._by_id.get(self._leaf_id)
        while current is not None:
            path.insert(0, current)
            parent_id = getattr(current, "parent_id", None)
            current = self._by_id.get(parent_id) if parent_id else None
        return path

    def _next_id(self) -> str:
        self._counter += 1
        return f"entry_{self._counter}"


def _entry_number(entry_id: str) -> int:
    raw = entry_id.removeprefix("entry_")
    return int(raw) if raw.isdigit() else 0


def _to_jsonl(entry: SessionEntry) -> str:
    return json.dumps(entry.model_dump(by_alias=True), ensure_ascii=False)
