# v2rayn-route-webui

一个计划运行于 Windows 本地的 v2rayN 路由管理 WebUI：用本地网页把用户自己的网站加入 v2rayN“绕过大陆”路由的直连规则，同时保留备份、事务确认和一键恢复能力。

- 许可证：[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)
- 实施基线：[plan.md](plan.md)
- 未决事项与事故记录：[docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md)
- 面向审核者的说明：[docs/REVIEW_GUIDE.md](docs/REVIEW_GUIDE.md)

## 功能

已实现并经过自动测试与无凭据 fixture 端到端冒烟：

1. 启动本地脚本后自动打开只监听 `127.0.0.1` 的 WebUI。
2. 保存多个 v2rayN 安装或配置位置，支持新增、编辑、删除和快速选择。
3. 读取 v2rayN 7.x `guiConfigs/guiNDB.db` 中的 `RoutingItem` 路由方案，运行时适配新旧 schema 漂移。
4. 不直接改原始“绕过大陆”方案；创建并复用 `...-WebUI托管` 副本。
5. 将域名或 URL 规范化为 `domain:<host>` 直连规则（含 IDNA/punycode），集中放入脚本管理规则；以完整目标状态写入，删除即生效。
6. 区分“脚本添加”“原生/继承”“手动/其他”三类规则。
7. 每次写入前创建路由表备份，写入使用事务、写后验证和显式确认；检测到 v2rayN 运行时默认阻止写入。
8. 支持一键恢复到脚本首次接管前的路由状态，可选删除或保留托管副本。

## 技术形态

- Python 标准库，无第三方运行时依赖。
- 本地 `http.server` + 原生 HTML/CSS/JavaScript。
- 外部数据是用户指定的 v2rayN SQLite 数据库；工具自身配置和备份保存在 `%LOCALAPPDATA%\v2rayn-route-webui\`。
- 不引入 npm、pip 依赖、Web 框架或额外数据库。

## 启动与测试

要求 Python 3.10+（仅标准库）。启动：

```powershell
python -X utf8 app.py
```

启动后自动打开浏览器；服务只监听 `127.0.0.1`。日常使用也可以在 PowerShell 执行一次 `scripts\New-DesktopShortcut.ps1` 生成桌面快捷方式，之后双击即可后台无窗口启动并打开 WebUI；服务已在运行时重复点击只会打开页面，不会重复启动。关闭服务可用 WebUI 右上角的「关闭服务」按钮。

可用环境变量 `V2RAYN_ROUTE_WEBUI_DATA_DIR` 覆盖工具自身数据目录（默认 `%LOCALAPPDATA%\v2rayn-route-webui`），便于演示和并行测试。

自动测试：

```powershell
python -X utf8 -m unittest discover -s tests -v
```

更多开发命令与验证方式见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)。

## 安全边界

- 不读取、复制、提交或输出真实节点凭据。
- 测试必须使用自行构造的无凭据 SQLite 数据，不使用真实导出配置做 fixture。
- 写入真实 v2rayN 数据库前必须由用户明确确认目标数据库、托管副本、备份位置和进程状态。
- 不自动结束或重启 v2rayN 进程。
- 普通恢复流程只恢复路由接管状态，不整库回滚，避免误回滚节点或订阅。

详细威胁模型见 [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md)。

## 文档入口

| 内容 | 文件 |
|---|---|
| Agent 操作入口与硬约束 | [AGENTS.md](AGENTS.md) |
| 产品需求与验收 | [docs/PRD.md](docs/PRD.md) |
| 架构设计 | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| 开发流程与命令 | [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) |
| 测试计划 | [docs/TEST_PLAN.md](docs/TEST_PLAN.md) |
| 项目发现与证据 | [docs/PROJECT_DISCOVERY.md](docs/PROJECT_DISCOVERY.md) |
| 决策与批准证据 | [docs/DECISIONS.md](docs/DECISIONS.md) |
| Git 治理 | [docs/GIT_GOVERNANCE.md](docs/GIT_GOVERNANCE.md) |

## 许可证

本项目使用 [MITNC-1.0](LICENSE)（`LicenseRef-MITNC-1.0`）。它在 MIT 风格授权基础上明确排除 Anthropic, PBC 及其关联系统；因为存在特定主体排除条款，它不是 OSI 意义上的开源许可证，而是 source-available 许可证。
