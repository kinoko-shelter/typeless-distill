"""Command-line interface for typeless-distill."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .analyzer import analyze_records
from .extractor import extract_history
from .locator import discover_typeless_dbs, resolve_typeless_db
from .packager import build_all_artifacts, merge_distilled_result, validate_style_pack_zip
from .redactor import PrivacyRedactor
from .report_html import generate_html_report


def _load_json(path: str | Path) -> dict[str, Any]:
    p = Path(path).expanduser().resolve()
    return json.loads(p.read_text(encoding="utf-8"))


def _cmd_locate(args: argparse.Namespace) -> int:
    candidates = discover_typeless_dbs(
        explicit_path=args.db,
        search_roots=args.search_root,
        scan=args.scan,
        max_depth=args.max_depth,
        timeout_sec=args.timeout,
    )
    if args.json:
        print(json.dumps([c.to_dict() for c in candidates], ensure_ascii=False, indent=2))
        return 0 if candidates else 1

    if not candidates:
        print("No valid Typeless SQLite database found.")
        print("Tips:")
        print("  1. Re-run with `typeless-distill locate --scan` to search common folders.")
        print("  2. Pass `--search-root /your/folder` or `--db /path/to/typeless.db`.")
        return 1

    print(f"Found {len(candidates)} verified Typeless database(s):\n")
    for idx, c in enumerate(candidates, start=1):
        mb = c.size_bytes / (1024 * 1024)
        print(f"  [{idx}] {c.path}")
        print(
            f"      source={c.source} | tables={','.join(c.tables)} | "
            f"valid_texts={c.valid_text_rows} | size={mb:.2f} MB | "
            f"recordings={c.recordings_count}"
        )
    return 0


def _extract_bundle_from_args(args: argparse.Namespace) -> dict[str, Any]:
    cand = resolve_typeless_db(
        explicit_path=args.db,
        search_roots=getattr(args, "search_root", None),
        scan=getattr(args, "scan", False),
    )
    records, meta = extract_history(
        cand.path,
        include_non_completed=getattr(args, "include_non_completed", False),
        min_chars=getattr(args, "min_chars", 1),
    )
    redactor = PrivacyRedactor(
        enabled=not getattr(args, "no_redact", False),
        extra_words=getattr(args, "redact_word", None),
    )
    for rec in records:
        rec.refined_text = redactor.redact(rec.refined_text)
        if rec.edited_text:
            rec.edited_text = redactor.redact(rec.edited_text)

    return analyze_records(
        records,
        extract_meta=meta,
        redaction_summary=redactor.summary(),
        max_samples=getattr(args, "max_samples", 50),
        max_chars_per_sample=getattr(args, "max_chars_per_sample", 600),
    )


def _cmd_inspect(args: argparse.Namespace) -> int:
    bundle = _extract_bundle_from_args(args)
    if args.json:
        summary_view = {k: v for k, v in bundle.items() if k != "samples"}
        print(json.dumps(summary_view, ensure_ascii=False, indent=2))
        return 0

    ov = bundle["overview"]
    src = bundle["source"]
    punct = bundle["stats"].get("punctuation", {})
    struct = bundle["stats"].get("structure", {})
    hotwords = [h["term"] for h in bundle.get("hotword_candidates", [])[:15]]

    print("Typeless Local Database Summary")
    print("=" * 48)
    print(f"Database       : {src.get('db_path')}")
    print(f"Tables         : {', '.join(src.get('tables_present', []))}")
    print(f"Valid Records  : {ov.get('valid_records')} ({ov.get('date_start')} -> {ov.get('date_end')})")
    print(f"Total Chars    : {ov.get('total_chars'):,} (avg {ov.get('avg_chars')})")
    print(f"Recordings     : {ov.get('audio_files_available')} local audio files")
    print(f"Redactions     : {sum(src.get('redaction_summary', {}).values())} sensitive matches scrubbed")
    print("-" * 48)
    print(
        f"No trailing '。' : {punct.get('statement_no_trailing_period_ratio', 0)*100:.1f}%"
    )
    print(
        f"Pangu spacing    : {punct.get('pangu_spacing_ratio', 0)*100:.1f}%"
    )
    print(
        f"Long-text para   : {struct.get('long_text_paragraphing_ratio', 0)*100:.1f}%"
    )
    print(
        f"List trigger     : {struct.get('any_list_ratio', 0)*100:.1f}%"
    )
    if hotwords:
        print(f"Top terms        : {', '.join(hotwords)}")
    if bundle.get("auto_insights"):
        print("\nAuto Insights:")
        for line in bundle["auto_insights"]:
            print(f"  - {line}")
    return 0


def _cmd_extract(args: argparse.Namespace) -> int:
    bundle = _extract_bundle_from_args(args)
    out = Path(args.output).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = {
        "bundle_path": str(out),
        "db_path": bundle["source"]["db_path"],
        "valid_records": bundle["overview"]["valid_records"],
        "samples_selected": len(bundle["samples"]),
        "hotword_candidates": len(bundle["hotword_candidates"]),
        "redacted_matches": sum(bundle["source"]["redaction_summary"].values()),
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Extracted bundle saved to: {out}")
        print(
            f"Records: {result['valid_records']} | Samples: {result['samples_selected']} | "
            f"Hotword candidates: {result['hotword_candidates']} | "
            f"Redacted: {result['redacted_matches']}"
        )
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    if args.bundle:
        bundle = _load_json(args.bundle)
    else:
        bundle = _extract_bundle_from_args(args)

    agent_distilled = _load_json(args.distilled) if args.distilled else None
    artifacts = build_all_artifacts(
        bundle=bundle,
        output_dir=args.output_dir,
        agent_distilled=agent_distilled,
        pack_name=args.name,
        author=args.author,
    )
    if args.json:
        print(json.dumps(artifacts, ensure_ascii=False, indent=2))
    else:
        print(f"Built all artifacts in: {artifacts['output_dir']}")
        for key, path in artifacts.items():
            if key == "output_dir":
                continue
            print(f"  - {key:22s}: {path}")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    if args.bundle:
        bundle = _load_json(args.bundle)
    else:
        bundle = _extract_bundle_from_args(args)

    agent_distilled = _load_json(args.distilled) if args.distilled else None
    distilled = merge_distilled_result(
        bundle,
        agent_distilled=agent_distilled,
        pack_name=args.name,
    )
    html_text = generate_html_report(bundle, distilled=distilled)
    out = Path(args.output).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_text, encoding="utf-8")
    if args.json:
        print(json.dumps({"report_html": str(out)}, ensure_ascii=False, indent=2))
    else:
        print(f"Visual HTML report saved to: {out}")
    return 0


def _cmd_verify_zip(args: argparse.Namespace) -> int:
    info = validate_style_pack_zip(args.zip_path)
    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
    else:
        print(f"Valid style-pack ZIP: {info['path']}")
        print(
            f"  name={info['manifest']['name']} | baseMode={info['manifest']['baseMode']} | "
            f"compressed={info['compressed_bytes']}B | prompt={info['prompt_chars']} chars | "
            f"examples={info['examples_count']}"
        )
    return 0


def _add_db_discovery_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--db",
        default=None,
        help="Explicit path to typeless.db or its containing folder (overrides auto-discovery).",
    )
    parser.add_argument(
        "--scan",
        action="store_true",
        help="Scan common user directories if the database is not in the default OS path.",
    )
    parser.add_argument(
        "--search-root",
        action="append",
        default=None,
        help="Additional root directory to scan for typeless.db (repeatable).",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="typeless-distill",
        description=(
            "Distill personal speaking & writing habits from local Typeless history into "
            "reusable prompts, third-party style-pack .zip archives, and visual HTML reports."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # locate
    p_loc = sub.add_parser("locate", help="Discover and verify local Typeless SQLite databases.")
    _add_db_discovery_args(p_loc)
    p_loc.add_argument("--max-depth", type=int, default=4, help="Max directory depth when scanning.")
    p_loc.add_argument("--timeout", type=float, default=6.0, help="Max scan duration in seconds.")
    p_loc.add_argument("--json", action="store_true", help="Output JSON.")
    p_loc.set_defaults(func=_cmd_locate)

    # inspect
    p_ins = sub.add_parser("inspect", help="Quickly inspect local Typeless stats without writing files.")
    _add_db_discovery_args(p_ins)
    p_ins.add_argument("--no-redact", action="store_true", help="Disable local PII redaction.")
    p_ins.add_argument("--redact-word", action="append", default=None, help="Extra sensitive term to redact.")
    p_ins.add_argument("--json", action="store_true", help="Output JSON.")
    p_ins.set_defaults(func=_cmd_inspect)

    # extract
    p_ext = sub.add_parser("extract", help="Extract, scrub, analyze, and sample into distill_bundle.json.")
    _add_db_discovery_args(p_ext)
    p_ext.add_argument("-o", "--output", default="distill_bundle.json", help="Output bundle JSON path.")
    p_ext.add_argument("--max-samples", type=int, default=50, help="Number of stratified samples to keep.")
    p_ext.add_argument("--max-chars-per-sample", type=int, default=600, help="Max chars per sample entry.")
    p_ext.add_argument("--min-chars", type=int, default=1, help="Filter out records shorter than this.")
    p_ext.add_argument("--include-non-completed", action="store_true", help="Include dismissed/error rows if text exists.")
    p_ext.add_argument("--no-redact", action="store_true", help="Disable local PII redaction.")
    p_ext.add_argument("--redact-word", action="append", default=None, help="Extra sensitive term to redact.")
    p_ext.add_argument("--json", action="store_true", help="Output JSON summary.")
    p_ext.set_defaults(func=_cmd_extract)

    # build
    p_bld = sub.add_parser("build", help="Pack style-pack.zip, prompts, dictionary, and report.html.")
    _add_db_discovery_args(p_bld)
    p_bld.add_argument("--bundle", default=None, help="Path to distill_bundle.json (auto-extracts if omitted).")
    p_bld.add_argument("--distilled", default=None, help="Path to Agent-authored distilled_result.json.")
    p_bld.add_argument("-o", "--output-dir", default="./output", help="Directory for built artifacts.")
    p_bld.add_argument("--name", default=None, help="Override style pack display name.")
    p_bld.add_argument("--author", default=None, help="Override style pack author.")
    p_bld.add_argument("--no-redact", action="store_true", help="Disable local PII redaction (when auto-extracting).")
    p_bld.add_argument("--redact-word", action="append", default=None, help="Extra sensitive term to redact.")
    p_bld.add_argument("--json", action="store_true", help="Output JSON artifact map.")
    p_bld.set_defaults(func=_cmd_build)

    # report
    p_rep = sub.add_parser("report", help="Generate a standalone visual HTML analytics report.")
    _add_db_discovery_args(p_rep)
    p_rep.add_argument("--bundle", default=None, help="Path to distill_bundle.json.")
    p_rep.add_argument("--distilled", default=None, help="Optional distilled_result.json.")
    p_rep.add_argument("-o", "--output", default="report.html", help="Output HTML report path.")
    p_rep.add_argument("--name", default=None, help="Report / pack title.")
    p_rep.add_argument("--no-redact", action="store_true", help="Disable local PII redaction.")
    p_rep.add_argument("--redact-word", action="append", default=None, help="Extra sensitive term to redact.")
    p_rep.add_argument("--json", action="store_true", help="Output JSON.")
    p_rep.set_defaults(func=_cmd_report)

    # verify-zip
    p_ver = sub.add_parser("verify-zip", help="Validate a third-party style-pack .zip archive.")
    p_ver.add_argument("zip_path", help="Path to style-pack .zip file.")
    p_ver.add_argument("--json", action="store_true", help="Output JSON.")
    p_ver.set_defaults(func=_cmd_verify_zip)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
