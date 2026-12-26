<p align="center">
  <img src="docs/assets/logo.svg" alt="typeless-distill logo" width="88" height="88" />
</p>

<h1 align="center">typeless-distill</h1>

<p align="center">
  <strong>把本机 Typeless 历史语音资产，一键蒸馏为第三方 AI Agent 个人习惯提示词、可导入风格包（.zip）、个人热词词典与专业级可视化诊断报告。</strong>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-2ea44f?style=flat-square" /></a>
  <a href="https://github.com/kinoko-shelter/typeless-distill/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/kinoko-shelter/typeless-distill/ci.yml?style=flat-square&label=CI" /></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white" />
  <img alt="Zero Dependencies" src="https://img.shields.io/badge/依赖-零第三方包%20(纯标准库)-0891b2?style=flat-square" />
  <img alt="Agent Native" src="https://img.shields.io/badge/Agent%20原生-免配%20API%20Key-4f46e5?style=flat-square" />
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong> · <a href="examples/README.md">实际案例 (Cases)</a> · <a href="USAGE.zh.md">详细使用指南</a> · <a href="CHANGELOG.md">更新日志</a> · <a href="CONTRIBUTING.md">参与贡献</a>
</p>

---

## 最简单用法：直接把仓库丢给你的 AI（30 秒搞定）

**不用配 API Key · 不用装一堆依赖 · 不用折腾命令行。**  
只要你正在使用 **Claude Code、Antigravity、Cursor、Codex 或 OpenCode**，直接把下面这句话发给你的 AI 即可：

> 请先阅读 `https://github.com/kinoko-shelter/typeless-distill`（重点看 `skills/typeless-distill/SKILL.md`），帮我把项目拉到本地，自动查找我电脑上的 Typeless 数据库，在本地脱敏分析我的表达与排版习惯，然后帮我生成可直接导入 OpenLess 的 `style-pack.zip`、给第三方 AI Agent 用的 `agent-prompt.md`、`dictionary.json` 和可视化报告 `report.html`。

你的 AI 会自动完成全部闭环：
1. 自动扫描并定位你电脑里的 `typeless.db`（即使不在默认目录或放在备份文件夹也能找到）。
2. 以只读副本提取数据、本地脱敏敏感信息，并计算全量量化风格指纹。
3. 直接调用你当前 AI 的大脑完成个人习惯蒸馏，并把所有成品打包输出到 `local_output/`。

---

## 实际使用案例（Before vs After）

下面看一段 35 秒的随口语音转写，用**通用默认润色** vs 导入 **`typeless-distill` 蒸馏后的风格包** 的真实对比（合成示例）：

> **原始语音转写**：  
> 呃这次重构主要有三个目标啊，第一是把那个 API 的 P99 延迟压到150毫秒以内，然后第二给 SQLite 查询加上只读快照防止锁表，呃不对，应该是先拷贝临时副本再只读打开，然后第三清理掉旧版的 Redis 缓存键。跑完之后别忘了把压测对比数据发我一下。

| ❌ 通用默认润色（AI 公文腔 + 糊成一坨） | ✅ `typeless-distill` 蒸馏风格包（贴合本人口吻） |
| --- | --- |
| 本次重构主要包括以下三个核心目标：首先，将接口的P99延迟优化至150毫秒以内；其次，为SQLite查询增加临时副本并采用只读方式打开，以避免锁表问题；最后，清理旧版本的Redis缓存键。测试完成后，请务必将压力测试对比数据发送给我。 | 这次重构主要有三个目标：<br><br>1. 把 API 的 P99 延迟压到 150ms 以内<br>2. 给 SQLite 查询先拷贝临时副本再只读打开，防止锁表<br>3. 清理旧版 Redis 缓存键<br><br>跑完别忘了把压测对比发我 |

**更多完整场景 Case（均含完整流程与对比）**：
- **[Case 1 · 开发者迁移到 OpenLess + 编程 Agent](examples/case-1-developer-openless.md)**：从 260 条开发口述中蒸馏出直白无句号风格包与 `CLAUDE.md` 协作规则。
- **[Case 2 · 产品经理给第三方 AI Agent 注入沟通偏好](examples/case-2-pm-third-party-agent.md)**：注入 `agent-prompt.md` 后，AI 告别 600 字客套废话、自动按「结论先行 + 要点列表」回复。
- **[Case 3 · 从非默认备份盘搜库 + 自定义敏感词脱敏](examples/case-3-backup-redaction-migration.md)**：使用 `--search-root --scan` 和 `--redact-word` 安全迁移备份数据库。
- **[标准输出结构参考 (`sample-distilled-result.json`)](examples/sample-distilled-result.json)**：可直接配合 `typeless-distill build` 试跑的标准 Schema 样例。

---

## 可视化报告效果预览

项目内置零外部 CDN、单文件离线可用的专业级诊断报告 `report.html`，包含**六维风格雷达图**、**标点与排版指纹仪表盘**、**24 小时与日趋势 SVG 图表**、**高频热词墙**、**浅色/深色一键切换**、**打印导出 PDF**，以及**支持一键复制与下载的成品提示词工作台**。

> *以下预览图完全基于匿名虚构数据生成，不含任何真实用户隐私记录。*

<table>
  <tr>
    <td width="50%">
      <img src="docs/assets/report-preview-light.png" alt="可视化诊断报告浅色模式预览" />
      <p align="center"><sub>浅色报告视图 · 顶部概览与六维风格雷达图</sub></p>
    </td>
    <td width="50%">
      <img src="docs/assets/report-preview-dark.png" alt="可视化诊断报告深色模式预览" />
      <p align="center"><sub>深色报告视图 · 顶栏一键切换主题与 PDF 导出</sub></p>
    </td>
  </tr>
</table>

---

## 为什么做 `typeless-distill`？

很多人在 Typeless 免费期攒下了几百条高质量口述记录，因为订阅费用转向了 **[OpenLess](https://github.com/Open-Less/openless)**、其他开源语音工具或第三方 AI Agent，但最舍不得的是 Typeless「懂我说话习惯、排版节奏和常用术语」的默契。

其实这些历史记录依然静静保存在你本机的 `typeless.db` 里。**`typeless-distill`** 把这份个人资产安全地提炼出来，让你带去任何平台继续使用：

| 对比维度 | `typeless-distill` | 手写个人 Prompt | 传统 LLM API 代理脚本 |
| --- | --- | --- | --- |
| **额外大模型 API Key** | **不需要**（直接复用手头 AI Agent） | 不需要 | 需单独配置与计费 |
| **运行时依赖** | **零第三方包**（纯 Python 3.10+ 标准库） | 无 | 需安装较多 SDK |
| **习惯还原精准度** | 全库量化测量 + 分层抽样归纳 | 靠主观印象易遗漏 | 全量塞入易超上下文 |
| **数据库路径适配** | 跨平台默认探测 + 自动扫描 + `--db` | 手动 | 常写死单一路径 |
| **隐私安全** | 只读临时快照 + 本地正则脱敏 | 手动 | 容易把原始隐私直接外发 |
| **输出交付物** | OpenLess v1 `.zip` + Agent 提示词 + 可视化报告 | 单一文本 | 单一文本 |

---

## 工作原理

```mermaid
flowchart LR
    DB[("本机 Typeless 数据库<br/>兼容 history_v2 + history")] -->|隔离只读副本| EXT["1. 本地提取与脱敏<br/>locator · redactor · analyzer"]
    EXT -->|"distill_bundle.json<br/>(量化指纹 + 6 维分层抽样)"| AGENT["2. 你的 AI Agent<br/>按 SKILL.md 深度蒸馏<br/>(零额外 API Key)"]
    AGENT -->|distilled_result.json| BUILD["3. 一键打包与校验<br/>packager · report_html"]
    BUILD --> ZIP["style-pack.zip<br/>(OpenLess v1 直接导入)"]
    BUILD --> AP["agent-prompt.md<br/>(CLAUDE.md / Cursor)"]
    BUILD --> VP["voice-polish-prompt.md<br/>+ dictionary.json"]
    BUILD --> HTML["report.html<br/>(离线可视化诊断报告)"]
```

---

## 产出文件与使用方式

所有产出默认写入被 `.gitignore` 屏蔽的 `local_output/` 目录：

| 文件 | 用途与导入方式 |
| --- | --- |
| `report.html` | **交互式可视化诊断报告**：双击浏览器直接打开，支持浅/深主题切换、导出 PDF、一键复制或下载成品 Prompt 与词典。 |
| `style-pack.zip` | **第三方语音工具风格包**：严格遵循 OpenLess `StylePackArchiveManifest` v1 规范（`manifest.json` + `prompt.md` + `examples.json`），在 OpenLess 风格包页面选择「导入 ZIP」即可生效。 |
| `agent-prompt.md` | **第三方 AI Agent 个人习惯提示词**：直接贴入 `CLAUDE.md`、`AGENTS.md`、Cursor Rules、Antigravity Rules 或 ChatGPT Custom Instructions。 |
| `voice-polish-prompt.md` | **通用语音润色系统提示词**：适用于任意语音转写 + 大模型润色工具（内置 `{{HOTWORDS}}` 热词槽位）。 |
| `dictionary.json` | **个人高频热词词典**：精选英文缩写、产品名与技术术语，保留用户真实大小写习惯。 |
| `correction-rules.json` | **谐音纠错规则表**：支持手动补充映射，二期将结合本地 `.ogg` 音频回放自动挖掘填充。 |

---

## 手动安装与命令行参考（可选）

环境要求：**Python 3.10+**（零第三方运行时依赖）。

```bash
# 直接从 GitHub 安装
pip install git+https://github.com/kinoko-shelter/typeless-distill.git

# 或克隆到本地开发安装
git clone https://github.com/kinoko-shelter/typeless-distill.git
cd typeless-distill
pip install -e . --no-build-isolation --no-deps
```

### 安装为常驻 Agent Skill

```bash
ln -s "$(pwd)/skills/typeless-distill" ~/.agents/skills/typeless-distill
```

### 常用子命令速查

| 命令 | 说明 |
| --- | --- |
| `typeless-distill locate --scan` | 自动探测并验证本机 `typeless.db`（支持 `--search-root` 指定备份盘或自定义目录）。 |
| `typeless-distill inspect [--db PATH]` | 终端快速体检：输出有效条数、标点/盘古空格/分段/列表指纹与高频热词（不写文件）。 |
| `typeless-distill extract -o local_output/distill_bundle.json` | 提取、本地脱敏、量化分析并 6 维分层抽样，生成供 Agent 读取的精简包。 |
| `typeless-distill build --bundle ... [--distilled ...] -o local_output` | 打包 `style-pack.zip`、双提示词、词典、纠错规则与 `report.html`。 |
| `typeless-distill report -o local_output/report.html` | 快捷生成单文件离线可视化报告。 |
| `typeless-distill verify-zip local_output/style-pack.zip` | 按 OpenLess v1 协议校验 `.zip` 风格包结构与体积限制。 |

> **数据库不在默认路径？** 直接传 `--db "/你的路径/Typeless"`（文件或文件夹均可）、`--search-root "/备份目录" --scan`，或设置环境变量 `TYPELESS_DB_PATH`。更多细节见 [USAGE.zh.md](USAGE.zh.md)。

---

## 隐私与安全承诺

1. **只读临时快照**：每次提取前先将 `typeless.db`（含 WAL/SHM）复制到隔离临时目录并以 SQLite `mode=ro` 打开，绝不锁表、绝不修改 Typeless 原库。
2. **跳过加密字段**：默认完全忽略 `audio_context` 与 `debug_info` 等内部加密载荷。
3. **默认开启本地脱敏**：自动替换 API Key、Bearer Token、URL 密钥参数、邮箱、手机号、身份证号、IPv4 地址，并支持 `--redact-word` 追加自定义敏感词。
4. **零联网、零埋点**：CLI 与 `report.html` 均不发出任何网络请求，无任何外部 CDN 依赖。

---

## 演进路线（Roadmap）

- [x] **v0.1.0（MVP）**：跨平台搜库与校验、`history_v2` + `history` 只读提取、本地隐私脱敏、全量量化风格指纹分析、标准 Agent Skill、OpenLess v1 `.zip` 打包与校验、专业级离线可视化 HTML 报告。
- [ ] **v0.2.0（音频回放对照蒸馏）**：按需利用本地 `Recordings/*.ogg` 录音对接目标 ASR（SenseVoice / Whisper / 豆包 ASR），构造真实 `(raw_asr, refined_text)` 平行语料对，自动挖掘个人专属谐音纠错规则、真实 Few-Shot 对照示例与对齐评测评分。

---

## 参与贡献、致谢与开源协议

欢迎提交 Issue 和 Pull Request！贡献前请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)（请特别注意切勿提交任何个人数据或真实数据库）。

感谢 **[LINUX DO](https://linux.do)** 社区与每一位开源贡献者的交流与支持。

本项目基于 **[MIT License](LICENSE)** 开源，可自由使用、修改与分发。
