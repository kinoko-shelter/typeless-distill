# Contributing to `typeless-distill`

Thank you for your interest in contributing to **typeless-distill**!

## Guiding Principles

1. **Zero runtime dependencies**: Keep `src/typeless_distill/` strictly Python 3.10+ standard library only so users can run it anywhere without dependency friction.
2. **Read-only & local-first privacy**: Never modify, lock, or attempt to decrypt Typeless internal encrypted fields (`audio_context`, `debug_info`). Always extract from an isolated temporary snapshot in SQLite `mode=ro`.
3. **Agent-native separation of concerns**: Deterministic extraction, scrubbing, quantitative analysis, packaging, and visualization stay in Python; semantic style synthesis stays cleanly driven by `skills/typeless-distill/SKILL.md`.
4. **Never commit personal data**: Do **not** include any real `typeless.db`, `.ogg` recordings, personal prompts, `distill_bundle.json`, `distilled_result.json`, or `local_output/` files in pull requests. Use synthetic fixtures in `tests/fixtures.py`.

## Local Development

```bash
git clone https://github.com/kinoko-shelter/typeless-distill.git
cd typeless-distill

# Run full test suite
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Editable install (no external build deps needed)
pip install -e . --no-build-isolation --no-deps
```

## Pull Request Checklist

- [ ] All unit tests pass (`python3 -m unittest discover -s tests -v`).
- [ ] New CLI flags or schema fields are documented in `README.md`, `README.zh.md`, and `skills/typeless-distill/SKILL.md`.
- [ ] Exported `.zip` archives remain strictly compliant with OpenLess `StylePackArchiveManifest` v1 (`verify-zip` passes).
- [ ] `report.html` remains 100% self-contained with zero external CDN links.
- [ ] `git status` confirms no personal data or local artifacts are staged.
