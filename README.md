<p align="center">
  <img src="docs/assets/logo.svg" alt="typeless-distill logo" width="88" height="88" />
</p>

<h1 align="center">typeless-distill</h1>

<p align="center">
  <strong>Turn your local Typeless voice history into portable AI Agent prompts, third-party style packs (.zip), personal dictionaries, and executive visual reports.</strong>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-2ea44f?style=flat-square" /></a>
  <a href="https://github.com/kinoko-shelter/typeless-distill/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/kinoko-shelter/typeless-distill/ci.yml?style=flat-square&label=CI" /></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white" />
  <img alt="Zero Dependencies" src="https://img.shields.io/badge/Dependencies-Zero%20(Stdlib%20Only)-0891b2?style=flat-square" />
  <img alt="Agent Native" src="https://img.shields.io/badge/Agent--Native-Zero%20API%20Key-4f46e5?style=flat-square" />
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh.md">简体中文</a> · <a href="examples/README.md">Real-World Cases</a> · <a href="USAGE.zh.md">中文详细指南</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="CONTRIBUTING.md">Contributing</a>
</p>

---

## Easiest Way to Use: Just Hand This Repo to Your AI

**No API key setup. No manual config. No dependency hell.**  
If you already use **Claude Code, Antigravity, Cursor, Codex, or OpenCode**, copy and paste this single message into your AI Agent:

> Please read `https://github.com/kinoko-shelter/typeless-distill` (especially `skills/typeless-distill/SKILL.md`), clone or install it locally, locate my local Typeless database, scrub sensitive info locally, distill my speaking & writing habits, and build my `style-pack.zip`, third-party `agent-prompt.md`, `dictionary.json`, and visual `report.html`.

Your AI Agent will automatically:
1. Discover your local `typeless.db` (even if it lives in a non-default folder or backup drive).
2. Read an isolated read-only snapshot, scrub PII locally, and compute your quantitative style fingerprint.
3. Distill your personal habits directly with your current Agent brain and bundle every ready-to-import artifact into `local_output/`.

---

## Real-World Cases (Before vs After)

Here is how a 35-second rambling dictation transforms with a **generic default prompt** vs a **distilled personal style pack** (synthetic developer example):

> **Raw ASR Transcript**:  
> *"uh this refactor has three main goals first bring API P99 latency under 150ms then second add a read-only snapshot for SQLite to avoid locking—wait no copy to a temp file first then open read-only and third clean up legacy Redis keys oh and send me the benchmark diff when done"*

| ❌ Generic Default Polish (Stiff & Wall-of-Text) | ✅ `typeless-distill` Personal Style Pack |
| --- | --- |
| This refactoring primarily encompasses three core objectives: first, optimizing the interface P99 latency to below 150 milliseconds; second, copying SQLite to a temporary file before opening in read-only mode to prevent table locking; finally, cleaning up legacy Redis cache keys. Upon completion, please be sure to send me the benchmark comparison report. | Three goals for this refactor:<br><br>1. Push API P99 latency under 150ms<br>2. Copy SQLite to a temp file before opening read-only to avoid locks<br>3. Clean up legacy Redis cache keys<br><br>Send me the benchmark diff once it's done |

**Explore Full End-to-End Cases in [`examples/`](examples/README.md)**:
- **[Case 1 · Developer → OpenLess + Coding Agent](examples/case-1-developer-openless.md)**: Distilling a direct, list-friendly style pack & `CLAUDE.md` rules from 260 engineering transcripts.
- **[Case 2 · PM / Ops → Third-Party AI Agents](examples/case-2-pm-third-party-agent.md)**: Before vs After AI replies once `agent-prompt.md` is added to Custom Instructions.
- **[Case 3 · Custom Backup Folder + Local PII Redaction](examples/case-3-backup-redaction-migration.md)**: Discovering `typeless.db` on an external drive (`--search-root --scan`) and scrubbing custom project names (`--redact-word`).
- **[Reference Schema (`sample-distilled-result.json`)](examples/sample-distilled-result.json)**: Ready-to-inspect JSON payload compatible with `typeless-distill build`.

---

## Visual Report Preview

`typeless-distill` generates a **single-file, zero-CDN, printable HTML diagnostic report** with a 6-axis style radar chart, punctuation & layout meters, 24-hour & daily cadence charts, hotword wall, light/dark toggle, and an interactive prompt workbench.

> *Screenshots below are generated from 100% synthetic demo data — zero personal transcripts.*

<table>
  <tr>
    <td width="50%">
      <img src="docs/assets/report-preview-light.png" alt="Executive Light Theme Report Preview" />
      <p align="center"><sub>Executive Report · Light Theme & 6-Axis Style Radar</sub></p>
    </td>
    <td width="50%">
      <img src="docs/assets/report-preview-dark.png" alt="Executive Dark Theme Report Preview" />
      <p align="center"><sub>Executive Report · One-Click Dark Theme</sub></p>
    </td>
  </tr>
</table>

---

## Why `typeless-distill`?

Many users built hundreds of voice transcripts during Typeless's free tier and grew attached to how well it matched their tone, punctuation, and terminology — before migrating to open-source tools like **[OpenLess](https://github.com/Open-Less/openless)** or everyday AI Agents due to subscription costs.

Your historical transcripts still sit locally in `typeless.db`. **`typeless-distill`** unlocks that stranded personal context cleanly and safely:

| Dimension | `typeless-distill` | Hand-writing Prompts | Traditional LLM Wrapper Scripts |
| --- | --- | --- | --- |
| **Extra LLM API Key** | **None** — reuses your existing AI Agent | None | Requires separate API key & billing |
| **Runtime Dependencies** | **Zero** (Pure Python 3.10+ stdlib) | N/A | Heavy SDK / pip stack |
| **Style Accuracy** | Quantitatively measured across full DB | Guesswork / incomplete | Context overflow on large history |
| **Database Discovery** | Auto-probing + bounded scan + custom `--db` | Manual | Hardcoded single OS path |
| **Privacy & Safety** | Isolated read-only copy + local PII scrubber | Manual | Often sends raw unredacted rows |
| **Third-Party Output** | OpenLess v1 `.zip` + Agent Prompt + HTML Report | Plain text only | Plain text only |

---

## Architecture

```mermaid
flowchart LR
    DB[("Local Typeless DB<br/>history_v2 + history")] -->|Read-only temp copy| EXT["1. Extract & Scrub<br/>locator · redactor · analyzer"]
    EXT -->|"distill_bundle.json<br/>(Stats + 6-Bucket Sample)"| AGENT["2. Your AI Agent<br/>follows SKILL.md<br/>(Zero API Key)"]
    AGENT -->|distilled_result.json| BUILD["3. Build & Verify<br/>packager · report_html"]
    BUILD --> ZIP["style-pack.zip<br/>(OpenLess v1 Ready)"]
    BUILD --> AP["agent-prompt.md<br/>(CLAUDE.md / Cursor)"]
    BUILD --> VP["voice-polish-prompt.md<br/>+ dictionary.json"]
    BUILD --> HTML["report.html<br/>(Offline Interactive UI)"]
```

---

## Deliverables & Where to Import Them

All generated files are placed in `local_output/` (ignored by `.gitignore` by default):

| Artifact | Purpose & How to Use |
| --- | --- |
| `report.html` | **Interactive Visual Analytics Report** — double-click to open offline in any browser; switch Light/Dark theme, print to PDF, or copy/download prompts. |
| `style-pack.zip` | **Third-Party Style Pack** — strictly validated against OpenLess `StylePackArchiveManifest` v1 (`manifest.json` + `prompt.md` + `examples.json`). Import directly in OpenLess → Style Packs → Import ZIP. |
| `agent-prompt.md` | **Third-Party AI Agent Prompt** — paste into `CLAUDE.md`, `AGENTS.md`, Cursor Rules, Antigravity Rules, or ChatGPT Custom Instructions. |
| `voice-polish-prompt.md` | **Universal Voice Post-Processing Prompt** — works with any ASR + LLM dictation pipeline (includes `{{HOTWORDS}}` slot). |
| `dictionary.json` | **Curated Personal Hotwords** — high-frequency domain terms, acronyms, and exact capitalization. |
| `correction-rules.json` | **Homophone / ASR Correction Rules** — ready for manual rules now and automatic audio-replay mining in Phase 2. |

---

## Manual CLI Usage (Optional)

Requires **Python 3.10+** (zero third-party packages).

```bash
# Install directly from GitHub
pip install git+https://github.com/kinoko-shelter/typeless-distill.git

# Or clone locally
git clone https://github.com/kinoko-shelter/typeless-distill.git
cd typeless-distill
pip install -e . --no-build-isolation --no-deps
```

### Install as a Reusable Agent Skill

```bash
# Universal Agent skills folder (Antigravity / Codex / Claude Code)
ln -s "$(pwd)/skills/typeless-distill" ~/.agents/skills/typeless-distill
```

### CLI Command Reference

| Command | Description |
| --- | --- |
| `typeless-distill locate --scan` | Auto-discover & schema-verify `typeless.db` across default OS paths or custom folders (`--search-root`). |
| `typeless-distill inspect [--db PATH]` | Print a zero-write terminal summary of records, punctuation/layout ratios, and top terms. |
| `typeless-distill extract -o local_output/distill_bundle.json` | Extract, scrub PII locally, compute style fingerprints, and take a 6-bucket stratified sample. |
| `typeless-distill build --bundle ... [--distilled ...] -o local_output` | Export `style-pack.zip`, prompts, `dictionary.json`, `correction-rules.json`, and `report.html`. |
| `typeless-distill report -o local_output/report.html` | Shortcut to render a standalone HTML visual report directly. |
| `typeless-distill verify-zip local_output/style-pack.zip` | Validate an exported `.zip` against OpenLess v1 archive schema & size budgets. |

> **Non-default database folder?** Pass `--db "/path/to/Typeless"` (file or directory), `--search-root "/Volumes/Backup" --scan`, or set `TYPELESS_DB_PATH`.

---

## Privacy & Security Guarantees

1. **Read-Only Isolated Snapshot**: Every run copies `typeless.db` (+ WAL/SHM) to a temporary folder and opens it with SQLite `mode=ro`. Your Typeless app is never locked or modified.
2. **Encrypted Fields Untouched**: Internal encrypted blobs (`audio_context`, `debug_info`) are skipped by design.
3. **Local PII Redaction On by Default**: Automatically scrubs API keys, Bearer tokens, secret URL parameters, emails, phone numbers, ID numbers, IPv4 addresses, plus optional `--redact-word` entries before creating any bundle.
4. **Zero Telemetry / Zero External CDN**: Neither the CLI nor `report.html` makes any network request.

---

## Roadmap

- [x] **v0.1.0 (MVP)**: Cross-platform DB locator & bounded scanner, read-only `history_v2` + `history` extraction, local PII redactor, quantitative style analyzer, Agent Skill (`SKILL.md`), OpenLess v1 `.zip` packager + validator, executive standalone HTML report.
- [ ] **v0.2.0 (Audio Replay Distillation)**: Optional replay of local `Recordings/*.ogg` against your target ASR engine (SenseVoice / Whisper / Doubao ASR) to construct real `(raw_asr, refined_text)` pairs — automatically mining homophone correction rules, authentic few-shot examples, and alignment scores.

---

## Contributing, Acknowledgements & License

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

Special thanks to the **[LINUX DO](https://linux.do)** community for inspiration, feedback, and open-source support.

This project is open-sourced under the **[MIT License](LICENSE)** — free to use, modify, and distribute.
