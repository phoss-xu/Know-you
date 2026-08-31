# Know You — 代码库地图

仓库分两层：Python agent 在根目录，Web UI 在 `web/`。

```
know-you/
  main.py              # Python 入口（后续 agent / API）
  pyproject.toml       # uv 管理的 Python 依赖
  src/shared/          # 前后端共用的 JSON 协议（Pydantic）
  src/server/agent/    # loop / MockModel / 消息 helper（Step 2）
  web/                 # Next.js 前端
    src/app/           # 页面与布局
    src/api/           # 浏览器侧请求，组件不直接 fetch
    src/components/ui/ # shadcn 组件（源码在仓库里）
    src/lib/utils.ts   # cn() 类名合并
```

## 技术栈

| 层 | 选择 | 包管理器 |
| --- | --- | --- |
| 前端 | Next.js 16、React 19、TypeScript 5、Tailwind CSS 4、shadcn/ui | pnpm |
| Agent / 后端 | Python 3.14 | uv |

`uv` 只装 Python 包。Next.js / React / TypeScript 走 pnpm，不能用 `uv add`。

## 边界

- 对话、记忆、模型调用：Python（根目录）。
- 页面、交互、展示：`web/`。
- 前端调后端：只通过 `web/src/api/`。
- 后端 HTTP 框架尚未选定；需要对外接口时再加（倾向 FastAPI）。

## 常用命令

```bash
uv sync                 # Python 依赖
cd web && pnpm install  # 前端依赖
cd web && pnpm dev      # http://localhost:3000
uv run python main.py   # Python 入口
```
