# v2rayn-route-webui 项目操作规则

<!-- CONSTRAINTS:BEGIN -->
> ⚠️ **AI 署名约定**（AI Signature Policy）：本项目不添加 AI 署名；若历史或待推送提交中出现 AI 署名，**push 前必须剥离署名**。
> 详细记录、检查流程和变更日志见 [GIT_GOVERNANCE](docs/GIT_GOVERNANCE.md)。
>
> ⚠️ **贡献者身份约定**（Author Identity Policy）：push 前由 pre-push hook 按 `author-drift-guard.json` 机器检查作者身份漂移；机制、名单权威与处置流程见 [GIT_GOVERNANCE](docs/GIT_GOVERNANCE.md)。
> 详细记录、检查流程和变更日志见 [GIT_GOVERNANCE](docs/GIT_GOVERNANCE.md)。
>
> ⚠️ **远端传输约定**（Remote Transport Policy）：Git clone/fetch/pull/push 默认优先 SSH；HTTP(S) Git remote 仅允许显式记录的例外；PR/API 等非 Git transport 操作如获授权，可使用 token + HTTPS。
> 详细记录、检查流程和变更日志见 [GIT_GOVERNANCE](docs/GIT_GOVERNANCE.md)。
<!-- CONSTRAINTS:END -->

本文件只保存稳定约束、必读入口和文档地图。状态使用规则、长期基线、未决事项、事故记录和外部事实索引统一读写 [PROJECT_STATUS](docs/PROJECT_STATUS.md)；阶段与批准状态不写入任何仓库文档——批准事件查 [DECISIONS](docs/DECISIONS.md)，执行状态、验证证据和外部实时事实按事实源查询，不写死在本文。

## 每次任务开始时的最低阅读

1. 先读 [PROJECT_STATUS](docs/PROJECT_STATUS.md)。
2. 再按任务类型读文档地图中的专门文档；实现前还必须读 [plan.md](plan.md)。
3. 文件存在、自评通过、用户沉默、超时或“看起来合理”都不是用户批准。
4. 只读审查和局部维护不重启项目发现；影响已批准基线时先走变更控制。

## 项目事实

- 目标：实现一个 Windows 本地 WebUI，管理多个 v2rayN 位置，并把用户指定网站加入“绕过大陆”路由的直连规则。
- 用户/使用场景：本机单人用户；本地启动、本地浏览器操作、本地保存配置和备份。
- 类型：本地产品 UI 工具；无远端服务、无部署环境、无 agent skill 产物。
- 许可证/分发形态：[MITNC-1.0](LICENSE)，source-available，不是 OSI 开源许可证。
- 技术形态：Python 标准库、`http.server`、原生 HTML/CSS/JavaScript、外部 v2rayN SQLite 数据库；无第三方运行时依赖。
- 非目标：不编辑节点/订阅/DNS/端口/系统代理/TUN，不直接修改原始内置方案，不自动结束或重启 v2rayN，不做复杂 Xray 规则编辑器。
- 计划关键目录：`app.py`、`locations.py`、`routing_store.py`、`web/`、`tests/`、`docs/`、`scripts/`。

## 文档地图

| 目的/任务 | 先读 | 修改后记录到哪里 |
|---|---|---|
| 状态使用规则、未决事项、事故记录 | [PROJECT_STATUS](docs/PROJECT_STATUS.md) | [PROJECT_STATUS](docs/PROJECT_STATUS.md) |
| 原始实施基线与 v2rayN 技术事实 | [plan.md](plan.md) | 冻结输入；新事实写 [PROJECT_DISCOVERY](docs/PROJECT_DISCOVERY.md)，新决策写 [DECISIONS](docs/DECISIONS.md) |
| 项目目标、范围、验收标准 | [PRD](docs/PRD.md) | 批准后实质变化先建 `docs/changes/CR-<id>.md` |
| 调研证据、初始化事实、风险 | [PROJECT_DISCOVERY](docs/PROJECT_DISCOVERY.md) | 新证据写入该文件；形成选择后同步 [DECISIONS](docs/DECISIONS.md) |
| 架构、模块边界、数据流、备份恢复 | [ARCHITECTURE](docs/ARCHITECTURE.md) | 结构变化时更新 |
| 开发命令、环境、维护流程 | [DEVELOPMENT](docs/DEVELOPMENT.md) | 命令或流程变化时更新；commit/PR/CI 验证证据分别写 commit message、PR body 和 Checks |
| 测试策略与验收设计 | [TEST_PLAN](docs/TEST_PLAN.md) | 测试策略变化时更新；失败/事故写 PROJECT_STATUS，例行结果不写流水 |
| 阶段审核门与裁剪理由 | [STAGE_GATES](docs/STAGE_GATES.md) | 阶段配置变化时更新；各阶段批准证据写 DECISIONS，评审以 PR 为载体 |
| 决策、批准证据、替代方案 | [DECISIONS](docs/DECISIONS.md) | 新决策或批准立即更新 |
| AI 署名、作者身份、push/merge 权限、远端传输与凭据边界 | [GIT_GOVERNANCE](docs/GIT_GOVERNANCE.md) | 政策和证据变化时更新 |
| commit message 规范 | [COMMIT_MESSAGES](docs/COMMIT_MESSAGES.md) | 规范变化时更新 |
| 信息权威归属 | [INFORMATION_AUTHORITY](docs/INFORMATION_AUTHORITY.md)、`docs/authority-registry.json` | 新增事实类型或权威位置变化时同步更新 |
| 治理覆盖 artifact | `docs/GOVERNANCE_COVERAGE.json`、`docs/GOVERNANCE_COVERAGE.md` | contract 事实或覆盖状态变化时重新求值/渲染；Markdown 不手工维护成第二权威 |
| 安全边界与敏感数据处理 | [SECURITY.md](SECURITY.md)、[THREAT_MODEL](docs/THREAT_MODEL.md) | 资产、边界或敏感数据处理变化时更新 |
| 版本号、tag、release 流程 | [VERSIONING](docs/VERSIONING.md)、`VERSION`、`CHANGELOG.md` | 版本政策变化时更新；用户可见变化记 CHANGELOG |
| UI 审核材料索引 | [WIREFRAMES](docs/WIREFRAMES.md)、[DESIGN_SPEC](docs/DESIGN_SPEC.md)、[PRODUCT_BASELINE](docs/PRODUCT_BASELINE.md)、[REVIEW_GUIDE](docs/REVIEW_GUIDE.md) | 对应阶段产物变化时更新 |
| `.gitignore` 边界 | [GITIGNORE_POLICY](docs/GITIGNORE_POLICY.md)、`.gitignore` | 忽略规则或理由变化时同步更新 |

<!-- CONSTRAINTS:BEGIN -->
## 核心不变量

1. `AGENTS.md` 是入口和稳定规则，不是项目日记、状态板或完整开发手册。
2. 一条事实只有一个权威来源；其他文档引用，不重复维护。
3. 不虚构批准、验证结果、运行时角色、CI 状态、远端配置或命令。
4. 不提交 token、密钥、凭据、真实节点信息、真实 v2rayN 导出配置或本机隐私路径。
5. 不擅自 push、merge、发布、创建 tag/release、改写历史或清理分支；这些操作按当次明确授权执行。
6. 未经用户明确确认，不得写入真实 v2rayN 数据库；确认内容至少包括目标数据库、托管副本、备份位置和 v2rayN 进程状态。
7. 不得自动 kill、结束或重启 v2rayN 进程；只能检测、提示并要求用户处理。
8. v1 只修改或创建 `...-WebUI托管` 副本，不直接修改原始内置 `V4-绕过大陆(Whitelist)`。
9. 每次 v2rayN 写入必须先备份、使用事务、写后重新读取验证；失败必须可回滚或明确报告未完成状态。
10. 测试和示例不得使用真实节点凭据；只能使用自行构造的无凭据 SQLite fixture。
11. WebUI 只监听 `127.0.0.1`，不请求外网，不加载 CDN。
12. 产品 UI 和实现必须遵守 [STAGE_GATES](docs/STAGE_GATES.md)；文件存在不等于对应阶段已批准。
13. `AGENTS*.md` 约束区内的任何变更都必须被用户明确点名、已批准提案或对应 D/CR 记录覆盖；“修正”“按规范处理”“继续”等模糊指令不构成约束变更授权，必须先展示原约束到新约束的最小 diff 并获确认。
14. 下层或领域规则只能收紧，不得豁免、覆盖或弱化本文件约束。

## Git 与提交约束

- 默认分支：`main`。
- 政策上禁止直接 push `main`；功能开发使用短期分支，经人工审核与 PR 合入。仓库初始化基线可以本地提交，但 push 仍需当次明确授权。
- 提交语言：摘要和正文默认中文，type 前缀英文机器可读。
- commit message 必须符合 [COMMIT_MESSAGES](docs/COMMIT_MESSAGES.md)；不得写 `update`、`fix`、`misc` 等无信息量摘要；约束区变更必须在摘要中显式声明。
- 提交前检查工作区、diff、staged diff、作者身份、AI 署名和敏感信息。
- 本地作者身份以仓库本地 git config 为执行来源；允许值必须与上方贡献者身份约定一致。
- 设置远端前检查 OpenSSH `Host` alias；无可用 SSH 配置时不得静默 fallback 到 HTTP(S) Git remote。
<!-- CONSTRAINTS:END -->

## 编码与验证

- 所有源码和文本数据使用 UTF-8；Python 文件读写显式声明 `encoding="utf-8"`。
- 格式化、lint、测试、启动和文档检查命令的权威细节见 [DEVELOPMENT](docs/DEVELOPMENT.md)。
- 未运行不宣称通过；commit 前验证写 commit message，PR 级验证写 PR body，CI 结果以 Checks 现场查询为准。
- 当前没有证据表明远端 CI 或分支保护已配置；需要时必须现场查询，不得从政策文件推断。

## 变更控制

对已批准页面/流程/API/数据模型/权限/安全边界/发布方式/文档治理的实质变化，先建立 `docs/changes/CR-<id>.md`；用户明确授权的当次变更可作为批准证据。仅创建 CR 不等于批准。

## Definition of Done 与审核包

每次完成输出一页以内 Review Packet：完成内容和产物入口、验证与置信度、至多三项待决定、风险/未完成事项、当前审核门与下一步。审核门处暂停，不自行进入下一阶段。
