# Gateloop

Gateloop 是一个**治理优先的 Coding Agent Harness**。它把 LLM 限定为“提出下一步动作”的决策器，主循环、工具执行、工作区围栏、风险分级、人工审批、反馈回灌、记忆与停机全部由本项目代码实现；未使用 LangChain AgentExecutor、AutoGen、CrewAI 等现成 Agent 循环。

> 当前交付状态：代码、WebUI、Docker/CI 配置和离线演示均可用；**WebUI 未部署到公网**，当前只有经过验证的本地运行地址。真实证据和未完成项记录在 `docs/DEPLOYMENT_EVIDENCE.md`。

远程源码仓库：[https://github.com/kongbai-dev/AI4SE](https://github.com/kongbai-dev/AI4SE)。真实证据与未完成项见 [`docs/DEPLOYMENT_EVIDENCE.md`](docs/DEPLOYMENT_EVIDENCE.md)。

## 1. 项目简介

Coding Agent 能写文件、执行命令，也可能误删文件、越过工作区或反复进行无效尝试。Gateloop 面向需要可控自动化的开发者、课程研究者和小型团队，保证每个动作遵循固定路径：

```text
组织上下文 → 单次 LLM 决策 → 严格解析 → 确定性治理 → 工具执行
       ↑                                      ↓
       └────────── 客观反馈 / 审计事件 ────────┘
```

主要贡献是深度治理机制：`allow / require_approval / deny` 三态决策、工作区路径围栏、命令 argv 约束、可执行文件白名单、危险模式识别，以及可恢复的 HITL 状态机。

## 2. 功能介绍

- 自研 Harness 主循环：上下文、决策、动作、反馈和停机由 `HarnessEngine` 明确编排。
- 工具层：读取/写入/枚举/删除文件、无 shell 命令执行；所有动作必须先过治理层。
- 治理层：路径逃逸与关键危险命令直接拒绝，删除/发布/依赖安装等动作暂停审批。
- 反馈层：命令退出码与 Python AST 语法检查形成客观信号并回灌下一轮。
- 记忆层：SQLite 持久化项目约定，基于查询词按需检索，避免全量注入。
- WebUI：创建任务、运行 Mock 演示、查看状态/审计事件、审批动作、管理凭据。
- 可观测性：append-only 任务事件时间线与日志 API Key 脱敏。

## 3. 技术栈

| 层 | 技术 | 理由 |
|---|---|---|
| Harness | Python 3.11、标准库 | 类型清晰，子进程和 AST 校验成熟 |
| API | FastAPI、Pydantic | 输入校验和 OpenAPI 自动生成 |
| WebUI | 原生 HTML/CSS/JavaScript | 零构建、容器简单、审计 UI 足够 |
| 数据 | SQLite | 单机持久化，事务和审计查询简单 |
| LLM | 自写 OpenAI-compatible 单次请求适配器 | 只使用底层补全 API，不借用 Agent loop |
| 测试 | pytest、TestClient、ScriptedLLM | 网络隔离且完全确定性 |
| 分发 | Python wheel、Docker | 同时支持本机与容器 |
| 部署 | Render Blueprint | `render.yaml` 可复现配置 |

## 4. 安装

需要 Python 3.11+：

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## 5. 运行

```bash
gateloop serve --host 127.0.0.1 --port 8000
```

浏览器访问 `http://127.0.0.1:8000`，API 文档为 `http://127.0.0.1:8000/docs`。默认工作区是启动目录；生产环境应通过 `GATELOOP_WORKSPACE` 指向专用、低权限目录。

无需 API Key 的确定性机制演示：

```bash
gateloop demo
```

演示会断言：危险删除被拒绝、注入失败被反馈、Agent 下一步改为安全写入、删除动作进入 HITL 暂停。

## 6. API Key / 凭据配置

WebUI 的“OpenAI 凭据”支持添加、状态查看、更新和删除；状态接口只返回 `configured/not_configured`，绝不回显 Key。也可设置环境变量（优先级更高）：

```bash
GATELOOP_OPENAI_API_KEY=your-key
GATELOOP_MODEL=gpt-4.1-mini
```

本地 UI 录入的 Key 存在 `.gateloop/credentials.json`，进程尝试设为仅当前用户可读，且已被 `.gitignore` 排除。该方案不等同于硬件/OS 密钥库；生产环境应使用部署平台 Secret 或 Key Vault，并禁止把 `.gateloop` 目录挂载给其他租户。更新即再次 PUT，删除使用 UI 或 `DELETE /api/credentials/openai`。

## 7. 测试

```bash
make test
# Windows 无 make 时：
python -m pytest --cov=gateloop --cov-report=term-missing
python -m ruff check src tests
gateloop demo
```

本次本地验证结果：22 tests passed，语句覆盖率 82%，Ruff 通过，演示 4/4 断言通过。测试不访问网络，不需要真实 LLM。

## 8. 分发

Wheel：

```bash
python -m pip install build
python -m build
python -m pip install dist/gateloop-0.1.0-py3-none-any.whl
```

Docker（Linux amd64/arm64，宿主需 Docker）：

```bash
docker build -t gateloop:0.1.0 .
docker run --rm -p 8000:8000 \
  -e GATELOOP_OPENAI_API_KEY=your-key \
  -v "$(pwd)/workspace:/workspace" \
  -v gateloop-data:/data gateloop:0.1.0
```

容器使用非 root 用户，不应挂载宿主仓库以外的目录。

## 9. 部署

- 目标平台：Render（Docker Web Service + 1GB persistent disk）。
- 前后端结构：FastAPI 同源托管 REST API 和静态 WebUI，无跨域依赖。
- 配置：仓库根目录已有 `render.yaml`；在平台 Secret 中设置 `GATELOOP_OPENAI_API_KEY`。
- CI/CD：GitLab CI 执行 lint、`unit-test`、wheel 构建和 Docker 构建。
- WebUI URL：未部署到公网；本地运行地址为 `http://127.0.0.1:8000`。

部署与取证步骤见 [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)。

## 10. 项目目录结构

```text
gateloop/
├── src/gateloop/       # 内核、API、CLI、WebUI
├── tests/              # 22 个确定性测试
├── docs/               # 部署、评审、演示和提交记录
├── SPEC.md             # 需求与设计规约
├── PLAN.md             # 实现任务与 commit
├── SPEC_PROCESS.md     # 规约迭代过程
├── AGENT_LOG.md        # Agent 开发记录
├── REFLECTION.md       # 反思报告
├── Dockerfile
├── render.yaml
├── .gitlab-ci.yml
└── pyproject.toml
```

## 11. 安全边界

- 只允许访问解析后仍位于 `GATELOOP_WORKSPACE` 内、且不含保护目录的路径。
- 命令只能是 argv 数组，`shell=False`；禁止 shell 链接符、磁盘格式化、根目录删除和凭据读取模式。
- 删除、远程发布、依赖安装等产生显著副作用的动作需审批。
- LLM 会收到目标、相关记忆、最近事件和工具结果；文件内容仅在调用 `read_file` 后发送。
- 审计数据库记录动作参数，故不应让任务把个人信息或秘密放入命令参数/文件内容。
- WebUI 当前无账号系统，只适合单用户可信网络；公开部署必须在反向代理增加身份认证与 TLS。

## 12. 已知限制

- 单进程、单节点 SQLite，不面向多租户或高并发生产负载。
- 审批后的动作在同一工作区继续执行；未实现文件内容哈希锁，审批等待期间的 TOCTOU 仍是风险。
- 命令规则是保守的正则与白名单，不构成通用恶意代码沙箱；建议额外使用容器/VM 隔离。
- 真实 Provider 目前只实现 OpenAI-compatible Chat Completions；Mock 不受此限制。
- 线上地址、GitLab Pipeline 截图和远程 PR 必须由提交者使用自己的账号补充。

## 13. 第三方依赖与许可证

- FastAPI（MIT）、Starlette（BSD-3-Clause）、Pydantic（MIT）、Uvicorn（BSD-3-Clause）
- pytest（MIT）、pytest-cov（MIT）、HTTPX（BSD-3-Clause）、Ruff（MIT）

项目源码采用 MIT License。依赖版本范围记录在 `pyproject.toml`，正式发布前应生成锁文件与 SBOM。
