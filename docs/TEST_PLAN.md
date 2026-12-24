# TEST_PLAN

- 项目：`v2rayn-route-webui`
- 状态：初始化测试策略，待用户审核
- 测试框架：Python 标准库 `unittest`

## 1. 测试目标

1. 证明路径解析不会猜测错误位置。
2. 证明域名/URL 规范化符合直连规则要求。
3. 证明 v2rayN `RoutingItem` schema 漂移下仍能安全复制和写入。
4. 证明托管副本、脚本规则 upsert、active 切换和恢复行为正确。
5. 证明写入有备份、事务和写后验证。
6. 证明测试和实现不接触、不保存、不输出真实节点凭据。

## 2. 测试数据原则

1. SQLite fixture 必须在测试中动态构造。
2. 不使用真实 v2rayN 数据库、真实导出 YAML、真实节点 URI 或真实订阅内容。
3. 域名例子使用 `example.com`、`example.org`、`example.net` 或明确保留测试域名。
4. 如需要模拟敏感字段，只使用显而易见的占位符，例如 `dummy-password`；更好的做法是完全不创建相关表字段。

## 3. 单元测试矩阵

### 3.1 路径解析

| 编号 | 场景 | 输入/夹具 | 期望 |
|---|---|---|---|
| T-0001 | db 文件本身 | 指向临时 `guiNDB.db` | 解析成功 |
| T-0002 | `guiConfigs` 目录 | 指向包含 db 的目录 | 解析成功 |
| T-0003 | 数据根目录 | 根目录下存在 `guiConfigs/guiNDB.db` | 解析成功 |
| T-0004 | 便携程序根目录 | 根目录下存在 `guiConfigs/guiNDB.db` | 解析成功 |
| T-0005 | `v2rayN.exe` 文件 | 同级或父级可定位 `guiConfigs/guiNDB.db` | 解析成功 |
| T-0006 | 无效路径 | 不存在或无 db | 明确失败，不猜测 |
| T-0007 | 多候选歧义 | 同时存在多个可能 db | 明确失败或要求用户选择 |
| T-0008 | 扫描常见位置 | 注入候选列表 | 只检查候选，不扫描全盘 |

### 3.2 域名规范化

| 编号 | 场景 | 输入 | 期望 |
|---|---|---|---|
| T-0101 | 普通域名 | `example.com` | `example.com` |
| T-0102 | HTTPS URL | `https://example.com/path?q=1` | `example.com` |
| T-0103 | 带端口 URL | `http://example.com:8080/a` | `example.com` |
| T-0104 | 大小写 | `EXAMPLE.COM` | `example.com` |
| T-0105 | 通配前缀 | `*.example.com` | `example.com` |
| T-0106 | 中文域名 | 中文域名输入 | punycode 主机名 |
| T-0107 | 末尾点 | `example.com.` | `example.com` |
| T-0108 | 用户信息 | `https://user@example.com/a` | `example.com` |
| T-0109 | 空白输入 | 空字符串或只含空白 | 拒绝并给出原因 |
| T-0110 | 含空白字符 | `exam ple.com` | 拒绝并给出原因 |
| T-0111 | 非法主机 | 明显非法字符或格式 | 拒绝并给出原因 |
| T-0112 | 高级规则输入 | `geosite:cn`、`regexp:*` | v1 拒绝 |

### 3.3 RoutingItem schema 漂移

| 编号 | 场景 | schema | 期望 |
|---|---|---|---|
| T-0201 | 旧 schema | 含 `Locked`，无 `RuleVersion` | 只写存在列，读写成功 |
| T-0202 | 新 schema | 含 `RuleVersion`、`FinalOutboundTag`，无 `Locked` | 只写存在列，读写成功 |
| T-0203 | 缺关键列 | 无 `RuleSet` 或 `Id` | 明确失败，不硬编码猜测 |
| T-0204 | RuleSet 非法 JSON | 插入非法 JSON fixture | 明确失败并定位方案 |

### 3.4 托管副本与脚本规则

| 编号 | 场景 | 期望 |
|---|---|---|
| T-0301 | 首次创建托管副本 | 原方案不变；副本字段复制正确；新 Id 不冲突 |
| T-0302 | 重复 apply | 不生成重复副本或重复脚本规则 |
| T-0303 | active 切换 | 写入后只有一个 `IsActive=true` |
| T-0304 | 插入顺序 | 脚本规则位于内置阻断 UDP 443 之后或列表开头 |
| T-0305 | 键风格 | 沿用现有 RuleSet 的 camelCase/PascalCase 风格 |
| T-0306 | 添加域名 | 新域名进入集中 direct 规则 |
| T-0307 | 去重 | 重复输入只保留一个 `domain:<host>` |
| T-0308 | 删除后 apply | 已删除域名从脚本规则移除 |
| T-0309 | 空集合 apply | 行为与既定设计一致；若采用删除规则，则脚本规则不存在 |
| T-0310 | RuleNum | 与实际 JSON 规则数一致 |

### 3.5 规则分类

| 编号 | 场景 | 期望 |
|---|---|---|
| T-0401 | 脚本添加 | metadata id 或 remarks 命中时分类为脚本添加 |
| T-0402 | 原生/继承 | 与接管 baseline 一致的规则分类为原生/继承 |
| T-0403 | 手动/其他 | 不属于以上两类时分类为手动/其他 |
| T-0404 | 不误判 | 非脚本规则不能全部简单归为原生 |

### 3.6 备份、事务与恢复

| 编号 | 场景 | 期望 |
|---|---|---|
| T-0501 | 写入前备份 | 备份包含 RoutingItem 全部行、schema 列名、时间和来源哈希 |
| T-0502 | 事务失败 | 模拟中途失败后数据库保持原状 |
| T-0503 | database locked | 返回中文提示，建议关闭 v2rayN 后重试 |
| T-0504 | 恢复原方案 | 原方案 active，其他方案 inactive |
| T-0505 | 删除托管副本 | 用户选择删除时副本不存在 |
| T-0506 | 保留托管副本 | 用户选择保留时副本 inactive 但存在 |
| T-0507 | 不触碰其他表 | 节点/订阅等 fixture 表内容不变 |
| T-0508 | 找不到原方案 | 禁止猜测，提示手动选择 |

## 4. API 与 WebUI 测试

实现初期以 API 级测试和手工冒烟为主：

| 编号 | 场景 | 期望 |
|---|---|---|
| T-0601 | `GET /api/state` | 返回位置、active 状态、备份摘要和进程提示 |
| T-0602 | 位置 CRUD API | 新增、编辑、删除、选择语义正确并持久化 |
| T-0603 | inspect API | 只读返回路由方案与规则分类，不泄露敏感表内容 |
| T-0604 | apply API 输入校验 | 缺 id、非法 sites、路径错误时返回中文结构化错误 |
| T-0605 | restore 确认参数 | 未明确选择删除/保留时不得执行 |
| T-0606 | WebUI 空状态 | 无位置、无网站、无备份时显示下一步 |
| T-0607 | WebUI loading/error | 操作期间防重复提交；错误可读 |
| T-0608 | WebUI 无外网请求 | 页面不加载 CDN 或远程资源 |

## 5. 安全回归检查

| 编号 | 检查 | 期望 |
|---|---|---|
| T-0701 | secrets 扫描 | `python -X utf8 scripts\check_secrets.py .` 未检出高置信度秘密材料 |
| T-0702 | fixture 审查 | 测试数据中不存在真实 token、密码、节点 URI 或订阅链接 |
| T-0703 | 日志/API 输出审查 | 不输出敏感数据库行、节点凭据或整库备份内容 |
| T-0704 | 监听地址 | 服务只绑定 `127.0.0.1` |
| T-0705 | 进程操作 | 代码中没有 kill/restart v2rayN 的调用 |

## 6. 验收冒烟

实现完成后至少执行：

```powershell
python -X utf8 -m unittest discover -s tests -v
python -X utf8 app.py
```

手工验收路径：

1. 新增一个临时无凭据 v2rayN 位置 fixture。
2. inspect 路由方案。
3. 添加两个域名/URL。
4. apply 并确认备份生成。
5. 检查规则分类和 active 状态。
6. 删除一个域名后再次 apply。
7. 一键恢复初始化。
8. 确认其他表未被修改。

## 7. 不做真实写入的默认边界

自动化测试不得写入真实 v2rayN 数据库。真实数据库只读 inspect 也必须在用户给出路径后执行；真实写入必须另行获得用户明确确认，并记录确认证据与备份位置。
