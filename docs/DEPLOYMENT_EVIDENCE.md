# 外部交付证据

核验日期：2026-09-01（Asia/Shanghai）。本表只记录实际发生且可复查的事实；未部署、未运行或未创建的项目明确标注，不以本地结果冒充公网结果。

| 项目 | 实际证据 | 状态 |
|---|---|---|
| 远程仓库 URL | [https://github.com/kongbai-dev/AI4SE](https://github.com/kongbai-dev/AI4SE) | 已完成；`git ls-remote` 可访问 |
| 远程 `main` | `d35f9866a8898ba759b03a7490f81d79f7adcc84` | 已完成；证据提交前的远端 HEAD |
| 远程功能分支 | `feature/harness-core`、`feature/web-ui`、`ci/delivery` | 已完成；远端引用已核验 |
| Git 提交历史 | 4 个逻辑提交，见提交历史截图 | 已完成 |
| WebUI 公网 URL | 未部署到公网 | 未完成；本地地址不可作为线上 URL |
| 本地 WebUI | `http://127.0.0.1:8765`，HTTP 200 | 已完成本地验证 |
| 本地 `/health` | 2026-09-01：`{"status":"ok","version":"0.1.0"}` | 已完成本地验证；非公网证据 |
| CI Pipeline URL | 尚未在 GitHub Actions/GitLab Runner 运行 | 未完成 |
| CI Pipeline commit | 无 | 未完成 |
| PR/MR URL | 尚未创建真实 PR/MR | 未完成 |
| Reviewer / 结论 | 仅有本地 `docs/REVIEW.md`，无独立远程 Reviewer | 部分完成 |
| Docker image/digest | Docker Desktop daemon 未运行，未生成镜像或 digest | 未完成 |
| 自动化测试 | 2026-09-01：22 passed，82% coverage，Ruff passed | 已完成本地验证 |
| Mock Harness 演示 | 4/4 断言为 true，退出码 0 | 已完成本地验证 |

## 证据文件

- `docs/evidence/屏幕截图 2026-08-31 232504.png`：GitHub 四个逻辑提交。
- `docs/evidence/屏幕截图 2026-08-31 232530.png`：GitHub 的 `main` 与三个功能分支。
- `docs/evidence/local-webui-2026-09-01.png`：本地 WebUI、健康状态和离线演示任务。
- `docs/evidence/verification-2026-09-01.txt`：测试、静态检查、交付检查、远端引用和本地 HTTP 核验摘要。

截图已检查，不包含 API Key、Authorization header 或部署平台 Secret。完整性哈希见 `docs/evidence/README.md`。
