# typeless-distill

> 将你本机 **Typeless** 历史记录一键蒸馏为：**第三方 AI Agent 个人习惯提示词**、**可直接导入第三方的风格包 `.zip`（兼容 OpenLess v1）**、**个人热词词典**，以及一份**单文件交互式可视化分析报告** —— **100% 本地运行、零第三方大模型 API Key、纯 Python 标准库**。

[English Documentation (README.md)](README.md) · [详细使用指南 (USAGE.zh.md)](USAGE.zh.md)

---

## 为什么做这个开源项目？

很多人在 Typeless 免费期攒下了几百条真实口述记录，因为订阅费用转向了 **OpenLess**、开源语音输入工具或各类 **AI Agent（Claude Code / Cursor / Antigravity 等）**，但最怀念的是 Typeless“懂我怎么说话、怎么排版、常用哪些专业词”的默契。

其实这些历史记录依然静静躺在你电脑本地的 `typeless.db` 里。**`typeless-distill`** 帮你把这份个人语言资产完整“捞出来、分析透、带得走”：

- **Agent 原生设计（无需配置 API Key）**：采用「零依赖本地 Python 引擎 + 标准 Agent Skill（`skills/typeless-distill/SKILL.md`）」架构。本地脚本负责确定性的捞取、脱敏、量化统计与打包；深度习惯提炼直接交给用户手头已有的 AI Agent 完成。
- **跨平台自动搜库（不写死固定路径）**：每个人的 Typeless 数据目录或备份位置可能各不相同。内置 `locate` 探测引擎支持 macOS / Windows / Linux / WSL 默认路径检查、有界目录扫描（`--scan`）、自定义扫描目录（`--search-root`）以及直接指定文件或目录（`--db`），强制只读验证并同时兼容 `history_v2` 与旧版 `history` 表。
- **本地隐私脱敏优先**：始终拷贝隔离副本并以 SQLite `mode=ro` 只读打开（绝不锁库、绝不修改 Typeless 原数据、绝不碰加密字段）；默认本地正则脱敏手机号、邮箱、API Key、Bearer Token、IP 地址、身份证号，并支持 `--redact-word` 追加自定义敏感词。
- **高颜值单文件可视化报告（`report.html`）**：零外链 CDN、双击浏览器即可打开，内置 SVG 图表（24 小时活跃节奏、每日趋势、星期分布、句长占比）、标点与排版指纹仪表盘、个人热词标签墙，以及带「一键复制」的成品 Prompt 预览区。
- **开箱即用的第三方产物**：
  - `style-pack.zip`：严格符合 OpenLess `StylePackArchiveManifest` v1 规范（`manifest.json` + `prompt.md` + `examples.json`），带内建校验器，导入即用。
  - `agent-prompt.md`：可直接粘贴到 `CLAUDE.md` / `AGENTS.md` / Cursor Rules / ChatGPT Custom Instructions 的个人习惯上下文提示词。
  - `voice-polish-prompt.md`：通用语音输入润色系统提示词（含 `{{HOTWORDS}}` 占位符）。
  - `dictionary.json` & `correction-rules.json`：精选个人热词词典与纠错规则。

---

## 三步工作流

```text
本机 Typeless 数据库（typeless.db，只读副本，兼容 history_v2 + history）
   │
   ▼  Step 1: typeless-distill extract（纯本地零 Token）
   │     • 自动定位 / 扫描数据库（支持非默认路径）
   │     • 本地 PII 隐私脱敏
   │     • 量化分析排版、标点、分段、列表、热词、活跃时段指纹
   │     • 6 维度分层抽样 → 输出 distill_bundle.json
   │
   ▼  Step 2: 你的 AI Agent 读取 SKILL.md + distill_bundle.json
   │     • 结合量化统计与代表样本，深度归纳个人沟通与表达习惯
   │     • 输出 distilled_result.json
   │
   ▼  Step 3: typeless-distill build（一键打包 + 校验）
         ├── style-pack.zip           # 直接导入 OpenLess 等第三方软件的风格包
         ├── agent-prompt.md          # 给第三方 AI Agent 用的个人习惯提示词
         ├── voice-polish-prompt.md   # 通用语音润色系统提示词
         ├── dictionary.json          # 个人高频热词词典
         ├── correction-rules.json    # 谐音/专词纠错规则
         └── report.html              # 单文件交互式可视化分析报告
```

---

## 快速开始

环境要求：**Python 3.10+**（零第三方运行时依赖）。

### 方式一：作为 Agent 插件使用（推荐）

1. 本地安装 CLI（或直接在仓库内使用 `PYTHONPATH=src python3 -m typeless_distill`）：
   ```bash
   pip install -e .
   ```
2. 将 `skills/typeless-distill` 复制或软链接到你的 Agent Skills 目录（如 `~/.agents/skills/typeless-distill` 或 `.claude/skills/typeless-distill`）。
3. 直接对你的 AI Agent 说：
   > “用 `typeless-distill` 帮我找一下本机的 Typeless 历史数据库，蒸馏出我的表达习惯，导出可导入第三方的 `.zip` 风格包、给 Agent 用的提示词和可视化分析报告。”

### 方式二：直接运行 CLI（一键产出统计基线与可视化报告）

```bash
# 1. 自动寻找本机 Typeless 数据库（若不在默认目录，加 --scan 自动扫描）
typeless-distill locate --scan

# 2. 终端快速查看统计指纹（不写文件）
typeless-distill inspect

# 3. 导出脱敏统计与抽样包（供 Agent 深度蒸馏使用）
typeless-distill extract -o local_output/distill_bundle.json

# 4. 打包全部产物（不传 --distilled 时也可直接生成本地统计基线版 + 可视化报告）
typeless-distill build \
  --bundle local_output/distill_bundle.json \
  --distilled local_output/distilled_result.json \
  -o local_output

# 5. 校验导出的第三方 .zip 风格包
typeless-distill verify-zip local_output/style-pack.zip
```

如果你的 Typeless 数据库在自定义路径或移动硬盘/备份目录中：

```bash
# 直接传文件或目录
typeless-distill extract --db "/你的路径/Typeless" -o local_output/distill_bundle.json

# 或指定根目录搜索
typeless-distill locate --search-root "/Volumes/Backup" --scan
```

---

## 演进路线（Roadmap）

- [x] **一期（MVP）**：跨平台数据库自动发现与有界扫描、`history_v2` + `history` 只读提取、本地 PII 脱敏、纯本地量化风格指纹引擎、标准 Agent Skill、OpenLess v1 `.zip` 打包与校验、离线单文件交互式 HTML 可视化报告。
- [ ] **二期（音频回放对照蒸馏）**：利用本地 `Recordings/*.ogg` 录音，按需调用目标 ASR（SenseVoice / Whisper / 豆包 ASR）构造真实 `(raw_asr, refined_text)` 平行语料对，自动挖掘个人专属谐音纠错规则、真实对照 Few-Shot 示例与对齐评测评分。

---

## 运行测试

```bash
python3 -m unittest discover -s tests -v
```

> **隐私安全提示**：请勿将 `*.db`、`*.ogg`、`distill_bundle.json`、`distilled_result.json` 或 `local_output/` 提交至 Git 仓库（`.gitignore` 已默认屏蔽）。

## 开源协议

[MIT License](LICENSE)
