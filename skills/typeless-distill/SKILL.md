---
name: typeless-distill
description: Distill personal speaking, writing, and formatting habits from a user's local Typeless SQLite history into reusable prompts for third-party AI Agents, importable third-party style-pack .zip archives (OpenLess v1 compatible), personal dictionaries, and a standalone interactive visual HTML analytics report — zero external API key required.
---

# Typeless Personal Habit Distiller (`typeless-distill`)

Use this skill when the user wants to:
- Extract and analyze their historical dictation records from local **Typeless** (`typeless.db`).
- Distill their personal communication style, formatting rules, and terminology into a **prompt for third-party AI Agents** (`CLAUDE.md` / `AGENTS.md` / Cursor Rules / Custom Instructions).
- Export an importable **third-party voice-input style pack (`.zip`)** (compatible with OpenLess `StylePackArchiveManifest` v1) + `dictionary.json` + `correction-rules.json`.
- Generate a **standalone visual HTML analytics report** (`report.html`) of their speaking & expression habits.

## Privacy & Safety Rules
1. **Read-only access only**: Never modify, lock, or decrypt Typeless files (`audio_context` / `debug_info` are ignored by design).
2. **Local PII scrubbing stays ON by default**: Do not pass `--no-redact` unless the user explicitly asks to keep raw identifiers. Ask if the user wants extra custom words redacted (`--redact-word`).
3. **Never commit personal outputs**: Keep extracted bundles, distilled JSON, and reports inside an ignored directory such as `./local_output/`.

## Execution Workflow (3 Steps)

> Invoke the CLI via `typeless-distill ...` if installed, or `PYTHONPATH=src python3 -m typeless_distill ...` inside the repository.

### Step 1: Locate & Extract Local Typeless History
Every user's Typeless folder may live in a non-standard path (custom install, backup folder, moved profile, WSL, etc.). Always locate first:

```bash
typeless-distill locate --json
```

- If no database is returned in default OS locations, run a bounded directory scan:
  ```bash
  typeless-distill locate --scan --json
  ```
- If still not found (or if the user has a backup directory), ask the user for the folder or file path and pass `--db <path>` or `--search-root <dir>`.
- If multiple verified databases are found, present their paths, `valid_text_rows`, and `modified_at` so the user can confirm which one to use (or pick the highest `valid_text_rows` when clearly the active one).

Then extract, scrub PII, compute quantitative style fingerprints, and take a stratified sample:

```bash
typeless-distill extract --db "<DB_PATH>" -o local_output/distill_bundle.json --max-samples 50 --json
```

### Step 2: Analyze & Author `local_output/distilled_result.json`
Read `local_output/distill_bundle.json`. Combine the **quantitative metrics** (`overview`, `stats`, `auto_insights`, `hotword_candidates`) with the **stratified samples** (`samples`) to deeply distill the user's authentic habits.

Write `local_output/distilled_result.json` with the following schema:

```json
{
  "schema_version": 1,
  "distilled_by": "agent",
  "pack_id": "custom.typeless-distilled",
  "pack_name": "My Typeless Style",
  "description": "Concise 1-sentence summary referencing record count and standout habits.",
  "author": "Custom",
  "version": "1.0.0",
  "base_mode": "light",
  "tags": ["Typeless", "Personal", "Distilled"],
  "persona_summary": "2-3 sentence portrait of how the user thinks, speaks, and structures instructions.",
  "style_rules": [
    "Concrete, evidence-backed habit rule #1 (citing measured ratios where helpful)",
    "Concrete habit rule #2..."
  ],
  "voice_polish_prompt": "Full system prompt for voice-input post-processing. Include {{HOTWORDS}} placeholder. Align strictly with measured punctuation (e.g., trailing period vs no trailing period), Pangu spacing, paragraphing, list triggers, and authentic tone (never stiff corporate prose).",
  "agent_context_prompt": "Full standalone personal context & communication-preference prompt ready to paste into CLAUDE.md / AGENTS.md / Cursor Rules / Custom Instructions. Cover: (1) communication & tone preferences, (2) formatting & structure expectations, (3) recurring domains/tech stack/terminology, (4) how to interpret spoken/informal instructions.",
  "hotwords": [
    {"phrase": "Kubernetes", "category": "infra", "note": "High-frequency domain term"}
  ],
  "correction_rules": [],
  "examples": [
    {
      "title": "Scenario label",
      "input": "Representative raw/colloquial phrasing matching the user's real speaking patterns (clearly illustrative unless sourced from audio replay)",
      "output": "Target formatted text matching the user's real Typeless output style"
    }
  ]
}
```

#### Distillation Quality Bar
- **Evidence-driven**: Every rule must match `stats` and `samples` (never invent habits not observed in the data).
- **Preserve authentic voice**: Explicitly forbid turning colloquial/direct users into bureaucratic AI prose.
- **Respect measured formatting**: Match the actual `statement_no_trailing_period_ratio`, `pangu_spacing_ratio`, `long_text_paragraphing_ratio`, and numbered vs bullet list preference.
- **Curate hotwords**: Filter out noise from `hotword_candidates` and keep 20–70 genuinely useful domain terms, acronyms, product names, and proper nouns with exact capitalization.
- **Keep both prompts distinct**:
  - `voice_polish_prompt` is a **text cleaner/formatter** (never answer questions or execute requests inside `<speech>`).
  - `agent_context_prompt` is a **personal collaboration guide** for third-party AI Agents.

### Step 3: Build & Verify Deliverables
Run the packager to generate the importable `.zip`, prompts, dictionary, and interactive visual HTML report:

```bash
typeless-distill build \
  --bundle local_output/distill_bundle.json \
  --distilled local_output/distilled_result.json \
  -o local_output \
  --json
```

Verify the exported third-party `.zip` archive:

```bash
typeless-distill verify-zip local_output/style-pack.zip --json
```

### Final Delivery to User
Report the paths to all generated artifacts cleanly:
- `local_output/report.html` — Double-click to open the interactive visual analytics report in any browser.
- `local_output/style-pack.zip` — Import directly into OpenLess (or compatible third-party voice tools).
- `local_output/agent-prompt.md` — Copy into any third-party AI Agent (`CLAUDE.md`, `AGENTS.md`, Cursor Rules, Custom Instructions).
- `local_output/voice-polish-prompt.md` — Standalone voice post-processing system prompt.
- `local_output/dictionary.json` & `local_output/correction-rules.json` — Curated personal hotwords & correction rules.
