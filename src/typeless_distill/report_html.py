"""Zero-dependency, self-contained interactive HTML visual analytics report generator."""

from __future__ import annotations

import html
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


def _svg_hourly_chart(by_hour: list[int]) -> str:
    vals = (by_hour or [0] * 24)[:24]
    max_v = max(vals) if any(vals) else 1
    w, h = 680, 190
    pad_l, pad_r, pad_t, pad_b = 28, 14, 18, 30
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    bar_w = plot_w / 24.0

    bars: list[str] = []
    for hour, count in enumerate(vals):
        bh = (count / max_v) * plot_h if max_v > 0 else 0
        x = pad_l + hour * bar_w + 3
        y = pad_t + plot_h - bh
        bw = max(4.0, bar_w - 6)
        opacity = 0.25 + 0.75 * (count / max_v) if count > 0 else 0.12
        bars.append(
            f'<g class="bar-group">'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(bh, 2):.1f}" rx="4" '
            f'fill="url(#gradBlue)" fill-opacity="{opacity:.2f}">'
            f"<title>{hour:02d}:00 - {hour:02d}:59 · {count} 条</title></rect>"
            f"</g>"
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
        '<stop offset="0%" stop-color="#6366f1"/>'
        '<stop offset="100%" stop-color="#06b6d4"/>'
        "</linearGradient>"
        "</defs>"
        f"{grid}{''.join(bars)}"
        "</svg>"
    )


def _svg_daily_chart(daily_series: list[dict[str, Any]]) -> str:
    if not daily_series:
        return '<div class="empty-hint">暂无按日统计数据</div>'

    # Keep at most last 45 active days so labels stay legible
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

    dots = []
    for x, y, dt_str, cnt in pts:
        dots.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" class="trend-dot">'
            f"<title>{_esc(dt_str)} · {cnt} 条</title></circle>"
        )

    labels = []
    label_indices = sorted({0, n // 2, n - 1})
    for li in label_indices:
        x, _, dt_str, _ = pts[li]
        labels.append(
            f'<text x="{x:.1f}" y="{h - 8}" text-anchor="middle" class="axis-label">{_esc(dt_str[5:])}</text>'
        )

    return (
        f'<svg viewBox="0 0 {w} {h}" class="chart-svg" role="img" aria-label="每日使用趋势">'
        "<defs>"
        '<linearGradient id="gradArea" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#8b5cf6" stop-opacity="0.32"/>'
        '<stop offset="100%" stop-color="#8b5cf6" stop-opacity="0.02"/>'
        "</linearGradient>"
        "</defs>"
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{w - pad_r}" y2="{pad_t + plot_h}" class="axis-line"/>'
        f'<text x="{pad_l - 6}" y="{pad_t + 5}" text-anchor="end" class="axis-label">{max_v}</text>'
        f'<text x="{pad_l - 6}" y="{pad_t + plot_h + 3}" text-anchor="end" class="axis-label">0</text>'
        f'<polygon points="{area_points}" fill="url(#gradArea)"/>'
        f'<polyline points="{poly_points}" fill="none" stroke="#8b5cf6" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>'
        f"{''.join(dots)}{''.join(labels)}"
        "</svg>"
    )


def _svg_weekday_chart(by_weekday: list[int]) -> str:
    vals = (by_weekday or [0] * 7)[:7]
    names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    max_v = max(vals) if any(vals) else 1
    rows: list[str] = []
    for name, count in zip(names, vals):
        pct = (count / max_v) * 100 if max_v else 0
        rows.append(
            f'<div class="mini-row">'
            f'<span class="mini-label">{name}</span>'
            f'<div class="mini-track"><div class="mini-fill" style="width:{pct:.1f}%"></div></div>'
            f'<span class="mini-val">{count}</span>'
            f"</div>"
        )
    return "".join(rows)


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
    """Render a standalone, visually rich HTML analytics & prompt preview report."""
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

    pack_name = (distilled or {}).get("pack_name") or "Typeless 个人表达习惯分析报告"
    distilled_by = (distilled or {}).get("distilled_by") or "local-stats"
    persona_summary = (distilled or {}).get("persona_summary") or (
        " ".join(auto_insights[:3]) if auto_insights else "基于本地 Typeless 历史生成的量化风格画像。"
    )
    style_rules = (distilled or {}).get("style_rules") or auto_insights
    agent_prompt = (distilled or {}).get("agent_context_prompt") or ""
    voice_prompt = (distilled or {}).get("voice_polish_prompt") or ""
    examples = (distilled or {}).get("examples") or []
    correction_rules = (distilled or {}).get("correction_rules") or []

    # Hotwords tag cloud (prefer curated hotwords if distilled provided, else candidates)
    hotword_pills: list[str] = []
    max_hw_count = max((h.get("count", 1) for h in hotwords_candidates[:40]), default=1) or 1
    for item in hotwords_candidates[:45]:
        term = item.get("term", "")
        cnt = int(item.get("count", 1))
        tier = "tier-high" if cnt >= max_hw_count * 0.4 else ("tier-mid" if cnt >= max_hw_count * 0.15 else "tier-low")
        hotword_pills.append(
            f'<span class="pill {tier}">{_esc(term)}<em>{cnt}</em></span>'
        )

    # Colloquial markers
    marker_pills = [
        f'<span class="pill pill-soft">{_esc(m["marker"])}<em>{m["count"]}</em></span>'
        for m in lang.get("top_colloquial_markers", [])[:14]
    ]
    connector_pills = [
        f'<span class="pill pill-amber">{_esc(c["connector"])}<em>{c["count"]}</em></span>'
        for c in lang.get("sentence_start_connectors", [])[:10]
    ]

    # Length distribution stacked bar
    short_pct = length.get("short_ratio", 0.0) * 100
    med_pct = length.get("medium_ratio", 0.0) * 100
    long_pct = length.get("long_ratio", 0.0) * 100

    # Date range string
    date_start = overview.get("date_start") or "-"
    date_end = overview.get("date_end") or "-"
    date_range = f"{date_start} → {date_end}" if date_start != "-" else "未知时间范围"

    # Rules list HTML
    rules_html = "".join(f"<li>{_esc(r)}</li>" for r in style_rules) or "<li>暂无提炼规则</li>"

    # Examples preview HTML
    examples_html_items: list[str] = []
    for idx, ex in enumerate(examples[:6], start=1):
        title = ex.get("title") or f"对照示例 {idx}"
        examples_html_items.append(
            f'<div class="example-card">'
            f'<div class="example-title">{_esc(title)}</div>'
            f'<div class="example-grid">'
            f'<div><span class="tag-raw">原始口述 / 场景</span><pre>{_esc(ex.get("input", ""))}</pre></div>'
            f'<div><span class="tag-out">目标风格输出</span><pre>{_esc(ex.get("output", ""))}</pre></div>'
            f"</div></div>"
        )
    examples_section = (
        f'<section class="card"><h2>代表性风格对照示例</h2>{"".join(examples_html_items)}</section>'
        if examples_html_items
        else ""
    )

    # Correction rules table (if any)
    corr_rows = "".join(
        f'<tr><td><code>{_esc(r.get("pattern"))}</code></td><td>→</td><td><code>{_esc(r.get("replacement"))}</code></td></tr>'
        for r in correction_rules[:30]
    )
    corr_section = (
        f'<section class="card"><h2>谐音与专词纠正规则 ({len(correction_rules)})</h2>'
        f'<table class="corr-table"><thead><tr><th>误识词</th><th></th><th>目标词</th></tr></thead>'
        f"<tbody>{corr_rows}</tbody></table></section>"
        if corr_rows
        else ""
    )

    prompts_section = ""
    if agent_prompt or voice_prompt:
        prompts_section = f"""
    <section class="card">
      <div class="section-head">
        <h2>蒸馏成品提示词（一键复制）</h2>
        <div class="tabs" role="tablist">
          <button class="tab-btn active" data-tab="tab-agent" type="button">第三方 Agent 习惯提示词</button>
          <button class="tab-btn" data-tab="tab-voice" type="button">语音输入润色 Prompt</button>
        </div>
      </div>
      <div id="tab-agent" class="tab-panel active">
        <div class="prompt-toolbar">
          <span class="muted">可粘贴至 CLAUDE.md / AGENTS.md / Cursor Rules / ChatGPT Custom Instructions</span>
          <button class="copy-btn" data-copy="code-agent" type="button">复制 Prompt</button>
        </div>
        <pre id="code-agent" class="prompt-box">{_esc(agent_prompt or "（尚未生成 Agent 习惯提示词）")}</pre>
      </div>
      <div id="tab-voice" class="tab-panel">
        <div class="prompt-toolbar">
          <span class="muted">可直接用于 OpenLess style-pack.zip 或任意语音输入后处理工具</span>
          <button class="copy-btn" data-copy="code-voice" type="button">复制 Prompt</button>
        </div>
        <pre id="code-voice" class="prompt-box">{_esc(voice_prompt or "（尚未生成语音润色提示词）")}</pre>
      </div>
    </section>
"""

    mode_badge = "Agent 深度蒸馏版" if distilled_by not in {"local-stats", "local-baseline"} else "本地量化统计版"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_esc(pack_name)} · Typeless Distill Report</title>
  <style>
    :root {{
      --bg: #0b1020;
      --surface: #121933;
      --surface-2: #182244;
      --border: rgba(148, 163, 184, 0.16);
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #6366f1;
      --cyan: #06b6d4;
      --violet: #8b5cf6;
      --emerald: #10b981;
      --amber: #f59e0b;
      --radius: 16px;
    }}
    @media (prefers-color-scheme: light) {{
      :root {{
        --bg: #f4f6fb;
        --surface: #ffffff;
        --surface-2: #f8fafc;
        --border: rgba(15, 23, 42, 0.09);
        --text: #0f172a;
        --muted: #64748b;
      }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }}
    .container {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 36px 20px 64px;
    }}
    .hero {{
      background: linear-gradient(135deg, rgba(99,102,241,0.18), rgba(6,182,212,0.12));
      border: 1px solid var(--border);
      border-radius: 22px;
      padding: 28px 30px;
      margin-bottom: 24px;
    }}
    .hero-top {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 10px;
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      background: rgba(99,102,241,0.18);
      color: #a5b4fc;
      border: 1px solid rgba(99,102,241,0.35);
    }}
    @media (prefers-color-scheme: light) {{
      .badge {{ color: #4338ca; background: rgba(99,102,241,0.1); }}
    }}
    .badge-safe {{
      background: rgba(16,185,129,0.15);
      border-color: rgba(16,185,129,0.35);
      color: #34d399;
    }}
    @media (prefers-color-scheme: light) {{
      .badge-safe {{ color: #047857; }}
    }}
    h1 {{
      margin: 6px 0 10px;
      font-size: 28px;
      letter-spacing: -0.02em;
    }}
    h2 {{
      margin: 0 0 16px;
      font-size: 18px;
      letter-spacing: -0.01em;
    }}
    h3 {{
      margin: 0 0 10px;
      font-size: 14px;
      color: var(--muted);
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    .hero-summary {{
      margin: 0;
      color: var(--text);
      opacity: 0.9;
      max-width: 880px;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 14px;
      margin-top: 22px;
    }}
    .kpi {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px 18px;
    }}
    .kpi-label {{
      font-size: 12px;
      color: var(--muted);
    }}
    .kpi-val {{
      font-size: 24px;
      font-weight: 700;
      margin-top: 4px;
      letter-spacing: -0.02em;
    }}
    .kpi-sub {{
      font-size: 12px;
      color: var(--muted);
      margin-top: 2px;
    }}
    .grid-2 {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 20px;
      margin-bottom: 20px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 22px 24px;
      margin-bottom: 20px;
    }}
    .grid-2 .card {{ margin-bottom: 0; }}
    .fp-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
    }}
    .fp-item {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
    }}
    .fp-head {{
      display: flex;
      justify-content: space-between;
      font-size: 13px;
      margin-bottom: 8px;
    }}
    .fp-track {{
      height: 8px;
      border-radius: 999px;
      background: rgba(148, 163, 184, 0.18);
      overflow: hidden;
    }}
    .fp-fill {{
      height: 100%;
      border-radius: 999px;
    }}
    .fp-fill.accent {{ background: linear-gradient(90deg, #6366f1, #06b6d4); }}
    .fp-fill.violet {{ background: linear-gradient(90deg, #8b5cf6, #ec4899); }}
    .fp-fill.emerald {{ background: linear-gradient(90deg, #10b981, #06b6d4); }}
    .fp-fill.amber {{ background: linear-gradient(90deg, #f59e0b, #ef4444); }}
    .fp-hint {{
      margin-top: 6px;
      font-size: 12px;
      color: var(--muted);
    }}
    .stack-bar {{
      display: flex;
      height: 14px;
      border-radius: 999px;
      overflow: hidden;
      background: rgba(148,163,184,0.18);
      margin: 10px 0 12px;
    }}
    .seg-short {{ background: #06b6d4; }}
    .seg-med {{ background: #6366f1; }}
    .seg-long {{ background: #8b5cf6; }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      font-size: 13px;
      color: var(--muted);
    }}
    .legend i {{
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 3px;
      margin-right: 6px;
    }}
    .chart-svg {{ width: 100%; height: auto; display: block; }}
    .axis-line {{ stroke: var(--border); stroke-width: 1.2; }}
    .grid-line {{ stroke: var(--border); stroke-dasharray: 4 4; }}
    .axis-label {{ fill: var(--muted); font-size: 11px; }}
    .trend-dot {{ fill: #8b5cf6; stroke: var(--surface); stroke-width: 1.5; }}
    .mini-row {{
      display: grid;
      grid-template-columns: 42px 1fr 42px;
      align-items: center;
      gap: 10px;
      margin: 8px 0;
      font-size: 13px;
    }}
    .mini-label {{ color: var(--muted); }}
    .mini-track {{
      height: 8px;
      border-radius: 999px;
      background: rgba(148,163,184,0.16);
      overflow: hidden;
    }}
    .mini-fill {{
      height: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, #6366f1, #8b5cf6);
    }}
    .mini-val {{ text-align: right; font-variant-numeric: tabular-nums; color: var(--muted); }}
    .pills {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 13px;
      border: 1px solid var(--border);
      background: var(--surface-2);
    }}
    .pill em {{
      font-style: normal;
      font-size: 11px;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }}
    .pill.tier-high {{
      border-color: rgba(99,102,241,0.5);
      background: rgba(99,102,241,0.15);
      font-weight: 600;
    }}
    .pill.tier-mid {{
      border-color: rgba(6,182,212,0.4);
      background: rgba(6,182,212,0.1);
    }}
    .pill-amber {{
      border-color: rgba(245,158,11,0.35);
      background: rgba(245,158,11,0.1);
    }}
    .rules-list {{
      margin: 0;
      padding-left: 20px;
    }}
    .rules-list li {{
      margin: 8px 0;
    }}
    .section-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }}
    .section-head h2 {{ margin: 0; }}
    .tabs {{ display: flex; gap: 8px; }}
    .tab-btn {{
      cursor: pointer;
      padding: 7px 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--muted);
      font-size: 13px;
      font-weight: 600;
    }}
    .tab-btn.active {{
      background: var(--accent);
      border-color: var(--accent);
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
    .muted {{ color: var(--muted); font-size: 13px; }}
    .copy-btn {{
      cursor: pointer;
      padding: 7px 14px;
      border-radius: 9px;
      border: 1px solid rgba(99,102,241,0.45);
      background: rgba(99,102,241,0.15);
      color: var(--text);
      font-size: 13px;
      font-weight: 600;
    }}
    .copy-btn:hover {{ background: rgba(99,102,241,0.28); }}
    .prompt-box {{
      margin: 0;
      padding: 18px;
      border-radius: 12px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      white-space: pre-wrap;
      word-break: break-word;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
      line-height: 1.65;
      max-height: 520px;
      overflow: auto;
    }}
    .example-card {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
      margin-bottom: 12px;
    }}
    .example-title {{ font-weight: 600; margin-bottom: 10px; font-size: 14px; }}
    .example-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 12px;
    }}
    .example-grid pre {{
      margin: 6px 0 0;
      padding: 10px 12px;
      border-radius: 8px;
      background: var(--surface);
      border: 1px solid var(--border);
      white-space: pre-wrap;
      font-family: inherit;
      font-size: 13px;
    }}
    .tag-raw, .tag-out {{
      display: inline-block;
      font-size: 11px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 6px;
    }}
    .tag-raw {{ background: rgba(245,158,11,0.15); color: #fbbf24; }}
    .tag-out {{ background: rgba(16,185,129,0.15); color: #34d399; }}
    .corr-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    .corr-table th, .corr-table td {{
      text-align: left;
      padding: 8px 10px;
      border-bottom: 1px solid var(--border);
    }}
    footer {{
      text-align: center;
      color: var(--muted);
      font-size: 12px;
      margin-top: 32px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header class="hero">
      <div class="hero-top">
        <span class="badge">Typeless Distill · {_esc(mode_badge)}</span>
        <span class="badge badge-safe">100% 本地只读分析 · 已脱敏 {total_redacted} 处敏感信息</span>
      </div>
      <h1>{_esc(pack_name)}</h1>
      <p class="hero-summary">{_esc(persona_summary)}</p>
      <div class="kpi-grid">
        <div class="kpi">
          <div class="kpi-label">有效历史记录</div>
          <div class="kpi-val">{overview.get('valid_records', 0)} 条</div>
          <div class="kpi-sub">{_esc(date_range)}</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">累计输出字数</div>
          <div class="kpi-val">{overview.get('total_chars', 0):,}</div>
          <div class="kpi-sub">平均 {length.get('avg_chars', 0)} 字 / P90 {length.get('p90_chars', 0)} 字</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">累计口述时长</div>
          <div class="kpi-val">{_esc(_fmt_duration(overview.get('total_duration_sec', 0)))}</div>
          <div class="kpi-sub">平均 {overview.get('avg_duration_sec', 0)} 秒/条</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">活跃天数 / 本地录音</div>
          <div class="kpi-val">{overview.get('active_days', 0)} 天</div>
          <div class="kpi-sub">可用 .ogg 录音 {overview.get('audio_files_available', 0)} 个</div>
        </div>
      </div>
    </header>

    <section class="card">
      <h2>排版与标点风格指纹</h2>
      <div class="fp-grid">
        {_render_metric_bar("句末不加句号率（陈述句）", punct.get("statement_no_trailing_period_ratio", 0.0), f"无句号 {punct.get('end_no_period_count', 0)} vs 有句号 {punct.get('end_period_count', 0)}", "accent")}
        {_render_metric_bar("中英 / 数字盘古空格率", punct.get("pangu_spacing_ratio", 0.0), f"统计边界样本 {punct.get('pangu_boundaries_sampled', 0)} 处", "emerald")}
        {_render_metric_bar("中长文自动分段率 (≥80字)", struct.get("long_text_paragraphing_ratio", 0.0), f"长记录 {struct.get('long_text_count', 0)} 条 · 平均 {struct.get('avg_paragraphs', 1)} 段", "violet")}
        {_render_metric_bar("结构化列表触发率", struct.get("any_list_ratio", 0.0), f"编号列表 {struct.get('numbered_list_count', 0)} · 要点列表 {struct.get('bullet_list_count', 0)}", "amber")}
        {_render_metric_bar("中英混说比例", lang.get("cjk_en_mixed_ratio", 0.0), f"中文占比 {lang.get('cjk_ratio', 0.0) * 100:.1f}%", "accent")}
        {_render_metric_bar("全角括号补充说明率", punct.get("fullwidth_parens_ratio", 0.0), f"问句结尾 {punct.get('end_question_count', 0)} 条 · 感叹 {punct.get('end_exclaim_count', 0)} 条", "emerald")}
      </div>
    </section>

    <section class="card">
      <h2>核心个人习惯提炼</h2>
      <ul class="rules-list">{rules_html}</ul>
    </section>

    <div class="grid-2">
      <section class="card">
        <h2>表达长度分布</h2>
        <div class="stack-bar" aria-label="短中长句占比">
          <div class="seg-short" style="width:{short_pct:.1f}%" title="短句 ≤35字: {short_pct:.1f}%"></div>
          <div class="seg-med" style="width:{med_pct:.1f}%" title="中段 36-120字: {med_pct:.1f}%"></div>
          <div class="seg-long" style="width:{long_pct:.1f}%" title="长段 >120字: {long_pct:.1f}%"></div>
        </div>
        <div class="legend">
          <span><i style="background:#06b6d4"></i>短句 ≤35字：{length.get('short_count', 0)} ({short_pct:.1f}%)</span>
          <span><i style="background:#6366f1"></i>中段 36-120字：{length.get('medium_count', 0)} ({med_pct:.1f}%)</span>
          <span><i style="background:#8b5cf6"></i>长段 &gt;120字：{length.get('long_count', 0)} ({long_pct:.1f}%)</span>
        </div>
        <h3 style="margin-top:22px">按星期分布</h3>
        {_svg_weekday_chart(activity.get("by_weekday", [0] * 7))}
      </section>

      <section class="card">
        <h2>24 小时口述活跃节奏</h2>
        {_svg_hourly_chart(activity.get("by_hour", [0] * 24))}
        <h3 style="margin-top:18px">每日记录趋势</h3>
        {_svg_daily_chart(activity.get("daily_series", []))}
      </section>
    </div>

    <div class="grid-2">
      <section class="card">
        <h2>高频专业术语与英文热词 Top {len(hotword_pills)}</h2>
        <div class="pills">{''.join(hotword_pills) or '<span class="muted">未检出高频英文术语</span>'}</div>
      </section>
      <section class="card">
        <h2>口语特征与句首连接词</h2>
        <h3>高频口语 / 语气词</h3>
        <div class="pills" style="margin-bottom:16px">{''.join(marker_pills) or '<span class="muted">无</span>'}</div>
        <h3>高频句首连接词</h3>
        <div class="pills">{''.join(connector_pills) or '<span class="muted">无</span>'}</div>
      </section>
    </div>

    {prompts_section}
    {examples_section}
    {corr_section}

    <footer>
      Generated locally by <strong>typeless-distill</strong> · Zero external CDN · Pure local SQLite read-only extraction
    </footer>
  </div>

  <script>
    document.querySelectorAll('.tab-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        const target = document.getElementById(btn.dataset.tab);
        if (target) target.classList.add('active');
      }});
    }});
    document.querySelectorAll('.copy-btn').forEach(btn => {{
      btn.addEventListener('click', async () => {{
        const el = document.getElementById(btn.dataset.copy);
        if (!el) return;
        try {{
          await navigator.clipboard.writeText(el.textContent);
          const orig = btn.textContent;
          btn.textContent = '已复制 ✓';
          setTimeout(() => (btn.textContent = orig), 1600);
        }} catch (_) {{
          const range = document.createRange();
          range.selectNodeContents(el);
          const sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
          document.execCommand('copy');
          btn.textContent = '已复制 ✓';
          setTimeout(() => (btn.textContent = '复制 Prompt'), 1600);
        }}
      }});
    }});
  </script>
</body>
</html>
"""
