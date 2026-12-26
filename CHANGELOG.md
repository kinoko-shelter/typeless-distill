# Changelog

All notable changes to `typeless-distill` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-26

### Added
- **Cross-Platform Database Discovery (`locator.py`)**: Automatic OS default path probing (macOS, Windows, Linux, WSL), bounded directory scanning (`--scan`, `--search-root`), directory/file `--db` support, physical inode deduplication, and read-only SQLite schema verification.
- **Read-Only History Extractor (`extractor.py`)**: Isolated temporary copy extraction supporting both `history_v2` and legacy `history` tables, preserving `audio_local_path` metadata for Phase 2 audio replay distillation.
- **Local PII Redactor (`redactor.py`)**: Deterministic scrubbing for API keys, Bearer tokens, secret URL query parameters, emails, phone numbers, ID cards, IPv4 addresses, and custom `--redact-word` terms.
- **Quantitative Style Analyzer & Stratified Sampler (`analyzer.py`)**: Zero-token measurement of trailing-period preference, Pangu spacing ratio, paragraphing rate, numbered/bullet list triggers, temporal cadence, English domain vocabulary extraction, and 6-bucket stratified sampling.
- **Third-Party Packager & Validator (`packager.py`)**: Export and validate OpenLess `StylePackArchiveManifest` v1 `.zip` style packs alongside `agent-prompt.md`, `voice-polish-prompt.md`, `dictionary.json`, and `correction-rules.json`.
- **Executive Visual HTML Report (`report_html.py`)**: Offline, zero-CDN interactive report featuring a 6-axis SVG style radar chart, 24-hour & daily trend SVG charts, light/dark theme toggle, PDF print styling, and one-click copy/download prompt workbench.
- **Agent Skill (`skills/typeless-distill/SKILL.md`)**: Ready-to-use skill workflow compatible with Antigravity, Claude Code, Cursor, Codex, and OpenCode.
- **Cross-Platform CI**: Automated test matrix on Ubuntu, macOS, and Windows (Python 3.10 & 3.12).
