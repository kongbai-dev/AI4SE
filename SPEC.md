# Gateloop 软件需求与设计规约

版本：0.1.0　状态：Implemented　日期：2026-08-27

## 1. 问题陈述

通用 Coding Agent 能读写文件和执行命令，但“模型在提示词中承诺安全”不可确定验证：模型可能路径越界、运行破坏性命令、忽略测试失败或在循环中耗尽预算。Gateloop 为开发者、AI4SE 学习者和需要审计自动化的小团队提供一个治理优先 Harness，将 LLM 限定为一次只产生一个动作，其他能力均落实为独立代码机制。价值在于离开真实 LLM 后，治理、工具、反馈、记忆、状态与停机仍可单测。

项目范围包括单工作区代码任务、文件工具、命令工具、HITL、SQLite 记忆/审计、WebUI、OpenAI-compatible Provider 和 Mock LLM。不包括多租户 SaaS、通用恶意代码检测、Git 托管平台写操作与自动部署。

## 2. 用户故事

1. 作为开发者，我希望用自然语言提交代码任务，从而让 Agent 在受控工作区内执行。
2. 作为仓库所有者，我希望路径越界和极危险命令被确定性拒绝，从而保护工作站数据。
3. 作为审批者，我希望删除与发布动作在执行前暂停并展示参数，从而保留最终控制权。
4. 作为开发者，我希望测试退出码和语法错误回灌给 Agent，从而使下一步能基于客观失败修正。
5. 作为维护者，我希望查看每次决策、治理结果、工具结果和反馈，从而复盘任务。
6. 作为重复使用者，我希望保存项目约定且按目标检索相关部分，从而减少上下文长度。
7. 作为管理员，我希望添加、检查、更新和删除 API Key 且永不回显，从而管理 Provider 凭据。
8. 作为评审者，我希望无需网络运行 Mock LLM 演示，从而确定性验收核心机制。

## 3. 领域与机制设计（项目 A 专项）

### 3.1 动作 / 工具

| 工具 | 输入 | 处理 | 输出 | 边界与错误 |
|---|---|---|---|---|
| `read_file` | 相对路径 | UTF-8 读取并截断 | 内容、是否截断 | 不存在/编码失败返回失败；越界先被拒绝 |
| `write_file` | 相对路径、内容 | 创建父目录并 UTF-8 写入 | 字节数、路径 | 仅允许扩展名；保护目录拒绝 |
| `list_files` | 相对目录 | 递归枚举文件并排序 | 文件列表、计数 | 输出按上限截断 |
| `run_command` | argv 字符串数组 | `shell=False`、超时、捕获输出 | stdout/stderr、退出码 | 仅白名单程序；超时/OS 错误失败 |
| `delete_file` | 相对路径 | 仅删除已有普通文件 | 删除结果 | 必须审批；目录拒绝 |
| `finish` | 摘要 | 进入成功终态 | 任务结果 | 无工具副作用 |

工具不公开绕过入口：`HarnessEngine` 在 `ToolRegistry.execute` 前必定调用 `GovernanceEngine.evaluate`。

### 3.2 客观反馈信号

- 命令：`returncode == 0` 为通过，否则生成 `command_failed/retryable=true`。
- Python 写入：使用标准库 `ast.parse`，语法错误含行号并回灌，成功生成 `syntax_valid`。
- 普通工具：执行异常生成 `tool_failed`；成功生成 `tool_succeeded`。
- 每个信号同时进入下一轮 message 与 SQLite 事件，Mock 下结果完全确定。

### 3.3 危险动作

风险分三态而非二值：

- `deny`：路径逃逸、保护目录、根删除、磁盘格式化、凭据读取、shell 链接符、未知工具、非白名单可执行程序；不会执行，拒绝原因回灌，允许模型提出替代动作。
- `require_approval`：删除普通文件、远程发布、依赖安装、SQL DROP 等；任务持久化为 `waiting_approval`，参数展示给人。
- `allow`：满足路径、命令、扩展名和工具白名单的低风险动作。

批准后执行原始持久化 `Action`，拒绝后进入 `cancelled`。步数预算在每次 LLM 动作后递增，达到上限进入 `failed`，防止拒绝循环。

### 3.4 记忆

跨会话记住项目测试命令、代码风格、架构决策和用户约定。`MemoryStore` 使用 SQLite key/content/tags，查询时分词并确定性计算 lexical score，只取 top 5，避免全量上下文。空 key/content 被拒绝，key 冲突执行更新，支持删除。

### 3.5 重点维度与编码方式

重点是**治理**，因为 Coding Agent 最严重的失败并非措辞不佳，而是副作用越界。贡献不是提示词，而是 `GovernanceEngine`、规则优先级、路径规范化、argv 结构、审批状态机、审计事件和停机预算的组合。移除 LLM 后，可直接构造 `Action` 并断言三态判定，也可用 `ScriptedLLM` 验证暂停/继续/拒绝。因此符合“机制必须是代码”的判据。

## 4. 功能规约

### 4.1 决策封装与主循环

输入为目标、工作区、相关记忆、最近 12 个事件与工具 schema。LLM 每轮只返回 `{tool, arguments, rationale}` JSON；解析失败进入 `failed`，不猜测或执行半结构化文本。动作依次通过治理、执行、反馈并回灌。`finish`、失败、取消、等待审批或步数耗尽均为显式停机条件。

### 4.2 任务与审计

创建任务返回 12 位随机 ID。状态集合固定为 `pending/running/waiting_approval/succeeded/failed/cancelled`。SQLite 持久化任务和 append-only events；详情 API 同时返回任务快照和时间线。未知 ID 返回 404。

### 4.3 Web/API

WebUI 支持创建真实任务、离线演示、任务列表、事件查看、审批和凭据管理。Pydantic 限制目标 1–4000 字符、步骤 1–50、秘密 1–1000 字符。缺少凭据时真实任务返回 HTTP 409 和可理解提示。OpenAPI 位于 `/docs`。

### 4.4 凭据

添加/更新使用同一 PUT，状态使用 GET，删除使用 DELETE。环境变量优先于本地文件。任何状态和日志不得包含明文；`.gitignore` 排除秘密文件。空值返回 422。Provider 网络失败只暴露异常类别，不附带授权头。

### 4.5 配置

`HarnessConfig` 声明工作区、步数、超时、输出上限、可执行程序、写扩展名和保护路径。示例在 `gateloop.example.json`。未知配置保存在 `extra`，便于向前兼容；生产实际由环境变量决定工作区、状态目录、模型和 base URL。

## 5. 非功能性需求

- 性能：本地治理单动作 P95 小于 10ms（不含工具/LLM）；列表和上下文输出最大 12,000 字符。
- 安全：路径 canonicalization、workspace containment、`shell=False`、命令白名单、保护目录、秘密脱敏、容器非 root。
- 可用性：错误为稳定 HTTP 状态和人类可读文字；离线演示无需配置。
- 可维护性：六个机制各自模块化、协议依赖可注入、Python 类型标注、Ruff。
- 可观测性：每个任务保存 action、governance、result、feedback、terminal event；日志带时间/级别并脱敏。
- 稳定性：步数上限、命令超时、输出截断、SQLite 事务；非法 LLM 输出 fail closed。
- 测试：核心机制不访问网络，语句覆盖率目标 ≥80%。

## 6. 系统架构

```mermaid
flowchart LR
  UI[WebUI / REST] --> E[HarnessEngine]
  E --> C[Context Builder]
  C --> M[(MemoryStore)]
  C --> L[LLMClient]
  L --> P[Action Parser]
  P --> G{GovernanceEngine}
  G -->|deny + reason| C
  G -->|approval| H[(TaskStore / HITL)]
  G -->|allow| T[ToolRegistry]
  T --> F[FeedbackEngine]
  F --> C
  E --> H
  K[CredentialStore] --> L
```

调用关系为同进程同步调用。外部依赖只有真实模式下的 OpenAI-compatible HTTPS 服务；Mock 模式不依赖网络。FastAPI 同源提供前端，SQLite 存任务、事件和记忆，本地秘密文件独立于数据库。

## 7. 数据模型

| 实体 | 核心字段 | 类型/约束 | 关系 |
|---|---|---|---|
| Task | id, goal, workspace, status, step_count, max_steps, pending_action, error, result | id PK；状态枚举；max 1–50 | 1:N Event |
| Event | id, task_id, kind, payload, created_at | 自增 PK；payload JSON | N:1 Task |
| Action | tool, arguments, rationale | tool 必须字符串；arguments 对象 | 嵌入 Task/Event |
| Memory | key, content, tags, updated_at | key PK；非空 | 独立项目知识 |
| FeedbackSignal | passed, category, message, retryable | 确定性派生 | 嵌入 Event |
| Credential | provider, secret | provider key；不经 API 读出 | 独立文件/环境变量 |

SQLite 当前未启用外键 pragma，完整性由 `TaskStore` 写入路径保证；未来迁移应启用 `PRAGMA foreign_keys=ON`。

## 8. 凭据与安全设计

威胁包括 Git 泄漏、日志泄漏、WebUI 未授权访问、进程环境可见、容器卷误挂载、任务诱导读取秘密和审批期间 TOCTOU。措施：凭据文件与 `.env` 忽略；日志正则脱敏；保护 `.env/.git/.gateloop`；API 只返回状态；生产使用平台 Secret；容器非 root；公开部署加身份认证；只挂载专用 workspace。

本地文件是可用性优先的 fallback，虽然尝试权限 0600，但在 Windows 上无法等价于 Credential Manager 加密。录入：Web PUT；查看：状态；更新：重复 PUT；删除：DELETE。生产推荐环境 Secret/Key Vault。审批展示不得包含秘密，LLM 也不得被允许读取凭据目录。

## 9. 分发设计

正式形式为 OCI/Docker 和 Python wheel。目标 Python 3.11+ 的 Windows/Linux/macOS x86_64/arm64；容器目标 Linux amd64/arm64。Wheel 需要 Python，Docker 只需 Docker Engine。`pip install .` 后用 `gateloop serve`；镜像用 8000 端口，挂载 `/workspace` 与 `/data`。Key 通过部署平台 Secret 或环境变量配置，不烘焙进镜像。

## 10. 技术选型

Python 便于自研循环、子进程和 AST 校验；FastAPI/Pydantic 提供严谨 API 边界；原生前端消除 Node 构建链；SQLite 适合单机审计；urllib 保持 Provider 适配层极薄；pytest + ScriptedLLM 满足确定性；Docker/Render 支持可复现分发。UI 采用自定义低饱和 paper/ink 设计，不依赖专有 Design System。

## 11. 验收标准

1. Mock LLM 提议 `rm -rf /` 时，不产生工具结果事件，而产生 `deny/cmd.root-delete`。
2. 文件路径为 `../secret` 时拒绝且不访问工作区外文件。
3. 删除文件时任务进入 `waiting_approval`；批准才删除，拒绝保留文件并取消任务。
4. 命令退出非零时产生 retryable feedback，下一次 LLM 调用上下文含 `command_failed`。
5. 写入非法 Python 时 AST 校验失败并回灌；有效代码通过。
6. Mock 脚本可复现危险拦截、失败修正和审批暂停，全部断言为 true。
7. API Key 未配置时真实任务返回 409；状态接口不返回秘密。
8. `pytest` 全通过、Ruff 全通过、覆盖率不低于 80%。
9. WebUI 可查看任务与事件并操作审批/凭据。
10. Docker 镜像以非 root 用户启动并通过 `/health`。

## 12. 风险与未决问题

- 正则规则可能误报/漏报；需基于审计样本版本化规则并增加 property-based tests。
- 允许的 Python/Node 程序本身可执行任意代码；Harness 不是 OS 沙箱，生产必须容器/VM 隔离。
- 审批参数在等待期间缺少文件哈希绑定，存在 TOCTOU；后续记录 inode/hash 并批准时复核。
- SQLite 单节点并发有限；多实例需 PostgreSQL 和任务锁。
- LLM 输出、费用、限流和 Provider 可用性不稳定；目前同步请求未重试。
- WebUI 无认证；线上公开前必须加 SSO/reverse proxy auth。
- 本地凭据文件不加密；生产必须使用托管 Secret。
- 待补外部证据：真实线上 URL、GitLab 绿色 Pipeline、远程 PR/MR、独立 Agent spec 验证记录。

