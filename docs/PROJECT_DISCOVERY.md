# PROJECT_DISCOVERY

- 项目：`v2rayn-route-webui`
- 发现日期：2026-12-24
- 任务类型：首次建项 / 初始化文档与治理
- 主要输入：[plan.md](../plan.md)、用户当次指令、仓库现状

## 1. 输入与证据

| 证据 | 路径/来源 | 结论 | 置信度 |
|---|---|---|---|
| 用户目标 | 用户指令“根据plan补全readme…补完后提交第一个commit” | 用户要求以 `plan.md` 为实施依据，补齐 README、许可证、AGENTS 与缺失文档，并创建初始化 commit | 高 |
| 实施计划 | [plan.md](../plan.md) | 已包含目标、v2rayN 技术事实、默认决策、非目标、核心设计、WebUI 规格、API、实施顺序、测试要求和验收标准 | 高 |
| README | [README.md](../README.md) | 发现时只有一行项目名，缺少使用说明、状态、边界和许可证信息 | 高 |
| Git 状态/历史 | `git status` / `git log` / `git remote -v` | 发现时已有 GitHub 初始提交，包含 `.gitignore` 与一行 README；`plan.md` 尚未跟踪；remote 使用 SSH alias | 高 |
| 代码/配置 | 仓库文件列表 | 发现时没有 `app.py`、`locations.py`、`routing_store.py`、`web/`、`tests/` 或 CI 配置 | 高 |
| 许可证 | 用户指令与 MITNC-1.0 原文 | 用户明确要求使用 MIT + NO CLAUDE License；版权持有人已在问答中选择 `stride-ground` | 高 |
| Git 治理选择 | 用户问答 | 未来本地 author 使用当前 repo-local `notebook` 配置；不添加 AI 署名；常规功能采用短分支 + PR | 高 |
| 测试/CI | 仓库文件列表 | 没有测试目录、workflow 或 CI 配置；当前不能声称 CI 已配置或通过 | 高 |
| 本地参考项目 | `plan.md` 中的泛化引用 | 可参考同类本地 WebUI 架构和 v2rayN schema 经验，但不得修改这些外部项目 | 中 |

## 2. 事实 / 推断 / 建议 / 待确认

### 事实（高置信度）

1. 仓库已初始化 Git，默认分支为 `main`，remote `origin` 使用 SSH 形式的 `git@github-sig-yjp:stride-ground/v2rayn-route-webui.git`。
2. 首个 GitHub 初始提交只包含 Python 通用 `.gitignore` 和一行 README。
3. `plan.md` 是项目实施入口和详细设计输入，且明确指出尚未实现任何代码。
4. v2rayN 7.x 路由配置存储在 SQLite `guiConfigs\guiNDB.db` 的 `RoutingItem` 表，`RuleSet` 是规则 JSON 数组。
5. v2rayN `RoutingItem` schema 存在版本漂移，不能硬编码列集合。
6. 真实 v2rayN 数据库可能包含节点凭据；测试和文档不得使用真实凭据。
7. 当前没有应用代码、测试、CI、部署配置或远端分支保护证据。

### 推断（注明依据）

1. 项目会被多次维护，而不是一次性脚本。依据：用户要求建立 AGENTS、文档体系和持续 Git 治理；置信度：中。
2. 项目应视为“本地产品 UI 工具”。依据：计划要求浏览器 WebUI、交互状态、位置 CRUD、规则分类视图；置信度：高。
3. 前端复杂度为低到中。依据：单页、五个区块、无复杂视觉/实时协作/多角色，但有 loading/error/empty/confirm 状态；置信度：高。
4. 工具自身不需要数据库。依据：计划明确配置保存为 JSON，备份为 JSON 文件；置信度：高。
5. 外部 v2rayN SQLite 是核心风险边界。依据：写入第三方应用配置且 schema 漂移、进程锁定、凭据敏感；置信度：高。

### 建议

1. 保持 Python 标准库和托管副本模式，不在 v1 引入框架或复杂规则编辑器。
2. 将 `plan.md` 视为冻结输入；后续事实和决策分别进入 PROJECT_DISCOVERY 与 DECISIONS，避免多点失步。
3. 实现前先完成低保真审核，即使页面简单也要确认区块、流程和危险操作确认文案。
4. 在实现测试中使用动态生成的无凭据 SQLite fixture。

### 待确认

1. Python 最低版本是否定为 3.10+。
2. “扫描常见位置”的便携版候选目录清单。
3. 高保真与 Demo 审核门是否允许在轻量化后合并评审；当前默认不合并。

## 3. 技术判断

| 项 | 结论 | 证据 | 置信度 | 是否保持/变更 |
|---|---|---|---|---|
| 语言/版本 | Python；建议最低 3.10+ | `plan.md` 指定 Python 标准库；最低版本未指定 | 中 | 保持 Python；最低版本待确认 |
| 框架/入口 | 标准库 `http.server`，计划入口 `app.py` | `plan.md` 默认决策 | 高 | 保持 |
| 前端 | 原生 HTML/CSS/JavaScript 单页 | `plan.md` 默认决策与 WebUI 规格 | 高 | 保持 |
| 构建/启动 | 目标命令 `python -X utf8 app.py` | `plan.md` 验收标准 | 高 | 保持；当前尚未实现 |
| 持久化 | 工具自身使用 JSON 配置/备份；外部数据为 v2rayN SQLite | `plan.md` 第 4、6 节 | 高 | 保持 |
| 数据库 | 不新增工具数据库 | 位置 CRUD 与 metadata 可用 JSON；无需关系查询、并发或多用户事务 | 高 | 保持 |
| 前端复杂度 | 低到中 | 单页五区块、表单/列表/确认，无实时协作 | 高 | 保留轻量 UI 审核门 |
| 分发/版本 | 公开仓库 + MITNC；使用 SemVer 预发布 `0.1.0-dev` | remote 存在、用户要求许可证 | 高 | 建立 VERSIONING，不自动发布 |
| CI | 未配置 | 无 `.github/workflows` | 高 | 当前不适用；实施后重新评估 |

## 4. 项目类型与审核门

- 项目类型：本地产品 UI 工具，兼具有高风险外部 SQLite 写入边界。
- 适用审核门：发现/需求/架构 → 低保真 → 高保真 → 可点击 Demo → 实现/联调 → 测试/发布检查。
- 裁剪：暂无默认裁剪；高保真和 Demo 可以轻量化，但在用户明确批准前不取消。

详细阶段表见 [STAGE_GATES](STAGE_GATES.md)。

## 5. 风险

| 风险 | 影响 | 缓解 | 状态 |
|---|---|---|---|
| 真实节点凭据泄露 | 高：隐私/账号安全风险 | 不读取敏感表；测试 fixture 无凭据；secrets 扫描；备份只放本机用户目录 | open |
| 错误写入 v2rayN 路由 | 高：代理行为异常或配置损坏 | 托管副本、写入前备份、事务、写后验证、用户确认、一键恢复 | open |
| SQLite schema 漂移 | 中：不同 v2rayN 版本不兼容 | `PRAGMA table_info` 动态 introspection，测试覆盖新旧 schema | open |
| v2rayN 进程锁定数据库 | 中：写入失败或用户误以为生效 | 检测进程并提示；捕获 locked；不 kill | open |
| 路径误解析 | 中：读取/写入错误 db | 固定候选顺序、歧义时报错、禁止全盘扫描 | open |
| 规则来源误分类 | 中：用户无法判断哪些规则可安全恢复 | baseline 对比 + metadata + remarks 三类分类测试 | open |
| 本地服务被外部访问 | 中：本机配置被操作 | 只绑定 `127.0.0.1`，API 输入校验，不暴露到 LAN | open |
| 文档批准后基线被无意修改 | 中：实现偏离审核结果 | STAGE_GATES + CR 变更控制 + AGENTS 约束 mutation guard | open |

## 6. 初始化后的证据边界

本文件记录发现与初始化判断。它不证明：

- 需求/架构已获最终批准；
- 任何代码已实现；
- 真实 v2rayN 已被 inspect 或写入；
- CI、分支保护或 release 已配置；
- 当前 git 实时状态。

这些事实分别由 [PROJECT_STATUS](PROJECT_STATUS.md)、[DECISIONS](DECISIONS.md)、git/平台现场查询和未来验证证据承载。
