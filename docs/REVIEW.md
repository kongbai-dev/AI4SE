# Code Review 记录

日期：2026-08-27　基线：`69dc022` 及后续文档提交

## 1. Spec Compliance Review

| 检查项 | 证据 | 结论 |
|---|---|---|
| 自研主循环 | `engine.py::HarnessEngine.run` | 通过；无高层 Agent 框架 |
| 可注入 LLM | `LLMClient`、`ScriptedLLM` | 通过；测试无网络 |
| 工具分发 | `ToolRegistry` | 通过；5 工具 + finish |
| 治理代码化 | `GovernanceEngine` 与 guardrail tests | 通过；三态确定性 |
| 反馈闭环 | exit code / AST + engine context assertions | 通过 |
| 记忆 | SQLite + lexical top-k | 通过；按需注入 |
| 配置 | dataclass + example JSON + env | 通过 |
| HITL | waiting/approve/reject tests | 通过 |
| WebUI | task/demo/timeline/approval/credential | 通过 |
| 凭据 CRUD | API + unit tests + gitignore | 通过；生产后端仍需强化 |
| 自动测试 | 22 passed、82% | 通过 |
| CI/分发 | GitLab CI、wheel、Docker、Render | 配置通过；远程证据待补 |
| 线上 URL | README placeholder | 未完成；不得虚构 |

未定义扩张检查：没有自动联网、Git push、任意 shell、多 Agent 或宿主 Skill 寄生行为。

## 2. Code Quality Review

### 已修复

1. **Windows SQLite 句柄（P1）**：CLI demo 离开临时目录时 `WinError 32`。为 stores 添加 `close()` 并在 demo 清理前调用；复测通过。
2. **静态格式（P2）**：初版 Ruff 报 21 个 E501。统一 `ruff format` 并复检为 passed。
3. **空失败输出（P2）**：非零退出可能没有 stdout/stderr。反馈 fallback 为 `Tool execution failed`，exit code 仍在 metadata。

### 接受但需后续跟踪

1. **Python 是强能力（P1）**：允许 `python` 意味着脚本可绕过应用层文件规则。缓解为非 root 容器和专用 workspace；真正生产需 seccomp/VM/无网络沙箱。
2. **审批 TOCTOU（P1）**：pending Action 未绑定目标文件 hash。后续在提议/批准两时点比对 fingerprint。
3. **Web 无认证（P1）**：只适合 localhost；公网前需反向代理身份认证、CSRF 和审批角色。
4. **本地秘密未加密（P1）**：仅为 fallback；生产使用环境 Secret/Key Vault。
5. **同步 Provider（P2）**：请求期间占用 worker；后续改异步队列、取消和重试。
6. **SQLite 外键未开启（P2）**：当前 store 保证写入顺序；后续启用 pragma 并迁移。
7. **规则可绕过（P2）**：正则不是完整语义分析；增加结构化工具、更小的 allowlist 与 fuzz corpus。

## 3. 测试证据

```text
python -m ruff check src tests
All checks passed!

python -m pytest --cov=gateloop --cov-report=term-missing
22 passed
TOTAL 647 statements, 82% coverage

gateloop demo
danger_denied=true
failure_fed_back=true
safe_repair_created=true
destructive_action_paused=true
```

