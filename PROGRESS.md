# 记录当前开发进度

- 2026-08-28：确定技术栈。前端 Next.js 16 + React 19 + TypeScript（pnpm，目录 `web/`）；agent 侧 Python 3.14（uv）。依赖已安装。
- 2026-08-28：`web/` 已初始化 shadcn/ui（base-nova），基础组件 button / input / textarea / card。对话套件未加。
- 2026-08-31：Step 2 内存 loop + MockModel 已能跑通 smoke（`assistant -> toolResult -> assistant`）。未接 HTTP / JSONL / 真实工具实现。
