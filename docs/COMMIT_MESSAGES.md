# Commit Message 规范

本文件是 commit message 的唯一权威规范。检查脚本和本文件必须同步演进。

## 格式

```text
<type>(<scope>): <中文摘要>

<中文正文：为什么改、改了什么、边界/影响>

验证：<验证命令与结果；未验证则说明原因>
Refs: <CR/issue/decision 组合引用；没有可省略>
```

- type 英文小写：`feat|fix|docs|style|refactor|test|chore|ci|perf|revert`。
- scope 可选；机器字符集为小写 ASCII 字母或数字开头，后续可含小写 ASCII 字母、数字、`.`、`_`、`/`、`-`。
- 完整首行显示宽度不超过 72 显示列；Wide/Fullwidth 字符计 2 列，Ambiguous 字符在中文项目语境下保守计 2 列，组合符和零宽格式字符计 0 列。
- 摘要中文，具体说明对象和变化。
- 正文中文，不能为空；重要变更应分点说明。
- `验证：` 必填。
- `Refs:` 可省略；涉及 CR、issue 或决策时应填写。

## type 语义

| type | 使用场景 |
|---|---|
| `feat` | 新增用户或 agent 可见能力 |
| `fix` | 修复可执行代码、脚本、检查器或流程机制的缺陷 |
| `docs` | 文档-only 变化；包括治理规则、流程语义、决策记录和文档归属澄清 |
| `style` | 格式、排版，不改变语义 |
| `refactor` | 重构，不改变外部行为 |
| `test` | 测试-only 或测试基础设施变化 |
| `chore` | 依赖整理、清理、构建辅助维护等无语义变化的杂务 |
| `ci` | CI/CD workflow、触发条件、流水线检查配置 |
| `perf` | 性能优化 |
| `revert` | 回滚既有提交 |

`docs` 与 `chore` 不混用：治理规则变化用 `docs`；无语义变化的维护杂务才用 `chore`。

## 摘要质量标准

禁止低信息量摘要：`更新文档`、`修复问题`、`优化结构`、`misc`、`wip`。

好的摘要应让 `git log --oneline` 能判断基本意图，例如：

```text
docs: 明确 AGENTS 状态与权威来源边界
fix(routing): 阻止重复创建托管路由副本
```

## 正文质量标准

正文至少回答：

1. 为什么改。
2. 改了什么关键行为、契约或文档归属。
3. 不改什么、兼容影响、风险或后续事项。

参考实现的默认机器下限是：排除 `验证：` section 后至少 30 个非空白 Unicode 字符，并能检出 CJK 字符。

`验证：` 是必填 section 起点，必须位于行首并使用全角冒号。验证内容可以写在同行，也可以从下一行开始写一行或多行；section 延伸到可选 `Refs:` 行或 message 末尾，且必须有非空内容。

## merge commit 边界

`merge` 不是普通人工 commit 的合法 type。项目可以另外约定人工定制 merge commit 标题，但普通提交不得复用该 type。参考 checker 默认结构性豁免 merge commit；`--include-merges` 只是诊断严格模式，不是 merge message 的合格标准。

## AI 署名

服从 [GIT_GOVERNANCE](GIT_GOVERNANCE.md)。本项目不添加 `Co-Authored-By`、`Generated with`、AI 工具链接、bot 邮箱或表情署名；若历史或待推送提交中出现，push 前必须剥离。

## 提交前机器检查

先把拟定 message 写入 UTF-8 文件，再在仓库根目录运行：

```powershell
python -X utf8 scripts\check_commit_messages.py --file <message-file>
```

通过后再执行：

```powershell
git commit -F <message-file>
```

不要通过 PowerShell/cmd 管道把中文 message 传给 git；那会经过不可靠的默认编码边界。hook 尚未配置；即使未来配置，也只是本地便利层，不替代人工审阅、pre-push 或 CI。

## `Refs:` 可解析性

`Refs:` 若存在，至少包含一个可解析对象（`CR-xxxx`、`D-xxxx` 或 `#N`）；没有引用时省略该行。
