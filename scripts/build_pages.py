#!/usr/bin/env python3
"""Generate the section pages that are not driven by project.yaml files.

Pages: Economics 2030, Professional Courses, Research Bank (/replications/), Trove Quant,
Enlightenment Technologies, Public Finance, the 404 page and the homepage.

Progress figures come from assets/data/progress.json, written by
scripts/build_progress_snapshot.py or scripts/import_public_progress.py. The homepage (index.html) is built from
content/profile.json, which holds only what the page shows publicly.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path

from site_layout import bi, bt, crumbs, esc, page, section

ROOT = Path(__file__).resolve().parents[1]
PROGRESS_PATH = ROOT / "assets" / "data" / "progress.json"
PROFILE_PATH = ROOT / "content" / "profile.json"

STATUS = {
    "done": ("Done", "已完成"),
    "active": ("In progress", "进行中"),
    "planned": ("Planned", "计划中"),
}
STREAM_STATUS = {
    "active": ("Active in the last 30 days", "近 30 天活跃"),
    "maintained": ("Maintained", "维护中"),
    "paused": ("Paused", "暂停"),
}
STAGE_LABELS = {
    "build": ("Building", "构建中"),
    "replicating": ("Replicating", "复现中"),
    "validating": ("Validating", "核验中"),
    "paper_trading": ("Paper trading", "模拟盘"),
    "live": ("Live", "实盘"),
    "maintained": ("Maintained", "维护中"),
    "paused": ("Paused", "暂停"),
    "active": ("Active", "进行中"),
}
CI_LABELS = {
    "pass": ("CI passed", "CI 通过"),
    "fail": ("CI failed", "CI 未通过"),
    "pending": ("CI pending", "CI 进行中"),
    "unknown": ("CI not reported", "未报告 CI"),
}
# Homepage totals read these exact English labels from section metrics.
OVERVIEW_FIELDS = (
    (("Verified against the source",), "Verified replications", "已验证复现"),
    (("Backtested",), "Backtested", "已回测"),
    (("Out of sample",), "Out of sample", "样本外"),
    (("Paper trading", "Paper strategies"), "Paper", "模拟"),
    (("Live", "Live strategies"), "Live", "实盘"),
)
PERFORMANCE_LABELS = ("Annualized return", "Sharpe ratio", "Maximum drawdown")
COUNT_RE = re.compile(r"^(?:\d{1,3}(?:,\d{3})*|\d+)$")
AS_OF_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STALE_AFTER_DAYS = 7
# English labels of the eight replication and strategy count cells.
FUNNEL_LABELS = {
    "Strategies": "total",
    "Backtested": "backtested",
    "Out of sample": "oos",
    "Paper trading": "paper",
    "Paper strategies": "paper",
    "Live": "live",
    "Live strategies": "live",
}
INTEGRATION_STAGE = {
    "backtest": ("backtest", "回测"),
    "out-of-sample": ("out of sample", "样本外"),
    "paper": ("paper", "模拟"),
    "live": ("live", "实盘"),
    "n/a": ("n/a", "n/a"),
}
PROGRESS_SECTIONS = (
    "research_bank",
    "trove_quant",
    "individual_research",
    "finance_os",
    "economics_2030",
    "courses",
)
DIRECTORY_SECTIONS = {
    "economics-2030/": "economics_2030",
    "courses/": "courses",
    "replications/": "research_bank",
    "research/": "individual_research",
    "trove-quant/": "trove_quant",
    "enlightenment/": "finance_os",
}
MONEY_TEXT = re.compile(r"(?:\$|¥|￥)\s*\d|\d[\d,]*(?:\.\d+)?\s*(?:元|万元|亿元|美元)")
HIDDEN_METRIC_LABELS = {
    "amount", "amounts", "capital", "nav", "aum", "notional", "pnl", "balance",
    "cash", "holdings", "positions", "qty", "quantity", "shares", "order", "orders",
}


def L(obj, tag: str = "span", cls: str = "") -> str:
    """Render a {"en": ..., "zh": ...} object."""
    if not obj:
        return ""
    return bi(esc(obj.get("en", "")), esc(obj.get("zh", obj.get("en", ""))), tag, cls)


def load_progress() -> dict:
    if not PROGRESS_PATH.exists():
        raise SystemExit("assets/data/progress.json is missing; run scripts/build_progress_snapshot.py first.")
    return json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- motifs (single ink line, one ochre element)

def prism() -> str:
    fan = []
    for i, y in enumerate((112, 134, 156, 178, 200, 222)):
        cls = ' class="ochre"' if i == 2 else ""
        width = "1.3" if i == 2 else "0.9"
        fan.append(f'<path{cls} d="M194 133.4L292 {y}" stroke="currentColor" stroke-width="{width}" fill="none"/>')
    return (
        '<svg class="motif" viewBox="0 0 300 300" aria-hidden="true" focusable="false">'
        '<path d="M150 52L70 200L230 200Z" stroke="currentColor" stroke-width="1.1" fill="none" stroke-linejoin="round"/>'
        '<path d="M8 170L110 126L194 133.4" stroke="currentColor" stroke-width="1.1" fill="none"/>'
        + "".join(fan)
        + '<path d="M40 236H260" stroke="currentColor" stroke-width="0.6" stroke-dasharray="1 5" fill="none"/></svg>'
    )


def orrery() -> str:
    orbits = "".join(
        f'<circle cx="150" cy="150" r="{r}" stroke="currentColor" stroke-width="0.8" fill="none"/>' for r in (40, 68, 98, 130)
    )
    planets = []
    for r, deg, size in ((40, 35, 3.5), (68, 160, 5), (98, 250, 4), (130, 320, 6)):
        a = math.radians(deg)
        planets.append(f'<circle cx="{150 + r * math.sin(a):.2f}" cy="{150 - r * math.cos(a):.2f}" r="{size}" fill="currentColor"/>')
    moon_a = math.radians(320)
    mx, my = 150 + 130 * math.sin(moon_a), 150 - 130 * math.cos(moon_a)
    return (
        '<svg class="motif" viewBox="0 0 300 300" aria-hidden="true" focusable="false">'
        + orbits
        + f'<circle cx="{mx:.2f}" cy="{my:.2f}" r="14" stroke="currentColor" stroke-width="0.6" fill="none"/>'
        + "".join(planets)
        + '<circle class="ochre" cx="150" cy="150" r="10"/></svg>'
    )


def star_chart() -> str:
    grid = []
    for x in (60, 120, 180, 240):
        grid.append(f"M{x} 26V262")
    for y in (70, 130, 190, 250):
        grid.append(f"M22 {y}H284")
    stars = ((48, 92, 1.6), (94, 58, 2.2), (132, 104, 1.4), (168, 82, 2.6), (206, 120, 1.8), (238, 72, 1.2),
             (84, 168, 1.2), (118, 206, 2.0), (158, 176, 1.4), (196, 222, 2.4), (252, 196, 1.6), (270, 150, 1.0),
             (62, 236, 1.0), (222, 160, 1.2), (146, 244, 1.0))
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="currentColor"/>' for x, y, r in stars)
    line = "M94 58L168 82L206 120L196 222L118 206L94 58"
    labels = "".join(
        f'<text x="{x}" y="278" font-size="9" fill="currentColor" text-anchor="middle">{t}</text>' for x, t in ((60, "0h"), (120, "4h"), (180, "8h"), (240, "12h"))
    ) + "".join(
        f'<text x="18" y="{y + 3}" font-size="9" fill="currentColor" text-anchor="end">{t}</text>' for y, t in ((70, "+60°"), (130, "+40°"), (190, "+20°"), (250, "0°"))
    )
    return (
        '<svg class="motif" viewBox="-6 0 306 290" aria-hidden="true" focusable="false" font-family="Libre Baskerville, Georgia, serif">'
        f'<path d="{"".join(grid)}" stroke="currentColor" stroke-width="0.5" stroke-dasharray="1 4" fill="none"/>'
        f'<path d="{line}" stroke="currentColor" stroke-width="0.8" fill="none"/>'
        + dots + labels
        + '<circle class="ochre" cx="168" cy="82" r="4"/></svg>'
    )


ET_LOCKUP = (
    '<svg class="lockup et-lockup" viewBox="0 0 430 104" role="img" aria-label="Enlightenment Technologies">'
    '<g transform="translate(0 2)"><path d="M50.00 31.00L50.00 3.00M54.92 31.65L59.32 15.23M59.50 33.55L73.50 9.30M63.44 36.56L75.46 24.54'
    "M66.45 40.50L90.70 26.50M68.35 45.08L84.77 40.68M69.00 50.00L97.00 50.00M68.35 54.92L84.77 59.32M66.45 59.50L90.70 73.50"
    "M63.44 63.44L75.46 75.46M59.50 66.45L73.50 90.70M54.92 68.35L59.32 84.77M50.00 69.00L50.00 97.00M45.08 68.35L40.68 84.77"
    "M40.50 66.45L26.50 90.70M36.56 63.44L24.54 75.46M33.55 59.50L9.30 73.50M31.65 54.92L15.23 59.32M31.00 50.00L3.00 50.00"
    'M31.65 45.08L15.23 40.68M33.55 40.50L9.30 26.50M36.56 36.56L24.54 24.54M40.50 33.55L26.50 9.30M45.08 31.65L40.68 15.23" '
    'stroke="#29241f" stroke-width="1.6" stroke-linecap="round" fill="none"/><circle cx="50" cy="50" r="11" fill="#8a2e1f"/></g>'
    '<text aria-hidden="true" x="132" y="44" font-size="25" fill="#29241f" textLength="290" lengthAdjust="spacing">ENLIGHTENMENT</text>'
    '<text aria-hidden="true" x="132" y="78" font-size="25" fill="#29241f" textLength="268" lengthAdjust="spacing">TECHNOLOGIES</text></svg>'
)


# ---------------------------------------------------------------- shared building blocks

def hero(eyebrow: str, title: str, lead: str, actions: str = "", art: str = "", crumb: str = "") -> str:
    art_html = f'<div class="hero-art">{art}</div>' if art else ""
    grid = "hero-grid" if art else "hero-grid no-art"
    act = f'<div class="hero-actions">{actions}</div>' if actions else ""
    return (
        f'<section class="hero"><div class="wrap {grid}"><div>{crumb}<p class="eyebrow">{eyebrow}</p>'
        f"<h1>{title}</h1><div class=\"lead\">{lead}</div>{act}</div>{art_html}</div></section>"
    )


def metrics(items: list[dict]) -> str:
    cells = []
    for m in items:
        detail = f'<span class="metric-detail">{L(m.get("detail"))}</span>' if m.get("detail") else ""
        cells.append(
            f'<div class="metric"><span class="metric-value">{esc(m["value"])}</span>'
            f'<span class="metric-label">{L(m.get("label"))}</span>{detail}</div>'
        )
    return f'<div class="metrics">{"".join(cells)}</div>'


def progress_bars(items: list[dict]) -> str:
    rows = []
    for p in items:
        done, total = p.get("done", 0), p.get("total", 0) or 1
        share = max(0.0, min(1.0, done / total))
        unit = L(p.get("unit")) if p.get("unit") else ""
        rows.append(
            f'<li><div class="progress-head"><span>{L(p.get("label"))}</span>'
            f'<span class="num">{done:,} / {total:,} {unit}</span></div>'
            f'<div class="bar" role="img" aria-label="{done} of {total}"><span style="width:{share * 100:.1f}%"></span></div></li>'
        )
    return f'<ul class="progress-list">{"".join(rows)}</ul>'


def metric_is_public(metric: dict) -> bool:
    """Drop amount, holding and order fields if one ever reaches a page."""
    label = ((metric.get("label") or {}).get("en") or "").strip().lower()
    if label in HIDDEN_METRIC_LABELS:
        return False
    parts = [str(metric.get("value") or "")]
    for key in ("label", "detail"):
        block = metric.get(key) or {}
        if isinstance(block, dict):
            parts.extend(str(block.get(lang) or "") for lang in ("en", "zh"))
    return MONEY_TEXT.search(" ".join(parts)) is None


def parse_count(value: object) -> int | None:
    if not isinstance(value, str) or not COUNT_RE.fullmatch(value.strip()):
        return None
    return int(value.replace(",", ""))


def overview_total(progress: dict, labels: tuple[str, ...]) -> str | None:
    """Sum one section-level metric across sections. Stream rows are not added again."""
    total = None
    for name, section in progress.items():
        if name == "generated_at" or not isinstance(section, dict):
            continue
        for metric in section.get("metrics") or []:
            if not isinstance(metric, dict) or not metric_is_public(metric):
                continue
            if (metric.get("label") or {}).get("en") not in labels:
                continue
            number = parse_count(metric.get("value"))
            if number is None:
                continue
            total = number if total is None else total + number
    if total is None:
        return None
    return f"{total:,}"


def engine_version(progress: dict) -> str | None:
    finance = progress.get("finance_os") or {}
    version = finance.get("version") if isinstance(finance, dict) else None
    if isinstance(version, str) and version.strip():
        return version.strip()
    return None


def overview_line(progress: dict) -> str:
    """One bilingual strip: verified replications, strategy stages, engine version."""
    items = []
    values = [overview_total(progress, labels) for labels, _en, _zh in OVERVIEW_FIELDS]
    if all(value is None for value in values):
        # No imported counts yet: leave the strip out instead of a row of dashes.
        return ""
    for (labels, en, zh), value in zip(OVERVIEW_FIELDS, values):
        shown = esc(value) if value is not None else "—"
        items.append(f"<li><strong class=\"num\">{shown}</strong>{bt(en, zh)}</li>")
    version = engine_version(progress)
    shown = esc(version) if version else "—"
    items.append(f"<li><strong class=\"num\">{shown}</strong>{bt('Engine', '引擎版本')}</li>")
    return (
        '<section class="overview-strip"><div class="wrap">'
        f'<ul class="overview-line">{"".join(items)}</ul></div></section>'
    )


def status_dot(state: str) -> str:
    kind = state if state in CI_LABELS else "unknown"
    en, zh = CI_LABELS[kind]
    return (
        f'<span class="status-dot {esc(kind)}"><span class="dot" aria-hidden="true"></span>'
        f"{bt(en, zh)}</span>"
    )


def performance_notes(metrics: list) -> str:
    """Percent return, Sharpe and drawdown only. Live and paper rows carry nothing else."""
    groups: dict[str, list] = {}
    order: list[str] = []
    for metric in metrics or []:
        if not isinstance(metric, dict) or not metric_is_public(metric):
            continue
        if (metric.get("label") or {}).get("en") not in PERFORMANCE_LABELS:
            continue
        detail = metric.get("detail") or {}
        key = detail.get("en") or ""
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(metric)
    lines = []
    for key in order:
        sample = groups[key][0]
        head = f"{L(sample.get('detail'))} " if sample.get("detail") else ""
        values = " · ".join(
            f'{L(metric.get("label"))} <strong class="num">{esc(metric.get("value", ""))}</strong>'
            for metric in groups[key]
        )
        lines.append(f'<p class="board-perf">{head}{values}</p>')
    return "".join(lines)


def build_today() -> date:
    """UTC date used to decide whether a snapshot date is stale. Tests replace this."""
    return datetime.now(timezone.utc).date()


def is_stale(updated: object, today: date | None = None) -> bool:
    """True when a YYYY-MM-DD stamp is more than seven days before today."""
    if not isinstance(updated, str) or not AS_OF_RE.fullmatch(updated):
        return False
    current = today or build_today()
    return (current - date.fromisoformat(updated)).days > STALE_AFTER_DAYS


def data_as_of(updated: object, tag: str = "p") -> str:
    """Bilingual stamp. Grey when the date is older than seven days. Empty if missing."""
    if not isinstance(updated, str) or not AS_OF_RE.fullmatch(updated):
        return ""
    stale = " stale" if is_stale(updated) else ""
    return (
        f'<{tag} class="data-as-of{stale}">'
        f'{bt("Data as of", "数据截至")} '
        f'<time datetime="{esc(updated)}">{esc(updated)}</time></{tag}>'
    )


def research_metric_list(items: list) -> str:
    """Dense label/value rows for a research project. Not the large count cells."""
    rows = []
    for metric in items or []:
        if not isinstance(metric, dict) or not metric_is_public(metric):
            continue
        rows.append(
            f"<li><span>{L(metric.get('label'))}</span>"
            f'<strong class="num">{esc(str(metric.get("value") or ""))}</strong></li>'
        )
    if not rows:
        return '<span class="num muted">—</span>'
    return f'<ul class="research-metrics">{"".join(rows)}</ul>'


def _metric_identity(metric: dict) -> tuple:
    label = metric.get("label") or {}
    return (label.get("en"), label.get("zh"), str(metric.get("value") or ""))


def section_repeats_research(block: dict) -> bool:
    """The section grid already shows the only research project's own metrics."""
    streams = [
        stream for stream in (block.get("streams") or [])
        if isinstance(stream, dict) and stream.get("kind") == "research"
    ]
    if len(streams) != 1:
        return False
    section_metrics = [
        metric for metric in (block.get("metrics") or [])
        if isinstance(metric, dict) and metric_is_public(metric)
    ]
    stream_metrics = [
        metric for metric in (streams[0].get("metrics") or [])
        if isinstance(metric, dict) and metric_is_public(metric)
    ]
    if not section_metrics:
        return False
    return [_metric_identity(metric) for metric in section_metrics] == [
        _metric_identity(metric) for metric in stream_metrics
    ]


def strategy_funnel(stream: dict) -> dict[str, int] | None:
    """Strategy counts already printed on the stream. Research rows are not books."""
    if not isinstance(stream, dict) or stream.get("kind") == "research":
        return None
    found: dict[str, int] = {}
    for metric in stream.get("metrics") or []:
        if not isinstance(metric, dict):
            continue
        key = FUNNEL_LABELS.get((metric.get("label") or {}).get("en"))
        if key is None or key in found:
            continue
        number = parse_count(metric.get("value"))
        if number is None:
            continue
        found[key] = number
    if found.get("total", 0) <= 0:
        return None
    return found


def integration_stage(counts: dict[str, int]) -> str:
    """One stage only when the whole book sits there. A mixed book is n/a."""
    total = counts.get("total", 0)
    live = counts.get("live", 0)
    paper = counts.get("paper", 0)
    oos = counts.get("oos", 0)
    backtested = counts.get("backtested", 0)
    if total > 0 and live == total:
        return "live"
    if paper == total and live == 0:
        return "paper"
    if oos == total and paper == 0:
        return "out-of-sample"
    if backtested == total and oos == 0:
        return "backtest"
    return "n/a"


def strategy_rows(progress: dict) -> list[dict]:
    rows = []
    for name in PROGRESS_SECTIONS:
        section = progress.get(name)
        if not isinstance(section, dict):
            continue
        for stream in section.get("streams") or []:
            counts = strategy_funnel(stream)
            if counts is None:
                continue
            rows.append({
                "id": str(stream.get("id") or ""),
                "label": stream.get("label"),
                "stage": integration_stage(counts),
            })
    return rows


def strategy_integration_table(progress: dict) -> str:
    """Public alias, stage, and signal-update status. No holdings or private names."""
    rows = strategy_rows(progress)
    if not rows:
        return ""
    body = []
    for row in rows:
        stage = row["stage"]
        en, zh = INTEGRATION_STAGE[stage]
        label = row.get("label")
        name = L(label) if label else esc(row["id"])
        body.append(
            f'<tr data-strategy="{esc(row["id"])}">'
            f"<td>{name}</td>"
            f'<td data-stage="{esc(stage)}">{bt(en, zh)}</td>'
            f'<td>{bt("n/a", "n/a")}</td></tr>'
        )
    note = bi(
        "Each row is a public project alias with a positive strategy count. The stage is filled only when every counted strategy is in that one stage. Whether its signal is being updated is not a field in the public snapshot, so that column is n/a.",
        "每一行是策略计数大于零的公开项目别名。仅当全部已计数策略都处于同一阶段时才填写阶段。公开快照没有“信号是否在更新”这一字段，因此该列为 n/a。",
        "p",
        "note",
    )
    return (
        '<div class="table-wrap"><table class="strategy-integration">'
        "<thead><tr>"
        f"<th>{bt('Strategy', '策略')}</th>"
        f"<th>{bt('Stage', '阶段')}</th>"
        f"<th>{bt('Signal updating', '信号是否在更新')}</th>"
        "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table></div>"
        + note
    )


def project_board(items: list[dict] | None, *, hide_research_metrics: bool = False) -> str:
    """Public-name, stage, done/total bar, date and CI dot. Empty when there are no rows."""
    if not items:
        return ""
    head = (
        '<div class="board-head" role="row">'
        f'{bt("Public name", "公开名称")}'
        f'{bt("Stage", "阶段")}'
        f'{bt("Progress", "进度")}'
        f'{bt("Updated", "更新日期")}'
        f'{bt("CI", "CI")}'
        "</div>"
    )
    rows = []
    for item in items:
        alias = str(item.get("alias") or item.get("id") or "")
        label = item.get("label")
        name = L(label) if label else esc(alias)
        stage = str(item.get("stage") or item.get("status") or "")
        stage_text = bt(*STAGE_LABELS[stage]) if stage in STAGE_LABELS else esc(stage)
        if item.get("kind") == "research":
            progress = (
                '<span class="num muted">—</span>'
                if hide_research_metrics
                else research_metric_list(item.get("metrics") or [])
            )
        else:
            bars = item.get("progress") or []
            progress = progress_bars(bars) if bars else '<span class="num muted">—</span>'
        updated = str(item.get("updated") or "")
        stale = " stale" if is_stale(updated) else ""
        rows.append(
            f'<article class="board-row" role="row" data-project="{esc(item.get("id") or alias)}">'
            f'<h3 class="board-name">{name}</h3>'
            f'<p class="board-stage">{stage_text}</p>'
            f'<div class="board-progress">{progress}</div>'
            f'<p class="board-updated{stale}"><span class="num">{esc(updated)}</span></p>'
            f'<p class="board-ci">{status_dot(str(item.get("ci") or "unknown"))}</p>'
            f"{performance_notes(item.get('metrics') or [])}</article>"
        )
    return f'<div class="board" role="table">{head}{"".join(rows)}</div>'


def section_progress_block(block: dict | None) -> str:
    """Section totals plus the project board. Empty when the snapshot has neither."""
    if not isinstance(block, dict):
        return ""
    metrics_html = [metric for metric in (block.get("metrics") or []) if metric_is_public(metric)]
    if not (metrics_html or block.get("progress") or block.get("streams")):
        return ""
    chunks = []
    note = data_as_of(block.get("updated"))
    if note:
        chunks.append(note)
    repeats = section_repeats_research(block)
    if metrics_html:
        chunks.append(research_metric_list(metrics_html) if repeats else metrics(metrics_html))
    if block.get("progress"):
        chunks.append(progress_bars(block["progress"]))
    board = project_board(block.get("streams") or [], hide_research_metrics=repeats)
    if board:
        chunks.append(board)
    return "".join(chunks)


def timeline(items: list[dict]) -> str:
    rows = []
    rank = {"done": 0, "active": 1, "planned": 2}
    for m in sorted(items, key=lambda item: (rank.get(item.get("status", "done"), 0), item.get("date", ""))):
        status = m.get("status", "done")
        en, zh = STATUS.get(status, STATUS["done"])
        rows.append(
            f'<li><span class="tl-date">{esc(m.get("date", ""))}</span><span class="tl-mark {esc(status)}" aria-hidden="true"></span>'
            f'<span>{L(m.get("label"))}</span><span class="tl-status">{bt(en, zh)}</span></li>'
        )
    return f'<ol class="timeline">{"".join(rows)}</ol>'


def streams(items: list[dict]) -> str:
    cards = []
    for s in items:
        status = s.get("status", "maintained")
        en, zh = STREAM_STATUS.get(status, STREAM_STATUS["maintained"])
        mets = "".join(
            f'<li><span>{L(m.get("label"))}</span><strong>{esc(m["value"])}</strong></li>'
            for m in s.get("metrics", []) if metric_is_public(m)
        )
        mets_html = f'<ul class="stream-metrics">{mets}</ul>' if mets else ""
        cards.append(
            f'<article class="stream"><h3>{L(s.get("label"))}</h3><p>{L(s.get("summary"))}</p>{mets_html}'
            f'<div class="stream-meta"><span>{bt(en, zh)}</span><span>{bt("Updated", "更新")} {esc(s.get("updated", ""))}</span></div></article>'
        )
    return f'<div class="streams">{"".join(cards)}</div>'


def snapshot_note(data: dict, generated: str) -> str:
    return (
        f'<p class="note">{bt("Snapshot of private repositories generated on", "私有仓库进度快照生成于")} {esc(generated)}'
        f'{bt("; latest repository update", "；仓库最近更新")} {esc(data.get("updated", ""))}. '
        + bt(
            "Only aggregate counts, stage status and dates are shown; repository names, code and results stay private.",
            "页面只展示汇总数字、阶段状态和日期；仓库名称、代码与结果均不公开。",
        )
        + "</p>"
    )


# ---------------------------------------------------------------- pages

def page_economics_2030(progress: dict | None = None) -> str:
    body = hero(
        bt("In development · Enlightenment Technologies", "编写中 · 因来明科技"),
        bi("Economics 2030<span class=\"sub\">Learning and Researching</span>", "经济学 2030<span class=\"sub\">学习与研究</span>"),
        bi(
            "A textbook for the economics of the coming decade: learned with data and code, and researched with the same tools that working economists use.",
            "一部面向未来十年的经济学教材：用数据和代码来学习，用职业经济学家实际使用的工具来研究。",
            "p",
        ),
        art=orrery(),
    )
    aim = (
        '<div class="prose">'
        + bi(
            "Economics is now an empirical and computational discipline. Most of what a student will be asked to do — read a policy debate, test a claim, build a forecast, judge a model — runs through data, code and the habits of replication. Economics 2030 is written for that reality.",
            "经济学已经是一门以实证和计算为基础的学科。学生将来要做的大部分事情——理解一场政策争论、检验一个论断、建立一个预测、评判一个模型——都离不开数据、代码和可复现的研究习惯。《经济学 2030》正是为此而写。",
            "p",
        )
        + bi(
            "Each chapter pairs a core idea with a real dataset, a reproducible exercise and a pointer to the current research frontier, so that learning the concept and doing research with it are the same activity.",
            "每一章把一个核心概念与一份真实数据、一个可复现的练习以及当前研究前沿的线索配在一起，让学会概念和用它做研究成为同一件事。",
            "p",
        )
        + "</div>"
    )
    tracks = (
        '<div class="cards two">'
        + '<article class="card">' + bt("Track I", "第一部分", "span", "kicker") + bt("Learning", "学习", "h3")
        + bi("Core micro, macro, econometrics and finance, taught through worked data examples and exercises that run in the browser or in Python.", "以数据实例讲授微观、宏观、计量与金融的核心内容，练习可以在浏览器或 Python 中直接运行。", "p")
        + '</article><article class="card">' + bt("Track II", "第二部分", "span", "kicker") + bt("Researching", "研究", "h3")
        + bi("Research design, causal inference and replication labs that draw on the papers catalogued in Research Bank.", "研究设计、因果推断与复现实验，素材来自研究库中收录的论文。", "p")
        + "</article></div>"
        + f'<p class="note">{bt("Draft outline; the structure may change as chapters are written.", "初步提纲，结构会随写作进展调整。")}</p>'
    )
    status = (
        bi("The book is in preparation. Chapters will be published on this page as they are drafted.", "教材正在编写中，各章完成初稿后会在本页陆续发布。", "p")
        + '<div class="links-row">'
        + f'<a href="../replications/">{bt("Research Bank →", "研究库 →")}</a>'
        + f'<a href="../courses/">{bt("Professional Courses →", "职业课程 →")}</a></div>'
    )
    body += section("I", "Aim", "宗旨", aim) + section("II", "Structure", "结构", tracks) + section("III", "Status", "进度", status)
    extra = section_progress_block((progress or {}).get("economics_2030"))
    if extra:
        body += section("IV", "Progress", "进度", extra)
    return page(depth=1, active="economics-2030", title_en="Economics 2030: Learning and Researching", title_zh="经济学 2030：学习与研究",
                description="Economics 2030: a forward-looking economics textbook for learning and research with data and code. In development.",
                body=body, path="economics-2030/")


def page_courses(progress: dict | None = None) -> str:
    body = hero(
        bt("In development", "筹备中"),
        bt("Professional Courses", "职业课程"),
        bi(
            "A career-oriented course series for students heading into economics, finance and quantitative roles: practical skills, real data, and the standards that employers check.",
            "面向经济、金融与量化岗位的就业导向系列课程：实用技能、真实数据，以及用人单位真正会检验的标准。",
            "p",
        ),
    )
    plan = [
        ("Data and programming for economics and finance", "经济金融数据与编程", "Python, SQL and reproducible workflows on real economic and market data.", "在真实经济与市场数据上使用 Python、SQL 和可复现的工作流程。"),
        ("Applied econometrics and causal inference", "应用计量与因果推断", "From regression to experiments and quasi-experiments, with the diagnostics a referee or a manager will ask for.", "从回归到实验与准实验设计，以及审稿人或主管会要求的各项诊断。"),
        ("Quantitative research and strategy replication", "量化研究与策略复现", "How to replicate a published strategy honestly: costs, look-ahead checks, out-of-sample discipline.", "如何诚实地复现一篇已发表的策略：交易成本、前视偏差检查和样本外纪律。"),
        ("Research communication", "研究表达", "Writing, charts and presentations that state findings with their limits.", "在写作、图表和演示中准确陈述结论及其边界。"),
    ]
    cards = "".join(
        f'<article class="card"><span class="kicker">{i:02d}</span>{bt(en, zh, "h3")}{bt(den, dzh, "p")}</article>'
        for i, (en, zh, den, dzh) in enumerate(plan, 1)
    )
    body += section("I", "Planned tracks", "课程方向",
                    f'<div class="cards two">{cards}</div><p class="note">{bt("Draft outline; course titles, order and format are not final.", "初步规划，课程名称、顺序与形式尚未确定。")}</p>')
    body += section("II", "Status", "进度",
                    bi("The series is being designed. Course pages, schedules and materials will appear here when the first course opens.", "系列课程正在设计中。首门课程开课时，课程页面、安排和资料会发布在这里。", "p")
                    + f'<div class="links-row"><a href="../economics-2030/">{bt("Economics 2030 →", "经济学 2030 →")}</a></div>')
    extra = section_progress_block((progress or {}).get("courses"))
    if extra:
        body += section("III", "Progress", "进度", extra)
    return page(depth=1, active="courses", title_en="Professional Courses", title_zh="职业课程",
                description="A career-oriented course series in economics, finance and quantitative research. In development.",
                body=body, path="courses/")


def page_research_bank(progress: dict) -> str:
    rb = progress.get("research_bank", {})
    body = hero(
        bt("Enlightenment Technologies · Replication programme", "因来明科技 · 论文复现项目"),
        bt("Research Bank", "研究库"),
        L(rb.get("summary"), "p") or bi(
            "Auditable replications of published research in economics and finance.", "经济学与金融学已发表研究的可审计复现。", "p"),
        art=star_chart(),
    )
    parts = ""
    stamp = data_as_of(rb.get("updated"))
    if rb.get("metrics"):
        parts += section("I", "Overview", "概览", stamp + metrics(rb["metrics"]) + snapshot_note(rb, progress.get("generated_at", "")))
        stamp = ""
    if rb.get("progress") or rb.get("streams"):
        parts += section("II", "Progress", "进度",
                         stamp
                         + (progress_bars(rb["progress"]) if rb.get("progress") else "")
                         + project_board(rb.get("streams") or [])
                         + f'<p class="note">{bt("Status labels follow each paper’s own review record. A completed main-conclusion review is not counted as a full replication.", "状态以每篇论文自身的审阅记录为准；主要结论审阅完成不计为全文复现。")}</p>')
    if rb.get("streams"):
        parts += section("III", "Replication streams", "复现方向",
                         bi("The bank’s research streams, including my own paper-replication repositories, described by scope rather than by name.",
                            "研究库的各个研究方向，包括我个人的论文复现仓库，按研究范围而非仓库名称列出。", "p", "sec-intro") + streams(rb["streams"]))
    if rb.get("milestones"):
        parts += section("IV", "Milestones", "里程碑", timeline(rb["milestones"]))
    return page(depth=1, active="research-bank", title_en="Research Bank", title_zh="研究库",
                description="Progress of the replication bank at Enlightenment Technologies and of Yang Xiao's paper-replication work, shown as aggregate counts and milestones.",
                body=body + parts, path="replications/")


def tq_head(no: str, en: str, zh: str, lead: str = "") -> str:
    lead_html = f"<p>{lead}</p>" if lead else ""
    return (
        f'<div class="tq-sec-head"><span class="tq-no">{esc(no)}</span><div class="tq-bar">'
        f'<h2 class="tq-title">{bt(en, zh)}</h2>{lead_html}</div></div>'
    )


def page_trove(progress: dict) -> str:
    tq = progress.get("trove_quant", {})
    generated = progress.get("generated_at", "")
    hero_html = (
        '<section class="tq-hero"><div class="wrap">'
        '<h1 class="tq-h1"><img class="tq-lockup" src="../assets/brand/trove/trove-lockup.png" width="1089" height="264" '
        'alt="崇文量化科技 Trove Applied Quant&amp;Tech" /></h1>'
        f'<p class="eyebrow">{bt("Founded 2021 · Founder: Yang Xiao", "2021 年创立 · 创始人：肖洋")}</p>'
        + (L(tq.get("summary"), "p", "lead") or bi(
            "A quantitative research group that turns published quantitative research into auditable, reproducible strategy code.",
            "一个把已发表的量化研究转化为可审计、可复现策略代码的量化研究团队。", "p", "lead"))
        + "</div></section>"
    )
    kpis = "".join(
        f'<div class="tq-kpi"><span class="tq-kpi-value">{esc(m["value"])}</span><span class="tq-kpi-label">{L(m.get("label"))}</span>'
        + (f'<span class="tq-kpi-detail">{L(m.get("detail"))}</span>' if m.get("detail") else "")
        + "</div>"
        for m in tq.get("metrics", [])
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(m["value"]))  # the date is in the snapshot note
    )
    sec1 = (
        f'<section class="tq-sec"><div class="wrap">{tq_head("01", "Overview", "概览")}'
        f'<div class="tq-kpis">{kpis}</div>'
        f'<p class="tq-note" style="margin-top:14px">{bt("Snapshot generated on", "快照生成于")} {esc(generated)}{bt("; latest repository update", "；仓库最近更新")} {esc(tq.get("updated", ""))}.</p>'
        f'{data_as_of(tq.get("updated"))}'
        f'{project_board(tq.get("streams") or [])}'
        "</div></section>"
    )
    families = tq.get("streams", [])
    counts = []
    for fam in families:
        value = next((m["value"] for m in fam.get("metrics", []) if str(m["value"]).replace(",", "").isdigit()), "0")
        counts.append(int(str(value).replace(",", "")))
    # All-zero counts (for example right after the first import) would divide by zero.
    top = max(counts, default=0) or 1
    bars = "".join(
        f'<li class="{"hi" if c == top and i == counts.index(top) else ""}"><span>{L(f.get("label"))}</span>'
        f'<span class="track"><span class="fill" style="width:{c / top * 100:.1f}%"></span></span><span class="val">{c}</span></li>'
        for i, (f, c) in enumerate(zip(families, counts))
    )
    cards = "".join(
        f'<article class="tq-card"><span class="tq-corner" aria-hidden="true"></span><h3>{L(f.get("label"))}</h3>'
        f'<p>{L(f.get("summary"))}</p><div class="tq-meta">'
        f'<span class="tq-status {esc(f.get("status", "maintained"))}">{bt(*STREAM_STATUS.get(f.get("status", "maintained"), STREAM_STATUS["maintained"]))}</span>'
        + "".join(f'<span>{L(m.get("label"))} <strong>{esc(m["value"])}</strong></span>' for m in f.get("metrics", []))
        + f'<span>{bt("Updated", "更新")} {esc(f.get("updated", ""))}</span></div></article>'
        for f in families
    )
    sec2 = (
        f'<section class="tq-sec"><div class="wrap">{tq_head("02", "Strategy families", "策略方向", bt("Repositories grouped by research family; counts only.", "按研究方向归类的仓库数量，仅列计数。"))}'
        f'<div class="tq-grid"><div class="tq-c7"><ul class="tq-bars">{bars}</ul>'
        f'<p class="tq-axis">{bt("Repositories per family", "各方向仓库数")}</p></div>'
        f'<div class="tq-c5"><p class="tq-note">{bt("Families are grouped from repository metadata. Archived repositories that were merged into the four asset-class collections are counted in the family they came from.", "研究方向依据仓库元数据归类。已合并进四个资产类别合集并归档的仓库，仍按其原有方向计数。")}</p></div></div>'
        f'<div class="tq-cards">{cards}</div></div></section>'
    )
    miles = "".join(
        f'<li><span class="d">{esc(m.get("date", ""))}</span><span>{L(m.get("label"))}</span>'
        f'<span class="tq-status {"active" if m.get("status") == "active" else "maintained" if m.get("status") == "done" else "paused"}">{bt(*STATUS.get(m.get("status", "done"), STATUS["done"]))}</span></li>'
        for m in sorted(tq.get("milestones", []), key=lambda x: ({"done": 0, "active": 1, "planned": 2}.get(x.get("status", "done"), 0), x.get("date", "")))
    )
    sec3 = f'<section class="tq-sec"><div class="wrap">{tq_head("03", "Milestones", "里程碑")}<ol class="tq-timeline">{miles}</ol></div></section>' if miles else ""
    sec4 = (
        f'<section class="tq-sec"><div class="wrap">{tq_head("04", "Disclosure", "披露说明")}'
        + bi(
            "Strategy code, parameters and results are private. This page reports only aggregate repository counts, stage status and dates, generated from the repositories themselves. Nothing here is investment advice or an offer of any product.",
            "策略代码、参数与结果均不公开。本页只报告由仓库本身生成的汇总数量、阶段状态和日期。本页内容不构成投资建议，也不构成任何产品的要约。",
            "p", "tq-note")
        + "</div></section>"
    )
    return page(depth=1, active="trove-quant", theme="trove", title_en="Trove Quant", title_zh="崇文量化科技",
                description="Trove Applied Quant&Tech: progress of a quantitative research group that turns published research into auditable strategy code.",
                body=hero_html + sec1 + sec2 + sec3 + sec4, path="trove-quant/")


def page_enlightenment(progress: dict) -> str:
    os_ = progress.get("finance_os", {})
    lead = bi(
        "Enlightenment Technologies builds research infrastructure for economics and finance. Its main build is a finance operating system that brings market data, factors, holdings disclosures, research search and one’s own strategies into a single engine.",
        "因来明科技为经济学与金融研究构建基础设施。核心产品是一套金融操作系统：把行情数据、因子、持仓披露、学术研究检索和使用者自己的策略整合进同一个引擎。",
        "p",
    )
    body = (
        '<section class="hero"><div class="wrap hero-grid no-art"><div>'
        f'<h1 class="et-h1">{ET_LOCKUP}</h1><p class="et-lockup-zh" lang="zh-Hans">因来明科技</p>'
        f'<p class="eyebrow">{bt("Founder: Yang Xiao · Sapere aude", "创始人：肖洋 · 敢于运用你的理智")}</p>'
        f'<div class="lead">{lead}</div></div></div></section>'
    )
    version = os_.get("version", "")
    sec1 = (
        f'<div class="sec-intro"><span class="kicker">{bt("Finance OS", "金融操作系统")} {esc(version)}</span>'
        + (L(os_.get("summary"), "p") or "")
        + "</div>"
        + data_as_of(os_.get("updated"))
        + (metrics(os_["metrics"]) if os_.get("metrics") else "")
        + (progress_bars(os_["progress"]) if os_.get("progress") else "")
        + project_board(os_.get("streams") or [])
        + snapshot_note(os_, progress.get("generated_at", ""))
    )
    parts = section("I", "Finance OS", "金融操作系统", sec1)
    numerals = iter(("II", "III", "IV", "V", "VI"))
    integration = strategy_integration_table(progress)
    if integration:
        parts += section(next(numerals), "Strategy integration", "策略集成", integration)
    caps = os_.get("capabilities", [])
    if caps:
        cards = "".join(
            f'<article class="card"><span class="kicker">{i:02d}</span><h3>{L(c.get("label"))}</h3><p>{L(c.get("summary"))}</p></article>'
            for i, c in enumerate(caps, 1)
        )
        parts += section(next(numerals), "Capabilities", "核心能力", f'<div class="cards">{cards}</div>')
    if os_.get("streams"):
        parts += section(next(numerals), "Modules", "功能板块",
                         bi("Platform sections and how many of their modules are ready.", "平台各板块及其已就绪的模块数量。", "p", "sec-intro") + streams(os_["streams"]))
    if os_.get("milestones"):
        parts += section(next(numerals), "Milestones", "里程碑", timeline(os_["milestones"]))
    parts += section(
        next(numerals), "Also at Enlightenment", "相关项目",
        bi("The organisation also runs <a href=\"../replications/\">Research Bank</a>, its programme of auditable replications in economics and finance.",
           "因来明科技同时运营<a href=\"../replications/\">研究库</a>，即经济学与金融学的可审计复现项目。", "p")
        + (f'<p class="note">{L(os_.get("disclaimer"))}</p>' if os_.get("disclaimer") else ""),
    )
    return page(depth=1, active="enlightenment", title_en="Enlightenment Technologies", title_zh="因来明科技",
                description="Enlightenment Technologies and the progress of its finance operating system for research and portfolio construction.",
                body=body + parts, path="enlightenment/")


def page_public_finance() -> str:
    fragment = (ROOT / "content" / "pages" / "public-finance.html").read_text(encoding="utf-8")
    trail = crumbs("../", [("research/", "Individual Research", "独立研究"), (None, "Public Finance", "公共财政")])
    fragment, count = re.subn(r'<div class="breadcrumbs">.*?</div>', trail, fragment, count=1, flags=re.S)
    if count != 1:
        raise SystemExit("public-finance fragment lost its breadcrumbs block")
    return page(depth=1, active="research", title_en="Public Finance: Tariffs as a Commodity Tax", title_zh="公共财政：作为商品税的关税",
                description="Tariffs as a commodity tax: who bore the 2018–2019 tariffs, and do prices come back down when a tariff is removed? Working paper and slides.",
                body=fragment, path="public-finance/")


def page_404() -> str:
    body = (
        '<section class="lost"><div class="wrap"><p class="eyebrow">404</p>'
        f'<h1>{bt("This page is not here.", "页面不存在。")}</h1>'
        + bi("It may have moved during the redesign. Start from one of the sections below.", "页面可能在改版中移动了位置，请从下面的版块重新进入。", "p", "lead")
        + '<div class="hero-actions">'
        + f'<a class="btn" href="/">{bt("Home", "主页")}</a><a class="btn-line" href="/research/">{bt("Individual Research", "独立研究")}</a>'
        + f'<a class="btn-line" href="/replications/">{bt("Research Bank", "研究库")}</a></div></div></section>'
    )
    return page(depth=0, prefix="/", active="", title_en="Page not found", title_zh="页面不存在",
                description="Page not found.", body=body, path="404.html", robots="noindex")


# ---------------------------------------------------------------- homepage (from content/profile.json)

def image_size(path: Path) -> tuple[int, int]:
    """Pixel width and height of a PNG or JPEG file (standard library only)."""
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    raise SystemExit(f"Cannot read image size: {path}")


def portrait(profile: dict) -> str:
    """The homepage photo named in content/profile.json, once the file is in the repository."""
    photo = profile.get("photo")
    if not photo or not (ROOT / photo["src"]).exists():
        return ""
    width, height = image_size(ROOT / photo["src"])
    return (f'<img class="portrait" src="{esc(photo["src"])}" alt="{esc(photo.get("alt", "Yang Xiao"))}" '
            f'width="{width}" height="{height}" />')


def page_home(profile: dict, progress: dict) -> str:
    p = ""
    def link(href: str) -> str:
        return href if re.match(r"^(https?:|mailto:|#)", href) else p + href

    contact = "".join(
        f'<a class="{"btn" if i == 0 else "btn-line"}" href="{esc(link(c["href"]))}">{L(c["label"])}</a>' for i, c in enumerate(profile.get("contact", []))
    )
    # English shows "Yang Xiao 肖洋"; Chinese shows 肖洋 alone.
    name = '<span lang="en">Yang Xiao</span><span class="both name-zh" lang="zh-Hans">肖洋</span>'
    body = hero(L(profile["eyebrow"]), name, L(profile["lead"], "p"), contact, portrait(profile))
    body += overview_line(progress)
    about = '<div class="prose">' + "".join(L(par, "p") for par in profile.get("about", [])) + "</div>"
    if profile.get("fields"):
        about += '<p class="note">' + L(profile["fields"]) + "</p>"
    body += section("I", "About", "简介", about)
    directory = [
        ("economics-2030/", "Economics 2030", "经济学 2030", "A forward-looking economics textbook for learning and research.", "面向未来的经济学教材，兼顾学习与研究。", ("In development", "编写中")),
        ("courses/", "Professional Courses", "职业课程", "A career-oriented course series in economics, finance and quant.", "面向就业的经济、金融与量化系列课程。", ("In development", "筹备中")),
        ("replications/", "Research Bank", "研究库", "Auditable replications at Enlightenment Technologies and my replication repositories.", "因来明科技的可审计复现项目与我的论文复现仓库。", ("Snapshot " + progress.get("generated_at", ""), "快照 " + progress.get("generated_at", ""))),
        ("research/", "Individual Research", "独立研究", "Eight empirical studies, a public-finance working paper, and an October 2026 out-of-sample record (archived, through 2026-10-28).", "八项实证研究、一篇公共财政工作论文，以及 2026 年 10 月样本外记录（已归档，截至 2026-10-28）。", ("8 studies · 1 working paper", "8 项研究 · 1 篇工作论文")),
        ("trove-quant/", "Trove Quant", "崇文量化", "Trove Applied Quant&Tech, the quantitative research group I founded in 2021.", "崇文量化科技，我于 2021 年创立的量化研究团队。", ("Founder", "创始人")),
        ("enlightenment/", "Enlightenment Technologies", "因来明科技", "Research infrastructure for economics and finance, including a finance operating system.", "经济与金融研究基础设施，包括一套金融操作系统。", ("Founder", "创始人")),
    ]
    rows = []
    for i, (href, en, zh, den, dzh, status) in enumerate(directory, 1):
        block = progress.get(DIRECTORY_SECTIONS[href])
        updated = block.get("updated") if isinstance(block, dict) else None
        rows.append(
            f'<a class="dir-item" href="{p}{href}"><span class="dir-no">{i:02d}</span><span>{bt(en, zh, "h3")}{bt(den, dzh, "p")}'
            f'<span class="dir-status">{bt(*status)}</span>{data_as_of(updated, "span")}</span></a>'
        )
    items = "".join(rows)
    body += section("II", "Sections", "版块", f'<div class="dir">{items}</div>')
    numerals = iter(("III", "IV", "V", "VI", "VII", "VIII"))
    integration = strategy_integration_table(progress)
    if integration:
        body += section(next(numerals), "Strategy integration", "策略集成", integration)

    def cv(entries):
        rows = []
        for e in entries:
            org = f'<p class="cv-org">{L(e["org"])}</p>' if e.get("org") else ""
            text = f"<p>{L(e['text'])}</p>" if e.get("text") else ""
            if e.get("courses"):
                # Course code and name in two aligned columns.
                text += '<ul class="course-list">' + "".join(
                    f'<li><span class="course-code">{esc(k["code"])}</span>{L(k["name"], "span", "course-name")}</li>'
                    for k in e["courses"]) + "</ul>"
            rows.append(f'<li><span class="cv-when">{L(e["when"]) if isinstance(e.get("when"), dict) else esc(e.get("when", ""))}</span><div class="cv-what"><h3>{L(e["title"])}</h3>{org}{text}</div></li>')
        return f'<ul class="cv-list">{"".join(rows)}</ul>'

    for key, en, zh in (("education", "Education", "教育"), ("experience", "Experience", "经历"), ("teaching", "Teaching", "教学")):
        if profile.get(key):
            body += section(next(numerals), en, zh, cv(profile[key]))
    if profile.get("skills"):
        rows = "".join(
            f'<li><span class="cv-when">{L(s["label"])}</span><div class="cv-what"><p>{L(s["value"]) if isinstance(s["value"], dict) else esc(s["value"])}</p></div></li>'
            for s in profile["skills"]
        )
        body += section(next(numerals), "Skills", "技能", f'<ul class="cv-list">{rows}</ul>')
    return page(depth=0, active="home", title_en="Yang Xiao", title_zh="肖洋",
                description="Yang Xiao: economics and quantitative research — Economics 2030, Professional Courses, Research Bank, Individual Research, Trove Quant and Enlightenment Technologies.",
                body=body, path="")


# ---------------------------------------------------------------- driver

def outputs() -> dict[Path, str]:
    progress = load_progress()
    out = {
        ROOT / "economics-2030" / "index.html": page_economics_2030(progress),
        ROOT / "courses" / "index.html": page_courses(progress),
        ROOT / "replications" / "index.html": page_research_bank(progress),
        ROOT / "trove-quant" / "index.html": page_trove(progress),
        ROOT / "enlightenment" / "index.html": page_enlightenment(progress),
        ROOT / "public-finance" / "index.html": page_public_finance(),
        ROOT / "404.html": page_404(),
    }
    out[ROOT / "index.html"] = page_home(json.loads(PROFILE_PATH.read_text(encoding="utf-8")), progress)
    return out


def build(check: bool = False) -> int:
    changed = 0
    for path, content in outputs().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        if check:
            raise SystemExit(f"Generated page is stale: {path.relative_to(ROOT)}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        changed += 1
    print(f"pages-ok changed={changed}")
    return changed


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if generated pages are stale.")
    args = parser.parse_args()
    build(args.check)
