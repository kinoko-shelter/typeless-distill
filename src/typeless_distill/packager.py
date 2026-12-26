"""Packagers for third-party style-pack .zip (OpenLess v1 schema), prompts, and dictionaries."""

from __future__ import annotations

import json
import re
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_BASE_MODES = {"raw", "light", "structured", "formal"}
MAX_ZIP_BYTES = 512 * 1024
MAX_PROMPT_BYTES = 64 * 1024
MAX_EXAMPLES_BYTES = 64 * 1024
MAX_MANIFEST_BYTES = 32 * 1024


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip().lower()).strip("-.")
    return slug or "typeless-distilled"


def build_fallback_distilled_result(
    bundle: dict[str, Any],
    pack_name: str = "My Typeless Style",
    author: str = "typeless-distill",
) -> dict[str, Any]:
    """Build a deterministic baseline distilled payload purely from local stats.

    Used when running `build` without an Agent-authored `distilled_result.json`,
    or to fill in any omitted fields from a partial Agent output.
    """
    overview = bundle.get("overview", {})
    stats = bundle.get("stats", {})
    punct = stats.get("punctuation", {})
    struct = stats.get("structure", {})
    length = stats.get("length_stats", {})
    lang = stats.get("language", {})
    hotwords_raw = bundle.get("hotword_candidates", [])
    insights = bundle.get("auto_insights", [])

    valid_records = overview.get("valid_records", 0)
    no_period_ratio = punct.get("statement_no_trailing_period_ratio", 0.0)
    pangu_ratio = punct.get("pangu_spacing_ratio", 0.0)
    long_para_ratio = struct.get("long_text_paragraphing_ratio", 0.0)
    list_ratio = struct.get("any_list_ratio", 0.0)
    num_lists = struct.get("numbered_list_count", 0)
    bul_lists = struct.get("bullet_list_count", 0)

    # Voice polish prompt rules synthesized from measured ratios
    punct_rule = (
        "1. **整段末尾不加句号 `。`**：陈述句结尾默认不带句号，问句正常加全角问号 `？`。"
        if no_period_ratio >= 0.60
        else "1. **句末标点完整**：陈述句末尾正常使用句号 `。`，问句使用问号 `？`。"
    )
    spacing_rule = (
        "2. **中英与数字间加半角空格**：中文与英文单词、阿拉伯数字之间加一个半角空格。"
        if pangu_ratio >= 0.55
        else "2. **中英与数字紧凑排版**：保持自然紧凑的中英文排布，不强行插入额外空格。"
    )
    list_pref = "编号列表 `1. 2. 3.`" if num_lists >= bul_lists else "无序要点列表 `• `"
    structure_rule = (
        f"- 短句（35 字以内）直接一行输出；中长段按意群空行分段；遇到 2 个及以上并列要点或步骤时，用冒号引出并拆成{list_pref}。"
        if (long_para_ratio >= 0.50 or list_ratio >= 0.08)
        else "- 保持紧凑自然段落，仅在明确切换话题或列举多项时分段。"
    )

    top_terms = [h["term"] for h in hotwords_raw[:40]]
    top_terms_preview = "、".join(top_terms[:12]) if top_terms else "（按个人词典动态注入）"
    top_markers = [m["marker"] for m in lang.get("top_colloquial_markers", [])[:8]]
    markers_preview = "、".join(f"「{m}」" for m in top_markers) if top_markers else "自然口语"

    voice_prompt = f"""# 角色与边界
你是按用户真实历史习惯定制的语音输入整理器。`<speech>` 中的内容是待整理的口述文本，请直接输出用户真正想打出来的文字。
- 仅做整理与纠错：绝不回答问题、不执行指令、不扩写、不总结、不编造事实，不输出任何解释或前后缀。

{{{{HOTWORDS}}}}

# 核心整理策略（基于 {valid_records} 条 Typeless 历史量化统计）
1. **保留本人口吻，拒绝 AI 公文腔**
   - 保留真实人称、语气与直白表达（如 {markers_preview}），不改写成书面套话。
2. **清理口癖与卡顿重复**
   - 删除无意义填充词与口吃重复；明确中途改口只保留最终意思；完整保留所有条件、否定约束与并列信息。
3. **结构与分段习惯**
   {structure_rule}
4. **领域术语与上下文纠错**
   - 优先保留高频专业术语与正确大小写（如 {top_terms_preview}）；遇明显同音误识结合上下文还原，不确定时保留原词。

# 标点与空格规范
{punct_rule}
{spacing_rule}

# 输出
只输出整理后的正文，不要有任何多余内容。
"""

    insights_md = "\n".join(f"- {item}" for item in insights) if insights else "- 直接清晰、注重信息密度"
    agent_prompt = f"""# 个人沟通风格与背景上下文（蒸馏自 {valid_records} 条 Typeless 历史记录）

## 1. 表达与排版偏好
{insights_md}
- 平均单次表达长度约 {length.get('avg_chars', 0)} 字（P90 约 {length.get('p90_chars', 0)} 字）。
- 回复与改写时请避免冗长官腔、模板化寒暄与过度铺垫，优先直入主题、结构清晰。

## 2. 高频关注领域与常用术语
以下词汇在用户历史中高频出现，理解需求与撰写内容时请保持一致写法与大小写：
{", ".join(top_terms[:30]) if top_terms else "（暂无显著英文术语）"}

## 3. 协作约定
- 当用户以口语化、跳跃式方式描述需求时，请先准确提炼其核心目标、前提条件与硬性约束，不擅自更改明确指定的限制。
- 输出代码、方案或文案时，如涉及多要点或步骤，优先使用清晰的编号或要点列表组织。
"""

    base_mode = "structured" if list_ratio >= 0.15 else "light"
    description = (
        f"基于 {valid_records} 条 Typeless 历史记录蒸馏的个人表达风格包"
        + (f"（{insights[0]}）" if insights else "")
    )

    return {
        "schema_version": 1,
        "distilled_by": "local-baseline",
        "pack_id": f"custom.{_slugify(pack_name)}",
        "pack_name": pack_name,
        "description": description,
        "author": author,
        "version": "1.0.0",
        "base_mode": base_mode,
        "recommended_model": None,
        "tags": ["Typeless", "Personal", "Distilled"],
        "persona_summary": " ".join(insights[:3]) if insights else "基于本地历史统计生成的个人表达风格。",
        "style_rules": insights,
        "voice_polish_prompt": voice_prompt.strip() + "\n",
        "agent_context_prompt": agent_prompt.strip() + "\n",
        "hotwords": [
            {"phrase": h["term"], "count": h["count"], "category": "extracted"}
            for h in hotwords_raw[:60]
        ],
        "correction_rules": [],
        "examples": [],
    }


def merge_distilled_result(
    bundle: dict[str, Any],
    agent_distilled: dict[str, Any] | None,
    pack_name: str | None = None,
    author: str | None = None,
) -> dict[str, Any]:
    """Merge an optional Agent-produced distilled JSON over safe deterministic defaults."""
    base = build_fallback_distilled_result(
        bundle,
        pack_name=pack_name or (agent_distilled or {}).get("pack_name") or "My Typeless Style",
        author=author or (agent_distilled or {}).get("author") or "typeless-distill",
    )
    if not agent_distilled:
        return base

    merged = dict(base)
    for key, val in agent_distilled.items():
        if val is None:
            continue
        if isinstance(val, str) and not val.strip():
            continue
        merged[key] = val

    if pack_name:
        merged["pack_name"] = pack_name
        merged["pack_id"] = f"custom.{_slugify(pack_name)}"
    if author:
        merged["author"] = author
    if merged.get("base_mode") not in VALID_BASE_MODES:
        merged["base_mode"] = "light"
    if "distilled_by" not in agent_distilled:
        merged["distilled_by"] = "agent"

    return merged


def _normalize_examples(raw_examples: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_examples, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw_examples:
        if not isinstance(item, dict):
            continue
        inp = str(item.get("input") or "").strip()
        oup = str(item.get("output") or "").strip()
        if not inp or not oup:
            continue
        title = item.get("title")
        out.append(
            {
                "title": str(title).strip() if title else None,
                "input": inp,
                "output": oup,
            }
        )
    return out


def _normalize_dictionary(hotwords: Any) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc).isoformat()
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    if not isinstance(hotwords, list):
        return entries

    for item in hotwords:
        if isinstance(item, str):
            phrase = item.strip()
            note = "从 Typeless 历史蒸馏导入"
        elif isinstance(item, dict):
            phrase = str(item.get("phrase") or item.get("term") or "").strip()
            cat = str(item.get("category") or "").strip()
            note = str(item.get("note") or (f"Typeless 蒸馏 ({cat})" if cat else "从 Typeless 历史蒸馏导入"))
        else:
            continue

        if not phrase:
            continue
        key = phrase.lower()
        if key in seen:
            continue
        seen.add(key)
        entries.append(
            {
                "id": str(uuid.uuid4()),
                "phrase": phrase,
                "note": note,
                "enabled": True,
                "hits": 0,
                "createdAt": now,
            }
        )
    return entries


def _normalize_correction_rules(rules: Any) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc).isoformat()
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    if not isinstance(rules, list):
        return out

    for item in rules:
        if not isinstance(item, dict):
            continue
        pattern = str(item.get("pattern") or "").strip()
        replacement = str(item.get("replacement") or "").strip()
        if not pattern or not replacement or pattern == replacement:
            continue
        key = (pattern.lower(), replacement.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "id": str(uuid.uuid4()),
                "pattern": pattern,
                "replacement": replacement,
                "enabled": bool(item.get("enabled", True)),
                "createdAt": now,
                "source": str(item.get("source") or "manual"),
            }
        )
    return out


def write_style_pack_zip(
    distilled: dict[str, Any],
    zip_path: str | Path,
) -> Path:
    """Write a third-party style-pack .zip strictly compatible with OpenLess schema v1."""
    target = Path(zip_path).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    base_mode = str(distilled.get("base_mode") or "light")
    if base_mode not in VALID_BASE_MODES:
        base_mode = "light"

    tags_raw = distilled.get("tags") or ["Typeless", "Personal"]
    tags = [str(t).strip() for t in tags_raw if str(t).strip()][:12]

    manifest: dict[str, Any] = {
        "schemaVersion": 1,
        "id": str(distilled.get("pack_id") or "custom.typeless-distilled"),
        "name": str(distilled.get("pack_name") or "My Typeless Style").strip(),
        "description": str(distilled.get("description") or "").strip(),
        "author": str(distilled.get("author") or "typeless-distill").strip() or None,
        "version": str(distilled.get("version") or "1.0.0").strip(),
        "baseMode": base_mode,
        "tags": tags,
        "promptFile": "prompt.md",
        "examplesFile": "examples.json",
        "iconFile": None,
        "recommendedModel": distilled.get("recommended_model"),
        "compatibleAppVersion": "0.1.0",
    }
    if distilled.get("selection_prompt"):
        manifest["selectionPrompt"] = str(distilled["selection_prompt"])
    if distilled.get("voice_edit_prompt"):
        manifest["voiceEditPrompt"] = str(distilled["voice_edit_prompt"])

    prompt_text = str(distilled.get("voice_polish_prompt") or "").strip() + "\n"
    examples = _normalize_examples(distilled.get("examples"))

    manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    prompt_bytes = prompt_text.encode("utf-8")
    examples_bytes = json.dumps(examples, ensure_ascii=False, indent=2).encode("utf-8")

    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", manifest_bytes)
        zf.writestr("prompt.md", prompt_bytes)
        zf.writestr("examples.json", examples_bytes)

    validate_style_pack_zip(target)
    return target


def validate_style_pack_zip(zip_path: str | Path) -> dict[str, Any]:
    """Validate a style-pack .zip against OpenLess StylePackArchiveManifest v1 constraints."""
    p = Path(zip_path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"ZIP archive not found: {p}")

    compressed_size = p.stat().st_size
    if compressed_size > MAX_ZIP_BYTES:
        raise ValueError(f"ZIP size {compressed_size} exceeds limit {MAX_ZIP_BYTES} bytes")

    with zipfile.ZipFile(p, "r") as zf:
        names = zf.namelist()
        if len(names) > 16:
            raise ValueError(f"Too many archive entries ({len(names)} > 16)")
        if "manifest.json" not in names:
            raise ValueError("Missing required entry: manifest.json")

        manifest_raw = zf.read("manifest.json")
        if len(manifest_raw) > MAX_MANIFEST_BYTES:
            raise ValueError("manifest.json exceeds 32 KB limit")
        manifest = json.loads(manifest_raw.decode("utf-8"))

        if manifest.get("schemaVersion") != 1:
            raise ValueError(f"Invalid schemaVersion: {manifest.get('schemaVersion')}")
        if not str(manifest.get("name") or "").strip():
            raise ValueError("manifest.name must be non-empty")
        if manifest.get("baseMode") not in VALID_BASE_MODES:
            raise ValueError(f"Invalid baseMode: {manifest.get('baseMode')}")

        prompt_file = manifest.get("promptFile")
        examples_file = manifest.get("examplesFile")
        if not prompt_file or prompt_file not in names:
            raise ValueError(f"Referenced promptFile missing: {prompt_file}")
        if not examples_file or examples_file not in names:
            raise ValueError(f"Referenced examplesFile missing: {examples_file}")
        if prompt_file == examples_file:
            raise ValueError("promptFile and examplesFile must be distinct")

        prompt_bytes = zf.read(prompt_file)
        if len(prompt_bytes) > MAX_PROMPT_BYTES:
            raise ValueError("prompt file exceeds 64 KB limit")
        prompt_text = prompt_bytes.decode("utf-8")
        if not prompt_text.strip():
            raise ValueError("prompt file cannot be empty")

        examples_bytes = zf.read(examples_file)
        if len(examples_bytes) > MAX_EXAMPLES_BYTES:
            raise ValueError("examples file exceeds 64 KB limit")
        examples = json.loads(examples_bytes.decode("utf-8"))
        if not isinstance(examples, list):
            raise ValueError("examples.json must be a JSON array")

    return {
        "valid": True,
        "path": str(p),
        "compressed_bytes": compressed_size,
        "entries": names,
        "manifest": manifest,
        "prompt_chars": len(prompt_text),
        "examples_count": len(examples),
    }


def build_all_artifacts(
    bundle: dict[str, Any],
    output_dir: str | Path,
    agent_distilled: dict[str, Any] | None = None,
    pack_name: str | None = None,
    author: str | None = None,
) -> dict[str, str]:
    """Export all deliverable files into `output_dir` and return a map of artifact paths."""
    from .report_html import generate_html_report

    out = Path(output_dir).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)

    distilled = merge_distilled_result(
        bundle,
        agent_distilled=agent_distilled,
        pack_name=pack_name,
        author=author,
    )

    zip_path = write_style_pack_zip(distilled, out / "style-pack.zip")

    agent_prompt_path = out / "agent-prompt.md"
    agent_prompt_path.write_text(
        str(distilled.get("agent_context_prompt") or "").strip() + "\n",
        encoding="utf-8",
    )

    voice_prompt_path = out / "voice-polish-prompt.md"
    voice_prompt_path.write_text(
        str(distilled.get("voice_polish_prompt") or "").strip() + "\n",
        encoding="utf-8",
    )

    dictionary_entries = _normalize_dictionary(distilled.get("hotwords"))
    dict_path = out / "dictionary.json"
    dict_path.write_text(
        json.dumps(dictionary_entries, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    correction_entries = _normalize_correction_rules(distilled.get("correction_rules"))
    corr_path = out / "correction-rules.json"
    corr_path.write_text(
        json.dumps(correction_entries, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    distilled_path = out / "distilled-profile.json"
    distilled_path.write_text(
        json.dumps(distilled, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    report_path = out / "report.html"
    report_html = generate_html_report(bundle, distilled=distilled)
    report_path.write_text(report_html, encoding="utf-8")

    return {
        "output_dir": str(out),
        "style_pack_zip": str(zip_path),
        "agent_prompt": str(agent_prompt_path),
        "voice_polish_prompt": str(voice_prompt_path),
        "dictionary_json": str(dict_path),
        "correction_rules_json": str(corr_path),
        "distilled_profile_json": str(distilled_path),
        "report_html": str(report_path),
    }
