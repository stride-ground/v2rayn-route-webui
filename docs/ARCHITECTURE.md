# ARCHITECTURE

- 项目：`v2rayn-route-webui`
- 状态：初始化架构基线，待用户审核
- 主要来源：[plan.md](../plan.md)

## 1. 架构目标

1. 用 Python 标准库实现本地 WebUI，不引入运行时依赖。
2. 把 v2rayN SQLite 写入风险集中在单一数据访问模块中。
3. 通过托管副本模式避免直接修改原始内置路由方案。
4. 通过备份、事务、写后验证和显式确认降低误写风险。
5. 让路径解析、域名规范化、路由写入和 Web API 可分别单元测试。

## 2. 总体结构

计划文件结构：

```text
app.py                  # 启动入口、HTTP 服务、自动打开浏览器
locations.py            # 位置解析、config.json CRUD、常见位置扫描
routing_store.py        # RoutingItem 读取、托管副本、写入、恢复、备份
web/
  index.html            # 单页结构
  app.js                # 原生 JavaScript 交互与 API 调用
  style.css             # 本地样式
tests/
  test_locations.py
  test_routing_store.py
  fixtures/             # 运行时动态生成也可；不得放真实凭据
scripts/                # 文档与治理检查脚本
docs/                   # 项目文档
```

该结构是计划基线，不是当前已完成实现。

## 3. 模块边界

### 3.1 `app.py`

职责：

- 初始化配置目录和静态文件服务。
- 只绑定 `127.0.0.1`。
- 自动打开默认浏览器。
- 提供 JSON API。
- 把 API 输入转换为 `locations.py` / `routing_store.py` 调用。
- 把异常转换为中文、结构化的 HTTP JSON 错误。

非职责：

- 不直接拼接 SQL 写路由。
- 不保存明文敏感信息到日志。
- 不执行进程 kill/restart。

### 3.2 `locations.py`

职责：

- 解析用户输入位置到唯一 `guiNDB.db`。
- 管理工具自身 `config.json` 中多个位置。
- 扫描明确的小范围常见位置。
- 原子写入 UTF-8 JSON 配置。

非职责：

- 不读取路由规则内容。
- 不全盘扫描磁盘。

### 3.3 `routing_store.py`

职责：

- 用只读/写入两种 SQLite 连接访问 `RoutingItem`。
- 运行时 introspect schema，适配 v2rayN 版本漂移。
- 解析和序列化 `RuleSet` JSON。
- 规范化域名/URL。
- 创建或复用托管副本。
- upsert 脚本管理规则并切换 active。
- 写入前备份、事务控制、写后验证。
- 执行一键恢复初始化。

非职责：

- 不处理 HTTP 请求。
- 不渲染 UI。
- 不读取或展示节点/订阅等其他表的敏感内容。

### 3.4 `web/`

职责：

- 展示位置、路由方案、自定义网站、规则分类、备份恢复五个区块。
- 调用 JSON API 并展示 loading/error/empty/success 状态。
- apply/restore 前显示确认信息。

非职责：

- 不直接访问文件系统或 SQLite。
- 不加载 CDN、外网字体或远程脚本。

## 4. 外部数据模型

### 4.1 v2rayN 路由表

已核对计划事实：v2rayN 7.x 路由配置存储在 `guiConfigs\guiNDB.db` 的 `RoutingItem` 表；`RuleSet` 是规则 JSON 数组，`IsActive` 标记当前启用方案。

schema 存在版本漂移：旧版本可能有 `Locked`，新版本可能有 `RuleVersion`、`FinalOutboundTag`。因此实现必须：

1. 运行时用 `PRAGMA table_info(RoutingItem)` 获取列集合。
2. 插入/更新时只写实际存在的列。
3. 复制托管副本时保留兼容字段。
4. 写后重新读取验证，而不是相信内存状态。

### 4.2 工具自身配置

配置路径：

```text
%LOCALAPPDATA%\v2rayn-route-webui\config.json
```

计划结构：

```json
{
  "version": 1,
  "last_location_id": "uuid",
  "locations": [],
  "managed_profiles": {}
}
```

`locations[]` 保存 id、显示名、用户输入路径、解析出的 db 路径和 timestamps；`managed_profiles` 保存位置、源方案、托管副本和脚本规则之间的映射。不得把该文件放入仓库。

### 4.3 备份

写入前备份路径：

```text
%LOCALAPPDATA%\v2rayn-route-webui\backups\<location-id>\routing-<timestamp>.json
```

备份至少包含：

- `RoutingItem` 全部行的 JSON 快照。
- schema 列名。
- 创建时间。
- 来源数据库路径哈希。

可选紧急整库备份只能在首次写入某位置时创建，并只保存在本机用户数据目录。整库可能含节点凭据，不得复制进仓库、日志、API 响应或测试材料。

## 5. 核心流程

### 5.1 位置解析

用户输入可能指向 db 文件、`guiConfigs` 目录、数据根目录、便携程序根目录或 `v2rayN.exe`。按固定候选顺序解析：

```text
<input>\guiNDB.db
<input>\guiConfigs\guiNDB.db
<input> 本身即 guiNDB.db
<input> 的父目录\guiConfigs\guiNDB.db
```

无法唯一解析时必须报错，不允许猜测。扫描常见位置只检查明确候选，例如 `%LOCALAPPDATA%\v2rayN\guiConfigs\guiNDB.db`。

### 5.2 域名规范化

接受 `example.com`、`https://example.com/path`、`http://example.com:8080/a` 等输入。规范化规则：

1. 去除 scheme、path、query、fragment、用户信息、端口号和末尾点。
2. 主机名转小写。
3. 非 ASCII 域名用 Python 内置 IDNA 编码转 punycode。
4. `*.example.com` 按 `example.com` 处理。
5. 拒绝空字符串、明显非法主机和含空白字符输入。

输出规则项为 `domain:<host>`。

### 5.3 托管副本创建/复用

首次写入某源方案时：

1. 读取源 `RoutingItem` 行。
2. 深拷贝所有兼容字段。
3. 生成新 `Id`。
4. 名称设为 `原名称-WebUI托管`。
5. `Sort` 设为当前最大值加一。
6. 初始 inactive，写入完成后切换 active。
7. 后续写入复用同一托管副本，不重复创建。

识别优先使用工具 metadata；metadata 缺失时可按名称后缀辅助识别。

### 5.4 脚本规则 upsert

所有脚本添加的网站集中在一条规则中：

```json
{
  "id": "<uuid>",
  "remarks": "WebUI-自定义直连站点",
  "outboundTag": "direct",
  "domain": ["domain:example.com"],
  "enabled": true
}
```

实际键名应匹配当前 `RuleSet` 风格。若规则已存在则原地更新；新建时插入到靠前位置，避免被前面的代理规则抢先匹配。若列表开头是内置“阻断 UDP 443”规则，则插入到它之后。

`POST /api/apply` 的 `sites` 是完整目标状态，而不是增量追加；这使 UI 删除域名后也能通过同一路径应用。

### 5.5 写入事务与验证

写入顺序：

1. 用户确认目标数据库、源方案、托管副本、备份位置和进程提示。
2. 创建 `RoutingItem` 表备份。
3. 打开写入连接，设置 `busy_timeout`。
4. `BEGIN IMMEDIATE`。
5. introspect schema。
6. 创建/更新托管副本和脚本规则。
7. 将托管副本设为唯一 active。
8. 重新读取验证：副本存在、`RuleNum` 与 JSON 规则数一致、脚本域名集合正确、只有一个 active。
9. 提交；任一步失败则回滚并报告中文错误。

捕获 `sqlite3.OperationalError: database is locked` 时提示用户关闭 v2rayN 后重试。

### 5.6 一键恢复初始化

默认恢复语义是“恢复到脚本首次接管前的路由状态”，不是出厂重置：

1. 创建当前路由表备份。
2. 找到原绕过大陆方案和托管副本。
3. 将原方案设为 active，其他方案 inactive。
4. 询问用户是否删除托管副本；UI 默认建议删除以满足恢复初始化。
5. 事务提交并重新读取验证。

无法找到原方案时禁止猜测，提示用户手动选择。

## 6. API 设计

JSON API：

```text
GET    /api/state
POST   /api/locations
GET    /api/locations
PUT    /api/locations/<id>
DELETE /api/locations/<id>
POST   /api/locations/<id>/select
POST   /api/locations/scan-common
POST   /api/locations/verify
POST   /api/inspect
POST   /api/apply
POST   /api/restore
```

`POST /api/locations/verify` 为规格列表外的增量端点：输入候选路径、返回解析结果与诊断，供 UI 在保存位置前预检，不产生任何写入。

`POST /api/apply` 输入：

```json
{
  "location_id": "uuid",
  "source_profile_id": "uuid",
  "sites": ["example.com", "https://www.example.org/path"]
}
```

API 错误响应应包含机器可读 `code`、中文 `message`、可选 `details`，不得在 `details` 中泄露节点凭据或整行敏感数据。

## 7. 安全设计

1. 本地服务只监听 `127.0.0.1`。
2. 不使用 CDN、不请求外网。
3. 不读取节点/订阅表；不输出 `RuleSet` 之外的敏感数据库内容。
4. 真实写入必须经用户明确确认。
5. 检测到 v2rayN 运行时只提示，不自动 kill。
6. API 对路径 id 和输入进行校验，避免任意路径写入。
7. 所有文件和 stdout 编码边界显式使用 UTF-8。

详细威胁模型见 [THREAT_MODEL](THREAT_MODEL.md)。

## 8. 可测试性设计

- 路径解析和域名规范化必须是纯函数或可注入文件系统对象。
- SQLite fixture 在测试中动态生成，不含真实凭据。
- 备份目录和配置目录可注入临时目录。
- `routing_store.py` 不依赖 HTTP 层，可用 `unittest` 直接测试。
- UI 初期以手工冒烟和 API 测试为主；如后续复杂度提高，再评估浏览器自动化。

## 9. 未决架构问题

1. Python 最低版本：已定 3.10+（DECISIONS D-0011）。
2. v2rayN 运行时写入：已按 PRD 实现为默认阻止、用户显式勾选“我已了解风险”（`risk_acknowledged`）后可继续；行为测试见 T-0609 对应用例。
3. 空网站集合 apply：已实现为删除脚本规则（语义一致），行为测试见 T-0309 对应用例。
