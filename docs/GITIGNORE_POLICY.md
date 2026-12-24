# GITIGNORE_POLICY

本文说明 `.gitignore` 的项目特有边界。具体规则以根目录 `.gitignore` 为执行配置；本文解释为什么存在这些规则以及何时可以调整。

## 1. 原则

1. 生成物、本地环境、缓存和秘密材料不入库。
2. 真实 v2rayN 数据库、备份、导出的节点配置和本机用户数据不入库。
3. 测试 fixture 原则上动态生成；如未来确需入库，必须使用无凭据最小样本，并显式审查是否需要例外。
4. 不用 `.gitignore` 替代秘密管理：已经入库的敏感内容需要按安全事故处理，而不是只补忽略规则。

## 2. 项目特有规则

`.gitignore` 末尾的项目区至少覆盖：

| 规则 | 原因 |
|---|---|
| `*.db`、`*.db-journal`、`*.db-wal`、`*.db-shm` | 防止真实或临时 SQLite 数据库入库 |
| `*.sqlite`、`*.sqlite3`、`*.sqlite-journal` | 防止其他 SQLite 数据入库 |
| `guiConfigs/` | 防止误复制 v2rayN 配置目录入库 |
| `backups/` | 防止本地备份或含敏感信息的快照入库 |
| `/config.json` | 防止本机工具配置和本机路径入库 |
| `/.v2rayn-route-webui/` | 防止本地运行数据入库 |

## 3. 修改边界

1. 新增忽略规则时应说明防止什么风险，优先选择最小范围规则。
2. 不得为了绕过检查而删除安全相关忽略规则。
3. 如果未来需要提交数据库结构样本，应优先提交生成 fixture 的 `.py` 或 `.sql` 文本，而不是二进制数据库。
4. 如果未来需要 GitHub Actions YAML，不得用宽泛的 `*.yml`/`*.yaml` 规则阻止 workflow 入库。

## 4. 检查

提交前运行：

```powershell
python -X utf8 scripts\check_secrets.py .
git status --short
```

`check_secrets.py` 只覆盖高置信度秘密模式，不能证明仓库没有敏感信息；人工仍应审查 diff。
