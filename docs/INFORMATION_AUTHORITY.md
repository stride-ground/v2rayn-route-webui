# INFORMATION_AUTHORITY

本文定义事实、政策、状态、决策和操作细节的唯一权威位置，防止同一事实多点维护后失步。机器可读登记见 `docs/authority-registry.json`。

## 1. 分类原则

| 类型 | 例子 | 权威位置 |
|---|---|---|
| 稳定项目事实 | 目标、用户、范围、非目标 | [PRD](PRD.md) |
| 原始实施输入 | v1 计划、上游 v2rayN 技术事实、实施顺序 | [plan.md](../plan.md)（冻结输入） |
| 调研证据 | 初始化事实、推断、风险、待确认项 | [PROJECT_DISCOVERY](PROJECT_DISCOVERY.md) |
| 架构事实 | 模块边界、数据流、备份恢复、API 设计 | [ARCHITECTURE](ARCHITECTURE.md) |
| 稳定工作约束 | 安全红线、Git 原则、变更控制、审批原则 | [AGENTS.md](../AGENTS.md) 约束区 |
| 状态登记处 | 状态使用规则、长期人工控制基线、未决问题、事故记录、外部事实索引 | [PROJECT_STATUS](PROJECT_STATUS.md) |
| 决策证据 | 谁批准、批准对象、替代方案、影响 | [DECISIONS](DECISIONS.md) |
| 执行与外部实时状态 | 当前阶段进度、待 push/PR/merge、CI 结果、远端 SHA、open PR、分支保护配置 | 仓库外事实源——git/GitHub 现场查询（查询入口见 PROJECT_STATUS）；**任何仓库文档都不是这类事实的权威** |
| 操作细节 | 环境、命令、开发顺序、文档同步 | [DEVELOPMENT](DEVELOPMENT.md) |
| 测试策略 | 测试矩阵、fixture 原则、验收冒烟 | [TEST_PLAN](TEST_PLAN.md) |
| Git 政策 | 作者身份、AI 署名、push/merge、远端传输 | [GIT_GOVERNANCE](GIT_GOVERNANCE.md) |
| 作者身份机器执法 | 漂移检查配置、允许身份名单（roster） | `author-drift-guard.json`、`governance/identity-roster.jsonl`（human 政策意图仍在 GIT_GOVERNANCE） |
| commit 规范 | message 格式、正文、验证、机器检查 | [COMMIT_MESSAGES](COMMIT_MESSAGES.md) |
| 安全政策 | 资产、威胁、凭据边界、泄漏响应 | [SECURITY.md](../SECURITY.md)、[THREAT_MODEL](THREAT_MODEL.md) |
| 版本政策 | VERSION、tag、release 授权边界 | [VERSIONING](VERSIONING.md) |
| UI 阶段产物索引 | 粗图、高保真、Demo 基线 | [WIREFRAMES](WIREFRAMES.md)、[DESIGN_SPEC](DESIGN_SPEC.md)、[PRODUCT_BASELINE](PRODUCT_BASELINE.md) |
| 忽略规则政策 | 哪些本地/敏感文件不得入库及原因 | [GITIGNORE_POLICY](GITIGNORE_POLICY.md)、`.gitignore` |
| 治理覆盖事实 | companion contract predicates、逐项覆盖状态和缺口 | `docs/GOVERNANCE_COVERAGE.json`；`docs/GOVERNANCE_COVERAGE.md` 仅为渲染摘要 |
| 可执行配置 | 检查脚本、`.gitignore`、`VERSION` | 对应实际文件 |

## 2. 状态与验证归属

1. 阶段状态、批准状态不写入任何仓库文档——文档永远落后于现实且无法批准记录自身的字节，会产生自指循环。批准事件证据唯一权威为 [DECISIONS](DECISIONS.md)（历史事实陈述，append-only）；评审过程与执行状态以 PR 为载体；阶段进度由 DECISIONS 批准事件与 PR merged 状态现场推导。
2. [PROJECT_STATUS](PROJECT_STATUS.md) 是登记处：只承载状态使用规则、长期人工控制基线、外部事实索引、未决问题和事故记录；不得出现状态快照/批准快照/验证快照类小节，不得复制 DECISIONS 批准原文。
3. commit 创建前验证写对应 commit message；PR/branch 级验证写 PR body；CI 结果以 Checks 现场查询为准。
4. 例行验证成功不写 PROJECT_STATUS 流水账；失败、flake、环境事故或需要后续处置的问题才写事故/未决事项。
5. 远端 branch protection、open PR、CI 当前状态、远端 SHA 的权威在仓库外；仓库内只保留查询入口和带时间戳的历史核验记录，不写当前值。

## 3. 冻结输入与活文档

`plan.md` 是 2026-12-24 的冻结实施输入。它不再作为持续更新的状态或决策文档：

- 新事实写入 [PROJECT_DISCOVERY](PROJECT_DISCOVERY.md)。
- 产品范围变化先评估是否影响已批准 [PRD](PRD.md)。
- 新架构判断写入 [ARCHITECTURE](ARCHITECTURE.md)。
- 新批准和替代方案写入 [DECISIONS](DECISIONS.md)。

## 4. 冲突处理

1. 文档之间冲突时，先按上表确定权威位置。
2. 非权威副本应改成链接或删除，不继续维护重复文本。
3. 权威文档本身需要实质变更且影响已批准基线时，先建立 `docs/changes/CR-<id>.md`。
4. 若权威位置本身不明确，先在 PROJECT_STATUS 记录未决事项，不得随意复制出第三份真相。

## 5. 文档地图维护

新增或删除长期文档时，必须同步检查：

- [AGENTS.md](../AGENTS.md) 文档地图；
- 本文；
- `docs/authority-registry.json`；
- 相关 README 链接；
- `check_doc_lifecycle.py` 与 `check_markdown_links.py` 检查结果。
