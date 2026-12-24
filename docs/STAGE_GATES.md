# STAGE_GATES

- 项目：`v2rayn-route-webui`
- 项目类型：本地产品 UI 工具，带有高风险外部 SQLite 写入边界
- 日期：2026-12-24

## 阶段表

本表只定义稳定的阶段结构、产物要求与进入条件。各阶段是否已批准不写入本表——批准事件以 [DECISIONS](DECISIONS.md) 为唯一权威，评审过程以 PR 为载体；从批准事件与 PR 状态现场推导阶段进度。

| 阶段 | 产物与验证 | 人工审核重点 | 进入条件 |
|---|---|---|---|
| 发现/需求/架构 | [plan.md](../plan.md)、[PRD](PRD.md)、[ARCHITECTURE](ARCHITECTURE.md)、[THREAT_MODEL](THREAT_MODEL.md)、[TEST_PLAN](TEST_PLAN.md)、治理文档 | 范围、非目标、重大技术选择、安全红线、阶段配置 | 用户审核初始化文档 |
| A 低保真 | `design/wireframes/` 可打开图稿 + [WIREFRAMES](WIREFRAMES.md) 页面/入口/跳转/状态索引 | 功能完整、区块位置、页面流程、危险操作确认位置；不审最终颜色字体 | 发现/需求/架构获批准 |
| B 高保真 | `design/high-fidelity/` 实际图片/设计稿与预览 + [DESIGN_SPEC](DESIGN_SPEC.md) | 信息层级、桌面宽度、错误/空/加载/确认状态、A 阶段清单覆盖 | 低保真获批准 |
| C 可点击 Demo | `prototype/` 或等价可运行页面，使用模拟/无凭据 fixture，支持正常/空/加载/错误状态切换 + [PRODUCT_BASELINE](PRODUCT_BASELINE.md) | 最终产品形态、交互文案、危险操作提示、是否允许进入实现 | 高保真获批准 |
| 实现/联调 | `app.py`、`locations.py`、`routing_store.py`、`web/`、`tests/`；使用无凭据 fixture 联调 | 是否严格保持已批准基线；偏差必须走 CR | Demo/产品基线获批准 |
| 测试/审查/发布检查 | 自动测试、文档检查、安全扫描、手工冒烟记录、README 更新 | 验收结果、高风险项、真实写入边界、回滚/恢复验证 | 实现/联调完成且测试通过 |

## 裁剪表

| 阶段/机制 | 状态 | 理由 | 何时重新启用 |
|---|---|---|---|
| 部署/远端服务验收 | 不适用 | 本项目是本地工具，无部署环境或远端服务 | 出现远端服务、自动更新或安装器分发时 |
| 多分支并行 ownership/integration queue | 暂不适用 | 当前不并行维护多条 feature 分支 | 同时存在多条 feature 分支或多个 worktree 时 |
| CI/CD 政策 | 暂不适用 | 当前无 CI 或 release 流程；实现后至少应重新评估单元测试 CI | 添加 `.github/workflows`、release 或自动检查时 |
| 高保真/Demo 合并评审 | 未批准裁剪 | 默认保留独立门；合并评审须用户明确批准（现行决策见 [DECISIONS](DECISIONS.md) D-0007） | 用户明确批准轻量化合并评审后更新本表和 DECISIONS |

## 审核规则

1. 只有用户明确批准才算批准；文件存在、自评通过、沉默、超时都不是批准。
2. 批准证据只写入 [DECISIONS](DECISIONS.md)；评审以 PR 为载体，不把阶段状态登记到任何仓库文档。
3. 产物实质变化时，评估原批准是否仍适用；影响已批准基线时建立 `docs/changes/CR-<id>.md`。
4. 每阶段结束输出一页以内 Review Packet 并停在人工门。
5. 不能用 Markdown 描述代替图稿，也不能用静态图冒充可操作 Demo。
6. Demo 和测试只能使用模拟数据或自行构造的无凭据 fixture，不能使用真实节点凭据。

## 阶段产物与文档映射

| 阶段 | 必须更新的索引/文档 |
|---|---|
| 发现/需求/架构 | PROJECT_DISCOVERY、PRD、ARCHITECTURE、TEST_PLAN、THREAT_MODEL、DECISIONS |
| A 低保真 | WIREFRAMES、REVIEW_GUIDE、DECISIONS |
| B 高保真 | DESIGN_SPEC、REVIEW_GUIDE、DECISIONS |
| C 可点击 Demo | PRODUCT_BASELINE、REVIEW_GUIDE、DECISIONS |
| 实现/联调 | DEVELOPMENT、README、TEST_PLAN（如策略变化）、DECISIONS（如偏差/决策） |
| 测试/发布检查 | README、CHANGELOG、DEVELOPMENT、DECISIONS |
