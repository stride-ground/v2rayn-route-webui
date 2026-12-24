# 项目状态登记处

本文件是状态使用规则、长期人工控制基线、未决问题登记、事故记录和外部事实索引。`AGENTS.md` 不复制本文件内容。

本文件**不是**实时项目 dashboard，也不是例行验证流水账。阶段状态、批准状态不写入本文件——批准事件查 [DECISIONS](DECISIONS.md)，执行状态查 git/GitHub/PR 现场；过渡执行状态（待 commit、待 push、待 PR、待 merge、CI 当前结果、分支当前状态）不得写入本文件。

## 状态使用规则

1. 批准、决策和替代方案：查 [DECISIONS](DECISIONS.md) 与对应 `docs/changes/CR-*.md`。
2. 阶段门进度：由 DECISIONS 批准事件与对应 PR 的 merged 状态现场推导，仓库文档不登记"当前阶段"。
3. 本地执行事实：现场运行 `git status`、`git branch`、`git log`。
4. push/PR/merge/CI/分支保护状态：现场查 GitHub PR、Checks、仓库设置或 `git ls-remote`。
5. 审核门评审以 PR 为载体进行；评审结论与批准证据记 DECISIONS，不记回本文件。

## 人工控制基线

这里只放长期、人工可控、不会因一次 push/merge 自动失效的基线信息。不要复制批准证据、单次执行进度或外部实时状态。

| 字段 | 当前值 | 证据/链接 | 更新时间 |
|---|---|---|---|
| 项目生命周期 | 初始化完成，处于 UI 审核门流程早期（低保真产物未开始） | [PRD](PRD.md)、[STAGE_GATES](STAGE_GATES.md) | 2026-12-24 |
| 常规授权边界 | push、创建/合并 PR、release/tag、仓库设置和分支删除按当次明确授权执行 | [GIT_GOVERNANCE](GIT_GOVERNANCE.md) | 2026-12-24 |
| 状态查询方式 | 执行状态不写入本文件；按"状态使用规则"现场查询 git、GitHub 与 PR | 本文件 | 2026-12-24 |

## 外部可变事实索引

以下事实只在产生它们的系统中取当前值。涉及 push/merge/分支保护/安装时，必须现场查询，不得引用本文件静态文本充当实时状态。

| 外部事实 | 权威来源 | 何时必须核对 | 仓库内允许记录 |
|---|---|---|---|
| 远端分支 SHA | `git ls-remote origin` / GitHub branch API | push/pull/merge 前 | 不写当前值；必要命令 |
| 分支保护/仓库设置 | GitHub 仓库设置页面/API | 修改 Git 治理、首次协作前 | 政策要求和带时间的历史核验记录，不写当前配置 |
| open PR / issue | GitHub PR/issue 列表或 API | 并行开发、合并前、恢复中断工作前 | 不写当前数量或状态；入口链接 |
| pre-push hook 安装状态 | 上游仓库 `install.sh -r <repo> --status` 现场查询 | push 前、升级 author-drift-guard 后 | 政策要求；不写安装版本当前值 |
| CI 运行结果 | 当前无 CI；引入后为 GitHub Actions/Checks | 引入 CI 后：push 后、release 前 | 查询入口；带时间戳的历史 incident 链接 |

## 验证证据入口

例行验证成功不登记到本文件。验证证据按对象分层：

| 对象 | 权威载体 |
|---|---|
| commit 创建前本地验证 | 对应 commit message 的 `验证：` section |
| PR/branch 级验证说明 | PR body 的验证区域 |
| commit/merge 后机器验证 | CI Checks/Actions（引入 CI 后） |
| 失败、flake、环境事故、阻塞后续工作的验证问题 | 本文件事故记录或未决问题 |
| release/专项审计证据 | 对应 release issue/PR/验收材料 |

## 未决问题

| ID | 问题 | 阻塞什么 | 提议处理 | 状态 |
|---|---|---|---|---|
| Q-0001 | "扫描常见位置"的便携版候选目录清单待确认 | v1 位置扫描实现 | 低保真阶段前确认 | open |
| Q-0002 | merge 方式和合并后分支清理策略待确认 | 首个 PR merge | 首次 merge 前确认 | open |
| Q-0003 | 版本与 release 控制基线仍为 proposed | release 流程 | 用户审核 D-0006 | open |
| Q-0004 | 是否引入 CI 尚未决定 | 质量门禁自动化 | 实现阶段前评估 | open |
| Q-0005 | stride-ground 账号的 API 凭据未配置，分支保护等仓库设置操作无法以正确身份执行 | main 分支保护设置 | 用户在 `~/.github-ops-aliases` 配置映射后由 agent 执行，或用户网页操作 | open |
| Q-0006 | 上游模板问题（issue <https://github.com/ai-project-hub-sg/agents-md-authoring/issues/71>）与终态对齐 | 无阻塞；跟踪项 | 上游修复后评估对齐 | open |
| Q-0007 | GOVERNANCE_COVERAGE artifact 为初始化时点快照，部分陈述已过时；v2 语义下其存废/重求值方式待定 | 无阻塞 | 用户决定重新求值、裁剪或移除 | open |

## 事故记录（incidents）

| 时间 | 事故 | 处置 | 状态 |
|---|---|---|---|
| 2026-12-24 | 初始化同步上游旧版状态模板，引入状态快照/批准快照/验证快照自指污染与阶段状态双权威；用户指出后确认根因为 ai-project-discovery 旧版模板滞后于 agents-md-authoring 已完成的登记处模型转型 | CR-0001 整改：状态归出文档，PROJECT_STATUS 重构为登记处模型 | resolved |

## 裁剪/不适用项

| 项 | 状态 | 理由 | 何时重新启用 |
|---|---|---|---|
| 部署/远端服务验收 | 不适用 | 本地工具，无部署环境 | 出现远端服务、自动更新或安装器分发时 |
| 多分支并行 ownership/integration queue | 暂不适用 | 当前不并行维护多条 feature 分支 | 同时存在多条 feature 分支或多个 worktree 时 |
| CI/CD 政策文件 | 暂不适用 | 当前无 CI 或 release 流程 | 添加 workflow、release 或自动检查时 |
| tracking issue 机制 | 暂不适用 | 现阶段变更均为单会话窄范围；审核以 PR 为载体 | 出现跨会话、多 PR、大型重构工作时 |
| agent skill 产物布局 | 不适用 | 本项目不产出 SKILL.md 或 agent runtime 资产 | 项目目标变为分发 skill 时 |
