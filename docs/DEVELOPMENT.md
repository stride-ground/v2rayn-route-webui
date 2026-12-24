# DEVELOPMENT

本文是环境、命令、开发顺序和维护流程的权威位置。验证是否真实运行过不在这里断言；commit 前验证写 commit message，PR 级验证写 PR body。

## 1. 目标环境

- 平台：Windows。
- Python：3.10+（DECISIONS D-0011 批准基线），建议使用 `python` 命令可用的解释器。
- 运行时依赖：仅 Python 标准库。
- 测试框架：Python 标准库 `unittest`，不安装 pytest。
- 前端：原生 HTML/CSS/JavaScript，无 npm、CDN 或外网资源。

如果系统没有 `python` 命令，使用 `py -3` 替代，并同步更新本文件与 README 中的实际命令。

## 2. 仓库初始化后的目录约定

```text
app.py                  # 启动入口、HTTP 服务、API 编排、自动打开浏览器
locations.py            # 位置解析、常见位置扫描、config.json CRUD
routing_store.py        # 路由读取、托管副本、写入、恢复、备份
web/                    # 原生 WebUI（index.html / app.js / style.css）
tests/                  # unittest 与动态生成的无凭据 fixture
scripts/                # 文档、commit、Git 与安全检查
docs/                   # 项目文档
```

## 3. 文档与治理检查命令

在仓库根目录运行：

```powershell
python -X utf8 -m py_compile scripts\_console_output.py scripts\check_agents_mutation.py scripts\check_commit_messages.py scripts\check_doc_lifecycle.py scripts\check_git_policy.py scripts\check_markdown_links.py scripts\check_secrets.py
python -X utf8 scripts\check_markdown_links.py .
python -X utf8 scripts\check_secrets.py .
python -X utf8 scripts\check_git_policy.py --repo-root . --require-local-identity
python -X utf8 scripts\check_doc_lifecycle.py --root .
```

说明：

- `check_markdown_links.py` 只检查本地相对链接存在性，不检查外链可达性。
- `check_secrets.py` 是高置信度教学/参考实现，不替代专业 secret scanner。
- `check_git_policy.py` 检查 remote transport、SSH alias、token-in-URL 和 repo-local identity；不能证明 SSH key 真实可用。
- `check_doc_lifecycle.py` 检查决策编号、CR 引用和测试编号的一致性。
- `check_agents_mutation.py` 主要用于 PR/diff 场景，作为 AGENTS 约束 mutation tripwire。

## 4. 实现验证命令

```powershell
python -X utf8 -m unittest discover -s tests -v
python -X utf8 app.py
```

工具自身数据目录可用环境变量 `V2RAYN_ROUTE_WEBUI_DATA_DIR` 覆盖（默认 `%LOCALAPPDATA%\v2rayn-route-webui`），便于演示实例和并行测试互不污染。

辅助脚本：`scripts\make_icon.py` 重新生成 `web/favicon.ico`（纯标准库手工编码，改动设计后需重跑）；`scripts\New-DesktopShortcut.ps1` 在桌面创建启动快捷方式（优先 pythonw.exe 无窗口后台运行）。

注意：Windows 上 `SO_REUSEADDR` 语义与 Linux 不同，允许重复绑定同一监听端口；服务单例依靠启动前探测 `/api/state` 实现，不能依赖 bind 失败。

- 单元测试必须通过后再做真实 v2rayN 只读 inspect。
- 未经用户明确确认，不得写入真实 v2rayN 数据库。
- 真实写入确认必须记录目标数据库、托管副本、备份位置和进程状态。

## 5. 开发顺序

按 [plan.md](../plan.md) 第 10 节执行：

1. 阅读 `README.md`、`AGENTS.md`、`docs/PROJECT_STATUS.md` 和 `plan.md`。
2. 建立最小文件结构。
3. 实现 `locations.py`：路径解析、常见位置扫描、位置 CRUD、UTF-8 JSON 原子写入。
4. 实现 `routing_store.py` 只读部分：schema introspection、路由方案列表、RuleSet JSON 解析、规则分类基础函数。
5. 实现托管副本写入：复制 `RoutingItem`、域名规范化、脚本规则 upsert、active 切换、事务与写后验证。
6. 实现备份与一键恢复。
7. 实现 `app.py` API 与静态文件服务。
8. 实现原生 JS WebUI。
9. 编写测试夹具与单元测试。
10. 运行自动验证并修复。
11. 更新 README 的状态、运行方式、验证结果、下一步。

阶段审核门见 [STAGE_GATES](STAGE_GATES.md)；不要用本开发顺序替代人工批准。

## 6. 编码纪律

1. 所有源码、JSON、Markdown 和测试数据使用 UTF-8。
2. Python 读写文件必须显式 `encoding="utf-8"`。
3. 含中文内容的 API payload、commit message 文件或脚本输出不得依赖 Windows 默认编码。
4. 写中文文件后用显式 UTF-8 回读抽查关键字符。
5. 不通过 PowerShell/cmd 管道传递中文 commit message；安全路径是 UTF-8 文件 + `git commit -F` 或 `git commit -m`。

## 7. 代码风格

1. 优先简单、可测试、少状态的标准库实现。
2. 不引入框架、数据库、npm、pip 依赖。
3. SQLite SQL 只访问 `RoutingItem` 所需的列；不读取节点/订阅表。
4. 错误处理集中在模块边界：底层抛出可诊断异常，HTTP 层转换为中文 JSON 错误。
5. 文件写入必须原子化；SQLite 写入必须事务化。
6. 不为“未来可能”引入抽象；先满足 v1 范围。

## 8. 安全开发规则

1. 测试 fixture 必须自行构造，不复制真实 v2rayN 数据库或导出的节点配置。
2. 不得在 print、log、API response、测试断言快照或文档中输出节点凭据。
3. 扫描常见位置只检查明确小范围候选，不全盘扫描。
4. 检测到 v2rayN 进程运行时只提示，不 kill。
5. 本地服务只监听 `127.0.0.1`。

## 9. Git 工作流

1. 默认分支是 `main`；政策上禁止直接 push `main`。
2. 常规功能使用短期分支，例如 `feat/<short-kebab>`；修复用 `fix/<short-kebab>`；维护用 `chore/<short-kebab>`。
3. push、PR、merge、tag、release 和远端设置变更都需要当次明确授权。
4. commit message 规范见 [COMMIT_MESSAGES](COMMIT_MESSAGES.md)。
5. 提交前至少检查：`git status`、`git diff`、`git diff --cached`、作者身份、AI 署名和敏感信息。
6. 提交前先把拟定 message 写入 UTF-8 文件，并运行：

```powershell
python -X utf8 scripts\check_commit_messages.py --file <message-file>
```

通过后再用 `git commit -F <message-file>` 提交；不要使用 `git commit -am` 跳过审阅。

## 10. 文档同步责任

- 改需求/范围：更新 [PRD](PRD.md)，若已批准则先建 CR。
- 改模块/数据/备份恢复：更新 [ARCHITECTURE](ARCHITECTURE.md)。
- 改命令/环境/流程：更新本文件。
- 改测试策略：更新 [TEST_PLAN](TEST_PLAN.md)。
- 新批准或决策：更新 [DECISIONS](DECISIONS.md)。
- 未决事项、事故或使用规则变化：更新 [PROJECT_STATUS](PROJECT_STATUS.md)；阶段/批准状态不写仓库文档（DECISIONS D-0012），以批准事件与 PR 现场推导。
- 新增事实类型或权威位置：同步 [INFORMATION_AUTHORITY](INFORMATION_AUTHORITY.md) 与 `docs/authority-registry.json`。
