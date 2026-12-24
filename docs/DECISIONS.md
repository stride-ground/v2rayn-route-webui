# DECISIONS

本文件记录决策、批准证据和替代方案。状态枚举：`proposed`、`approved`、`rejected`、`superseded`。只创建记录不等于批准；批准必须有用户明确证据。

### D-0001：采用 plan.md 作为 v1 冻结实施输入

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次指令明确要求“根据plan补全readme”。
- 决策：`plan.md` 是 v1 的原始实施入口、范围基线和 v2rayN 技术事实来源；入库版本中本机绝对路径已泛化。它是冻结输入，不作为持续更新的状态文档。
- 替代方案：重新访谈并编写全新需求文档；直接在代码实现中隐式继承计划。
- 影响：PRD/ARCHITECTURE/TEST_PLAN 从该计划提炼长期有效内容；后续新证据写 PROJECT_DISCOVERY，新决策写 DECISIONS，已批准基线实质变化走 CR。
- 关联：[plan.md](../plan.md)、[PRD](PRD.md)、[ARCHITECTURE](ARCHITECTURE.md)

### D-0002：许可证采用 MITNC-1.0，版权持有人为 stride-ground

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次指令要求“补全协议为MIT + NO CLAUDE License”；初始化问答中明确选择 Copyright 持有人为 `stride-ground`。
- 决策：项目使用 MIT + NO CLAUDE License (MITNC-1.0)，SPDX 标识为 `LicenseRef-MITNC-1.0`，`LICENSE` 中版权行写 `Copyright (c) 2026 stride-ground`。
- 替代方案：标准 MIT；其他 source-available 许可证；版权持有人写 `notebook` 或项目贡献者。
- 影响：README 与 LICENSE 保持一致；由于该许可证排除特定主体，项目不得宣称自己是 OSI 开源许可证。
- 关联：[LICENSE](../LICENSE)、[README.md](../README.md)

### D-0003：本地作者身份与 AI 署名政策

- 状态：approved
- 日期：2026-12-24
- 批准证据：初始化问答中，用户明确选择未来本地提交使用“notebook 当前配置”，并选择“不添加 AI 署名”。
- 决策：未来本地提交使用 `notebook <yjpcrseukw@outlook.com>`，执行值以仓库本地 git config 为准；本项目不添加 AI 署名，若历史或待推送提交中出现 AI 署名，push 前必须剥离。
- 替代方案：使用 `stride-ground` 作为本地 author；每次 push 前单独询问；允许保留 AI 署名。
- 影响：AGENTS 顶部硬约束和 GIT_GOVERNANCE 记录该政策；commit 前必须检查 author 与署名。
- 关联：[GIT_GOVERNANCE](GIT_GOVERNANCE.md)、[COMMIT_MESSAGES](COMMIT_MESSAGES.md)

### D-0004：常规开发采用短分支 + PR，禁止直接 push main

- 状态：approved
- 日期：2026-12-24
- 批准证据：初始化问答中，用户明确选择“短分支 + PR”。
- 决策：默认分支为 `main`；政策上禁止直接 push `main`；常规功能使用短期分支，经人工审核与 PR 合入。push、PR、merge、tag、release 和远端设置变更均需当次明确授权。初始化基线按要求本地提交不构成后续 push 授权。
- 替代方案：轻量 main 流；待确认前不做任何本地提交。
- 影响：GIT_GOVERNANCE 与 AGENTS 记录该边界；merge 方式和分支清理策略仍待后续确认。
- 关联：[GIT_GOVERNANCE](GIT_GOVERNANCE.md)

### D-0005：初始化文档骨架与 AGENTS 约束区

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次指令明确要求“补全项目的agents.md和缺失的其他文档”，并在初始化问答中确认了 license、author、AI 署名和分支策略。
- 决策：建立根 `AGENTS.md`、核心产品/架构/开发/测试文档、状态与决策文档、Git 治理、安全/版本/信息权威文档和 UI 审核材料索引。初始 AGENTS 约束区只写入用户已批准政策、plan.md 明确安全红线和稳定治理原则；未来任何约束区 mutation 必须按 AGENTS 第 13 条取得明确授权。
- 替代方案：只补 README/LICENSE，不建立文档体系；把当前阶段和验证流水直接写入 AGENTS。
- 影响：仓库具备零上下文续接入口；文档内容和阶段批准状态仍需用户在发现/需求/架构门审核。
- 关联：[AGENTS.md](../AGENTS.md)、[INFORMATION_AUTHORITY](INFORMATION_AUTHORITY.md)、[STAGE_GATES](STAGE_GATES.md)

### D-0006：版本与 release 控制基线

- 状态：proposed
- 日期：2026-12-24
- 批准证据：初始化任务要求补齐缺失文档；用户尚未单独审核版本策略。
- 决策：建议使用 Semantic Versioning，`VERSION` 初始为 `0.1.0-dev`；release tag 使用 `vX.Y.Z`；不自动发布、不自动 tag、不自动上传 artifact，所有 release/tag 操作需当次明确授权。
- 替代方案：不维护版本号直到首个可用版本；使用日期版本。
- 影响：若用户批准，VERSIONING 成为版本政策；若拒绝，可移除或调整 VERSION/CHANGELOG 机制。
- 关联：[VERSIONING](VERSIONING.md)、[VERSION](../VERSION)、[CHANGELOG.md](../CHANGELOG.md)

### D-0007：保留独立低保真、高保真、Demo 审核门

- 状态：superseded
- 日期：2026-12-24
- superseded 注记：2026-12-24 被 D-0014 取代——三门整体裁剪，不再仅合并。
- 批准证据：2026-12-24 用户当次"批准"覆盖初始化基线文档包；合并高保真/Demo 未获明确批准，按既定默认确认保留独立门。
- 决策：即使页面简单，也保留独立低保真、高保真和可点击 Demo 门；各阶段可以轻量化，但默认不合并。是否合并高保真与 Demo 待用户明确批准——截至批准日未获合并授权，维持独立门。
- 替代方案：取消高保真/Demo；将二者合并为一次轻量 UI 审核。
- 影响：实现前需要至少完成低保真审核；未经许可跳过会违反 STAGE_GATES。
- 关联：[STAGE_GATES](STAGE_GATES.md)、[REVIEW_GUIDE](REVIEW_GUIDE.md)

### D-0008：采用 author-drift-guard contract v2 配置模式作为作者身份治理临时方案

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次指令指出 AGENTS.md 贡献者身份约束不符合 author-drift-guard 规范，明确指示"使用 author-drift-guard 的方案作为临时方案"，且不参考 agents-md-authoring 与 ai-project-discovery（两者处于 v2 迭代中）；上游模板修复由上游自行处理。
- 决策：opt-in contract v2 配置模式——仓库根 `author-drift-guard.json`（`identity_mechanism=repo-local-config`、`policy=ask_each_time`）；roster 唯一权威为 `governance/identity-roster.jsonl`（`identity-roster-jsonl-v1`）；confirmation event 落库指针为 GIT_GOVERNANCE「变更日志」；安装 pre-push dispatcher hook；AGENTS.md 约束区身份行不再承载邮箱与名单。
- 替代方案：legacy fallback（AGENTS.md `允许身份：` 行）——上游明确仅为迁移兼容格式，非新项目推荐终态；等待上游模板 v2 迭代完成后再 opt-in——但初始化写出的散文格式在 hook 下实为结构硬错误（fail-closed），等待期间无任何可用保护。
- 影响：约束区 email hygiene 要求所有 CONSTRAINTS 标记块无裸邮箱；roster 修改需按 mutation policy 记录；上游模板问题已提交 issue 跟踪，模板 v2 迭代完成后按上游终态对齐本临时方案。
- 关联：[GIT_GOVERNANCE](GIT_GOVERNANCE.md)、`author-drift-guard.json`、`governance/identity-roster.jsonl`

### D-0009：stride-ground 平台侧身份纳入 roster

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次明确指令"stride-ground 纳入"。
- 决策：`governance/identity-roster.jsonl` 增加 `stride-ground <yjpcrseukw@outlook.com>`，context 注明其为 GitHub 平台侧身份（web 初始提交与 merge 操作作者串），不作为本地提交身份。
- 替代方案：不纳入，每次含平台提交的 push 命中名单门人工确认——短分支 + PR 流程下 web merge 会持续产生该作者提交，噪音大且无上安全收益；上游 agents-md-authoring roster 先例亦为纳入平台侧身份。
- 影响：本地提交身份政策不变（仍只有 notebook）；roster 是 push 合法性认可而非本地使用许可；GIT_GOVERNANCE 人类可读身份表与 roster 自此一致。
- 关联：[GIT_GOVERNANCE](GIT_GOVERNANCE.md)、`governance/identity-roster.jsonl`、D-0003、D-0008

### D-0010：批准发现/需求/架构初始化基线

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次明确指令"批准"（针对 PROJECT_STATUS 未决事项 1 的审核问题）。
- 决策：批准 PRD、ARCHITECTURE、THREAT_MODEL、TEST_PLAN 与治理文档作为后续实现基线；阶段门推进到 A 低保真（未开始）。
- 替代方案：继续停留在待审核状态——会阻塞全部后续阶段；用户已审核并选择推进。
- 影响：A 低保真阶段进入条件满足；实现/联调仍须依次通过 A/B/C 三门；基线实质变化走 CR 变更控制。
- 关联：[STAGE_GATES](STAGE_GATES.md)、[REVIEW_GUIDE](REVIEW_GUIDE.md)、[PROJECT_STATUS](PROJECT_STATUS.md)

### D-0011：Python 最低版本定为 3.10+

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次明确指令"批准"（针对 PROJECT_STATUS 未决事项 2 的确认问题）。
- 决策：项目以 Python 3.10 为最低支持版本，仅使用标准库。
- 替代方案：更低版本（3.8/3.9）扩大兼容面——无明确需求，且 3.10 的结构模式匹配等特性有利于实现；更高最低版本无理由排除旧环境。
- 影响：DEVELOPMENT/TEST_PLAN 中版本矩阵以此为准；author-drift-guard hook 的 Python>=3.8 要求自动满足。
- 关联：[DEVELOPMENT](DEVELOPMENT.md)、[TEST_PLAN](TEST_PLAN.md)

### D-0012：状态归出文档——批准事件唯一权威为 DECISIONS，执行状态以 PR/git/GitHub 为载体

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次明确指出"PROJECT_STATUS 与 STAGE_GATES 阶段状态这是明确不对的。状态变更应该在 issue 或者 pr 中体现，不应该文档中体现。文档中永远会比实际落后一个版本，这会造成无限循环的自指"，并指出上游 v2 改造已完成此类治理。
- 决策：阶段状态与批准状态不写入任何仓库文档；批准事件（含阶段门批准）唯一权威为 DECISIONS append-only 记录；评审过程与执行状态以 PR 为载体；阶段进度由 DECISIONS 批准事件与 PR merged 状态现场推导；PROJECT_STATUS 重构为登记处模型（状态使用规则/人工控制基线/外部事实索引/验证证据入口/未决问题/事故记录）；STAGE_GATES 去除状态列；UI 索引文档去除状态自陈述。整改范围与细节见 CR-0001。
- 替代方案：保留快照模型加限定语——不解决自指循环与双权威；等上游模板终态再整改——污染在仓内持续生效且随每次阶段推进加重。
- 影响：agent 不再向仓库文档写"当前状态"；会话开始读 PROJECT_STATUS 获得的是查询规则而非状态本身；本决策不改变 D-0001 至 D-0011 已记录的历史事实。
- 关联：[CR-0001](changes/CR-0001.md)、[PROJECT_STATUS](PROJECT_STATUS.md)、[STAGE_GATES](STAGE_GATES.md)、[INFORMATION_AUTHORITY](INFORMATION_AUTHORITY.md)

### D-0013：常规 merge 方式为 squash；已合并分支删除本地与远端

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次明确指令"常规为squash"、"已经合并的分支可以删除，删除本地与远端"。
- 决策：PR 合入 `main` 常规使用 squash merge，squash commit message 显式采用符合 COMMIT_MESSAGES 规范的完整消息（不使用平台默认拼接）；分支 PR merge 后例行删除本地与远端分支——对**已合并**分支的删除属于常规清理，不需逐次授权；未合并分支的删除仍需当次明确授权。
- 替代方案：merge commit（保留完整分支历史，对本规模项目噪音大于收益）；rebase merge（线性但多人协作语义复杂，solo 无必要）。
- 影响：main 历史为每 PR 一个压缩 commit；Q-0002（merge 方式与分支清理）两项子问题就此关闭；GIT_GOVERNANCE「分支与合并」节同步更新。
- 关联：[GIT_GOVERNANCE](GIT_GOVERNANCE.md)、[COMMIT_MESSAGES](COMMIT_MESSAGES.md)

### D-0014：裁剪低保真/高保真/Demo 三道 UI 审核门，直接实现 WebUI

- 状态：approved
- 日期：2026-12-24
- 批准证据：用户当次明确指令"本项目不需要做保真了，直接上webui前端。就简单的功能，不要浪费精力了。直接在前端改也就这么点事情"。
- 决策：A 低保真、B 高保真、C 可点击 Demo 三门从阶段表裁入裁剪表；实现/联调进入条件改为发现/需求/架构基线获批准；UI 评审（页面结构、文案、交互、危险操作确认）沿原三门审核标准改在真实实现 PR 上进行。细节见 CR-0002。
- 替代方案：保留三门（D-0007 原案）——用户明确否决；只合并 B/C——用户指示比合并更彻底。
- 影响：D-0007 被 supersede；实现路径缩短为 基线→实现 PR→测试/发布检查；若交互复杂度超预期应按裁剪表重新启用条件恢复门径；写入安全红线不因裁剪降低。
- 关联：[CR-0002](changes/CR-0002.md)、[STAGE_GATES](STAGE_GATES.md)、D-0007、D-0010
