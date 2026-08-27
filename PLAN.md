# Gateloop 实现计划

状态说明：`[x]` 已在当前仓库实现并本地验证；`[ ]` 需要提交者的外部账号或人工课程流程。依赖图：T1 → T2 → {T3,T4,T5} → T6 → T7；T8 可在 T6 后并行。

## [x] Task 1：领域建模与配置边界

- 目标：定义 Action、Task、Feedback、状态枚举和声明式限制。
- 文件：`src/gateloop/models.py`、`config.py`、`gateloop.example.json`。
- 实现：严格动作解析、固定终态、工作区/命令/扩展名/预算配置。
- 测试：非法 action、预算边界、配置加载（配置加载的更多边界列入后续）。
- 验证：`python -m pytest tests/test_engine.py tests/test_guardrails.py`
- 依赖：无。
- Commit：`05a6a8d`

## [x] Task 2：治理与工具分发（重点）

- 目标：所有动作先经三态治理，然后才能进入工具层。
- 文件：`guardrails.py`、`tools.py`。
- 实现：路径 canonicalization、保护目录、argv、白名单、deny/approval 规则、无 shell 执行、超时/截断。
- 测试：根删除、磁盘格式化、命令链、路径逃逸、未知程序、删除审批和安全命令。
- 异常/边界：字符串命令 fail closed；目录删除拒绝；工作区外路径拒绝。
- 验证：`python -m pytest tests/test_guardrails.py`
- 依赖：T1。
- Commit：`05a6a8d`

## [x] Task 3：主循环、HITL 与停机

- 目标：自行实现 context → LLM → parse → guard → tool → feedback 循环。
- 文件：`engine.py`、`llm.py`、`store.py`。
- 实现：单次 Provider 抽象、ScriptedLLM、审批持久化、继续/取消、step budget、事件时间线。
- 测试：Mock 完整循环、审批两分支、非法/耗尽、LLM 调用上下文变化。
- 验证：`python -m pytest tests/test_engine.py`
- 依赖：T1、T2。
- Commit：`05a6a8d`

## [x] Task 4：反馈闭环与记忆

- 目标：让客观传感器而非 LLM 自评推动修正，并按需注入跨会话知识。
- 文件：`feedback.py`、`memory.py`。
- 实现：退出码、AST 校验、错误分类、SQLite upsert/delete、词法 top-k。
- 测试：失败命令、合法/非法 Python、记忆更新/检索/删除/空值。
- 验证：`python -m pytest tests/test_feedback.py tests/test_memory.py`
- 依赖：T1；可与 T2 并行。
- Commit：`05a6a8d`

## [x] Task 5：凭据与可观测性

- 目标：完成 Key CRUD、状态查询、Git 保护、日志脱敏与审计。
- 文件：`credentials.py`、`observability.py`、`.gitignore`。
- 实现：环境变量优先、本地限制权限、状态不回显、多种密钥模式脱敏。
- 测试：CRUD、不回显、日志不含秘密。
- 验证：`python -m pytest tests/test_credentials.py`
- 依赖：T1；可与 T2/T4 并行。
- Commit：`05a6a8d`、`69dc022`

## [x] Task 6：API、WebUI 与机制演示

- 目标：让用户操作主要机制，提供 A.6 可重复演示。
- 文件：`api.py`、`cli.py`、`web/*`、`tests/test_api.py`。
- 实现：任务/审批/凭据/记忆 API、审计时间线、真实与离线入口、4 个演示断言。
- 测试：健康检查、Mock 演示、缺 Key、凭据与记忆 API。
- 验证：`gateloop demo && python -m pytest tests/test_api.py`
- 依赖：T2–T5。
- Commit：`a17dcd8`、`69dc022`

## [x] Task 7：测试、CI 与分发

- 目标：统一验证并提供 wheel、Docker、Render 和 GitLab Pipeline。
- 文件：`tests/*`、`pyproject.toml`、`Makefile`、`Dockerfile`、`.gitlab-ci.yml`、`render.yaml`。
- 测试：22 tests；覆盖率 82%；Ruff；Mock 演示；Docker healthcheck。
- 验证：`make test`、`make lint`、`docker build -t gateloop:0.1.0 .`。
- 依赖：T6。
- Commit：`69dc022`

## [x] Task 8：交付文档与 Review

- 目标：补齐 SPEC、计划、过程、Agent 日志、反思、评审、部署和证据模板。
- 文件：根目录六份必需文档、`docs/*`、`LICENSE`。
- 测试：对照两份课程清单逐项核验；所有未完成外部证据明确标注。
- 验证：`python scripts/check_delivery.py`（交付检查脚本随文档提交）。
- 依赖：T6；可与 T7 验证并行。
- Commit：以 `git log -1 --oneline` 的文档提交为准。

## [ ] Task 9：远程协作与线上证据（提交者执行）

- 目标：满足必须由个人账号产生的远程 PR/MR、CI 绿灯和线上 URL。
- 涉及：GitLab 项目、Render 服务、`docs/DEPLOYMENT_EVIDENCE.md`。
- 内容：推送仓库；从 `feature/*` 创建 MR；粘贴本地 Review；让 Pipeline 全绿；部署；验证 `/health`、WebUI 和 demo；记录 commit、URL、截图时间。
- 测试：公网无凭据也能访问 health/UI/demo；真实任务仅在安全认证后开启。
- 验证：`curl https://<service>/health`，GitLab Pipeline 页面，MR 页面。
- 依赖：T7/T8、提交者账号和 Secret。
- 状态：未执行，不在本地代码生成权限内。

