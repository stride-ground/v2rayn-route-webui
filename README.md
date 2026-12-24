# v2rayn-route-webui

一个计划运行于 Windows 本地的 v2rayN 路由管理 WebUI：用本地网页把用户自己的网站加入 v2rayN“绕过大陆”路由的直连规则，同时保留备份、事务确认和一键恢复能力。

- 许可证：[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)
- 实施基线：[plan.md](plan.md)
- 当前阶段与未决事项：[docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md)
- 面向审核者的说明：[docs/REVIEW_GUIDE.md](docs/REVIEW_GUIDE.md)

## 当前状态

本项目处于**初始化文档待审核**阶段：实施计划、产品需求、架构、安全边界、测试策略和 Git 治理已整理完成，但 `app.py`、WebUI、测试和正式写入能力尚未实现。当前仓库没有进行过真实 v2rayN 数据库写入。

## 计划功能

1. 启动本地脚本后自动打开只监听 `127.0.0.1` 的 WebUI。
2. 保存多个 v2rayN 安装或配置位置，并支持新增、编辑、删除和快速选择。
3. 读取 v2rayN 7.x `guiConfigs/guiNDB.db` 中的 `RoutingItem` 路由方案。
4. 不直接改原始“绕过大陆”方案；创建并复用 `...-WebUI托管` 副本。
5. 将域名或 URL 规范化为 `domain:<host>` 直连规则，集中放入脚本管理规则。
6. 区分“脚本添加”“原生/继承”“手动/其他”三类规则。
7. 每次写入前创建路由表备份，写入使用事务和写后验证。
8. 支持一键恢复到脚本首次接管前的路由状态。

## 技术形态

- Python 标准库，无第三方运行时依赖。
- 本地 `http.server` + 原生 HTML/CSS/JavaScript。
- 外部数据是用户指定的 v2rayN SQLite 数据库；工具自身配置和备份保存在 `%LOCALAPPDATA%\v2rayn-route-webui\`。
- 不引入 npm、pip 依赖、Web 框架或额外数据库。

## 计划启动与测试

实现完成后的目标启动命令为：

```powershell
python -X utf8 app.py
```

目标自动测试命令为：

```powershell
python -X utf8 -m unittest discover -s tests -v
```

上述命令是实施目标，不代表当前已经可以运行；真实可用命令和验证状态以 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) 为准。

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
