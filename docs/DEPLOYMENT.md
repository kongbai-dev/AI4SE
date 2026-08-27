# 部署指南（Render + GitLab）

## Render

1. 将仓库推送到个人 GitLab/GitHub，确保 `render.yaml` 位于根目录。
2. Render 创建 Blueprint，选择仓库。持久磁盘需要支持该功能的套餐；若只做短期课程演示，可去掉 `disk`，但重启后 SQLite/凭据会丢失。
3. 在 Render Dashboard 的 Secret 中添加 `GATELOOP_OPENAI_API_KEY`；不要把值写入 YAML。
4. 部署后检查 `/health`、`/`、`/docs` 和 WebUI 的“运行离线演示”。
5. 公开真实任务前，在 Cloudflare Access/反向代理增加身份认证。课程演示若无需真实 LLM，可不配置 Key。

## GitLab CI/CD

1. 推送后 Pipeline 自动运行 lint、unit-test、package-wheel 和 docker-build。
2. 下载 `coverage.xml`、`mechanism-demo.json` 与 `dist/` artifacts。
3. 若 GitLab Runner 不允许 Docker-in-Docker，将 `docker-build` runner 绑定 privileged tag，或改用 Kaniko。
4. 将成功 Pipeline URL、commit SHA 和截图写入证据表。

## 验收命令

```bash
curl -fsS https://<service>.onrender.com/health
curl -fsS -X POST https://<service>.onrender.com/api/demo
```

预期 health 为 `{"status":"ok","version":"0.1.0"}`，demo task 状态为 `succeeded`。不要用公网 API 提交会修改敏感仓库的任务。

