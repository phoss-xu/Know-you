from src.server.agent.message import create_assistant_message, message_text, text
from src.server.agent.model import CompleteInput, TeachingModel
from src.shared.messages import AssistantMessage, ToolCallContent, ToolResultMessage
from src.utils.time import now_timestamp


class MockModel:
    async def complete(self, payload: CompleteInput) -> AssistantMessage:
        last = payload.messages[-1] if payload.messages else None
        if last is None:
            return create_assistant_message([text("还没有上下文。")])

        if last.role == "toolResult":
            return self.answerFromTool(last)

        if last.role != "user":
            return create_assistant_message(
                [text("当前没有新的用户目标，我会等待下一条输入。")]
            )

        user_text = message_text(last).lower()
        if self.includesAny(user_text, ["列出", "文件列表", "list", "files", "文件"]):
            return create_assistant_message(
                [
                    ToolCallContent(
                        id=f"call_{now_timestamp()}_list",
                        name="list_files",
                        arguments={"path": "."},
                    )
                ],
                "toolUse",
            )

        if self.includesAny(user_text, ["读取", "read", "打开", "查看"]):
            return create_assistant_message(
                [
                    ToolCallContent(
                        id=f"call_{now_timestamp()}_read",
                        name="read_file",
                        arguments={"path": self.pickFile(user_text)},
                    )
                ],
                "toolUse",
            )

        if self.includesAny(user_text, ["写", "笔记", "note", "保存"]):
            file_name = (
                "secret-note.md"
                if self.includesAny(user_text, ["secret", "秘密"])
                else "agent-loop-note.md"
            )
            return create_assistant_message(
                [
                    ToolCallContent(
                        id=f"call_{now_timestamp()}_write",
                        name="write_note",
                        arguments={
                            "fileName": file_name,
                            "content": (
                                "Agent Loop = context -> model -> tool execution"
                                " -> tool result -> next model request."
                            ),
                        },
                    )
                ],
                "toolUse",
            )

        return create_assistant_message(
            [
                text(
                    "教学版 Agent 收到你的问题。当前 MockModel 会在你提到"
                    "“列出文件”“读取文件”“写笔记”时调用工具；其他问题会直接回答。"
                )
            ]
        )

    def answerFromTool(self, tool_result: ToolResultMessage) -> AssistantMessage:
        output = message_text(tool_result)
        if tool_result.is_error:
            return create_assistant_message(
                [text(f"工具 {tool_result.tool_name} 执行失败：{output}")],
                "stop",
            )
        if tool_result.tool_name == "list_files":
            return create_assistant_message([text(f"我已经列出工作区文件：\n{output}")])
        if tool_result.tool_name == "read_file":
            return create_assistant_message(
                [text(f"我读取到了文件内容。关键内容如下：\n{output}")]
            )
        if tool_result.tool_name == "write_note":
            return create_assistant_message([text(f"笔记已经写入：{output}")])
        return create_assistant_message([text(f"工具结果：{output}")])

    def includesAny(self, value: str, keywords: list[str]) -> bool:
        return any(keyword in value for keyword in keywords)

    def pickFile(self, value: str) -> str:
        if "agent" in value:
            return "agent-notes.md"
        if "package" in value:
            return "package.json"
        return "README.md"
