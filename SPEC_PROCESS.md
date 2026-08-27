# Gateloop 规约过程记录

## 1. Brainstorming 过程

最初问题不是“怎样让 LLM 更会写代码”，而是“当 LLM 只负责下一步决策时，哪些工程机制仍然成立”。讨论集中在四个问题：工具要不要支持任意 shell；危险行为按提示词、黑名单还是能力白名单约束；反馈采用模型自评还是系统传感器；记忆是全量历史还是按需项目约定。用户被界定为单人开发者/课程评审者，功能边界收缩到单工作区和单进程，排除多 Agent、自动 Git push、任意联网工具与生产多租户。

架构按六个 Harness 维度拆开：`LLMClient` 只做一次补全；`HarnessEngine` 掌握循环；`ToolRegistry` 掌握副作用；`GovernanceEngine` 在副作用前做决定；`FeedbackEngine` 从真实结果产生信号；`MemoryStore` 与 `TaskStore` 负责跨轮/跨会话状态。安全的原则是 fail closed、显式状态和最小能力。

## 2. 关键迭代

### 迭代一：从危险/安全二值到三态治理

- 原始方案：匹配危险模式后统一拒绝。
- AI 建议：永久拒绝与可由人承担的副作用应分开，否则 Agent 无法完成删除旧文件、安装依赖等正常任务。
- 最终方案：`deny / require_approval / allow`，并以 `waiting_approval` 持久化原始 Action。
- 修改原因：既不让模型绕过关键边界，也不把 Harness 做成只能读不能改的演示。

### 迭代二：从 shell 字符串到 argv + 无 shell

- 原始方案：接收一个 command 字符串，先用正则扫描再执行。
- AI 建议：正则无法可靠解析所有 shell 语法，且字符串执行易受连接符/重定向影响。
- 最终方案：LLM 必须输出 argv 数组，程序名还需白名单，执行固定 `shell=False`；出现 `; && || | > < backtick $(` 直接拒绝。
- 修改原因：结构化边界更容易确定性测试，减少命令注入面。

### 迭代三：从“运行测试”提示词到反馈对象

- 原始方案：系统提示要求模型在修改后检查代码并运行测试。
- AI 建议：模型自述“已检查”不是客观信号，且无法在移除真实 LLM 后验证。
- 最终方案：工具结果交给 `FeedbackEngine`，命令按 exit code、Python 文件按 `ast.parse` 产生 `FeedbackSignal`，同时进入下一轮上下文与事件库。
- 修改原因：失败分类、是否可重试和信号内容都成为可测试接口。

### 迭代四：从完整历史到相关记忆 + 近期事件

- 原始方案：每轮将全部任务历史和全部项目约定发送给模型。
- AI 建议：历史增长无界且会稀释失败信号。
- 最终方案：项目记忆 lexical top-5；事件只取最近 12 条；工具输出截断 12,000 字符。
- 修改原因：上下文可预测，跨会话信息仍能按目标进入。

## 3. AI 建议与人工决策

被采纳：三态治理、argv、无 shell、Mock LLM、AST 传感器、事件溯源、步数预算、同源 WebUI。被修改：建议使用 OS keyring，但考虑容器和无桌面环境的可运行性，交付采用环境 Secret 优先 + 本地受限文件 fallback，并在 SPEC 明确风险。被否决：使用 LangChain tool calling/agent executor，因为它会替代本项目必须自行实现的 loop；使用向量数据库，因为当前记忆量下词法检索更确定、更易离线测试；开放任意 Bash，因为白名单更符合最小权限。

人工判断保留了一个重要限制：Gateloop 不宣称自己是恶意代码沙箱。即使 `python` 在白名单内，脚本仍可能有任意能力，故生产安全必须与容器/VM、低权限用户和专用挂载组合，而不能由应用层正则独立承担。

## 4. SPEC 验证记录

### 当前 Agent 的实现验证

以 `SPEC.md` 与早期任务清单驱动 Mock 场景时，暴露三个问题：

1. 初版 CLI 演示在 Windows 清理临时目录时报 SQLite 文件占用。原因是两个 store 未显式关闭。修复为增加 `close()` 并在 demo 返回前释放连接。
2. 仅记录工具 stdout 时，`python -c "raise SystemExit(7)"` 没有输出，反馈信息为空。最终让 `FeedbackEngine` 在空输出时提供稳定的 `Tool execution failed`，同时保留 exit code metadata。
3. 单纯拒绝危险动作后若模型不断重复，会形成无界循环。明确 `step_count` 对每个 LLM action 递增，并用 `max_steps` 确定性停止。

规约 diff：

```diff
- 系统拦截危险命令。
+ 系统对每个动作返回 allow、require_approval 或 deny。
+ deny 原因回灌但仍消耗一步；达到 max_steps 后任务 failed。

- 系统保存任务状态。
+ 状态固定为 pending、running、waiting_approval、succeeded、failed、cancelled。
+ pending_action 与审计事件持久化到 SQLite。
```

### 独立 Agent 验证状态

课程要求的“另一个 Agent 依据 SPEC/PLAN 执行部分 Task”需要独立运行证据。本次本地生成过程没有获得第二个独立 Agent 会话，因此**不伪造结果**。已提供 `docs/INDEPENDENT_AGENT_VALIDATION.md`，其中包含可直接交给另一个 Agent 的 Task 2/3 验证提示、记录表和期望差异格式。提交者应在最终提交前运行一次，并把真实对话/commit/发现写回该文件；这一项是当前材料唯一的规约过程外部待办之一。

## 5. 规约过程总结

最有效的是先写出“移除 LLM 后如何断言”，它迫使设计从提示词转向函数接口。三态风险和显式状态机也显著降低了实现歧义。不够有效的是早期低估运行环境差异，Windows SQLite 句柄问题直到机制演示才出现；如果只跑单测而不跑 CLI 会遗漏。最容易遗漏的还有审批等待期间工作区变化、凭据文件的操作系统差异和公开 WebUI 鉴权。

SPEC 使模块边界、错误语义和验收样例先于 UI 固定，后续测试几乎可从验收标准直接翻译。未来应更早加入 threat modeling、并发模型和 deployment evidence 任务，而不是在交付阶段才发现这些内容需要外部账号配合。

