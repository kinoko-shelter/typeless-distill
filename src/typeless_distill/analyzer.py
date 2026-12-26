"""Pure-local quantitative style analyzer & stratified sampler (zero LLM tokens)."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from .extractor import HistoryRecord

# Common English stopwords / filler tokens that should not pollute personal hotwords.
EN_STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "have", "has", "had",
    "are", "was", "were", "will", "would", "could", "should", "can", "may",
    "not", "but", "you", "your", "our", "their", "its", "they", "them", "she",
    "him", "her", "his", "all", "any", "one", "two", "out", "use", "using",
    "used", "into", "just", "like", "more", "most", "some", "such", "than",
    "then", "when", "what", "where", "which", "who", "why", "how", "about",
    "after", "also", "back", "been", "being", "between", "both", "come",
    "does", "doing", "done", "down", "each", "even", "find", "first", "get",
    "give", "good", "here", "make", "many", "much", "need", "new", "now",
    "only", "other", "over", "same", "see", "take", "time", "very", "want",
    "way", "well", "work", "yes", "yeah", "okay", "ok", "hello", "hey",
    "email", "phone", "ip_addr", "api_key", "token", "redacted", "custom_redacted",
}

# Common Chinese spoken / colloquial markers & discourse connectors to track.
COLLOQUIAL_MARKERS = [
    "然后", "就是", "其实", "你看", "感觉", "应该", "大概", "比如", "比如说",
    "对吧", "是吧", "吧", "啊", "呢", "嘛", "哈", "一下", "这边", "那边",
    "直接", "反正", "基本", "或者", "如果", "但是", "不过", "所以", "因为",
    "不是", "不要", "不用", "不行", "没问题", "可以", "试试", "看看",
]

SENTENCE_START_CONNECTORS = [
    "然后", "但是", "不过", "所以", "因为", "另外", "还有", "而且", "其实", "就是", "如果", "那",
]

RE_CJK = re.compile(r"[\u4e00-\u9fff]")
RE_NUMBERED_LIST = re.compile(r"(?m)^\s*\d+[\.\)、]\s+\S")
RE_BULLET_LIST = re.compile(r"(?m)^\s*(?:[•·●▪◦\-*])\s+\S")
RE_PANGU_BOUNDARY_TOTAL = re.compile(
    r"(?:[\u4e00-\u9fff]\s?[A-Za-z0-9])|(?:[A-Za-z0-9]\s?[\u4e00-\u9fff])"
)
RE_PANGU_BOUNDARY_SPACED = re.compile(
    r"(?:[\u4e00-\u9fff] [A-Za-z0-9])|(?:[A-Za-z0-9] [\u4e00-\u9fff])"
)
RE_EN_TERM = re.compile(r"\b[A-Za-z][A-Za-z0-9_+.#-]{1,28}\b")
RE_FULLWIDTH_PARENS = re.compile(r"（[^）]{2,60}）")
RE_HALFWIDTH_PARENS = re.compile(r"\([^)]{2,60}\)")
RE_EMOJI = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def _parse_iso_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone()
    except ValueError:
        return None


def _safe_ratio(num: int, den: int) -> float:
    return round(num / den, 4) if den > 0 else 0.0


def _extract_english_terms(records: list[HistoryRecord], top_n: int = 80) -> list[dict[str, Any]]:
    """Extract high-signal English terms/acronyms preserving the user's dominant casing."""
    lower_counts: Counter[str] = Counter()
    casing_votes: dict[str, Counter[str]] = {}

    for rec in records:
        text = rec.refined_text
        # Ignore redaction placeholders like [API_KEY]
        cleaned = re.sub(r"\[[A-Z_]+\]", " ", text)
        for match in RE_EN_TERM.finditer(cleaned):
            raw = match.group(0).strip("._+-")
            if len(raw) < 2:
                continue
            low = raw.lower()
            if low in EN_STOPWORDS:
                continue
            # Filter pure-digit-like or trivial hex noise
            if re.fullmatch(r"[a-f0-9]{8,}", low):
                continue
            lower_counts[low] += 1
            casing_votes.setdefault(low, Counter())[raw] += 1

    results: list[dict[str, Any]] = []
    for low, count in lower_counts.most_common(top_n * 2):
        # Keep terms seen >=2 times, OR capitalized acronyms/CamelCase seen at least once if corpus is small
        dominant = casing_votes[low].most_common(1)[0][0]
        is_special_case = dominant.isupper() or any(c.isupper() for c in dominant[1:])
        if count < 2 and not (len(records) < 30 and is_special_case):
            continue
        results.append(
            {
                "term": dominant,
                "count": count,
                "variants": [v for v, _ in casing_votes[low].most_common(4)],
            }
        )
        if len(results) >= top_n:
            break
    return results


def _analyze_punctuation_and_layout(records: list[HistoryRecord]) -> dict[str, Any]:
    total = len(records)
    if total == 0:
        return {}

    end_no_period = 0
    end_period = 0
    end_question = 0
    end_exclaim = 0
    end_other = 0
    statement_total = 0
    statement_no_period = 0

    pangu_total_boundaries = 0
    pangu_spaced_boundaries = 0

    has_blank_line_para = 0
    has_single_newline = 0
    long_records = 0
    long_with_para = 0

    has_numbered_list = 0
    has_bullet_list = 0
    has_any_list = 0
    bullet_symbol_counts: Counter[str] = Counter()

    has_fullwidth_parens = 0
    has_halfwidth_parens = 0
    has_colon_intro = 0
    has_emoji = 0

    short_count = 0   # <= 35 chars
    medium_count = 0  # 36 - 120 chars
    long_count = 0    # > 120 chars

    char_lengths: list[int] = []
    paragraph_counts: list[int] = []

    for rec in records:
        text = rec.refined_text.strip()
        n = len(text)
        char_lengths.append(n)

        if n <= 35:
            short_count += 1
        elif n <= 120:
            medium_count += 1
        else:
            long_count += 1

        last_ch = text[-1] if text else ""
        if last_ch in {"？", "?"}:
            end_question += 1
        elif last_ch in {"！", "!"}:
            end_exclaim += 1
        elif last_ch in {"。", "."}:
            end_period += 1
            statement_total += 1
        elif last_ch in {"”", '"', "）", ")", "…", "~", "—"}:
            end_other += 1
        else:
            end_no_period += 1
            statement_total += 1
            statement_no_period += 1

        # Pangu spacing (CJK <-> Latin/Digit boundaries)
        b_total = len(RE_PANGU_BOUNDARY_TOTAL.findall(text))
        b_spaced = len(RE_PANGU_BOUNDARY_SPACED.findall(text))
        pangu_total_boundaries += b_total
        pangu_spaced_boundaries += b_spaced

        # Paragraphing
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        paragraph_counts.append(len(paras))
        if len(paras) >= 2:
            has_blank_line_para += 1
        elif "\n" in text:
            has_single_newline += 1

        if n >= 80:
            long_records += 1
            if len(paras) >= 2 or "\n" in text:
                long_with_para += 1

        # Lists
        is_num = bool(RE_NUMBERED_LIST.search(text))
        is_bul = bool(RE_BULLET_LIST.search(text))
        if is_num:
            has_numbered_list += 1
        if is_bul:
            has_bullet_list += 1
            for m in RE_BULLET_LIST.finditer(text):
                sym = m.group(0).strip()[0]
                bullet_symbol_counts[sym] += 1
        if is_num or is_bul:
            has_any_list += 1

        if RE_FULLWIDTH_PARENS.search(text):
            has_fullwidth_parens += 1
        if RE_HALFWIDTH_PARENS.search(text):
            has_halfwidth_parens += 1
        if "：\n" in text or ":\n" in text:
            has_colon_intro += 1
        if RE_EMOJI.search(text):
            has_emoji += 1

    sorted_lens = sorted(char_lengths)
    median_len = sorted_lens[len(sorted_lens) // 2]
    p90_len = sorted_lens[min(len(sorted_lens) - 1, int(len(sorted_lens) * 0.9))]

    return {
        "length_stats": {
            "total_chars": sum(char_lengths),
            "avg_chars": round(sum(char_lengths) / total, 1),
            "median_chars": median_len,
            "p90_chars": p90_len,
            "max_chars": max(char_lengths),
            "short_ratio": _safe_ratio(short_count, total),
            "medium_ratio": _safe_ratio(medium_count, total),
            "long_ratio": _safe_ratio(long_count, total),
            "short_count": short_count,
            "medium_count": medium_count,
            "long_count": long_count,
        },
        "punctuation": {
            "statement_no_trailing_period_ratio": _safe_ratio(
                statement_no_period, statement_total
            ),
            "end_no_period_count": end_no_period,
            "end_period_count": end_period,
            "end_question_count": end_question,
            "end_exclaim_count": end_exclaim,
            "end_other_count": end_other,
            "pangu_spacing_ratio": _safe_ratio(
                pangu_spaced_boundaries, pangu_total_boundaries
            ),
            "pangu_boundaries_sampled": pangu_total_boundaries,
            "fullwidth_parens_ratio": _safe_ratio(has_fullwidth_parens, total),
            "halfwidth_parens_ratio": _safe_ratio(has_halfwidth_parens, total),
            "emoji_ratio": _safe_ratio(has_emoji, total),
        },
        "structure": {
            "multi_paragraph_ratio": _safe_ratio(has_blank_line_para, total),
            "single_newline_ratio": _safe_ratio(has_single_newline, total),
            "long_text_paragraphing_ratio": _safe_ratio(long_with_para, long_records),
            "long_text_count": long_records,
            "avg_paragraphs": round(sum(paragraph_counts) / total, 2),
            "any_list_ratio": _safe_ratio(has_any_list, total),
            "numbered_list_count": has_numbered_list,
            "bullet_list_count": has_bullet_list,
            "dominant_bullet_symbols": dict(bullet_symbol_counts.most_common(5)),
            "colon_intro_list_count": has_colon_intro,
        },
    }


def _analyze_language_and_activity(records: list[HistoryRecord]) -> dict[str, Any]:
    total = len(records)
    cjk_records = sum(1 for r in records if RE_CJK.search(r.refined_text))
    en_mixed_records = sum(
        1
        for r in records
        if RE_CJK.search(r.refined_text) and RE_EN_TERM.search(r.refined_text)
    )
    pure_en_records = sum(
        1
        for r in records
        if not RE_CJK.search(r.refined_text) and RE_EN_TERM.search(r.refined_text)
    )

    # Colloquial & connector markers
    marker_counts: Counter[str] = Counter()
    start_connector_counts: Counter[str] = Counter()
    for rec in records:
        text = rec.refined_text
        for m in COLLOQUIAL_MARKERS:
            c = text.count(m)
            if c:
                marker_counts[m] += c
        for line in re.split(r"[\n。！？!?]+", text):
            s = line.strip()
            for conn in SENTENCE_START_CONNECTORS:
                if s.startswith(conn):
                    start_connector_counts[conn] += 1
                    break

    # Temporal activity
    dts = [dt for r in records if (dt := _parse_iso_dt(r.created_at)) is not None]
    by_hour = [0] * 24
    by_weekday = [0] * 7  # 0=Mon .. 6=Sun
    by_date: Counter[str] = Counter()
    for dt in dts:
        by_hour[dt.hour] += 1
        by_weekday[dt.weekday()] += 1
        by_date[dt.strftime("%Y-%m-%d")] += 1

    durations = [r.duration for r in records if r.duration is not None and r.duration > 0]
    total_duration_sec = round(sum(durations), 1)
    avg_duration_sec = round(sum(durations) / len(durations), 1) if durations else 0.0

    # Focused app distribution (available in legacy history or future schemas)
    app_counts: Counter[str] = Counter()
    for r in records:
        if r.focused_app_name:
            app_counts[r.focused_app_name] += 1

    mode_counts = Counter(r.mode for r in records)
    date_min = min(by_date.keys()) if by_date else None
    date_max = max(by_date.keys()) if by_date else None

    return {
        "language": {
            "cjk_ratio": _safe_ratio(cjk_records, total),
            "cjk_en_mixed_ratio": _safe_ratio(en_mixed_records, total),
            "pure_en_ratio": _safe_ratio(pure_en_records, total),
            "modes": dict(mode_counts),
            "top_colloquial_markers": [
                {"marker": k, "count": v} for k, v in marker_counts.most_common(15)
            ],
            "sentence_start_connectors": [
                {"connector": k, "count": v}
                for k, v in start_connector_counts.most_common(10)
            ],
        },
        "activity": {
            "date_start": date_min,
            "date_end": date_max,
            "active_days": len(by_date),
            "total_duration_sec": total_duration_sec,
            "avg_duration_sec": avg_duration_sec,
            "by_hour": by_hour,
            "by_weekday": by_weekday,
            "daily_series": [
                {"date": d, "count": by_date[d]} for d in sorted(by_date.keys())
            ],
            "focused_apps": [
                {"app": a, "count": c} for a, c in app_counts.most_common(15)
            ],
        },
    }


def _stratified_sample(
    records: list[HistoryRecord],
    max_samples: int = 50,
    max_chars_per_sample: int = 600,
) -> list[dict[str, Any]]:
    """Select a balanced, high-signal subset across 6 stylistic buckets."""
    if not records:
        return []

    buckets: dict[str, list[HistoryRecord]] = {
        "list_structured": [],
        "long_multi_para": [],
        "questions_and_commands": [],
        "tech_mixed_terms": [],
        "colloquial_expressive": [],
        "short_crisp": [],
    }

    for rec in records:
        t = rec.refined_text.strip()
        n = len(t)
        if RE_NUMBERED_LIST.search(t) or RE_BULLET_LIST.search(t):
            buckets["list_structured"].append(rec)
        if n >= 120 and ("\n\n" in t or "\n" in t):
            buckets["long_multi_para"].append(rec)
        if t.endswith(("？", "?")) or any(
            k in t[:24] for k in ("帮我", "你看", "你试", "请", "怎么", "为什么")
        ):
            buckets["questions_and_commands"].append(rec)
        if RE_CJK.search(t) and len(RE_EN_TERM.findall(t)) >= 2:
            buckets["tech_mixed_terms"].append(rec)
        if any(k in t for k in ("！", "!", "其实", "感觉", "反正", "对吧", "啊", "吧")):
            buckets["colloquial_expressive"].append(rec)
        if 8 <= n <= 40 and "\n" not in t:
            buckets["short_crisp"].append(rec)

    # Sort each bucket by information density (prefer slightly richer representative entries, evenly spaced)
    def _pick_evenly(items: list[HistoryRecord], quota: int, chosen_ids: set[str]) -> list[HistoryRecord]:
        pool = [r for r in items if r.id not in chosen_ids]
        if not pool or quota <= 0:
            return []
        if len(pool) <= quota:
            return pool
        # Spread across timeline to capture full habit evolution
        step = len(pool) / quota
        picked: list[HistoryRecord] = []
        for i in range(quota):
            idx = min(len(pool) - 1, int(i * step))
            picked.append(pool[idx])
        return picked

    quotas = {
        "list_structured": max(4, int(max_samples * 0.24)),
        "long_multi_para": max(4, int(max_samples * 0.22)),
        "tech_mixed_terms": max(4, int(max_samples * 0.18)),
        "questions_and_commands": max(3, int(max_samples * 0.14)),
        "colloquial_expressive": max(3, int(max_samples * 0.12)),
        "short_crisp": max(3, int(max_samples * 0.10)),
    }

    chosen: list[tuple[str, HistoryRecord]] = []
    chosen_ids: set[str] = set()

    for bname, quota in quotas.items():
        for rec in _pick_evenly(buckets[bname], quota, chosen_ids):
            chosen.append((bname, rec))
            chosen_ids.add(rec.id)
            if len(chosen) >= max_samples:
                break
        if len(chosen) >= max_samples:
            break

    # Top up from remaining records if total is still below max_samples
    if len(chosen) < max_samples:
        remaining = [r for r in records if r.id not in chosen_ids and len(r.refined_text) >= 15]
        for rec in _pick_evenly(remaining, max_samples - len(chosen), chosen_ids):
            chosen.append(("general", rec))
            chosen_ids.add(rec.id)

    samples: list[dict[str, Any]] = []
    for bucket, rec in chosen[:max_samples]:
        text = rec.refined_text
        truncated = False
        if len(text) > max_chars_per_sample:
            text = text[:max_chars_per_sample].rstrip() + "…"
            truncated = True
        samples.append(
            {
                "id": rec.id,
                "bucket": bucket,
                "created_at": rec.created_at,
                "duration": rec.duration,
                "char_count": len(rec.refined_text),
                "has_audio_file": rec.has_audio_file,
                "truncated": truncated,
                "text": text,
            }
        )
    return samples


def _derive_auto_insights(stats: dict[str, Any], hotwords: list[dict[str, Any]]) -> list[str]:
    """Generate deterministic, human-readable habit highlights from quantitative metrics."""
    insights: list[str] = []
    punct = stats.get("punctuation", {})
    struct = stats.get("structure", {})
    length = stats.get("length_stats", {})
    lang = stats.get("language", {})

    no_period = punct.get("statement_no_trailing_period_ratio", 0.0)
    if no_period >= 0.70:
        insights.append(
            f"陈述句末尾强烈倾向不加句号（无句号占比 {no_period * 100:.1f}%），更接近即时聊天/直白打字风格。"
        )
    elif no_period <= 0.25:
        insights.append(
            f"陈述句末尾习惯保留完整句号（保留占比 {(1 - no_period) * 100:.1f}%），偏向规范书面收尾。"
        )

    pangu = punct.get("pangu_spacing_ratio", 0.0)
    if punct.get("pangu_boundaries_sampled", 0) >= 20:
        if pangu >= 0.70:
            insights.append(
                f"高频遵循中英/数字盘古空格规范（空格覆盖率 {pangu * 100:.1f}%）。"
            )
        elif pangu <= 0.25:
            insights.append(
                f"中英与数字之间通常紧凑排版、不额外加空格（紧凑率 {(1 - pangu) * 100:.1f}%）。"
            )

    long_para = struct.get("long_text_paragraphing_ratio", 0.0)
    if struct.get("long_text_count", 0) >= 5 and long_para >= 0.65:
        insights.append(
            f"中长口述高度依赖分段阅读（80 字以上记录中 {long_para * 100:.1f}% 进行了换行或空行分段）。"
        )

    list_ratio = struct.get("any_list_ratio", 0.0)
    if list_ratio >= 0.08:
        num_c = struct.get("numbered_list_count", 0)
        bul_c = struct.get("bullet_list_count", 0)
        pref = "编号列表 (1. 2.)" if num_c >= bul_c else "无序要点列表 (• / -)"
        insights.append(
            f"表达多要点/多步骤时经常自动拆分为结构化列表（列表占比 {list_ratio * 100:.1f}%，偏好 {pref}）。"
        )

    mixed_ratio = lang.get("cjk_en_mixed_ratio", 0.0)
    if mixed_ratio >= 0.35:
        top_terms = "、".join(h["term"] for h in hotwords[:6])
        insights.append(
            f"高频中英混说（占比 {mixed_ratio * 100:.1f}%），常见专业词/缩写包括：{top_terms}。"
        )

    if length.get("avg_chars", 0) >= 75:
        insights.append(
            f"偏向长段落深度口述（平均 {length['avg_chars']} 字/条，P90 达 {length['p90_chars']} 字），适合长 Prompt 与复杂任务表达。"
        )
    elif length.get("short_ratio", 0) >= 0.55:
        insights.append(
            f"以高频短句交互为主（35 字以内占比 {length['short_ratio'] * 100:.1f}%），追求短平快直出。"
        )

    return insights


def analyze_records(
    records: list[HistoryRecord],
    extract_meta: dict[str, Any],
    redaction_summary: dict[str, int],
    max_samples: int = 50,
    max_chars_per_sample: int = 600,
) -> dict[str, Any]:
    """Build the complete `distill_bundle.json` payload for Agent consumption and reporting."""
    layout = _analyze_punctuation_and_layout(records)
    lang_act = _analyze_language_and_activity(records)
    hotwords = _extract_english_terms(records, top_n=80)

    stats = {
        **layout,
        **lang_act,
    }
    auto_insights = _derive_auto_insights(stats, hotwords)
    samples = _stratified_sample(
        records,
        max_samples=max_samples,
        max_chars_per_sample=max_chars_per_sample,
    )

    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "app": "Typeless",
            **extract_meta,
            "redaction_summary": redaction_summary,
        },
        "overview": {
            "valid_records": len(records),
            "total_chars": layout.get("length_stats", {}).get("total_chars", 0),
            "avg_chars": layout.get("length_stats", {}).get("avg_chars", 0),
            "total_duration_sec": lang_act.get("activity", {}).get("total_duration_sec", 0),
            "avg_duration_sec": lang_act.get("activity", {}).get("avg_duration_sec", 0),
            "date_start": lang_act.get("activity", {}).get("date_start"),
            "date_end": lang_act.get("activity", {}).get("date_end"),
            "active_days": lang_act.get("activity", {}).get("active_days", 0),
            "audio_files_available": extract_meta.get("audio_files_available", 0),
        },
        "stats": stats,
        "auto_insights": auto_insights,
        "hotword_candidates": hotwords,
        "samples": samples,
    }
