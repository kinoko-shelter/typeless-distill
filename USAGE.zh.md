# typeless-distill 使用指南

本指南面向希望将本地 **Typeless** 历史语音记录蒸馏为**第三方 AI Agent 个人习惯提示词**、**可导入第三方（如 OpenLess）的风格包 `.zip`** 以及**可视化分析报告**的用户。

> 全程 **100% 本地只读运行**，不需要任何外部大模型 API Key，仅需 **Python 3.10+**（纯标准库，零第三方依赖），基于 **MIT License** 开源。

---

## 零门槛推荐：直接把 GitHub 链接发给你的 AI

如果你已经在使用 **Claude Code / Antigravity / Cursor / Codex / OpenCode**，甚至不需要自己克隆和敲命令，直接把下面这句话发给你的 AI 即可：

> 请先阅读 `https://github.com/kinoko-shelter/typeless-distill` 和 `skills/typeless-distill/SKILL.md`，帮我把项目拉到本地，自动查找我电脑上的 Typeless 数据库，在本地脱敏分析我的个人表达习惯，并帮我生成 `style-pack.zip`、给第三方 AI Agent 用的 `agent-prompt.md`、`dictionary.json` 和可视化报告 `report.html`。

---

## 一、手动安装（可选）

在仓库根目录执行（任选一种方式）：

### 方式 1：本地可编辑安装（推荐，安装后全局可用 `typeless-distill` 命令）
```bash
pip install -e . --no-build-isolation --no-deps
```

### 方式 2：免安装直接运行
```bash
PYTHONPATH=src python3 -m typeless_distill --help
```

---

## 二、推荐用法：作为 Agent 插件（Skill）零配置蒸馏

这是效果最好的方式——本地 Python 脚本负责**搜库、只读捞取、隐私脱敏、统计指纹、打包与画图**；深度习惯归纳直接由你正在使用的 AI Agent（Antigravity / Claude Code / Cursor / Codex / OpenCode）完成。

### 1. 安装 Skill 到你的 Agent
将仓库里的 `skills/typeless-distill` 复制或软链接到对应 Agent 的技能目录：

```bash
# 通用 Agent Skills 目录（Antigravity / Codex / Claude Code 等）
ln -s "$(pwd)/skills/typeless-distill" ~/.agents/skills/typeless-distill

# 或者 Claude Code 项目级目录
mkdir -p .claude/skills
ln -s "$(pwd)/skills/typeless-distill" .claude/skills/typeless-distill
```

### 2. 直接对 Agent 说话
在对话里发送类似指令即可：
> 「用 `typeless-distill` 帮我找一下本机的 Typeless 历史数据库，脱敏分析我的个人表达习惯，生成可导入 OpenLess 的风格包 `.zip`、给第三方 Agent 用的个人习惯提示词，以及可视化分析报告。」

Agent 会自动按 `SKILL.md` 执行 3 步闭环：
1. 调用 `locate` 自动定位你的 `typeless.db`（找不到时自动扫描或向你确认路径），再调用 `extract` 生成脱敏统计包 `local_output/distill_bundle.json`。
2. 读取统计指纹与代表性抽样，深度归纳并写入 `local_output/distilled_result.json`。
3. 调用 `build` + `verify-zip` 一键产出全部成品，并给出报告与打包路径。

---

## 三、命令行（CLI）完整操作步骤

即使不通过 Agent，也可以用命令行 4 步完成本地统计、基线风格包打包和可视化报告生成：

### Step 1：定位你本机的 Typeless 数据库
因为每个人的 Typeless 数据目录、备份文件夹或安装方式可能不同，先用 `locate` 自动找库：

```bash
# 检查系统默认路径（macOS / Windows / Linux / WSL）
typeless-distill locate

# 如果默认路径没找到，启用有界目录扫描
typeless-distill locate --scan

# 如果数据库放在移动硬盘或自定义备份目录，指定搜索根目录
typeless-distill locate --search-root "/Volumes/Backup" --scan
```

也支持直接传路径（文件或目录均可）或环境变量：
```bash
typeless-distill inspect --db "/你的路径/Typeless"
# 或
export TYPELESS_DB_PATH="/你的路径/Typeless/typeless.db"
```

### Step 2：终端快速体检（不写任何文件）
```bash
typeless-distill inspect
```
会在终端输出：有效记录数、时间跨度、字数均值、句末无句号率、中英盘古空格率、长文分段率、列表触发率、高频英文热词与自动习惯洞察。

### Step 3：提取、本地脱敏并导出统计抽样包
```bash
typeless-distill extract -o local_output/distill_bundle.json --max-samples 50
```
常用可选参数：
- `--redact-word "公司名" --redact-word "内部代号"`：追加自定义敏感词脱敏（默认已自动脱敏手机号、邮箱、API Key、Bearer Token、IP 地址、身份证号）。
- `--max-samples 60`：调整分层抽样条数（默认 50 条，覆盖列表/长分段/技术术语/问答指令/口语情绪/短句 6 个维度）。

### Step 4：一键打包全部产物并校验 ZIP
```bash
# 仅基于本地统计生成基线版（零 LLM）
typeless-distill build --bundle local_output/distill_bundle.json -o local_output --name "我的 Typeless 风格"

# 或者合并 Agent 深度蒸馏后的 distilled_result.json（黄金版）
typeless-distill build \
  --bundle local_output/distill_bundle.json \
  --distilled local_output/distilled_result.json \
  -o local_output

# 校验导出的第三方 .zip 风格包是否完全合规
typeless-distill verify-zip local_output/style-pack.zip
```

---

## 四、如何使用生成的产物？

打包完成后，`local_output/` 目录下会生成以下文件：

| 文件 | 用途与导入方式 |
| --- | --- |
| `report.html` | **可视化分析报告**：直接双击用任意浏览器打开（零外链、离线可用），查看你的活跃节奏、排版指纹、热词云，并可一键复制生成的 Prompt。 |
| `style-pack.zip` | **第三方语音工具风格包**：严格遵循 OpenLess v1 协议（`manifest.json` + `prompt.md` + `examples.json`）。在 OpenLess 的「风格包」页面点击「导入 ZIP」选中即可立即生效。 |
| `agent-prompt.md` | **第三方 AI Agent 个人习惯提示词**：复制内容粘贴到 `CLAUDE.md`、`AGENTS.md`、Cursor Rules、Antigravity Rules 或 ChatGPT Custom Instructions 中，让任意 Agent 立刻懂你的沟通习惯与专业术语。 |
| `voice-polish-prompt.md` | **通用语音润色系统提示词**：适用于 Superwhisper、CapsWriter 或任何自定义语音后处理流水线（包含 `{{HOTWORDS}}` 热词占位符）。 |
| `dictionary.json` | **个人高频热词词典**：结构化高频术语与英文缩写列表，可作为语音识别热词表或导入支持词典的工具。 |
| `correction-rules.json` | **谐音纠错规则表**：可手动补充常见 ASR 误识映射（二期音频回放功能将支持自动挖掘填充）。 |

---

## 五、常见问题（FAQ）

1. **会修改或锁住我正在运行的 Typeless 吗？**
   不会。每次读取都会先将 `typeless.db`（及 WAL/SHM 辅助文件）拷贝到临时目录，以 SQLite `mode=ro` 只读打开，用完自动销毁临时目录。
2. **我的历史记录里有手机号、邮箱或 API Key 怎么办？**
   `extract` 默认开启本地正则脱敏，所有敏感信息在写入 `distill_bundle.json` 前就被替换为 `[EMAIL]`、`[PHONE]`、`[API_KEY]`、`[IP_ADDR]` 等占位符；也可以通过 `--redact-word` 增加自定义脱敏词。
3. **会不小心把个人历史提交到 Git 吗？**
   仓库 `.gitignore` 已默认屏蔽 `*.db`、`*.ogg`、`local_output/`、`output/`、`distill_bundle.json`、`distilled_result.json`。开源二次开发时请把个人导出都放在 `local_output/` 中。
