# Know You

A Know you agent.

## 技术栈

前端用 **Next.js + React + TypeScript**（生产向，已选定）。Python agent 用 **uv**。两者包管理器不同：`uv` 不能安装 npm 包。

| 层 | 选择 | 包管理 |
| --- | --- | --- |
| 前端 `web/` | Next.js 16、React 19、TypeScript 5、Tailwind CSS 4、shadcn/ui | pnpm |
| Agent 根目录 | Python 3.14 | uv |

地图见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

## 开发

```bash
uv sync
cd web && pnpm dev
```

前端：http://localhost:3000  
Python：`uv run python main.py`
