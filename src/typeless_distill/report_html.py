"""Zero-dependency, self-contained executive HTML analytics report generator."""

from __future__ import annotations

import html
import json
import math
from typing import Any


def _esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _fmt_duration(seconds: float) -> str:
    sec = int(round(seconds or 0))
    if sec < 60:
        return f"{sec} 秒"
    mins, rem = divmod(sec, 60)
    if mins < 60:
        return f"{mins} 分 {rem} 秒"
    hours, rem_m = divmod(mins, 60)
    return f"{hours} 小时 {rem_m} 分"


def _fmt_date_short(iso_str: str | None) -> str:
    if not iso_str:
        return "-"
    return str(iso_str).replace("T", " ")[:16]


def _svg_radar_chart(axes: list[tuple[str, float, str]]) -> str:
    """Render a 6-axis SVG radar chart.

    Each tuple in `axes` is (label, normalized_0_to_1, display_value).
    """
    n = len(axes)
    if n < 3:
        return ""

    cx, cy, r_max = 190.0, 150.0, 96.0
    w, h = 380, 300

    def _pt(index: int, ratio: float) -> tuple[float, float]:
        angle = -math.pi / 2 + (2 * math.pi * index / n)
        r = max(0.06, min(1.0, ratio)) * r_max
        return cx + r * math.cos(angle), cy + r * math.sin(angle)

    rings: list[str] = []
    for level in (0.25, 0.5, 0.75, 1.0):
        pts = " ".join(f"{_pt(i, level)[0]:.1f},{_pt(i, level)[1]:.1f}" for i in range(n))
        rings.append(f'<polygon points="{pts}" class="radar-ring"/>')

    spokes: list[str] = []
    labels: list[str] = []
    data_pts: list[tuple[float, float]] = []
    dots: list[str] = []

    for i, (label, val, disp) in enumerate(axes):
        ox, oy = _pt(i, 1.0)
        spokes.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ox:.1f}" y2="{oy:.1f}" class="radar-spoke"/>')

        dx, dy = _pt(i, val)
        data_pts.append((dx, dy))
        dots.append(
            f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="4" class="radar-dot">'
            f"<title>{_esc(label)}: {_esc(disp)}</title></circle>"
        )

        # Place label slightly outside the outer ring
        angle = -math.pi / 2 + (2 * math.pi * i / n)
        lx = cx + (r_max + 24) * math.cos(angle)
        ly = cy + (r_max + 20) * math.sin(angle)
        anchor = "middle"
        if math.cos(angle) > 0.25:
            anchor = "start"
        elif math.cos(angle) < -0.25:
            anchor = "end"
        labels.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" class="radar-label">{_esc(label)}</text>'
            f'<text x="{lx:.1f}" y="{ly + 13:.1f}" text-anchor="{anchor}" class="radar-val">{_esc(disp)}</text>'
        )

    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in data_pts)
    return (
        f'<svg viewBox="0 0 {w} {h}" class="radar-svg" role="img" aria-label="六维个人表达特征雷达图">'
        "<defs>"
        '<linearGradient id="radarGrad" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#4f46e5" stop-opacity="0.34"/>'
        '<stop offset="100%" stop-color="#0891b2" stop-opacity="0.22"/>'
        "</linearGradient>"
        "</defs>"
        f"{''.join(rings)}{''.join(spokes)}"
        f'<polygon points="{poly}" fill="url(#radarGrad)" stroke="#4f46e5" stroke-width="2.2" stroke-linejoin="round"/>'
        f"{''.join(dots)}{''.join(labels)}"
        "</svg>"
    )


def _svg_hourly_chart(by_hour: list[int]) -> str:
    vals = (by_hour or [0] * 24)[:24]
    max_v = max(vals) if any(vals) else 1
    peak_hour = vals.index(max_v) if any(vals) else -1
    w, h = 680, 195
    pad_l, pad_r, pad_t, pad_b = 30, 14, 22, 30
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    bar_w = plot_w / 24.0

    bars: list[str] = []
    for hour, count in enumerate(vals):
        bh = (count / max_v) * plot_h if max_v > 0 else 0
        x = pad_l + hour * bar_w + 3
        y = pad_t + plot_h - bh
        bw = max(4.0, bar_w - 6)
        is_peak = hour == peak_hour and count > 0
        fill = "url(#gradPeak)" if is_peak else "url(#gradBlue)"
        opacity = 1.0 if is_peak else (0.30 + 0.65 * (count / max_v) if count > 0 else 0.14)
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(bh, 2):.1f}" rx="4" '
            f'fill="{fill}" fill-opacity="{opacity:.2f}">'
            f"<title>{hour:02d}:00 - {hour:02d}:59 · {count} 条</title></rect>"
        )
        if is_peak:
            bars.append(
                f'<text x="{x + bw / 2:.1f}" y="{max(12, y - 5):.1f}" text-anchor="middle" '
                f'class="peak-label">{count}</text>'
            )
        if hour % 3 == 0:
            bars.append(
                f'<text x="{x + bw / 2:.1f}" y="{h - 10}" text-anchor="middle" '
                f'class="axis-label">{hour:02d}:00</text>'
            )

    grid = (
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{w - pad_r}" y2="{pad_t + plot_h}" class="axis-line"/>'
        f'<line x1="{pad_l}" y1="{pad_t + plot_h / 2:.1f}" x2="{w - pad_r}" y2="{pad_t + plot_h / 2:.1f}" class="grid-line"/>'
        f'<text x="{pad_l - 6}" y="{pad_t + 5}" text-anchor="end" class="axis-label">{max_v}</text>'
        f'<text x="{pad_l - 6}" y="{pad_t + plot_h + 3}" text-anchor="end" class="axis-label">0</text>'
    )
    return (
        f'<svg viewBox="0 0 {w} {h}" class="chart-svg" role="img" aria-label="24 小时口述活跃分布">'
        "<defs>"
        '<linearGradient id="gradBlue" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#4f46e5"/>'
        '<stop offset="100%" stop-color="#06b6d4"/>'
        "</linearGradient>"
        '<linearGradient id="gradPeak" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#7c3aed"/>'
        '<stop offset="100%" stop-color="#4f46e5"/>'
        "</linearGradient>"
        "</defs>"
        f"{grid}{''.join(bars)}"
        "</svg>"
    )


def _svg_daily_chart(daily_series: list[dict[str, Any]]) -> str:
    if not daily_series:
        return '<div class="empty-hint">暂无按日统计数据</div>'

    series = daily_series[-45:]
    max_v = max((d.get("count", 0) for d in series), default=1) or 1
    w, h = 680, 175
    pad_l, pad_r, pad_t, pad_b = 30, 16, 18, 28
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    n = len(series)

    pts: list[tuple[float, float, str, int]] = []
    for idx, item in enumerate(series):
        x = pad_l + (idx / max(1, n - 1)) * plot_w if n > 1 else pad_l + plot_w / 2
        cnt = int(item.get("count", 0))
        y = pad_t + plot_h - (cnt / max_v) * plot_h
        pts.append((x, y, str(item.get("date", "")), cnt))

    poly_points = " ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in pts)
    area_points = (
        f"{pts[0][0]:.1f},{pad_t + plot_h:.1f} "
        + poly_points
        + f" {pts[-1][0]:.1f},{pad_t + plot_h:.1f}"
    )

    dots = [
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" class="trend-dot">'
        f"<title>{_esc(dt_str)} · {cnt} 条</title></circle>"
        for x, y, dt_str, cnt in pts
    ]

    labels = []
    for li in sorted({0, n // 2, n - 1}):
        x, _, dt_str, _ = pts[li]
        labels.append(
            f'<text x="{x:.1f}" y="{h - 8}" text-anchor="middle" class="axis-label">{_esc(dt_str[5:])}</text>'
        )

    return (
        f'<svg viewBox="0 0 {w} {h}" class="chart-svg" role="img" aria-label="每日使用趋势">'
        "<defs>"
        '<linearGradient id="gradArea" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#6366f1" stop-opacity="0.28"/>'
        '<stop offset="100%" stop-color="#6366f1" stop-opacity="0.02"/>'
        "</linearGradient>"
        "</defs>"
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{w - pad_r}" y2="{pad_t + plot_h}" class="axis-line"/>'
        f'<line x1="{pad_l}" y1="{pad_t + plot_h / 2:.1f}" x2="{w - pad_r}" y2="{pad_t + plot_h / 2:.1f}" class="grid-line"/>'
        f'<text x="{pad_l - 6}" y="{pad_t + 5}" text-anchor="end" class="axis-label">{max_v}</text>'
        f'<text x="{pad_l - 6}" y="{pad_t + plot_h + 3}" text-anchor="end" class="axis-label">0</text>'
        f'<polygon points="{area_points}" fill="url(#gradArea)"/>'
        f'<polyline points="{poly_points}" fill="none" stroke="#6366f1" stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round"/>'
        f"{''.join(dots)}{''.join(labels)}"
        "</svg>"
    )


def _render_weekday_bars(by_weekday: list[int]) -> tuple[str, str]:
    vals = (by_weekday or [0] * 7)[:7]
    names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    max_v = max(vals) if any(vals) else 1
    peak_idx = vals.index(max_v) if any(vals) else 0
    rows: list[str] = []
    for idx, (name, count) in enumerate(zip(names, vals)):
        pct = (count / max_v) * 100 if max_v else 0
        cls = "mini-fill peak" if idx == peak_idx and count > 0 else "mini-fill"
        rows.append(
            f'<div class="mini-row">'
            f'<span class="mini-label">{name}</span>'
            f'<div class="mini-track"><div class="{cls}" style="width:{pct:.1f}%"></div></div>'
            f'<span class="mini-val">{count}</span>'
            f"</div>"
        )
    peak_label = f"{names[peak_idx]} ({vals[peak_idx]} 条)" if any(vals) else "-"
    return "".join(rows), peak_label


def _render_metric_bar(label: str, ratio: float, hint: str, color_class: str = "accent") -> str:
    pct = max(0.0, min(100.0, ratio * 100.0))
    return (
        f'<div class="fp-item">'
        f'<div class="fp-head"><span>{_esc(label)}</span><strong>{pct:.1f}%</strong></div>'
        f'<div class="fp-track"><div class="fp-fill {color_class}" style="width:{pct:.1f}%"></div></div>'
        f'<div class="fp-hint">{_esc(hint)}</div>'
        f"</div>"
    )


def generate_html_report(
    bundle: dict[str, Any],
    distilled: dict[str, Any] | None = None,
) -> str:
    """Render an executive-grade, standalone, zero-CDN HTML analytics report."""
    overview = bundle.get("overview", {})
    source = bundle.get("source", {})
    stats = bundle.get("stats", {})
    length = stats.get("length_stats", {})
    punct = stats.get("punctuation", {})
    struct = stats.get("structure", {})
    lang = stats.get("language", {})
    activity = stats.get("activity", {})

    auto_insights = bundle.get("auto_insights", [])
    hotwords_candidates = bundle.get("hotword_candidates", [])
    redaction_summary = source.get("redaction_summary") or {}
    total_redacted = sum(int(v) for v in redaction_summary.values())

    pack_name = (distilled or {}).get("pack_name") or "Typeless 个人表达习惯诊断报告"
    distilled_by = (distilled or {}).get("distilled_by") or "local-stats"
    persona_summary = (distilled or {}).get("persona_summary") or (
        " ".join(auto_insights[:3]) if auto_insights else "基于本地 Typeless 历史生成的量化风格画像。"
    )
    style_rules = (distilled or {}).get("style_rules") or auto_insights
    agent_prompt = (distilled or {}).get("agent_context_prompt") or ""
    voice_prompt = (distilled or {}).get("voice_polish_prompt") or ""
    hotwords_curated = (distilled or {}).get("hotwords") or [
        {"phrase": h["term"], "count": h["count"]} for h in hotwords_candidates[:40]
    ]
    examples = (distilled or {}).get("examples") or []
    correction_rules = (distilled or {}).get("correction_rules") or []

    # Radar chart axes
    no_period_r = punct.get("statement_no_trailing_period_ratio", 0.0)
    pangu_r = punct.get("pangu_spacing_ratio", 0.0)
    long_para_r = struct.get("long_text_paragraphing_ratio", 0.0)
    list_r = struct.get("any_list_ratio", 0.0)
    mixed_r = lang.get("cjk_en_mixed_ratio", 0.0)
    depth_r = min(1.0, length.get("medium_ratio", 0.0) + length.get("long_ratio", 0.0))

    radar_svg = _svg_radar_chart(
        [
            ("句末无句号", no_period_r, f"{no_period_r * 100:.1f}%"),
            ("盘古空格", pangu_r, f"{pangu_r * 100:.1f}%"),
            ("长文分段", long_para_r, f"{long_para_r * 100:.1f}%"),
            ("结构列表", min(1.0, list_r * 3.0), f"{list_r * 100:.1f}%"),
            ("中英混说", min(1.0, mixed_r * 1.5), f"{mixed_r * 100:.1f}%"),
            ("中长深度", depth_r, f"{depth_r * 100:.1f}%"),
        ]
    )

    # Peak activity labels
    by_hour = activity.get("by_hour", [0] * 24)
    peak_hour_val = max(by_hour) if any(by_hour) else 0
    peak_hour_str = f"{by_hour.index(peak_hour_val):02d}:00 ({peak_hour_val} 条)" if peak_hour_val > 0 else "-"
    weekday_html, peak_weekday_str = _render_weekday_bars(activity.get("by_weekday", [0] * 7))

    # Hotwords tag cloud
    hotword_pills: list[str] = []
    max_hw_count = max((h.get("count", 1) for h in hotwords_candidates[:45]), default=1) or 1
    for item in hotwords_candidates[:48]:
        term = item.get("term", "")
        cnt = int(item.get("count", 1))
        tier = "tier-high" if cnt >= max_hw_count * 0.4 else ("tier-mid" if cnt >= max_hw_count * 0.15 else "tier-low")
        hotword_pills.append(f'<span class="pill {tier}">{_esc(term)}<em>{cnt}</em></span>')

    marker_pills = [
        f'<span class="pill pill-soft">{_esc(m["marker"])}<em>{m["count"]}</em></span>'
        for m in lang.get("top_colloquial_markers", [])[:15]
    ]
    connector_pills = [
        f'<span class="pill pill-amber">{_esc(c["connector"])}<em>{c["count"]}</em></span>'
        for c in lang.get("sentence_start_connectors", [])[:10]
    ]

    short_pct = length.get("short_ratio", 0.0) * 100
    med_pct = length.get("medium_ratio", 0.0) * 100
    long_pct = length.get("long_ratio", 0.0) * 100

    date_start = overview.get("date_start") or "-"
    date_end = overview.get("date_end") or "-"
    date_range = f"{date_start} 至 {date_end}" if date_start != "-" else "未知时间范围"
    generated_str = _fmt_date_short(bundle.get("generated_at"))
    valid_records = overview.get("valid_records", 0)
    active_days = overview.get("active_days", 0)
    avg_per_day = round(valid_records / active_days, 1) if active_days > 0 else 0

    # Numbered style rules cards
    rules_cards = "".join(
        f'<div class="rule-card"><span class="rule-idx">{idx:02d}</span><p>{_esc(r)}</p></div>'
        for idx, r in enumerate(style_rules, start=1)
    ) or '<div class="muted">暂无提炼规则</div>'

    # Dictionary JSON preview for Tab 3
    dict_preview_json = json.dumps(hotwords_curated[:50], ensure_ascii=False, indent=2)

    # Examples section
    examples_html_items: list[str] = []
    for idx, ex in enumerate(examples[:6], start=1):
        title = ex.get("title") or f"对照示例 {idx}"
        examples_html_items.append(
            f'<div class="example-card">'
            f'<div class="example-head"><span class="ex-num">CASE {idx:02d}</span><strong>{_esc(title)}</strong></div>'
            f'<div class="example-grid">'
            f'<div class="ex-col"><span class="tag-raw">原始口述输入</span><pre>{_esc(ex.get("input", ""))}</pre></div>'
            f'<div class="ex-arrow" aria-hidden="true">→</div>'
            f'<div class="ex-col"><span class="tag-out">目标对齐输出</span><pre>{_esc(ex.get("output", ""))}</pre></div>'
            f"</div></div>"
        )
    examples_section = (
        f'<section id="sec-examples" class="card">'
        f'<div class="sec-kicker">SECTION 06 · BENCHMARK EXAMPLES</div>'
        f'<h2>代表性风格对照示例</h2>'
        f'{"".join(examples_html_items)}</section>'
        if examples_html_items
        else ""
    )

    corr_rows = "".join(
        f'<tr><td><code>{_esc(r.get("pattern"))}</code></td><td class="arrow-cell">→</td><td><code>{_esc(r.get("replacement"))}</code></td></tr>'
        for r in correction_rules[:30]
    )
    corr_section = (
        f'<section class="card">'
        f'<div class="sec-kicker">CORRECTION RULES</div>'
        f'<h2>谐音与专词纠正规则 ({len(correction_rules)})</h2>'
        f'<table class="data-table"><thead><tr><th>误识原词</th><th></th><th>标准目标词</th></tr></thead>'
        f"<tbody>{corr_rows}</tbody></table></section>"
        if corr_rows
        else ""
    )

    mode_badge = "Agent 深度蒸馏版" if distilled_by not in {"local-stats", "local-baseline"} else "本地量化统计版"
    tables_str = ", ".join(source.get("tables_present") or ["history_v2"])

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_esc(pack_name)} · Typeless Distill Report</title>
  <style>
    :root {{
      --bg: #f5f7fb;
      --surface: #ffffff;
      --surface-2: #f8fafc;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --text: #0f172a;
      --text-secondary: #334155;
      --muted: #64748b;
      --accent: #4f46e5;
      --accent-soft: rgba(79, 70, 229, 0.08);
      --cyan: #0891b2;
      --violet: #7c3aed;
      --emerald: #059669;
      --amber: #d97706;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
      --shadow-md: 0 8px 24px -6px rgba(15, 23, 42, 0.06);
      --radius: 14px;
    }}
    [data-theme="dark"] {{
      --bg: #0a0f1e;
      --surface: #11182d;
      --surface-2: #17213b;
      --border: rgba(148, 163, 184, 0.16);
      --border-strong: rgba(148, 163, 184, 0.28);
      --text: #f1f5f9;
      --text-secondary: #cbd5e1;
      --muted: #94a3b8;
      --accent: #6366f1;
      --accent-soft: rgba(99, 102, 241, 0.16);
      --shadow-sm: none;
      --shadow-md: 0 10px 30px -10px rgba(0, 0, 0, 0.45);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.65;
      -webkit-font-smoothing: antialiased;
    }}

    /* Sticky Topbar */
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      background: color-mix(in srgb, var(--surface) 88%, transparent);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }}
    .topbar-inner {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 11px 22px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-weight: 700;
      font-size: 14px;
      letter-spacing: -0.01em;
    }}
    .brand-mark {{
      width: 26px;
      height: 26px;
      border-radius: 7px;
      background: linear-gradient(135deg, #4f46e5, #0891b2);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 13px;
      font-weight: 800;
    }}
    .nav-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
    }}
    .nav-links a {{
      text-decoration: none;
      color: var(--muted);
      font-size: 12.5px;
      font-weight: 500;
      padding: 5px 10px;
      border-radius: 8px;
      transition: background 0.15s, color 0.15s;
    }}
    .nav-links a:hover {{
      background: var(--accent-soft);
      color: var(--accent);
    }}
    .top-actions {{
      display: flex;
      gap: 8px;
      flex-shrink: 0;
    }}
    .icon-btn {{
      cursor: pointer;
      padding: 6px 11px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      font-size: 12px;
      font-weight: 600;
      transition: border-color 0.15s, background 0.15s;
    }}
    .icon-btn:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}

    .container {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 28px 22px 72px;
    }}

    /* Cover Header */
    .report-cover {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 18px;
      box-shadow: var(--shadow-md);
      overflow: hidden;
      margin-bottom: 22px;
    }}
    .cover-accent-strip {{
      height: 5px;
      background: linear-gradient(90deg, #4f46e5 0%, #7c3aed 48%, #0891b2 100%);
    }}
    .cover-body {{
      padding: 28px 32px 26px;
    }}
    .meta-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 14px;
    }}
    .badge-group {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 11px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 600;
      background: var(--accent-soft);
      color: var(--accent);
      border: 1px solid color-mix(in srgb, var(--accent) 26%, transparent);
    }}
    .badge-safe {{
      background: rgba(5, 150, 105, 0.1);
      color: var(--emerald);
      border-color: rgba(5, 150, 105, 0.28);
    }}
    .meta-stamp {{
      font-size: 12px;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }}
    h1 {{
      margin: 0 0 12px;
      font-size: 28px;
      line-height: 1.25;
      letter-spacing: -0.025em;
    }}
    .exec-summary {{
      margin: 0 0 22px;
      padding: 14px 18px;
      border-left: 3px solid var(--accent);
      background: var(--surface-2);
      border-radius: 0 10px 10px 0;
      color: var(--text-secondary);
      font-size: 14.5px;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
    }}
    .kpi {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 15px 16px;
    }}
    .kpi-label {{
      font-size: 11.5px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
    }}
    .kpi-val {{
      font-size: 24px;
      font-weight: 750;
      margin-top: 5px;
      letter-spacing: -0.02em;
      font-variant-numeric: tabular-nums;
    }}
    .kpi-sub {{
      font-size: 12px;
      color: var(--muted);
      margin-top: 3px;
    }}

    /* Cards & Sections */
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow-sm);
      padding: 24px 26px;
      margin-bottom: 20px;
      scroll-margin-top: 72px;
    }}
    .sec-kicker {{
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: var(--accent);
      text-transform: uppercase;
      margin-bottom: 4px;
    }}
    h2 {{
      margin: 0 0 18px;
      font-size: 19px;
      letter-spacing: -0.015em;
    }}
    h3 {{
      margin: 0 0 10px;
      font-size: 12.5px;
      color: var(--muted);
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .grid-2 {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
      gap: 20px;
      margin-bottom: 20px;
    }}
    .grid-2 .card {{ margin-bottom: 0; }}
    .radar-layout {{
      display: grid;
      grid-template-columns: minmax(280px, 370px) 1fr;
      gap: 24px;
      align-items: center;
    }}
    @media (max-width: 860px) {{
      .radar-layout {{ grid-template-columns: 1fr; }}
      .nav-links {{ display: none; }}
    }}
    .radar-wrap {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      align-items: center;
    }}
    .radar-svg {{ width: 100%; max-width: 350px; height: auto; }}
    .radar-ring {{ fill: none; stroke: var(--border-strong); stroke-width: 0.9; stroke-opacity: 0.65; }}
    .radar-spoke {{ stroke: var(--border-strong); stroke-width: 0.8; stroke-dasharray: 3 3; }}
    .radar-dot {{ fill: var(--accent); stroke: var(--surface); stroke-width: 2; }}
    .radar-label {{ fill: var(--text-secondary); font-size: 11px; font-weight: 600; }}
    .radar-val {{ fill: var(--muted); font-size: 10px; font-variant-numeric: tabular-nums; }}

    .fp-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 12px;
    }}
    .fp-item {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 13px 15px;
    }}
    .fp-head {{
      display: flex;
      justify-content: space-between;
      font-size: 13px;
      margin-bottom: 8px;
      color: var(--text-secondary);
    }}
    .fp-head strong {{ color: var(--text); font-variant-numeric: tabular-nums; }}
    .fp-track {{
      height: 7px;
      border-radius: 999px;
      background: color-mix(in srgb, var(--border-strong) 55%, transparent);
      overflow: hidden;
    }}
    .fp-fill {{ height: 100%; border-radius: 999px; }}
    .fp-fill.accent {{ background: linear-gradient(90deg, #4f46e5, #0891b2); }}
    .fp-fill.violet {{ background: linear-gradient(90deg, #7c3aed, #ec4899); }}
    .fp-fill.emerald {{ background: linear-gradient(90deg, #059669, #06b6d4); }}
    .fp-fill.amber {{ background: linear-gradient(90deg, #d97706, #ef4444); }}
    .fp-hint {{ margin-top: 6px; font-size: 11.5px; color: var(--muted); }}

    /* Numbered Rules */
    .rules-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 12px;
    }}
    .rule-card {{
      display: flex;
      gap: 12px;
      align-items: flex-start;
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 13px 15px;
    }}
    .rule-idx {{
      flex-shrink: 0;
      width: 26px;
      height: 26px;
      border-radius: 7px;
      background: var(--accent-soft);
      color: var(--accent);
      font-size: 12px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-variant-numeric: tabular-nums;
    }}
    .rule-card p {{ margin: 0; font-size: 13.5px; color: var(--text-secondary); }}

    /* Charts */
    .card-head-inline {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 14px;
    }}
    .card-head-inline h2 {{ margin: 0; }}
    .chip-stat {{
      font-size: 12px;
      font-weight: 600;
      color: var(--accent);
      background: var(--accent-soft);
      padding: 3px 10px;
      border-radius: 999px;
    }}
    .stack-bar {{
      display: flex;
      height: 12px;
      border-radius: 999px;
      overflow: hidden;
      background: var(--border);
      margin: 8px 0 12px;
    }}
    .seg-short {{ background: #0891b2; }}
    .seg-med {{ background: #4f46e5; }}
    .seg-long {{ background: #7c3aed; }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      font-size: 12.5px;
      color: var(--muted);
    }}
    .legend i {{
      display: inline-block;
      width: 9px;
      height: 9px;
      border-radius: 3px;
      margin-right: 5px;
    }}
    .quantile-strip {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin: 16px 0 18px;
    }}
    .q-cell {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 8px 10px;
      text-align: center;
    }}
    .q-cell span {{ display: block; font-size: 11px; color: var(--muted); }}
    .q-cell strong {{ font-size: 15px; font-variant-numeric: tabular-nums; }}
    .chart-svg {{ width: 100%; height: auto; display: block; }}
    .axis-line {{ stroke: var(--border-strong); stroke-width: 1.1; }}
    .grid-line {{ stroke: var(--border); stroke-dasharray: 4 4; }}
    .axis-label {{ fill: var(--muted); font-size: 11px; }}
    .peak-label {{ fill: var(--violet); font-size: 11px; font-weight: 700; }}
    .trend-dot {{ fill: #4f46e5; stroke: var(--surface); stroke-width: 1.6; }}

    .mini-row {{
      display: grid;
      grid-template-columns: 38px 1fr 42px;
      align-items: center;
      gap: 10px;
      margin: 7px 0;
      font-size: 12.5px;
    }}
    .mini-label {{ color: var(--muted); font-weight: 500; }}
    .mini-track {{
      height: 7px;
      border-radius: 999px;
      background: color-mix(in srgb, var(--border-strong) 50%, transparent);
      overflow: hidden;
    }}
    .mini-fill {{
      height: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, #6366f1, #0891b2);
    }}
    .mini-fill.peak {{ background: linear-gradient(90deg, #7c3aed, #4f46e5); }}
    .mini-val {{ text-align: right; font-variant-numeric: tabular-nums; color: var(--muted); }}

    /* Pills */
    .pills {{ display: flex; flex-wrap: wrap; gap: 7px; }}
    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12.5px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text-secondary);
    }}
    .pill em {{
      font-style: normal;
      font-size: 11px;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }}
    .pill.tier-high {{
      border-color: color-mix(in srgb, var(--accent) 45%, transparent);
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 650;
    }}
    .pill.tier-mid {{
      border-color: rgba(8, 145, 178, 0.35);
      background: rgba(8, 145, 178, 0.08);
    }}
    .pill-amber {{
      border-color: rgba(217, 119, 6, 0.32);
      background: rgba(217, 119, 6, 0.08);
    }}

    /* Prompt Workbench */
    .section-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }}
    .section-head h2 {{ margin: 0; }}
    .tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      padding: 4px;
      border-radius: 10px;
    }}
    .tab-btn {{
      cursor: pointer;
      padding: 6px 13px;
      border-radius: 7px;
      border: none;
      background: transparent;
      color: var(--muted);
      font-size: 12.5px;
      font-weight: 600;
      transition: background 0.15s, color 0.15s;
    }}
    .tab-btn.active {{
      background: var(--accent);
      color: #fff;
    }}
    .tab-panel {{ display: none; }}
    .tab-panel.active {{ display: block; }}
    .prompt-toolbar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 10px;
    }}
    .toolbar-actions {{ display: flex; gap: 8px; align-items: center; }}
    .muted {{ color: var(--muted); font-size: 12.5px; }}
    .action-btn {{
      cursor: pointer;
      padding: 6px 12px;
      border-radius: 8px;
      border: 1px solid color-mix(in srgb, var(--accent) 40%, transparent);
      background: var(--accent-soft);
      color: var(--accent);
      font-size: 12px;
      font-weight: 650;
    }}
    .action-btn:hover {{ background: color-mix(in srgb, var(--accent) 18%, transparent); }}
    .action-btn.ghost {{
      border-color: var(--border);
      background: var(--surface-2);
      color: var(--text-secondary);
    }}
    .prompt-box {{
      margin: 0;
      padding: 18px 20px;
      border-radius: 11px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      white-space: pre-wrap;
      word-break: break-word;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12.5px;
      line-height: 1.7;
      max-height: 500px;
      overflow: auto;
      color: var(--text);
    }}

    /* Examples */
    .example-card {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px 18px;
      margin-bottom: 12px;
    }}
    .example-head {{
      display: flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
      font-size: 14px;
    }}
    .ex-num {{
      font-size: 10.5px;
      font-weight: 700;
      letter-spacing: 0.06em;
      padding: 2px 7px;
      border-radius: 5px;
      background: var(--accent-soft);
      color: var(--accent);
    }}
    .example-grid {{
      display: grid;
      grid-template-columns: 1fr 24px 1fr;
      gap: 10px;
      align-items: stretch;
    }}
    @media (max-width: 780px) {{
      .example-grid {{ grid-template-columns: 1fr; }}
      .ex-arrow {{ display: none; }}
    }}
    .ex-arrow {{
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--muted);
      font-weight: 700;
      font-size: 16px;
    }}
    .ex-col pre {{
      margin: 6px 0 0;
      padding: 12px 14px;
      border-radius: 9px;
      background: var(--surface);
      border: 1px solid var(--border);
      white-space: pre-wrap;
      font-family: inherit;
      font-size: 13px;
      line-height: 1.65;
      color: var(--text-secondary);
    }}
    .tag-raw, .tag-out {{
      display: inline-block;
      font-size: 11px;
      font-weight: 650;
      padding: 2px 8px;
      border-radius: 6px;
    }}
    .tag-raw {{ background: rgba(217, 119, 6, 0.12); color: var(--amber); }}
    .tag-out {{ background: rgba(5, 150, 105, 0.12); color: var(--emerald); }}

    .data-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    .data-table th, .data-table td {{
      text-align: left;
      padding: 9px 12px;
      border-bottom: 1px solid var(--border);
    }}
    .data-table th {{
      font-size: 11.5px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      background: var(--surface-2);
    }}
    .arrow-cell {{ color: var(--muted); width: 28px; text-align: center; }}

    footer {{
      border-top: 1px solid var(--border);
      padding-top: 20px;
      margin-top: 32px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 10px;
      color: var(--muted);
      font-size: 12px;
    }}

    @media print {{
      .topbar, .top-actions, .toolbar-actions {{ display: none !important; }}
      body {{ background: #fff; color: #0f172a; }}
      .card, .report-cover {{ box-shadow: none; break-inside: avoid; }}
      .prompt-box {{ max-height: none; overflow: visible; }}
    }}
  </style>
</head>
<body>
  <nav class="topbar" aria-label="报告导航">
    <div class="topbar-inner">
      <div class="brand">
        <span class="brand-mark">TD</span>
        <span>Typeless Distill Report</span>
      </div>
      <div class="nav-links">
        <a href="#sec-overview">01 总览</a>
        <a href="#sec-fingerprint">02 风格雷达</a>
        <a href="#sec-rules">03 习惯法则</a>
        <a href="#sec-rhythm">04 活跃节奏</a>
        <a href="#sec-vocab">05 词汇特征</a>
        <a href="#sec-prompts">06 成品提示词</a>
      </div>
      <div class="top-actions">
        <button id="themeToggle" class="icon-btn" type="button">深色模式</button>
        <button class="icon-btn" type="button" onclick="window.print()">打印 / PDF</button>
      </div>
    </div>
  </nav>

  <main class="container">
    <header id="sec-overview" class="report-cover">
      <div class="cover-accent-strip"></div>
      <div class="cover-body">
        <div class="meta-bar">
          <div class="badge-group">
            <span class="badge">{_esc(mode_badge)}</span>
            <span class="badge badge-safe">100% 本地只读分析 · 已脱敏 {total_redacted} 处敏感项</span>
          </div>
          <span class="meta-stamp">生成时间 {_esc(generated_str)} UTC · 数据表 {_esc(tables_str)}</span>
        </div>
        <h1>{_esc(pack_name)}</h1>
        <p class="exec-summary">{_esc(persona_summary)}</p>
        <div class="kpi-grid">
          <div class="kpi">
            <div class="kpi-label">有效历史记录</div>
            <div class="kpi-val">{valid_records} 条</div>
            <div class="kpi-sub">{_esc(date_range)}</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">累计输出字数</div>
            <div class="kpi-val">{overview.get('total_chars', 0):,}</div>
            <div class="kpi-sub">均值 {length.get('avg_chars', 0)} 字 · P90 {length.get('p90_chars', 0)} 字</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">累计口述时长</div>
            <div class="kpi-val">{_esc(_fmt_duration(overview.get('total_duration_sec', 0)))}</div>
            <div class="kpi-sub">单条均长 {overview.get('avg_duration_sec', 0)} 秒</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">活跃天数与频次</div>
            <div class="kpi-val">{active_days} 天</div>
            <div class="kpi-sub">活跃日均 {avg_per_day} 条 · 高峰 {_esc(peak_weekday_str)}</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">本地音频资产</div>
            <div class="kpi-val">{overview.get('audio_files_available', 0)} 份</div>
            <div class="kpi-sub">可用于二期音频回放纠错</div>
          </div>
        </div>
      </div>
    </header>

    <section id="sec-fingerprint" class="card">
      <div class="sec-kicker">SECTION 01 · QUANTITATIVE STYLE FINGERPRINT</div>
      <h2>六维风格雷达与排版标点指纹</h2>
      <div class="radar-layout">
        <div class="radar-wrap">
          {radar_svg}
          <span class="muted" style="margin-top:4px">各维度按历史全量语料客观测量（悬停顶点查看数值）</span>
        </div>
        <div class="fp-grid">
          {_render_metric_bar("陈述句末无句号率", no_period_r, f"无句号 {punct.get('end_no_period_count', 0)} 条 vs 保留句号 {punct.get('end_period_count', 0)} 条", "accent")}
          {_render_metric_bar("中英 / 数字盘古空格率", pangu_r, f"采样 {punct.get('pangu_boundaries_sampled', 0)} 处中英数字边界", "emerald")}
          {_render_metric_bar("中长文自动分段率 (≥80字)", long_para_r, f"长文本 {struct.get('long_text_count', 0)} 条 · 平均 {struct.get('avg_paragraphs', 1)} 段", "violet")}
          {_render_metric_bar("结构化列表触发率", list_r, f"编号列表 {struct.get('numbered_list_count', 0)} · 要点列表 {struct.get('bullet_list_count', 0)}", "amber")}
          {_render_metric_bar("中英混说比例", mixed_r, f"含中文记录 {lang.get('cjk_ratio', 0.0) * 100:.1f}%", "accent")}
          {_render_metric_bar("全角括号补充说明率", punct.get("fullwidth_parens_ratio", 0.0), f"问句结尾 {punct.get('end_question_count', 0)} · 感叹 {punct.get('end_exclaim_count', 0)} · Emoji {punct.get('emoji_ratio', 0.0) * 100:.1f}%", "emerald")}
        </div>
      </div>
    </section>

    <section id="sec-rules" class="card">
      <div class="sec-kicker">SECTION 02 · DISTILLED HABIT RULES</div>
      <h2>核心个人表达习惯法则</h2>
      <div class="rules-grid">{rules_cards}</div>
    </section>

    <div id="sec-rhythm" class="grid-2">
      <section class="card">
        <div class="sec-kicker">SECTION 03A · LENGTH & CADENCE</div>
        <div class="card-head-inline">
          <h2>表达长度与星期分布</h2>
          <span class="chip-stat">最活跃：{_esc(peak_weekday_str)}</span>
        </div>
        <div class="stack-bar" aria-label="短中长句占比">
          <div class="seg-short" style="width:{short_pct:.1f}%" title="短句 ≤35字: {short_pct:.1f}%"></div>
          <div class="seg-med" style="width:{med_pct:.1f}%" title="中段 36-120字: {med_pct:.1f}%"></div>
          <div class="seg-long" style="width:{long_pct:.1f}%" title="长段 >120字: {long_pct:.1f}%"></div>
        </div>
        <div class="legend">
          <span><i style="background:#0891b2"></i>短句 ≤35字：{length.get('short_count', 0)} ({short_pct:.1f}%)</span>
          <span><i style="background:#4f46e5"></i>中段 36-120字：{length.get('medium_count', 0)} ({med_pct:.1f}%)</span>
          <span><i style="background:#7c3aed"></i>长段 &gt;120字：{length.get('long_count', 0)} ({long_pct:.1f}%)</span>
        </div>
        <div class="quantile-strip">
          <div class="q-cell"><span>均值</span><strong>{length.get('avg_chars', 0)}</strong></div>
          <div class="q-cell"><span>中位数</span><strong>{length.get('median_chars', 0)}</strong></div>
          <div class="q-cell"><span>P90</span><strong>{length.get('p90_chars', 0)}</strong></div>
          <div class="q-cell"><span>最长单条</span><strong>{length.get('max_chars', 0)}</strong></div>
        </div>
        <h3>按星期活跃分布</h3>
        {weekday_html}
      </section>

      <section class="card">
        <div class="sec-kicker">SECTION 03B · TEMPORAL ACTIVITY</div>
        <div class="card-head-inline">
          <h2>24 小时活跃节奏与日趋势</h2>
          <span class="chip-stat">高峰时段：{_esc(peak_hour_str)}</span>
        </div>
        {_svg_hourly_chart(by_hour)}
        <h3 style="margin-top:18px">每日记录变化趋势</h3>
        {_svg_daily_chart(activity.get("daily_series", []))}
      </section>
    </div>

    <div id="sec-vocab" class="grid-2">
      <section class="card">
        <div class="sec-kicker">SECTION 04A · DOMAIN VOCABULARY</div>
        <h2>高频专业术语与英文热词 Top {len(hotword_pills)}</h2>
        <div class="pills">{''.join(hotword_pills) or '<span class="muted">未检出高频英文术语</span>'}</div>
      </section>
      <section class="card">
        <div class="sec-kicker">SECTION 04B · DISCOURSE MARKERS</div>
        <h2>口语习惯与句首连接词</h2>
        <h3>高频口语 / 语气词</h3>
        <div class="pills" style="margin-bottom:18px">{''.join(marker_pills) or '<span class="muted">无</span>'}</div>
        <h3>高频句首连接词</h3>
        <div class="pills">{''.join(connector_pills) or '<span class="muted">无</span>'}</div>
      </section>
    </div>

    <section id="sec-prompts" class="card">
      <div class="sec-kicker">SECTION 05 · EXPORTABLE PROMPT WORKBENCH</div>
      <div class="section-head">
        <h2>蒸馏成品提示词与词典工作台</h2>
        <div class="tabs" role="tablist">
          <button class="tab-btn active" data-tab="tab-agent" type="button">第三方 Agent 习惯提示词</button>
          <button class="tab-btn" data-tab="tab-voice" type="button">语音输入润色 Prompt</button>
          <button class="tab-btn" data-tab="tab-dict" type="button">个人热词词典 JSON</button>
        </div>
      </div>

      <div id="tab-agent" class="tab-panel active">
        <div class="prompt-toolbar">
          <span class="muted">适用：CLAUDE.md · AGENTS.md · Cursor Rules · Custom Instructions（{len(agent_prompt)} 字符）</span>
          <div class="toolbar-actions">
            <button class="action-btn ghost dl-btn" data-source="code-agent" data-filename="agent-prompt.md" type="button">下载 .md</button>
            <button class="action-btn copy-btn" data-copy="code-agent" type="button">复制 Prompt</button>
          </div>
        </div>
        <pre id="code-agent" class="prompt-box">{_esc(agent_prompt or "（尚未生成 Agent 习惯提示词）")}</pre>
      </div>

      <div id="tab-voice" class="tab-panel">
        <div class="prompt-toolbar">
          <span class="muted">适用：OpenLess style-pack.zip 或任意语音后处理工具（{len(voice_prompt)} 字符）</span>
          <div class="toolbar-actions">
            <button class="action-btn ghost dl-btn" data-source="code-voice" data-filename="voice-polish-prompt.md" type="button">下载 .md</button>
            <button class="action-btn copy-btn" data-copy="code-voice" type="button">复制 Prompt</button>
          </div>
        </div>
        <pre id="code-voice" class="prompt-box">{_esc(voice_prompt or "（尚未生成语音润色提示词）")}</pre>
      </div>

      <div id="tab-dict" class="tab-panel">
        <div class="prompt-toolbar">
          <span class="muted">已精选 {len(hotwords_curated)} 条高频专业术语与缩写，可直接导入第三方词典</span>
          <div class="toolbar-actions">
            <button class="action-btn ghost dl-btn" data-source="code-dict" data-filename="dictionary.json" type="button">下载 .json</button>
            <button class="action-btn copy-btn" data-copy="code-dict" type="button">复制 JSON</button>
          </div>
        </div>
        <pre id="code-dict" class="prompt-box">{_esc(dict_preview_json)}</pre>
      </div>
    </section>

    {examples_section}
    {corr_section}

    <footer>
      <span>Generated locally by <strong>typeless-distill</strong> · Read-only SQLite snapshot</span>
      <span>Zero external CDN · Zero third-party tracking · Printable to PDF</span>
    </footer>
  </main>

  <script>
    // Theme switcher
    const rootEl = document.documentElement;
    const themeBtn = document.getElementById('themeToggle');
    function applyTheme(mode) {{
      rootEl.setAttribute('data-theme', mode);
      if (themeBtn) themeBtn.textContent = mode === 'dark' ? '浅色模式' : '深色模式';
    }}
    if (themeBtn) {{
      themeBtn.addEventListener('click', () => {{
        const next = rootEl.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
        applyTheme(next);
      }});
    }}

    // Tabs
    document.querySelectorAll('.tab-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        const target = document.getElementById(btn.dataset.tab);
        if (target) target.classList.add('active');
      }});
    }});

    // Copy buttons
    document.querySelectorAll('.copy-btn').forEach(btn => {{
      btn.addEventListener('click', async () => {{
        const el = document.getElementById(btn.dataset.copy);
        if (!el) return;
        const orig = btn.textContent;
        try {{
          await navigator.clipboard.writeText(el.textContent);
        }} catch (_) {{
          const range = document.createRange();
          range.selectNodeContents(el);
          const sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
          document.execCommand('copy');
        }}
        btn.textContent = '已复制 ✓';
        setTimeout(() => (btn.textContent = orig), 1600);
      }});
    }});

    // Offline Blob download buttons
    document.querySelectorAll('.dl-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        const el = document.getElementById(btn.dataset.source);
        if (!el) return;
        const blob = new Blob([el.textContent], {{ type: 'text/plain;charset=utf-8' }});
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = btn.dataset.filename || 'export.txt';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      }});
    }});
  </script>
</body>
</html>
"""
