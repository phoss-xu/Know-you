import math
from collections.abc import Callable

from src.server.agent.message import message_text, text
from src.shared.messages import AgentMessage, UserMessage
from src.shared.session import MessageEntry, SessionEntry
from src.utils.time import iso_to_timestamp


def build_context(path: list[SessionEntry]) -> list[AgentMessage]:
    latest = _find_last_index(path, lambda entry: entry.type == "compaction")
    if latest == -1:
        return [message for entry in path for message in entry_to_messages(entry)]

    compaction = path[latest]
    if compaction.type != "compaction":
        raise TypeError("Expected compaction entry")

    messages: list[AgentMessage] = [
        UserMessage(
            content=[
                text(
                    "以下是旧上下文摘要。后续回答必须参考它，但最近消息优先级更高。"
                    f"\n\n{compaction.summary}"
                )
            ],
            timestamp=iso_to_timestamp(compaction.timestamp),
        )
    ]

    found_first_kept = False
    for entry in path[:latest]:
        if entry.id == compaction.first_kept_entry_id:
            found_first_kept = True
        if found_first_kept:
            messages.extend(entry_to_messages(entry))

    for entry in path[latest + 1 :]:
        messages.extend(entry_to_messages(entry))
    return messages


def entry_to_messages(entry: SessionEntry) -> list[AgentMessage]:
    if entry.type != "message":
        return []
    return [entry.message]


def summarize_entries(entries: list[MessageEntry]) -> str:
    return "\n".join(
        f"{entry.message.role}: {message_text(entry.message)}" for entry in entries
    )


def estimate_tokens(messages: list[AgentMessage]) -> int:
    return sum(math.ceil(len(message_text(message)) / 2) for message in messages)


def _find_last_index(
    items: list[SessionEntry], predicate: Callable[[SessionEntry], bool]
) -> int:
    for index in range(len(items) - 1, -1, -1):
        if predicate(items[index]):
            return index
    return -1
