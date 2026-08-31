import asyncio
import json
from pathlib import Path

from src.server.agent.loop import run_agent_loop
from src.server.agent.message import create_user_message
from src.server.agent.mockModel import MockModel
from src.server.agent.tools import create_tool_registry


async def main() -> None:
    registry = create_tool_registry(str(Path.cwd()))
    result = await run_agent_loop(
        system_prompt="你是教学 Agent。",
        messages=[create_user_message("列出工作区文件")],
        tools=registry.definitions(),
        model=MockModel(),
        tool_registry=registry,
    )
    print(
        json.dumps(
            [message.to_wire() for message in result.new_messages],
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
