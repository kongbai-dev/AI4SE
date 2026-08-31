# 本地验证记录

环境：Windows，Python 3.11.9，Git 2.46.0，日期 2026-08-27。

| 检查 | 结果 |
|---|---|
| `python -m ruff check src tests scripts` | All checks passed |
| `python -m pytest --cov=gateloop` | 22 passed；82% coverage |
| `gateloop demo` | 4/4 assertions true，进程退出 0 |
| `python scripts/check_delivery.py` | 19 required files present |
| `GET /health` | HTTP 200，status=ok，version=0.1.0 |
| `GET /` | HTTP 200，页面包含 Gateloop |
| `POST /api/demo` | HTTP 201，succeeded，4 steps |
| `python -m build` | sdist 与 wheel 构建成功 |
| `docker build -t gateloop:0.1.0 .` | 未执行成功：本机 Docker Desktop daemon 未启动 |

Dockerfile 的远程构建由 `.gitlab-ci.yml` 的 `docker-build` job 覆盖；最终提交前仍应在 Docker daemon 可用的机器或 GitLab Runner 上取得真实绿灯，并写入 `DEPLOYMENT_EVIDENCE.md`。

## 2026-09-01 复验

环境：Windows，Python 3.11.9，时区 Asia/Shanghai。

| 检查 | 结果 |
|---|---|
| `python -m pytest --cov=gateloop --cov-report=term` | 22 passed；82% coverage |
| `python -m ruff check src tests scripts` | All checks passed |
| `python scripts/check_delivery.py` | 19 required files；20 test functions |
| `gateloop demo` | 4/4 assertions true；进程退出 0 |
| `GET http://127.0.0.1:8765/health` | HTTP 200；status=ok；version=0.1.0 |
| `GET http://127.0.0.1:8765/` | HTTP 200；Edge headless 成功渲染截图 |
| `git ls-remote --heads origin` | `main` 与三个功能分支均存在 |
| `docker info` | 失败；Docker Desktop Linux daemon 未运行 |

本次证据保存在 `docs/evidence/`。WebUI 仅为本地验证，没有公网部署；Docker 与远程 CI 的状态仍为未完成。
