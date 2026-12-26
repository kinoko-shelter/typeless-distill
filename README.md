# typeless-distill

> Distill your personal speaking & writing habits from local **Typeless** history into reusable prompts for third-party AI Agents, importable `.zip` style packs (OpenLess v1 compatible), personal hotword dictionaries, and a standalone interactive visual HTML report — **100% local, zero external API keys, pure Python standard library**.

[中文文档 (README.zh.md)](README.zh.md) · [中文详细指南 (USAGE.zh.md)](USAGE.zh.md)

---

## Why `typeless-distill`?

Many people loved Typeless during its free tier because it gradually felt like it "understood how you talk", but moved on to open-source or third-party tools (such as **OpenLess**, **Claude Code**, **Cursor**, **Antigravity**, etc.) due to subscription costs.

Your historical transcripts are still sitting quietly inside your local `typeless.db`. **`typeless-distill`** turns that stranded history into portable, structured personal intelligence:

- **Agent-Native (Zero API Key Setup)**: Ships as a standard **Agent Skill** (`skills/typeless-distill/SKILL.md`) paired with a zero-dependency local Python engine. Your existing AI Agent does the deep semantic distillation directly — no extra LLM keys or proxy server needed.
- **Smart Cross-Platform DB Discovery**: Because everyone's Typeless folder may live in different paths or backups, `locate` automatically checks OS default paths (macOS / Windows / Linux / WSL), supports bounded directory scanning (`--scan`), custom `--search-root`, or direct `--db` file/folder paths, and verifies SQLite schemas read-only (supporting both `history_v2` and legacy `history`).
- **Privacy First**: Opens an isolated temporary snapshot in SQLite `mode=ro` (never locks or touches Typeless) and automatically scrubs emails, phone numbers, API keys, Bearer tokens, IPs, ID numbers, and optional custom sensitive terms locally.
- **Rich Visual Analytics Report (`report.html`)**: Single-file, offline-ready HTML report with embedded SVG charts (24h rhythm, daily trend, weekday activity, length distribution), typography & punctuation fingerprint meters, hotword tag cloud, and one-click copy tabs for all distilled prompts.
- **Third-Party Ready Exports**:
  - `style-pack.zip` — Strictly validated against the OpenLess `StylePackArchiveManifest` v1 spec (`manifest.json` + `prompt.md` + `examples.json`) for one-click import.
  - `agent-prompt.md` — Personal communication preferences & terminology context for `CLAUDE.md`, `AGENTS.md`, Cursor Rules, or Custom Instructions.
  - `voice-polish-prompt.md` — Standalone voice post-processing system prompt (with `{{HOTWORDS}}` slot).
  - `dictionary.json` & `correction-rules.json` — Curated personal hotword dictionary & correction rules.

---

## Architecture (3-Step Pipeline)

```text
Local Typeless DB (typeless.db, read-only copy, history_v2 + history)
   │
   ▼  1. typeless-distill extract (Pure local Python · 0 tokens)
   │     • Auto-locate / scan DB across custom folders
   │     • Local PII redaction
   │     • Quantitative fingerprint (punctuation, Pangu spacing, paragraphing, lists, hotwords)
   │     • 6-bucket stratified sampling → distill_bundle.json
   │
   ▼  2. Your AI Agent reads SKILL.md + distill_bundle.json
   │     • Deeply distills personal style rules, domain terminology, and dual prompts
   │     • Outputs distilled_result.json
   │
   ▼  3. typeless-distill build
         ├── style-pack.zip           (Import directly into OpenLess / compatible tools)
         ├── agent-prompt.md          (Paste into any third-party AI Agent)
         ├── voice-polish-prompt.md   (Universal voice post-processing prompt)
         ├── dictionary.json          (Curated personal hotword dictionary)
         ├── correction-rules.json    (Homophone / ASR correction rules)
         └── report.html              (Interactive visual analytics report)
```

---

## Quick Start

Requires **Python 3.10+** (zero third-party runtime dependencies).

### Option A: Use with Your AI Agent (Recommended)

1. Install the package locally (or run directly with `PYTHONPATH=src python3 -m typeless_distill`):
   ```bash
   pip install -e .
   ```
2. Copy or symlink `skills/typeless-distill` into your Agent's skills directory (e.g. `~/.agents/skills/typeless-distill` or `.claude/skills/typeless-distill`).
3. Ask your Agent:
   > "Use `typeless-distill` to locate my local Typeless database, analyze my expression habits, build an importable style-pack `.zip`, an Agent prompt, and open the visual report."

### Option B: Run Standalone CLI (Instant Baseline + Visual Report)

```bash
# 1. Locate Typeless database(s) on your machine (add --scan if moved to a non-default folder)
typeless-distill locate --scan

# 2. Quick terminal overview without writing files
typeless-distill inspect

# 3. Extract scrubbed bundle for Agent distillation
typeless-distill extract -o local_output/distill_bundle.json

# 4. Build all deliverables (works with or without --distilled)
typeless-distill build \
  --bundle local_output/distill_bundle.json \
  --distilled local_output/distilled_result.json \
  -o local_output

# 5. Validate exported third-party style-pack ZIP
typeless-distill verify-zip local_output/style-pack.zip
```

If your database is in a custom or backup directory:

```bash
typeless-distill extract --db "/path/to/your/Typeless" -o local_output/distill_bundle.json
# or search inside a specific directory tree:
typeless-distill locate --search-root "/Volumes/Backup" --scan
```

---

## Roadmap

- [x] **Phase 1 (MVP)**: Cross-platform DB locator & bounded scanner, read-only `history_v2` + `history` extraction, local PII redactor, quantitative style fingerprint analyzer, Agent Skill (`SKILL.md`), OpenLess v1 `.zip` exporter + validator, standalone visual HTML report.
- [ ] **Phase 2 (Audio Replay Distillation)**: Optional replay of local `Recordings/*.ogg` through your target ASR engine (SenseVoice / Whisper / Doubao ASR) to construct true `(raw_asr, refined_text)` pairs — automatically mining personalized homophone correction rules, real few-shot examples, and alignment eval scores.

---

## Development & Tests

```bash
python3 -m unittest discover -s tests -v
```

> **Privacy Reminder**: Never commit `*.db`, `*.ogg`, `distill_bundle.json`, `distilled_result.json`, or `local_output/`. All of these are blocked by `.gitignore`.

## License

[MIT](LICENSE)
