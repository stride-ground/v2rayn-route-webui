# Git 治理

本文件是作者身份、AI 署名、分支、push/merge 权限和远端操作边界的权威文档。`AGENTS.md` 顶部只保留必须立即看到的摘要。

## 作者身份政策

### 机器执法：author-drift-guard contract v2 配置模式（临时方案）

本仓库已按用户指令 opt-in author-drift-guard contract v2 配置模式，作为上游模板（agents-md-authoring）完成 v2 迭代前的临时方案。机器权威文件：

- 配置：仓库根 `author-drift-guard.json`（v1 闭集 schema）；`identity_mechanism=repo-local-config`，`policy=ask_each_time`——唯一 conforming policy，语义为命中名单门或 baseline 门时暂停、由人选择四条处置之一，不是每次 push 都询问。
- 允许身份名单（roster）唯一权威：`governance/identity-roster.jsonl`（`identity-roster-jsonl-v1`）。禁止在 `AGENTS*.md` 或任何约束区添加 roster 行（`允许身份：`）——配置模式下那构成多权威结构硬错误。
- email hygiene：所有 tracked 文件的 CONSTRAINTS 标记块内禁止裸邮箱；身份邮箱只记录在 roster 与本节人类可读表格中。
- 事件落库：hook 输出的去身份化 confirmation event 按配置指向本文件「变更日志」一节；本工具只输出事件与落库配方，不擅自修改本文件。
- 执行边界：pre-push hook 只覆盖本机本仓库的 git push；`--no-verify`、GitHub 网页端、其他机器、删除 hook 均不在覆盖范围。hook 安装状态用上游仓库的 `install.sh -r <repo> --status` 现场查询，不写入本文档。

机制选举决策见 [DECISIONS](DECISIONS.md) D-0008。下方人类可读身份表表达治理意图；它与 roster 应保持一致，若失步，hook 机械上按 roster 执行，失步本身视为待修正问题。

### 人类可读身份表

| 场景 | 允许身份 | 处理方式 |
|---|---|---|
| 本地普通提交 | `notebook <yjpcrseukw@outlook.com>` | 提交前检查 author/committer；执行值以仓库本地 git config 为准 |
| GitHub 初始提交/平台操作 | `stride-ground <yjpcrseukw@outlook.com>` | 仅视为已存在历史事实，不作为未来本地提交身份 |
| 其他身份 | 无默认允许 | 暂停并询问用户 |

发现历史或待推送提交身份不符时，不得静默改写历史；先说明影响并等待用户决定。当前仓库本地 config 已设置 `user.name=notebook` 与 `user.email=yjpcrseukw@outlook.com`；文档不把这些值当作实时状态，执行前仍应以 `git config --local` 现场核对为准。

## 本地仓库初始化身份确认

本仓库不是由本轮 agent 执行 `git init` 创建；发现时已有初始提交和 repo-local identity。用户在 2026-12-24 的初始化问答中明确选择：未来本地提交使用当前仓库本地配置 `notebook <yjpcrseukw@outlook.com>`。

不得修改全局 git config。若本地 config 被移除或运行环境禁止修改 git config，必须在每次提交命令中显式传入 `git -c user.name=... -c user.email=...`，并先获得用户确认具体值。

## AI 署名政策

合法枚举必须原样使用，供 hook/脚本解析：

- `允许保留署名推送`
- `push 前必须剥离署名`
- `每次单独询问`

当前约定：`push 前必须剥离署名`

用户选择的更强创建期规则是：本项目不添加 AI 署名。commit message 不得加入 `Co-Authored-By`、`Generated with`、AI 工具链接、bot 邮箱或表情署名；若历史或待推送提交中检出这些署名，push 前必须剥离。改写历史前必须确认远端是否已包含相关提交，并获得用户明确授权。

## 分支与合并

- 默认分支：`main`。
- 是否允许直接 push 默认分支：否。
- 常规功能分支命名：`feat/<short-kebab>`；修复：`fix/<short-kebab>`；维护：`chore/<short-kebab>`。
- 合并方式：squash merge（D-0013）；squash commit message 必须显式采用符合 [COMMIT_MESSAGES](COMMIT_MESSAGES.md) 规范的完整消息，不使用平台默认拼接。
- 合并后分支清理：**已合并**分支例行删除本地与远端，属常规清理不需逐次授权（D-0013）；未合并分支的删除仍需当次明确授权。
- 多分支并行时是否需要 ownership/integration queue：当前不适用；一旦并行维护多条 feature 分支或多个 worktree，必须补齐 `docs/BRANCHING.md` 与 ownership/integration queue。

仓库初始化基线可以在本地 `main` 上提交，因为用户明确要求创建初始化 commit 且本次不 push；这不构成以后直接 push `main` 的授权。

## push / merge / 发布授权边界

以下操作不随“完成任务”自动授权，必须按当次明确授权执行：

- `git push`
- 创建或合并 PR
- 改写历史、强推
- 删除分支
- 创建 release/tag
- 修改远端仓库设置、分支保护、secrets

## 远端传输与凭据边界

| 操作类型 | 默认方式 | 凭据边界 | 说明 |
|---|---|---|---|
| Git clone/fetch/pull/push | SSH | SSH key/agent | 当前 remote 使用 SSH alias `github-sig-yjp` |
| HTTP(S) Git remote | 仅显式例外 | credential helper/平台凭据 | SSH 不可用时必须暂停询问并记录例外范围/原因；不得静默 fallback |
| GitHub Actions checkout fetch | 无默认允许 | 平台 token | 若未来使用 `actions/checkout` 的 token + HTTPS，必须记录 CI-only 例外或改用 deploy key/SSH |
| GitHub PR/API/release 等操作 | HTTPS API | token | 非 Git transport；如操作本身已获授权，可使用 token + HTTPS，并使用最小权限 token，不输出到日志 |

禁止把 token、密码或敏感 userinfo 写入 remote URL。检查 SSH config 时不得读取、复制或提交私钥内容；只记录 alias 名称、是否存在和高层用途，不记录本机密钥路径。

## 远端配置核对

远端配置不是仓库内容，必须在需要时单独核验。下表只记录初始化时的政策和已核对证据，不代表实时状态。

| 项目 | 政策 | 初始化观察/证据 | 观察日期 |
|---|---|---|---|
| Git transport / SSH alias | SSH-first；使用 `github-sig-yjp` | `check_git_policy.py --repo-root . --require-local-identity` 通过，alias 可解析到 `github.com` | 2026-12-24 |
| HTTP(S) Git remote 例外 | 无默认允许；例外需逐仓库记录 | 无已批准例外 | 2026-12-24 |
| 默认分支保护 | 政策要求禁止直接 push `main` | 2026-12-24 经 API 核验已配置：要求 PR 合入（0 审批人）、enforce_admins、禁 force-push、禁删除分支、无 required checks（无 CI）。此行为带时间的历史核验记录，不代表实时状态，涉保护操作前须现场复核 | 2026-12-24 |
| required checks | 待实现后确定 | 无 CI 配置证据 | 2026-12-24 |
| secrets/deploy keys | 不得写入仓库；需要时单独授权 | 未配置证据 | 2026-12-24 |

## 变更日志

| 日期 | 变化 | 原因/证据 |
|---|---|---|
| 2026-12-24 | 初始记录 author、AI 署名、短分支 + PR 与 SSH-first 政策 | 用户初始化问答与 [DECISIONS](DECISIONS.md) D-0003、D-0004 |
| 2026-12-24 | opt-in author-drift-guard contract v2 配置模式：新增 `author-drift-guard.json` 与 `governance/identity-roster.jsonl`，安装 pre-push hook，AGENTS.md 约束区身份行移除裸邮箱 | 用户当次指令（上游模板 v2 迭代完成前的临时方案）；[DECISIONS](DECISIONS.md) D-0008 |
| 2026-12-24 | roster 纳入 `stride-ground <yjpcrseukw@outlook.com>`（GitHub 平台侧身份，context 注明不作为本地提交身份） | 用户当次明确指令；[DECISIONS](DECISIONS.md) D-0009 |
| 2026-12-24 | 配置 main 分支保护：要求 PR 合入（0 审批人）、enforce_admins、禁 force-push、禁删除；`~/.github-ops-aliases` 补全 `stride-ground` 账号凭据映射（本机配置，不入库） | 用户当次明确授权（严格 PR 流方案）；API 核验证据见上文「远端配置核对」 |
