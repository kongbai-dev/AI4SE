# Gateloop Agent 开发日志

说明：开发 Agent 为 Codex（GPT-5 系列，本地 Codex Desktop）。本次没有调用外部 Superpowers 插件；下文的 brainstorming、planning、TDD、review 指采用了对应工程方法，不冒充已运行的 Skill。所有测试均在 `D:\复习资料\new\gateloop` 离线执行，真实 OpenAI API 未调用。

## 2026-08-27 13:50 — 需求解析与方案设计

- Task：T1、SPEC brainstorming。
- 方法：brainstorming、writing-plans。
- Context：提供 `通用要求.md` 与 `AI4SE_Final_Project_A_Coding_Agent_Harness.md`；约束为项目 A gateloop、提交完整材料和代码。
- Agent 输出：选择治理为重点；定义六维架构、三态风险、Mock LLM、SQLite 事件/记忆、FastAPI + 原生 Web。
- 人工调整：没有线上平台账号权限，决定明确输出部署待办而不虚构 URL/CI 记录。
- 总结：最关键 Prompt 约束是“机制移除真实 LLM 后仍可测试”。

## 2026-08-27 14:00 — Harness 内核

- Task：T1–T5。
- 方法：test-driven-development、context engineering。
- Context：先实现 Action/Task/Config，再将 LLM、工具、治理、反馈、记忆和 store 作为注入依赖。
- Agent 输出：12 个核心 Python 模块；主循环、三态治理、路径围栏、argv 白名单、HITL、AST/exit-code 反馈、SQLite memory/events、凭据 CRUD、日志脱敏。
- 测试结果：首轮 `pytest -q` 为 22 passed。
- Commit：`05a6a8d feat: implement governance-first harness core`。
- 人工调整：Provider 只保留单次 HTTP completion，不引入高层 Agent SDK。
- 总结：显式 dataclass 与事件 schema 让 Mock 断言直接对应规约。

## 2026-08-27 14:15 — WebUI、API 与演示

- Task：T6。
- 方法：incremental delivery、mechanism demonstration。
- Context：WebUI 必须覆盖任务、状态、结果、错误、审批与凭据；演示必须无网络。
- Agent 输出：FastAPI REST、OpenAPI、paper/ink 风格响应式 WebUI、四步 ScriptedLLM 演示和 CLI。
- Commit：`a17dcd8 feat: add web api ui and mechanism demo`。
- 测试结果：API 测试通过；demo 业务断言全部 true。
- 人工调整：真实任务缺 Key 使用 409；状态接口不回显秘密。
- 总结：把演示同时放在 CLI 和 WebUI，使课程评审不需要安装 Provider Key。

## 2026-08-27 14:25 — Review、故障修复与交付流水线

- Task：T7，requesting-code-review。
- Context：执行 Ruff、覆盖率测试和独立 CLI demo；平台为 Windows/Python 3.11.9。
- Agent 输出：GitLab CI 的 lint/unit-test/wheel/docker jobs，Docker 非 root 镜像，Render Blueprint，Makefile。
- 发现：Ruff 初次报告 21 个超长行；CLI 在 Windows 临时目录清理时报 `WinError 32`。
- 人工调整：运行统一格式化；为 TaskStore/MemoryStore 增加 `close()`，demo 显式关闭连接后复测。
- 最终结果：Ruff passed；22 passed；coverage 82%；demo 4/4；commit `69dc022 test: add deterministic harness suite and delivery pipeline`。
- 总结：机制脚本比单元测试多发现一个资源生命周期缺陷。

## 2026-08-27 14:35 — 文档与提交审计

- Task：T8。
- 方法：spec-compliance-review、code-quality-review、reflection。
- Context：逐条对照通用要求和 A 专项，要求不把模板写成已发生证据。
- Agent 输出：六份必需文档、Review、部署指南、外部证据表、独立 Agent 验证提示、交付检查脚本和 MIT License。
- 人工调整：线上 URL、远程 PR、GitLab 绿灯、第二 Agent 会话标记为待提交者完成，避免学术记录失真。
- Commit：见 `git log -1 --oneline`。
- 总结：交付物分为“本地可证实产物”和“账号相关外部证据”，两者不可混写。

