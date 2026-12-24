# GOVERNANCE_COVERAGE

- 项目：`v2rayn-route-webui`
- 生成时间：`2026-12-24T02:03:40Z`
- companion：`agents-md-authoring`
- companion 状态：`available`
- contract version：`1.6.0`
- contract SHA-256：`b4cacb2b8fc1a61f7155fa787f77b1211e7e15eb55275908731b300e3b801930`

## Predicates

| predicate | value | source | evidence / reason |
|---|---|---|---|
| `has_deployment` | `false` | `repo_evidence` | 项目是本地工具；仓库无部署配置，plan.md 明确本地启动 WebUI |
| `has_ui` | `true` | `repo_evidence` | plan.md 要求本地 WebUI、页面区块、交互状态和确认提示 |
| `installed_runtime_asset` | `false` | `repo_evidence` | 项目不是 agent skill 或 runtime 插件，无 SKILL.md 产物 |
| `library_cli_or_skill` | `false` | `repo_evidence` | 项目是本地应用/脚本，不作为库、CLI 或 skill 被其他项目依赖消费 |
| `long_lived_project` | `true` | `user_answer` | 用户要求建立 AGENTS、文档体系和初始化 commit，项目预期进入多阶段实现与维护 |
| `multi_branch_parallel` | `false` | `repo_evidence` | 当前不存在多条并行 feature 分支或多 worktree；用户选择常规短分支 + PR |
| `multi_doc` | `true` | `repo_evidence` | docs/ 下建立多份长期维护文档 |
| `multi_domain` | `false` | `repo_evidence` | 项目是单一本地工具领域，无多模块/多领域分层规则需求 |
| `public_or_distributed` | `true` | `repo_evidence` | 仓库配置 GitHub remote，用户要求补充公开分发许可证 |
| `security_sensitive` | `true` | `repo_evidence` | plan.md 明确 v2rayN 数据库可能含真实节点凭据，禁止读取/复制/提交 |
| `ships_agent_skills` | `false` | `repo_evidence` | 项目不产出或分发 agent skill |
| `uses_agents_constraints` | `true` | `repo_evidence` | AGENTS.md 使用 CONSTRAINTS 约束区 |
| `uses_ci_or_release` | `false` | `repo_evidence` | 仓库当前无 .github/workflows、release 或自动发布配置 |
| `uses_git` | `true` | `repo_evidence` | 仓库存在 .git、初始 commit、main 分支和 SSH remote |

## Contract Items

| item id | title | requirement | applicability | status | evidence / reason |
|---|---|---|---|---|---|
| `core.docs-skeleton` | 核心文档骨架 | `core` | `applicable` | `missing` | target_path:AGENTS.md<br>target_path:README.md<br>decision:D-0005：初始化文档骨架与 AGENTS 约束区<br>文档骨架文件已建立，但用户尚未完成发现/需求/架构人工审核；因此不声称该治理项完成 |
| `git.commit-governance` | Git 协作与 commit 治理 | `conditional` | `applicable` | `covered` | target_path:docs/GIT_GOVERNANCE.md<br>target_path:docs/COMMIT_MESSAGES.md<br>decision:D-0003：本地作者身份与 AI 署名政策<br>decision:D-0004：常规开发采用短分支 + PR，禁止直接 push main |
| `info.single-authority` | 信息权威来源与防漂移 registry | `recommended` | `applicable` | `covered` | target_path:docs/INFORMATION_AUTHORITY.md<br>target_path:docs/authority-registry.json |
| `agents.constraint-mutation-guard` | AGENTS 约束区 mutation 授权与 guard | `conditional` | `applicable` | `covered` | decision:D-0005：初始约束区创建授权与未来 mutation 授权标准<br>target_path:scripts/check_agents_mutation.py<br>scripts/check_agents_mutation.py 是仓库内 tripwire，不是授权真实性的外部证明 |
| `agents.domain-rules` | 领域规则分层（多领域/多模块） | `conditional` | `not_applicable` | `not_applicable` | applies_when 按当前 predicates 求值为 false；若项目事实变化必须重新评估 |
| `ci.quality-policy` | CI/CD 政策与边界 | `conditional` | `not_applicable` | `not_applicable` | applies_when 按当前 predicates 求值为 false；若项目事实变化必须重新评估 |
| `release.versioning` | 版本、tag、release 与 CHANGELOG | `conditional` | `applicable` | `missing` | target_path:VERSION<br>target_path:docs/VERSIONING.md<br>target_path:CHANGELOG.md<br>decision:D-0006：版本与 release 控制基线（proposed）<br>文件和 proposed 决策已建立，但用户尚未批准版本与 release 控制基线 |
| `runtime.install-source` | 运行时安装方式与来源的显式决策 | `conditional` | `not_applicable` | `not_applicable` | applies_when 按当前 predicates 求值为 false；若项目事实变化必须重新评估 |
| `skill.repo-layout` | skill 源仓库技能容器布局为复数 skills/ | `conditional` | `not_applicable` | `not_applicable` | applies_when 按当前 predicates 求值为 false；若项目事实变化必须重新评估 |
| `branch.parallel-governance` | 多分支并行开发门禁 | `conditional` | `not_applicable` | `not_applicable` | applies_when 按当前 predicates 求值为 false；若项目事实变化必须重新评估 |
| `license.distribution` | 许可证与分发合规 | `conditional` | `applicable` | `covered` | target_path:LICENSE<br>decision:D-0002：许可证采用 MITNC-1.0，版权持有人为 stride-ground<br>human_review:README 与 LICENSE 均声明 MITNC-1.0；无 package metadata |
| `security.secrets-hygiene` | 安全/secrets 边界 | `conditional` | `applicable` | `covered` | target_path:SECURITY.md<br>target_path:docs/THREAT_MODEL.md<br>target_path:.gitignore<br>other:python -X utf8 scripts/check_secrets.py . 未检出高置信度秘密材料 |
| `ui.review-materials` | UI 审核材料与变更控制 | `conditional` | `applicable` | `missing` | target_path:docs/WIREFRAMES.md<br>target_path:docs/DESIGN_SPEC.md<br>target_path:docs/PRODUCT_BASELINE.md<br>target_path:docs/REVIEW_GUIDE.md<br>索引文件已建立但明确标记未开始；尚无 design/wireframes、design/high-fidelity、prototype 实际产物，也不存在 CR，因为初始化基线尚未批准 |
| `deploy.deployment` | 部署边界 | `conditional` | `not_applicable` | `not_applicable` | applies_when 按当前 predicates 求值为 false；若项目事实变化必须重新评估 |
| `docs.lifecycle-consistency` | 文档生命周期一致性（CR/决策/测试编号） | `recommended` | `applicable` | `covered` | target_path:docs/DECISIONS.md<br>target_path:scripts/check_doc_lifecycle.py<br>other:python -X utf8 scripts/check_doc_lifecycle.py --root . 检查通过 |

## Completion

- status：`incomplete`
- blocking reasons：
  - core.docs-skeleton：文档骨架已建立，但用户尚未完成发现/需求/架构人工审核
  - release.versioning：D-0006 仍为 proposed，版本与 release 控制基线未获用户批准
  - ui.review-materials：低保真、高保真、Demo 和 CR 产物尚未到对应阶段，不能声称覆盖完成

## Project-specific Extensions

无。
