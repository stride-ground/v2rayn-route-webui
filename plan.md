# v2rayN 路由管理 WebUI 实施计划

> 给后续执行 agent：本文档是本项目的实施入口。先完整阅读本文，再开始实现。若用户在同一项目会话中给出更新指令，以用户新指令为准；否则按本文默认决策执行，不要反复询问已给出的默认项。本文生成于 2026-12-24，尚未实现任何代码。
>
> 入库说明：为避免把本机隐私路径写入公开仓库，本地参考项目的绝对路径已泛化；其余技术事实和实施要求保持原意。

## 1. 目标

实现一个本地启动的 WebUI 脚本，用于管理 Windows 上多个 v2rayN 安装/配置位置，并向 v2rayN 的“绕过大陆”路由中添加用户自己的网站，使这些网站直连。

必须满足：

1. 启动脚本后自动打开本地 WebUI。
2. WebUI 可以指定要调整哪一个 v2rayN。
3. 输入过的 v2rayN 位置必须持久保存，可快速下拉选择。
4. v2rayN 位置支持增删改查。
5. 能清楚区分：
   - 原生/继承自原绕过大陆的规则；
   - 通过本脚本添加的规则；
   - 用户在 v2rayN 或其他工具中手动添加的规则。
6. 支持一键恢复到脚本接管前的状态。
7. 写入必须有备份、事务和确认提示，不能无声破坏 v2rayN 配置。

## 2. 已完成的检索结论

没有发现已完整实现本需求的现成项目。可参考但不要直接修改以下项目：

- `<本地参考项目：clash-profile-settings-ui>`：最接近的同类工具。它是 Go 单文件本地 WebUI，用于 Clash Verge Rev / mihomo 的节点、策略组、listeners 配置；不包含 v2rayN 路由编辑。可参考其“本地 WebUI、扫描客户端位置、保存前备份、单页原生 JS”的架构经验。
- `<本地参考项目：ai-price-calculate>`：其中 `server/nodepool.py` 读取 v2rayN SQLite 节点库，并记录了 v2rayN 7.x schema 漂移经验；但它明确只读，不修改 v2rayN 配置，也不是路由编辑器。
- `<本地调研笔记：proxy-client-research.md>`：代理客户端调研笔记。

硬性注意：检索过程中发现某些本地文件含真实节点凭据，例如由 v2rayN 导出的机场 YAML。**不得读取、复制、提交、打印或用这些文件做测试 fixture**。测试必须使用自行构造的无凭据 SQLite 数据库。

## 3. v2rayN 技术事实

已核对 v2rayN 上游实现，执行时按以下事实设计：

1. v2rayN 7.x 路由配置存储在 SQLite 数据库 `guiConfigs\guiNDB.db` 的 `RoutingItem` 表。
2. `RoutingItem.RuleSet` 是规则 JSON 数组；`RoutingItem.IsActive` 标记当前启用的路由方案。
3. 内置绕过大陆方案名称通常为 `V4-绕过大陆(Whitelist)`。
4. 内置绕过大陆规则包含 `geoip:cn`、`geosite:cn` 直连等规则。
5. v2rayN 的 `RoutingItem` schema 有版本漂移：
   - 旧版本可能有 `Locked`；
   - 新版本可能有 `RuleVersion`、`FinalOutboundTag`；
   - 不允许硬编码列集合，必须运行时用 `PRAGMA table_info(RoutingItem)` 检查。
6. v2rayN 配置目录不固定：
   - 便携版通常位于程序目录下的 `guiConfigs`；
   - 非便携模式可能位于 `%LOCALAPPDATA%\v2rayN\guiConfigs`；
   - 所以必须由用户指定位置，并保存多个位置。
7. v2rayN 反序列化规则 JSON 时对属性名大小写不敏感；但为了贴近原数据，写入时应尽量沿用现有 `RuleSet` 的键风格（`outboundTag` 或 `OutboundTag`）。
8. v2rayN 正在运行时可能持有 SQLite 连接，也未必会自动重载外部修改。脚本不能强行杀进程；只能检测并提示用户先关闭，或写入后重启/重新切换路由方案。

## 4. 默认决策

除非用户另行要求，按以下默认决策实现：

| 决策点 | 默认选择 |
|---|---|
| 技术栈 | Python 标准库脚本，无第三方依赖 |
| GUI 形态 | 本地 `http.server` + 原生 HTML/CSS/JS，启动后自动打开浏览器 |
| 修改模式 | **托管副本模式**：复制原“绕过大陆”，在副本中追加脚本管理规则，激活副本；原始方案保持不动 |
| 网站输入 | 支持域名和 URL；自动提取主机名；默认生成 `domain:<host>` 直连规则 |
| 恢复语义 | “恢复到脚本首次接管前的路由状态”，不是 v2rayN 出厂重置 |
| 配置保存位置 | `%LOCALAPPDATA%\v2rayn-route-webui\config.json` |
| 备份保存位置 | `%LOCALAPPDATA%\v2rayn-route-webui\backups\` |
| 依赖策略 | 不引入框架、数据库、npm、pip 依赖 |
| 编码 | 全部源码与数据文件使用 UTF-8；Python 文件读写显式 `encoding="utf-8"` |

## 5. 非目标（v1 不做）

1. 不编辑节点、订阅、DNS、入站端口、系统代理、TUN。
2. 不直接修改原始内置 `V4-绕过大陆(Whitelist)`；v1 只修改托管副本。
3. 不自动结束或重启 v2rayN 进程。
4. 不支持复杂 Xray 规则编辑器；只面向“把若干网站加入直连”。
5. 不把整库恢复作为普通一键初始化路径，避免回滚节点/订阅。
6. 不打包 exe；后续如用户要求，再考虑 Go 单文件版本。
7. 不读取、不复制、不输出任何真实节点凭据。

## 6. 核心设计

### 6.1 托管副本模式

首次对某个“绕过大陆”方案执行写入时：

1. 读取目标 `RoutingItem` 行，例如 `V4-绕过大陆(Whitelist)`。
2. 深拷贝该行的所有兼容字段。
3. 生成新 `Id`，建议用 `uuid.uuid4().hex`，模拟无连字符 GUID。
4. 新方案名称设为：`原名称-WebUI托管`。
5. `Sort` 设为当前最大 `Sort + 1`。
6. 初始 `IsActive=false`；写入完成后，将原方案置为 inactive、托管副本置为 active。
7. 之后所有脚本添加的网站都只写入托管副本。

如果同一位置已经存在对应托管副本，不重复创建，直接复用。识别依据优先为本工具 metadata；metadata 缺失时可按名称后缀 `-WebUI托管` 辅助识别。

### 6.2 脚本管理规则

所有脚本添加的网站集中放在一条规则中，便于识别和恢复：

```json
{
  "id": "<uuid>",
  "remarks": "WebUI-自定义直连站点",
  "outboundTag": "direct",
  "domain": ["domain:example.com"],
  "enabled": true
}
```

实际写入键名应匹配当前 `RuleSet` 的风格，可能是 `OutboundTag`、`Domain`、`Enabled` 等 PascalCase。

插入顺序：

- 如果托管副本已存在该规则，则原地更新，不改变其位置。
- 新建时，若规则列表开头是内置“阻断 UDP 443”规则，则插入到它之后；否则插入到规则列表开头。
- 不要把脚本规则放到最后，避免被前面的代理规则抢先匹配。

域名规范化：

- 接受 `example.com`、`https://example.com/path`、`http://example.com:8080/a`。
- 去除 scheme、path、query、fragment、用户信息、端口号和末尾点。
- 主机名转小写；非 ASCII 域名用 Python 内置 IDNA 编码转 punycode。
- `*.example.com` 可按 `example.com` 处理，因为 `domain:example.com` 通常已覆盖子域名。
- v1 只接受主机名；不开放 `regexp:`、`full:`、`geosite:` 等高级输入。
- 空字符串、明显非法主机、含空白字符的输入必须拒绝并在 UI 显示原因。

### 6.3 规则分类

WebUI 中每条规则显示为三类之一：

1. **脚本添加**：规则 `id` 在本工具 metadata 中，或 `remarks` 等于/前缀匹配 `WebUI-自定义直连站点`。
2. **原生/继承**：规则内容与接管时 baseline 中原始绕过大陆规则一致。
3. **手动/其他**：不属于以上两类。

不要把所有“非脚本规则”简单称作原生；用户手动添加的规则应明确显示为“手动/其他”。

### 6.4 v2rayN 位置解析

用户输入可能指向以下任一层级：

1. `guiNDB.db` 文件本身；
2. `guiConfigs` 目录；
3. v2rayN 数据目录；
4. v2rayN 便携版程序根目录；
5. `v2rayN.exe` 文件。

解析逻辑按候选顺序检查：

```text
<input>\guiNDB.db
<input>\guiConfigs\guiNDB.db
<input> 本身即 guiNDB.db
<input> 的父目录\guiConfigs\guiNDB.db    # 输入 v2rayN.exe 时
```

如果无法唯一解析，必须在 UI 报错，不允许猜测。允许提供“扫描常见位置”按钮，但只检查明确的小范围候选，例如：

- `%LOCALAPPDATA%\v2rayN\guiConfigs\guiNDB.db`
- 常见 v2rayN 便携目录下的 `guiConfigs\guiNDB.db`

不得全盘扫描。

### 6.5 位置持久化

工具自身配置写入：

```text
%LOCALAPPDATA%\v2rayn-route-webui\config.json
```

建议结构：

```json
{
  "version": 1,
  "last_location_id": "uuid",
  "locations": [
    {
      "id": "uuid",
      "name": "便携版 v2rayN",
      "input_path": "...",
      "resolved_db_path": "...",
      "created_at": "...",
      "updated_at": "...",
      "last_used_at": "..."
    }
  ],
  "managed_profiles": {
    "<location-id>:<source-profile-id>": {
      "managed_profile_id": "uuid",
      "managed_rule_id": "uuid",
      "source_remarks": "V4-绕过大陆(Whitelist)",
      "created_at": "..."
    }
  }
}
```

写配置必须原子化：先写临时文件，再替换正式文件。不要把配置或备份放进项目仓库目录。

### 6.6 备份与恢复

写入前必须创建路由表级备份：

```text
%LOCALAPPDATA%\v2rayn-route-webui\backups\
  <location-id>\
    routing-<timestamp>.json
```

备份内容至少是 `RoutingItem` 表全部行的 JSON 快照，并记录 schema 列名、创建时间、来源数据库路径哈希。不要只复制内存中的局部规则。

可选地，在首次写入某位置时用 Python SQLite backup API 创建一份紧急整库备份。注意整库包含节点凭据：

- 只能保存在本机用户数据目录；
- 不得复制进项目目录或 git；
- 不得在日志、控制台、WebUI API 响应中输出其内容；
- 普通“一键初始化”不得默认恢复整库。

一键初始化在托管副本模式下的默认行为：

1. 创建当前路由表备份。
2. 找到原绕过大陆方案和托管副本。
3. 将原方案 `IsActive=true`，其他方案 `IsActive=false`。
4. 询问用户是否删除托管副本；为了满足“恢复初始化”，UI 默认建议删除。
5. 用事务提交。

如果无法找到原方案，禁止猜测；提示用户手动选择。

### 6.7 SQLite 写入纪律

1. 只读检查使用 SQLite URI 的 `mode=ro`。
2. 写入连接设置 `busy_timeout`，建议 5 秒。
3. 写操作使用 `BEGIN IMMEDIATE` 事务。
4. 写入前用 `PRAGMA table_info(RoutingItem)` 获取实际列集合。
5. 插入/更新时只写实际存在的列；新版本有 `RuleVersion`、`FinalOutboundTag` 就保留/填充，旧版本没有就跳过。
6. 每次写入后重新读取并验证：
   - 托管副本存在；
   - `RuleNum` 与 JSON 规则数一致；
   - 脚本规则存在且域名集合正确；
   - 只有一个 `IsActive=true`。
7. 捕获 `sqlite3.OperationalError: database is locked`，向用户说明应关闭 v2rayN 后重试。

### 6.8 v2rayN 进程检测

在 Windows 上可用 `tasklist` 检查 `v2rayN.exe` 是否运行。检测到运行时：

- UI 显著提示“建议先关闭 v2rayN 再写入；写入后需重启 v2rayN 或重新切换路由方案生效”。
- 不得自动 kill 进程。
- 是否允许用户在提示后继续写入，由产品实现决定；建议默认阻止，除非用户明确勾选“我已了解风险”。

## 7. WebUI 规格

页面只监听 `127.0.0.1`，不对外暴露。

### 7.1 页面区块

1. **v2rayN 位置**
   - 历史位置下拉框；
   - 新增/编辑/删除按钮；
   - 路径输入框；
   - “验证路径”和“扫描常见位置”按钮；
   - 当前解析出的 `guiNDB.db` 路径与状态。

2. **路由方案**
   - 列出所有 `RoutingItem`；
   - 显示备注、规则数、是否 active、是否托管副本；
   - 默认选择 active 的绕过大陆或其源方案。

3. **自定义网站**
   - 输入框，一次可输入一个域名/URL；可用文本区支持多行批量添加；
   - 当前脚本管理域名列表；
   - 单个删除、清空脚本域名按钮；
   - “写入 v2rayN”按钮。

4. **规则分类视图**
   - 分组显示脚本添加、原生/继承、手动/其他；
   - 至少显示 remarks、outboundTag、domain/ip 摘要、enabled；
   - 脚本规则高亮，不需要实现复杂编辑。

5. **备份与恢复**
   - 显示最近一次备份时间；
   - “一键恢复初始化”按钮；
   - 点击后必须出现确认说明，明确会切回原绕过大陆，并可删除托管副本。

### 7.2 用户体验要求

- 所有错误用中文显示，能定位到哪个位置/哪个方案/哪条输入出错。
- 保存成功后明确提示：需要重启 v2rayN 或重新切换路由方案才会生效。
- 页面不需要美观复杂，但信息层级要清楚。
- 不使用 CDN、不请求外网。

## 8. 建议文件结构

项目实施时优先采用简单结构，不要引入框架：

```text
app.py                  # 启动入口、HTTP 服务、自动打开浏览器
locations.py            # 位置解析、config.json CRUD
routing_store.py        # RoutingItem 读取、托管副本、写入、恢复、备份
web/
  index.html
  app.js
  style.css
tests/
  test_locations.py
  test_routing_store.py
  fixtures/             # 运行时动态生成也可，不要放真实凭据
README.md
```

如果项目根目录已有自己的 `AGENTS.md` 或 `README.md`，执行 agent 必须先读并遵守。

## 9. API 建议

可用标准库 `http.server` 实现以下 JSON API；命名可微调，但功能不能缺：

```text
GET    /api/state
POST   /api/locations
GET    /api/locations
PUT    /api/locations/<id>
DELETE /api/locations/<id>
POST   /api/locations/<id>/select
POST   /api/locations/scan-common
POST   /api/inspect
POST   /api/apply
POST   /api/restore
```

`POST /api/apply` 输入建议：

```json
{
  "location_id": "uuid",
  "source_profile_id": "uuid",
  "sites": ["example.com", "https://www.example.org/path"]
}
```

语义：以传入的 `sites` 作为脚本管理域名集合的完整目标状态，而不是只增量追加。这样 UI 删除域名后也能通过同一路径应用。

## 10. 实施顺序

1. 阅读项目自己的 `README.md` / `AGENTS.md`（如有）和本计划。
2. 建立最小文件结构。
3. 实现 `locations.py`：
   - 路径解析；
   - 常见位置扫描；
   - 位置 CRUD；
   - UTF-8 JSON 原子写入。
4. 实现 `routing_store.py` 只读部分：
   - schema introspection；
   - 路由方案列表；
   - RuleSet JSON 解析；
   - 规则分类基础函数。
5. 实现托管副本写入：
   - 复制 `RoutingItem`；
   - 域名规范化；
   - 脚本规则 upsert；
   - active 切换；
   - 事务与写后验证。
6. 实现备份与一键恢复。
7. 实现 `app.py` API 与静态文件服务。
8. 实现原生 JS WebUI。
9. 编写测试夹具与单元测试。
10. 运行自动验证并修复。
11. 更新项目 `README.md` 的状态、运行方式、验证结果、下一步。

## 11. 测试要求

只用 Python 标准库 `unittest`，不安装 pytest。

必须覆盖：

1. 路径解析：
   - db 文件；
   - `guiConfigs` 目录；
   - 数据根目录；
   - 便携程序根目录；
   - 无效路径不猜测。
2. 域名规范化：
   - 普通域名；
   - 带 scheme/path/port 的 URL；
   - 大小写；
   - `*.example.com`；
   - 中文域名转 punycode；
   - 非法输入拒绝。
3. 新旧两种 `RoutingItem` schema：
   - 含 `Locked` 无 `RuleVersion`；
   - 含 `RuleVersion` 与 `FinalOutboundTag` 无 `Locked`。
4. 托管副本创建：
   - 原方案不变；
   - 副本字段复制正确；
   - 新 Id 不冲突；
   - active 只保留一个。
5. 脚本规则 upsert：
   - 添加成功；
   - 重复添加去重；
   - 删除后 apply 能移除；
   - 空集合时删除或清空脚本规则的行为一致。
6. 规则分类：
   - 脚本添加；
   - 原生/继承；
   - 手动/其他。
7. 恢复：
   - 切回原方案；
   - 托管副本删除或停用行为符合选择；
   - 节点/订阅等其他表不被触碰。
8. `RuleNum` 与实际 JSON 规则数一致。

验证命令：

```powershell
python -X utf8 -m unittest discover -s tests -v
```

如果系统没有 `python` 命令，再用 `py -3 -X utf8` 替代，并把实际命令写入 README。

## 12. 真实 v2rayN 写入门槛

执行 agent 不得在未经用户明确确认的情况下写入真实 v2rayN 数据库。允许的操作顺序：

1. 先用临时无凭据 SQLite fixture 通过全部单元测试。
2. 如用户提供真实路径，只读 inspect 并展示识别结果。
3. 在第一次真实写入前明确告诉用户：
   - 将要修改哪个数据库；
   - 会创建/更新哪个托管副本；
   - 备份位置在哪里；
   - v2rayN 需要先关闭或写入后重启。
4. 用户确认后才执行真实写入。

## 13. 验收标准

完成后至少满足：

1. `python -X utf8 app.py` 能启动本地服务并打开 WebUI。
2. WebUI 能新增、编辑、删除、选择多个 v2rayN 位置；重启脚本后位置仍在。
3. 能读取指定位置的路由方案列表。
4. 能创建或复用 `...-WebUI托管` 路由副本。
5. 能添加多个自定义网站，并在规则视图中标记为脚本添加。
6. 原生/继承规则和手动/其他规则显示正确。
7. 重复写入不会产生重复副本或重复域名。
8. 一键恢复能切回原始绕过大陆；按用户选择删除或保留托管副本。
9. 所有写入前都有路由表备份。
10. 自动测试通过；没有把真实凭据写入测试、日志、README 或 git。

## 14. 可参考但不要修改的本地项目

- `<本地参考项目：clash-profile-settings-ui>`：单文件本地 WebUI 架构参考。
- `<本地参考项目：ai-price-calculate>`：v2rayN SQLite schema 漂移经验参考。

除非用户明确允许，不得修改这些目录中的任何文件。

## 15. 完成汇报格式

实现完成后用中文简洁汇报：

1. 改动入口与主要文件；
2. 启动命令；
3. 自动验证命令与实际结果；
4. 是否做过真实 v2rayN 写入；若做过，写明用户确认与备份位置；
5. 未完成事项；
6. 建议下一步。

若项目仍是半成品，必须指出 README 中记录的接续位置。
