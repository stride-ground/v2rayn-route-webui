# PROJECT_STATUS

本文件是阶段、批准快照、长期人工控制基线、未决事项、事故记录和外部事实索引的权威位置；不要把稳定规则写在这里。实时 git/CI/远端状态必须在需要时现场查询。

## 状态快照

| 字段 | 值 |
|---|---|
| 快照时间 | 2026-12-24 |
| 阶段 | 发现/需求/架构 |
| 状态 | 待审核 |
| 当前分支/远端 | 实时状态不入库；本快照编制时位于本地 `main`，remote `origin` 为 SSH 形式；实时状态用 `git status --short --branch` 和 `git remote -v` 查询 |
| 允许修改范围 | 初始化文档、LICENSE、`.gitignore`、治理检查脚本；不允许实现 `app.py`/`web/`/正式写入逻辑，不允许写入真实 v2rayN |
| 下一门 | 用户审核发现/需求/架构初始化文档 |

## 批准快照

| 批准对象 | 用户 | 日期 | 批准内容 | 证据 |
|---|---|---|---|---|
| 实施输入 | 用户 | 2026-12-24 | 以 `plan.md` 为 v1 冻结实施输入 | D-0001 |
| 许可证 | 用户 | 2026-12-24 | MITNC-1.0；Copyright 持有人 `stride-ground` | D-0002 |
| Git 身份与署名 | 用户 | 2026-12-24 | 本地 author 使用当前 repo-local `notebook` 配置；不添加 AI 署名 | D-0003 |
| 分支策略 | 用户 | 2026-12-24 | 常规开发短分支 + PR；禁止直接 push `main` | D-0004 |
| 初始化文档骨架 | 用户 | 2026-12-24 | 授权创建 AGENTS 与缺失文档；具体内容仍待本阶段审核 | D-0005 |
| 作者身份机器治理 | 用户 | 2026-12-24 | opt-in author-drift-guard contract v2 配置模式作为临时方案；约束区身份行按用户确认的 diff 改为指针形式 | D-0008 |

文件存在、自评通过、沉默或超时都不是批准；新批准同时写入 [DECISIONS](DECISIONS.md)。

## 验证快照

| 时间 | 命令/检查 | 结果 | 限制 |
|---|---|---|---|
| 2026-12-24 | `python -X utf8 -m py_compile` 覆盖 `scripts/` 七个 Python 文件 | 通过 | 仅证明语法可编译 |
| 2026-12-24 | `python -X utf8 scripts\check_markdown_links.py .` | 通过 | 只检查本地相对链接存在性 |
| 2026-12-24 | `python -X utf8 scripts\check_secrets.py .` | 通过 | 高置信度模式扫描，不替代专业 secret scanner |
| 2026-12-24 | `python -X utf8 scripts\check_git_policy.py --repo-root . --require-local-identity` | 通过 | 证明当前 repo-local identity 与 SSH remote 形态符合检查，不证明 SSH key 可用或远端保护已配置 |
| 2026-12-24 | `python -X utf8 scripts\check_doc_lifecycle.py --root .` | 通过 | 只检查仓库内部编号/引用一致性 |
| 2026-12-24 | `python -X utf8 -m json.tool docs\authority-registry.json` 与 `docs\GOVERNANCE_COVERAGE.json` | 通过 | 仅证明 JSON 语法有效 |
| 2026-12-24 | governance coverage schema 校验 | 通过 | 覆盖状态为 incomplete，缺口见 `docs/GOVERNANCE_COVERAGE.md` |
| 2026-12-24 | UTF-8 回读抽查 24 个 Markdown 文件 | 通过 | 证明文件可按 UTF-8 解码且含 CJK 内容，不证明语义正确 |

未运行的检查必须写“未运行 + 原因”；不得把 CI 结果自指写回仓库。

## 未决事项

1. 用户尚未批准发现/需求/架构初始化基线；审核入口见 [REVIEW_GUIDE](REVIEW_GUIDE.md)。
2. Python 最低版本是否定为 3.10+ 待确认。
3. “扫描常见位置”的便携版候选目录清单待确认。
4. 是否允许合并轻量化高保真与 Demo 审核门待确认；当前默认保留独立门。
5. merge 方式和合并后分支清理策略待确认；确认前不得 merge PR 或删除分支。
6. 版本与 release 控制基线仍为 D-0006 proposed。
7. 是否引入 CI 尚未决定；当前没有 CI 配置证据。
8. `stride-ground <yjpcrseukw@outlook.com>`（GitHub 平台侧身份）是否加入 `governance/identity-roster.jsonl` 待确认：短分支 + PR 流程下 web merge 会持续产生该作者的提交，不入 roster 则每次含此类提交的 push 都会命中名单门需人工确认；上游 agents-md-authoring 的 roster 先例是纳入平台侧身份并注明 context。
9. 上游模板问题已报 issue <https://github.com/ai-project-hub-sg/agents-md-authoring/issues/71>；待上游模板 v2 迭代完成后按终态对齐本仓临时方案（D-0008）。

## 不适用项

| 项 | 状态 | 理由 | 何时重新启用 |
|---|---|---|---|
| 部署/远端服务 | 不适用 | 本地工具，无部署环境 | 出现远端服务、自动更新或安装器分发时 |
| 多分支并行 ownership/integration queue | 暂不适用 | 当前不并行维护多条 feature 分支 | 同时存在多条 feature 分支或多个 worktree 时 |
| CI/CD 政策文件 | 暂不适用 | 当前无 CI 或 release 流程 | 添加 workflow、release 或自动检查时 |
| agent skill 产物布局 | 不适用 | 本项目不产出 SKILL.md 或 agent runtime 资产 | 项目目标变为分发 skill 时 |

## 事故记录

暂无。

## 外部事实索引

| 事实 | 权威来源 | 查询方式 |
|---|---|---|
| git 当前分支、工作区、远端 SHA | 本地/远端 git | `git status --short --branch`、`git remote -v`、`git ls-remote origin`（如需） |
| open PR、branch protection、Checks | GitHub 平台 | 经授权后使用浏览器、API 或 `gh` 现场查询 |
| v2rayN 实际 schema/行为 | 用户本机 v2rayN 与上游实现 | 只读 inspect 或上游源码核对；真实写入需单独确认 |
