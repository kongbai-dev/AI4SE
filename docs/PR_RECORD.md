# PR / MR 与分支记录

核验日期：2026-09-01。远端分支已经存在，但尚未创建真实 PR/MR；因此下列内容是可核验的分支/提交记录，不将计划中的 PR 冒充为已完成。

## MR：Governance-first harness core

- 对应 Task：T1–T5
- 远程分支：`feature/harness-core`
- 基线 commit：`05a6a8d`
- 实现：主循环、工具、治理、反馈、记忆、凭据和审计。
- Agent：Codex；人工 Review 重点见 `docs/REVIEW.md`。
- 测试：2026-09-01 本地测试 22 passed、覆盖率 82%、Ruff passed。
- PR/MR URL：未创建。
- Reviewer / merge SHA：无；该分支提交已在当前 `main` 历史中。

## MR：WebUI, tests and delivery

- 对应 Task：T6–T8
- 远程分支：`feature/web-ui`、`ci/delivery`
- 基线 commits：`a17dcd8`、`69dc022`、文档提交。
- 实现：API、WebUI、Mock demo、测试、CI、Docker、文档。
- Review：本地 Review 见 `docs/REVIEW.md`，已记录无认证公网风险、秘密处理和部署边界。
- PR/MR URL：未创建。
- Reviewer / merge SHA：无；两个分支提交已在当前 `main` 历史中。

## 远端核验证据

- 仓库：[https://github.com/kongbai-dev/AI4SE](https://github.com/kongbai-dev/AI4SE)
- 分支截图：`docs/evidence/屏幕截图 2026-08-31 232530.png`
- 提交截图：`docs/evidence/屏幕截图 2026-08-31 232504.png`

若课程严格要求 PR Review，需要从新的、有实际差异的分支创建 PR 并由真实 Reviewer 审查；现有祖先分支不能伪造为尚未发生的 PR。
