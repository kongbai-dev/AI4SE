# Evidence index

核验日期：2026-09-01（Asia/Shanghai）。本目录只收录真实截图和实际命令输出，不包含模拟的公网部署、CI、PR、Reviewer 或镜像结果。

| 文件 | 内容 | SHA-256 |
|---|---|---|
| `屏幕截图 2026-08-31 232504.png` | GitHub 提交历史：core、WebUI、tests/delivery、docs 四个提交 | `D42C7009369C100DEECCA1705C08EADCEB0C69085F9CD6E172182E9FA79080A1` |
| `屏幕截图 2026-08-31 232530.png` | GitHub 分支：main、ci/delivery、feature/harness-core、feature/web-ui | `FE2FEC6C0BACB64299DEA04BE3FA0E1EBD017B95219161F03E6AB9C37A578252` |
| `local-webui-2026-09-01.png` | Edge headless 从 `http://127.0.0.1:8765/` 实际渲染的本地 WebUI | `741B348F29883CB973BE22B62C746EE4513B4B5E531095574FECCCD5125FE697` |
| `verification-2026-09-01.txt` | 测试、Ruff、交付检查、Mock 演示、远端 refs、本地 HTTP 状态摘要 | `E0C86FB1389DD2692A5567C6BA6B040F8FBA3137432FF205EABCAA6946F815B9` |

局限：本地 WebUI 截图只能证明程序能在本机运行，不能证明存在公网 URL。远端 CI、PR 和 Docker 镜像尚未实际产生，故没有相应截图。
