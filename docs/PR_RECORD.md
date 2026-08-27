# PR / MR 记录模板

## MR：Governance-first harness core

- 对应 Task：T1–T5
- 分支建议：`feature/harness-core`
- 基线 commit：`05a6a8d`
- 实现：主循环、工具、治理、反馈、记忆、凭据和审计。
- Agent：Codex；人工 Review 重点见 `docs/REVIEW.md`。
- 测试：粘贴远程 Pipeline 结果，不要只写“passed”。
- 人工修改：记录 reviewer 要求及修改 commit。
- MR URL / reviewer / merge SHA：待远程仓库创建后填写。

## MR：WebUI, tests and delivery

- 对应 Task：T6–T8
- 分支建议：`feature/web-delivery`
- 基线 commits：`a17dcd8`、`69dc022`、文档提交。
- 实现：API、WebUI、Mock demo、测试、CI、Docker、文档。
- Review：重点核对无认证公网风险、秘密处理和部署证据。
- MR URL / reviewer / merge SHA：待远程仓库创建后填写。

