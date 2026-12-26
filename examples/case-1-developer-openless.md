# Case 1: 开发者从 Typeless 迁移到 OpenLess + 编程 Agent

> **适用人群**：写代码、提 PR、常给 Claude Code / Cursor / Antigravity 口述长需求，想把 Typeless 的顺手风格无痛迁到 OpenLess 或其他开源语音工具的开发者。  
> *(本案例所有语料与数据均为虚构示例)*

---

## 1. 背景痛点

开发者 Alex 在 Typeless 免费期攒了 260 条语音记录，改用开源的 OpenLess 后，用默认「轻度润色」经常遇到三个别扭点：
1. 默认润色总喜欢在每句话末尾加句号，还把直白口语改写成“请协助优化如下事项……”的 AI 公文腔。
2. 中英混说（`Kubernetes`、`PostgreSQL`、`P99`、`SQLite`）大小写乱跳、不加盘古空格。
3. 连续口述 3 个开发目标时，默认输出糊成一大段纯文字，还要手工断行编号。

---

## 2. `typeless-distill` 自动提取出的量化指纹

运行 `typeless-distill inspect` 后，本地引擎零 Token 测出 Alex 的真实习惯：

```text
Valid Records    : 260 (avg 78.4 chars, P90 165 chars)
No trailing '。' : 96.2%   → 强烈习惯陈述句末不加句号
Pangu spacing    : 94.1%   → 严格遵循中英/数字半角空格
Long-text para   : 95.0%   → ≥80 字几乎全部空行分段
List trigger     : 18.5%   → 偏好编号列表 (1. 2. 3.)
Top terms        : Kubernetes, Docker, SQLite, PostgreSQL, Redis, API, P99, PR, CLI
```

---

## 3. 效果对比：通用润色 vs 蒸馏后的个人风格包

### 原始口述（35 秒随口语音转写）
> 呃这次重构主要有三个目标啊，第一是把那个 API 的 P99 延迟压到150毫秒以内，然后第二给 SQLite 查询加上只读快照防止锁表，呃不对，应该是先拷贝临时副本再只读打开，然后第三清理掉旧版的 Redis 缓存键。跑完之后别忘了把压测对比数据发我一下。

### ❌ 使用默认通用润色 Prompt 的输出
> 本次重构主要包括以下三个核心目标：首先，将接口的P99延迟优化至150毫秒以内；其次，为SQLite查询增加临时副本并采用只读方式打开，以避免锁表问题；最后，清理旧版本的Redis缓存键。测试完成后，请务必将压力测试对比数据发送给我。

*问题：浓重的书面公文腔（「本次」「请务必」）、整段糊在一起、缺失中英空格、句末强加句号、丢掉了本人的直白语气。*

### ✅ 导入 `typeless-distill` 生成的 `style-pack.zip` 后的输出
> 这次重构主要有三个目标：
>
> 1. 把 API 的 P99 延迟压到 150ms 以内
> 2. 给 SQLite 查询先拷贝临时副本再只读打开，防止锁表
> 3. 清理旧版 Redis 缓存键
>
> 跑完别忘了把压测对比发我

*效果：自动识别中途改口、去掉口癖与无意义「然后」、自动拆出编号列表、严格盘古空格、句末无句号、保留本人直白口吻——几乎 100% 复刻 Typeless 长期磨合后的手感。*

---

## 4. 配套产出的 `agent-prompt.md`（贴入 `CLAUDE.md` / Cursor Rules）

```markdown
# Personal Collaboration Preferences (Distilled from 260 Typeless Records)

- **Direct & concise**: Lead with conclusions or execution plans; never pad replies with bureaucratic filler ("综上所述", "请务必").
- **Strict constraint retention**: Spoken requests often include hard negative constraints ("don't touch frontend styles", "keep JSON camelCase", "read-only snapshot only"). Extract and honor every negative constraint before coding.
- **Formatting**: Use blank lines between logical paragraphs and numbered lists (`1. 2. 3.`) for multi-step plans; keep Pangu spacing between Chinese and English/numbers.
- **Frequent stack & terminology**: `Kubernetes`, `Docker`, `SQLite`, `PostgreSQL`, `Redis`, `P99`, `CLI`, `PR`, `GraphQL`.
```
