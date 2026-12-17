#!/usr/bin/env python3
"""Map a progress_public.v1 file onto the homepage progress document.

Named projects live in public[]. Unnamed totals live in aggregate[]. A hidden
project is dropped and is not counted. An aggregate row adds to the section
totals and never becomes its own row.

config/progress_public_template.json supplies the count rules, the progress
rules and optional display names. When a section's entries list is empty, every
non-hidden public alias becomes a project row and the alias is the display
name. A non-empty entries list is an allow-list: only those aliases are
published, an entry marked aggregate contributes counts only, and the entry
label replaces the alias. An alias left off a non-empty allow-list is omitted
and is not counted.

Curated copy already stored in the output file is kept when this import would
otherwise clear it. That covers section summaries, milestones, finance_os
capability cards and the disclaimer, plus metrics, progress bars and project
rows when the public file contributed none.

Mapping
-------
progress_public.v1                         homepage assets/data/progress.json
schema == enlightenment.progress_public.v1   (checked, not copied)
generated_at                               generated_at, the YYYY-MM-DD prefix
sections[].id                              the same top-level key

Section ids, in collector order:
    research_bank, trove_quant, individual_research, finance_os,
    economics_2030, courses

Each homepage section keeps the existing shape: updated, summary, metrics,
progress, milestones, streams. finance_os also has version, capabilities and
disclaimer. Version comes from the template. Summary, capabilities and
disclaimer stay as curated on the previous snapshot when that snapshot has them.

public[] item                              one stream
    public_alias                           default id and display name; also
                                           stored as stream alias
    as_of                                  stream updated; the section updated
                                           is the latest included as_of
    stage                                  stream stage, and status via STAGE_STATUS
    ci                                     pass, fail, pending or unknown
    counts                                 stream metrics chosen by the template,
                                           and the stream progress bars
    metrics                                copied when the project is research
                                           (type is research, or both count
                                           groups are zero and metrics exist);
                                           otherwise leak-checked and not copied
    type                                   optional; only "research" changes
                                           which metrics the page shows
    performance.segments                   extra stream metrics
        live and paper                     annualized return, Sharpe, drawdown
        backtest and post-publication      the template's performance list,
                                           never benchmark, costs or nav
aggregate[]                                section counts only; no stream
visibility hidden, on a public item        dropped, and not counted
visibility aggregate, on a public item     counted, and not a stream
an alias missing from a non-empty allow-list
                                           dropped, and not counted

Counts from included public items and from aggregate rows are summed for the
section metrics and progress bars. Missing count fields are an error; this
script does not fill them with zero.

The public-derived document is checked with build_progress_snapshot.validate_schema,
validate_section and assert_no_leaks, and with the hashed-name list. Curated
fields copied from the previous snapshot are checked again for structure and
for hashed names. They are not run through the holdings filter: the published
snapshot already describes public filings in those words.

    python scripts/import_public_progress.py PATH --output SOMEWHERE

The default output is assets/data/progress.json. The refresh workflow does not
call this script when the public file is missing.
"""

from __future__ import annotations

import hashlib
import argparse
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from build_progress_snapshot import (
    DATE_RE,
    looks_like_path,
    STREAM_STATUSES,
    TOKEN_LIKE_RE,
    SnapshotError,
    assert_no_leaks,
    check_bilingual,
    validate_schema,
    validate_section,
)
from forbidden_names import line_hits, load_hashes

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = ROOT / "config" / "progress_public_template.json"
DEFAULT_HASHES = ROOT / "config" / "forbidden_name_hashes.txt"
DEFAULT_OUTPUT = ROOT / "assets" / "data" / "progress.json"
PUBLIC_SCHEMA = "enlightenment.progress_public.v1"
TEMPLATE_SCHEMA = "homepage.progress_template.v1"

# Same ids and order as the public collector.
SECTION_ORDER = (
    "research_bank",
    "trove_quant",
    "individual_research",
    "finance_os",
    "economics_2030",
    "courses",
)

STAGE_STATUS = {
    "build": "active",
    "replicating": "active",
    "validating": "active",
    "paper_trading": "active",
    "live": "active",
    "maintained": "maintained",
    "paused": "paused",
}

REPLICATION_FIELDS = (
    "catalogued",
    "queued",
    "in_progress",
    "reproduced",
    "verified",
    "failed",
    "not_reproducible",
)
STRATEGY_FIELDS = ("total", "backtested", "oos_validated", "paper_trading", "live")
COUNT_GROUPS = {"replication": REPLICATION_FIELDS, "strategy": STRATEGY_FIELDS}

# Live and paper keep only these three. Volatility, turnover, benchmark and costs stay out.
LIVE_PAPER_FIELDS = ("annualized_return", "sharpe", "max_drawdown")
RESEARCH_PERFORMANCE_FIELDS = LIVE_PAPER_FIELDS + ("volatility", "turnover")
PERCENT_FIELDS = {"annualized_return", "max_drawdown", "volatility"}
PERFORMANCE_LABELS = {
    "annualized_return": {"en": "Annualized return", "zh": "年化收益"},
    "sharpe": {"en": "Sharpe ratio", "zh": "夏普比率"},
    "max_drawdown": {"en": "Maximum drawdown", "zh": "最大回撤"},
    "volatility": {"en": "Annualized volatility", "zh": "年化波动"},
    "turnover": {"en": "Annualized turnover", "zh": "年化换手"},
}
KIND_LABELS = {
    "backtest": {"en": "Backtest", "zh": "回测"},
    "oos_post_publication": {"en": "Post-publication out of sample", "zh": "发表后样本外"},
    "paper": {"en": "Paper trading", "zh": "模拟盘"},
    "live": {"en": "Live trading", "zh": "实盘"},
}
ID_RE = re.compile(r"^[a-z][a-z0-9-]{0,63}$")
CI_STATES = {"pass", "fail", "pending", "unknown"}

# Keys that would publish money, holdings or orders. Known performance keys such as
# "costs" are not in this set: they are stripped, and an amount-like key is refused.
MONEY_KEYS = {
    "amount", "amounts", "capital", "capital_base", "nav", "nav_ref", "aum",
    "notional", "pnl", "balance", "cash",
}
HOLDING_KEYS = {"holdings", "positions", "qty", "quantity", "shares"}
ORDER_KEYS = {"order", "orders", "target_qty"}

MONEY_RE = re.compile(
    r"(?:\$|¥|￥)\s*\d"
    r"|\d[\d,]*(?:\.\d+)?\s*(?:元|万元|亿元|美元|美金|港币|块钱)"
    r"|\b(?:USD|CNY|HKD|EUR|USDT)\s*\d"
    r"|\d[\d,]*(?:\.\d+)?\s*(?:USD|CNY|HKD|EUR|USDT)\b"
)
HOLDINGS_RE = re.compile(
    r"持仓|仓位|限价|capital_base|target_qty|\bholdings\b|\bpositions\b",
    re.IGNORECASE,
)
# "Order flow" / 订单流 is a market-microstructure research topic, not a trade order.
ORDER_RE = re.compile(r"订单(?!流)|委托|(?<![A-Za-z])orders?(?![A-Za-z])(?!\s*-?\s*flow)", re.IGNORECASE)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
WINDOWS_PATH_RE = re.compile(r"[A-Za-z]:\\|/(?:Users|home|tmp|private)/")
NORMALIZED_MIN_LENGTH = 4


class ProgressImportError(RuntimeError):
    """Import refused. The message is a category, not the offending text."""


def format_count(value: int) -> str:
    return f"{value:,}"


def format_decimal(value: float) -> str:
    number = Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return format(number, "f").rstrip("0").rstrip(".")


def format_percent(value: float) -> str:
    number = (Decimal(str(value)) * Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(number, "f").rstrip("0").rstrip(".") + "%"


def as_date(value: Any, what: str) -> str:
    if not isinstance(value, str):
        raise ProgressImportError(f"{what} is not a date")
    head = value[:10]
    if not DATE_RE.match(head):
        raise ProgressImportError(f"{what} is not a date")
    if len(value) > 10 and value[10] not in "T ":
        raise ProgressImportError(f"{what} is not a date")
    return head


def require_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ProgressImportError("counts do not match the public schema")
    return value


def parse_counts(raw: Any) -> dict[str, dict[str, int]]:
    if not isinstance(raw, dict) or set(raw) != set(COUNT_GROUPS):
        raise ProgressImportError("counts do not match the public schema")
    parsed: dict[str, dict[str, int]] = {}
    for group, fields in COUNT_GROUPS.items():
        block = raw[group]
        if not isinstance(block, dict) or set(block) != set(fields):
            raise ProgressImportError("counts do not match the public schema")
        parsed[group] = {field: require_int(block[field]) for field in fields}
    replication = parsed["replication"]
    if replication["verified"] > replication["reproduced"]:
        raise ProgressImportError("counts are inconsistent")
    strategy = parsed["strategy"]
    funnel = [strategy[field] for field in reversed(STRATEGY_FIELDS)]
    if any(left > right for left, right in zip(funnel, funnel[1:])):
        raise ProgressImportError("counts are inconsistent")
    return parsed


def add_counts(total: dict[str, dict[str, int]], extra: dict[str, dict[str, int]]) -> None:
    for group, fields in COUNT_GROUPS.items():
        for field in fields:
            total[group][field] += extra[group][field]


def empty_counts() -> dict[str, dict[str, int]]:
    return {group: {field: 0 for field in fields} for group, fields in COUNT_GROUPS.items()}


def lookup_count(counts: dict[str, dict[str, int]], path: list) -> int:
    if not (isinstance(path, list) and len(path) == 2 and path[0] in COUNT_GROUPS and path[1] in COUNT_GROUPS[path[0]]):
        raise ProgressImportError("template count path is invalid")
    return counts[path[0]][path[1]]


def bilingual_pair(value: Any, what: str) -> dict[str, str]:
    try:
        check_bilingual(value, what)
    except SnapshotError as exc:
        raise ProgressImportError(str(exc)) from exc
    return {"en": value["en"], "zh": value["zh"]}


def leak_category(text: str) -> str | None:
    if MONEY_RE.search(text) or HOLDINGS_RE.search(text):
        return "money_or_holdings"
    if ORDER_RE.search(text):
        return "order"
    if EMAIL_RE.search(text):
        return "email"
    if WINDOWS_PATH_RE.search(text) or looks_like_path(text):
        return "path"
    if TOKEN_LIKE_RE.search(text):
        return "token"
    if "://" in text or "github.com/" in text.lower():
        return "url"
    return None


def assert_clean(node: Any, hashes: set[str]) -> None:
    """Refuse money, holdings, orders, mail, paths, tokens, URLs and hashed names."""
    if isinstance(node, dict):
        for key, value in node.items():
            if not isinstance(key, str):
                raise ProgressImportError("invalid document")
            lowered = key.lower()
            if lowered in MONEY_KEYS or lowered in HOLDING_KEYS:
                raise ProgressImportError("leak: money_or_holdings")
            if lowered in ORDER_KEYS:
                raise ProgressImportError("leak: order")
            if line_hits(key, hashes):
                raise ProgressImportError("leak: private_name")
            assert_clean(value, hashes)
        return
    if isinstance(node, list):
        for item in node:
            assert_clean(item, hashes)
        return
    if isinstance(node, str):
        if line_hits(node, hashes):
            raise ProgressImportError("leak: private_name")
        category = leak_category(node)
        if category:
            raise ProgressImportError(f"leak: {category}")


def assert_text_clean(text: str, hashes: set[str]) -> None:
    for line in text.splitlines():
        if line_hits(line, hashes):
            raise ProgressImportError("leak: private_name")
        category = leak_category(line)
        if category:
            raise ProgressImportError(f"leak: {category}")


def safe_snapshot_error(exc: SnapshotError) -> str:
    message = str(exc)
    if message.startswith("a path-like"):
        return "leak: path"
    if "token-like" in message:
        return "leak: token"
    if "URL" in message:
        return "leak: url"
    if "private" in message:
        return "leak: private_name"
    return message


def counts_all_zero(counts: dict[str, dict[str, int]]) -> bool:
    return all(value == 0 for group in counts.values() for value in group.values())


def is_research_item(item: dict, counts: dict[str, dict[str, int]]) -> bool:
    """A research project shows its own metrics instead of the eight count cells.

    The public file may say type=research. When that field is absent, a project
    whose replication and strategy counts are all zero and which carries its own
    metrics is treated the same way. Those eight cells would otherwise be zeros.
    """
    kind = item.get("type")
    metrics = item.get("metrics")
    has_metrics = isinstance(metrics, list) and len(metrics) > 0
    if kind == "research":
        return True
    if kind is not None:
        return False
    return counts_all_zero(counts) and has_metrics


def format_public_metrics(raw: Any) -> list[dict]:
    """Copy a research project's own metrics. Counts, ratios and short text only."""
    if not isinstance(raw, list):
        raise ProgressImportError("research metrics are invalid")
    metrics = []
    for row in raw:
        if not isinstance(row, dict) or set(row) != {"key", "label", "unit", "value"}:
            raise ProgressImportError("research metrics are invalid")
        if not isinstance(row["key"], str) or not row["key"].strip():
            raise ProgressImportError("research metrics are invalid")
        label = bilingual_pair(row["label"], "metric.label")
        unit = row["unit"]
        value = row["value"]
        if unit == "count":
            shown = format_count(require_int(value))
        elif unit == "ratio":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ProgressImportError("research metrics are invalid")
            shown = format_percent(float(value))
        elif unit == "text":
            if not isinstance(value, str) or not value.strip():
                raise ProgressImportError("research metrics are invalid")
            shown = value.strip()
        else:
            raise ProgressImportError("research metrics are invalid")
        metrics.append({"label": label, "value": shown})
    return metrics


def metric_from_template(spec: dict, counts: dict[str, dict[str, int]]) -> dict:
    if not isinstance(spec, dict) or "count" not in spec or "label" not in spec:
        raise ProgressImportError("template metric is invalid")
    extra = set(spec) - {"count", "label", "detail"}
    if extra:
        raise ProgressImportError("template metric is invalid")
    metric = {
        "label": bilingual_pair(spec["label"], "metric.label"),
        "value": format_count(lookup_count(counts, spec["count"])),
    }
    if "detail" in spec:
        metric["detail"] = bilingual_pair(spec["detail"], "metric.detail")
    return metric


def progress_from_template(spec: dict, counts: dict[str, dict[str, int]]) -> dict | None:
    if not isinstance(spec, dict) or set(spec) != {"done", "total", "label", "unit"}:
        raise ProgressImportError("template progress rule is invalid")
    done = lookup_count(counts, spec["done"])
    total = lookup_count(counts, spec["total"])
    if total == 0:
        return None
    if done > total:
        raise ProgressImportError("counts are inconsistent")
    return {
        "done": done,
        "label": bilingual_pair(spec["label"], "progress.label"),
        "total": total,
        "unit": bilingual_pair(spec["unit"], "progress.unit"),
    }


def performance_metrics(segment: dict, allowed: list[str]) -> list[dict]:
    if not isinstance(segment, dict):
        raise ProgressImportError("performance segment is incomplete")
    kind = segment.get("kind")
    if kind not in KIND_LABELS:
        raise ProgressImportError("performance segment is incomplete")
    interval = segment.get("interval")
    if not isinstance(interval, dict):
        raise ProgressImportError("performance segment is incomplete")
    start = as_date(interval.get("start"), "performance start")
    end = as_date(interval.get("end"), "performance end")
    if start > end:
        raise ProgressImportError("performance segment is incomplete")
    if kind in ("live", "paper"):
        fields = [name for name in allowed if name in LIVE_PAPER_FIELDS]
    else:
        fields = [name for name in allowed if name in RESEARCH_PERFORMANCE_FIELDS]
    labels = KIND_LABELS[kind]
    detail = {
        "en": f"{labels['en']}, {start} to {end}",
        "zh": f"{labels['zh']}，{start} 至 {end}",
    }
    metrics = []
    for name in fields:
        if name not in segment:
            continue
        value = segment[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ProgressImportError("performance segment is incomplete")
        shown = format_percent(value) if name in PERCENT_FIELDS else format_decimal(value)
        metrics.append({
            "detail": detail,
            "label": dict(PERFORMANCE_LABELS[name]),
            "value": shown,
        })
    return metrics


CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
UNNAMED_LABEL_EN = "Unnamed project"


def load_alias_labels(raw: Any) -> dict[str, dict]:
    """Optional English (and Chinese) names for public aliases. A label map, not an allow-list."""
    if not isinstance(raw, dict):
        raise ProgressImportError("template alias labels are invalid")
    labels: dict[str, dict] = {}
    for alias, pair in raw.items():
        if not isinstance(alias, str) or not alias.strip():
            raise ProgressImportError("template alias labels are invalid")
        label = bilingual_pair(pair, "alias_labels")
        if CJK_RE.search(label["en"]):
            raise ProgressImportError("template alias label en has Chinese text")
        labels[alias] = label
    return labels


def alias_label(alias: str, labels: dict[str, dict]) -> dict:
    if alias in labels:
        return labels[alias]
    if CJK_RE.search(alias):
        return {"en": UNNAMED_LABEL_EN, "zh": alias}
    return {"en": alias, "zh": alias}


def load_template(template: dict) -> dict[str, dict]:
    if not isinstance(template, dict) or template.get("schema") != TEMPLATE_SCHEMA:
        raise ProgressImportError("template schema is not homepage.progress_template.v1")
    shared_metrics = template.get("count_metrics", [])
    shared_progress = template.get("progress", [])
    shared_performance = template.get("performance_fields", list(LIVE_PAPER_FIELDS))
    if not isinstance(shared_metrics, list) or not isinstance(shared_progress, list):
        raise ProgressImportError("template metrics are invalid")
    if not isinstance(shared_performance, list) or any(name not in PERFORMANCE_LABELS for name in shared_performance):
        raise ProgressImportError("template performance fields are invalid")
    sections = template.get("sections")
    if not isinstance(sections, list):
        raise ProgressImportError("template sections are invalid")
    alias_labels = load_alias_labels(template.get("alias_labels", {}))
    by_id: dict[str, dict] = {}
    for section in sections:
        if not isinstance(section, dict) or section.get("id") not in SECTION_ORDER:
            raise ProgressImportError("template section id is not one of the public sections")
        section_id = section["id"]
        if section_id in by_id:
            raise ProgressImportError("template section id is repeated")
        summary = bilingual_pair(section.get("summary"), f"{section_id}.summary")
        entries = section.get("entries", [])
        if not isinstance(entries, list):
            raise ProgressImportError("template entries are invalid")
        normalized_entries = []
        seen_alias: set[str] = set()
        seen_id: set[str] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                raise ProgressImportError("template entry is invalid")
            alias = entry.get("alias")
            stream_id = entry.get("id")
            visibility = entry.get("visibility")
            if not isinstance(alias, str) or not alias.strip():
                raise ProgressImportError("template entry is invalid")
            if not isinstance(stream_id, str) or not ID_RE.match(stream_id):
                raise ProgressImportError("template entry is invalid")
            if visibility not in ("public", "aggregate"):
                raise ProgressImportError("template entry is invalid")
            if alias in seen_alias or stream_id in seen_id:
                raise ProgressImportError("template entry is repeated")
            seen_alias.add(alias)
            seen_id.add(stream_id)
            performance = entry.get("performance", section.get("performance_fields", shared_performance))
            if not isinstance(performance, list) or any(name not in PERFORMANCE_LABELS for name in performance):
                raise ProgressImportError("template performance fields are invalid")
            metrics = entry.get("metrics", section.get("metrics", shared_metrics))
            if not isinstance(metrics, list):
                raise ProgressImportError("template metrics are invalid")
            normalized_entries.append({
                "alias": alias,
                "id": stream_id,
                "label": bilingual_pair(entry.get("label"), "entry.label"),
                "metrics": metrics,
                "performance": performance,
                "summary": bilingual_pair(entry.get("summary"), "entry.summary"),
                "visibility": visibility,
            })
        record = {
            "alias_labels": alias_labels,
            "entries": normalized_entries,
            "id": section_id,
            "metrics": section.get("metrics", shared_metrics),
            "milestones": section.get("milestones", []),
            "progress": section.get("progress", shared_progress),
            "summary": summary,
        }
        performance = section.get("performance_fields", shared_performance)
        if not isinstance(performance, list) or any(name not in PERFORMANCE_LABELS for name in performance):
            raise ProgressImportError("template performance fields are invalid")
        record["performance"] = list(performance)
        if not isinstance(record["metrics"], list) or not isinstance(record["progress"], list):
            raise ProgressImportError("template metrics are invalid")
        if not isinstance(record["milestones"], list):
            raise ProgressImportError("template milestones are invalid")
        if section_id == "finance_os":
            version = section.get("version")
            if not isinstance(version, str) or not version.strip():
                raise ProgressImportError("finance_os template needs a version")
            record["version"] = version.strip()
            record["disclaimer"] = bilingual_pair(section.get("disclaimer"), "finance_os.disclaimer")
            capabilities = section.get("capabilities", [])
            if not isinstance(capabilities, list):
                raise ProgressImportError("capabilities must be a list")
            record["capabilities"] = capabilities
        by_id[section_id] = record
    if set(by_id) != set(SECTION_ORDER):
        raise ProgressImportError("template is missing a public section")
    return by_id


def render_milestones(specs: list) -> list[dict]:
    milestones = []
    for spec in specs:
        if not isinstance(spec, dict) or set(spec) != {"date", "status", "label"}:
            raise ProgressImportError("template milestone is invalid")
        if spec["status"] not in {"done", "active", "planned"} or not isinstance(spec.get("date"), str) or not DATE_RE.match(spec["date"]):
            raise ProgressImportError("template milestone is invalid")
        milestones.append({
            "date": spec["date"],
            "label": bilingual_pair(spec["label"], "milestone.label"),
            "status": spec["status"],
        })
    return milestones


def public_items_by_alias(items: list) -> dict[str, dict]:
    found: dict[str, dict] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ProgressImportError("public item is invalid")
        allowed = {"public_alias", "as_of", "stage", "counts", "metrics", "performance", "visibility", "ci", "type"}
        if not set(item) <= allowed or "public_alias" not in item:
            raise ProgressImportError("public item is invalid")
        if "type" in item and item["type"] not in ("research", "strategy", "replication"):
            raise ProgressImportError("public item is invalid")
        alias = item["public_alias"]
        if not isinstance(alias, str) or not alias.strip() or alias in found:
            raise ProgressImportError("public item is invalid")
        found[alias] = item
    return found


def ci_value(item: dict) -> str:
    if "ci" not in item:
        return "unknown"
    value = item.get("ci")
    if value not in CI_STATES:
        raise ProgressImportError("public item is invalid")
    return value


ALIAS_MAX = 80


def entry_id(alias: str) -> str:
    """Page anchor for an alias. Slug aliases are used as they are; display names get a stable short hash."""
    if ID_RE.match(alias):
        return alias
    return "p-" + hashlib.sha256(alias.encode("utf-8")).hexdigest()[:10]


def default_entries(template_section: dict, by_alias: dict[str, dict]) -> list[dict]:
    """One row per public alias, used when the template names no entries."""
    entries = []
    for alias, item in by_alias.items():
        visibility = item.get("visibility") or "public"
        if visibility == "hidden":
            continue
        if visibility not in ("public", "aggregate"):
            raise ProgressImportError("public item is invalid")
        if not isinstance(alias, str) or not alias.strip() or len(alias) > ALIAS_MAX:
            raise ProgressImportError("public alias is not a valid name")
        entries.append({
            "alias": alias,
            "id": entry_id(alias),
            "label": alias_label(alias, template_section.get("alias_labels", {})),
            "metrics": template_section["metrics"],
            "performance": template_section["performance"],
            "summary": {
                "en": "Public counts and stage for this project.",
                "zh": "该项目公开的计数与阶段。",
            },
            "visibility": "aggregate" if visibility == "aggregate" else "public",
        })
    return entries


def stream_from_item(entry: dict, item: dict, *, research: bool = False) -> dict:
    stage = item.get("stage")
    if stage not in STAGE_STATUS or STAGE_STATUS[stage] not in STREAM_STATUSES:
        raise ProgressImportError("public item stage is invalid")
    counts = parse_counts(item.get("counts"))
    # Research projects publish their own metrics. The eight count cells are all
    # zero for those projects and would hide the target and hit-rate figures.
    if research:
        metrics = format_public_metrics(item.get("metrics"))
    else:
        metrics = [metric_from_template(spec, counts) for spec in entry["metrics"]]
    performance = item.get("performance")
    if performance is not None:
        if not isinstance(performance, dict):
            raise ProgressImportError("performance segment is incomplete")
        # as_of is accepted and leak-checked. Segment dates are what the page shows.
        if "as_of" in performance:
            as_date(performance.get("as_of"), "performance as_of")
        segments = performance.get("segments")
        if not isinstance(segments, list):
            raise ProgressImportError("performance segment is incomplete")
        allowed_keys = {"as_of", "segments"}
        if not set(performance) <= allowed_keys:
            raise ProgressImportError("performance segment is incomplete")
        for segment in segments:
            if isinstance(segment, dict):
                # Drop anything outside the published performance shape before display.
                extra = set(segment) - {
                    "kind", "label", "interval", "benchmark", "costs", "public_fields",
                    *RESEARCH_PERFORMANCE_FIELDS,
                }
                if extra:
                    raise ProgressImportError("performance segment is incomplete")
            metrics.extend(performance_metrics(segment, entry["performance"]))
    result = {
        "id": entry["id"],
        "label": entry["label"],
        "metrics": metrics,
        "status": STAGE_STATUS[stage],
        "summary": entry["summary"],
        "updated": as_date(item.get("as_of"), "as_of"),
    }
    if research and result["summary"]["en"] == "Public counts and stage for this project.":
        result["summary"] = {
            "en": "Public metrics for this research project.",
            "zh": "该研究项目的公开指标。",
        }
    return result


def build_section(section_id: str, source: dict | None, template_section: dict, generated_on: str) -> dict:
    public_raw: list = []
    aggregate_raw: list = []
    if source is not None:
        if not isinstance(source, dict) or set(source) != {"id", "public", "aggregate"}:
            raise ProgressImportError("public section is invalid")
        if source.get("id") != section_id:
            raise ProgressImportError("public section is invalid")
        public_raw = source.get("public")
        aggregate_raw = source.get("aggregate")
        if not isinstance(public_raw, list) or not isinstance(aggregate_raw, list):
            raise ProgressImportError("public section is invalid")
    by_alias = public_items_by_alias(public_raw)
    counted: list[dict[str, dict[str, int]]] = []
    for row in aggregate_raw:
        if not isinstance(row, dict) or set(row) != {"counts"}:
            raise ProgressImportError("aggregate item must contain only counts")
        counted.append(parse_counts(row["counts"]))
    included: list[tuple[dict, dict]] = []
    # An empty template list publishes every non-hidden public alias. A non-empty
    # list remains an allow-list, and its labels replace those aliases.
    entries = template_section["entries"] or default_entries(template_section, by_alias)
    for entry in entries:
        item = by_alias.get(entry["alias"])
        if item is None or item.get("visibility") == "hidden":
            continue
        if item.get("visibility") not in (None, "public", "aggregate"):
            raise ProgressImportError("public item is invalid")
        included.append((entry, item))
    streams = []
    included_dates: list[str] = []
    research_streams: list[dict] = []
    for entry, item in included:
        # Hidden items never reach this loop. With a non-empty allow-list, an
        # alias the template does not name does not reach it either.
        counts = parse_counts(item.get("counts"))
        research = is_research_item(item, counts)
        # A research project's eight count cells are zeros. Leave them out of
        # the section total so the grid can show targets and hit rate instead.
        if not research:
            counted.append(counts)
        included_dates.append(as_date(item.get("as_of"), "as_of"))
        if item.get("stage") not in STAGE_STATUS:
            raise ProgressImportError("public item stage is invalid")
        # The template can fold a named alias into the total. A public-file
        # aggregate mark does the same, even when a template entry says public.
        if item.get("visibility") == "aggregate" or entry["visibility"] != "public":
            continue
        stream = stream_from_item(entry, item, research=research)
        stream["alias"] = entry["alias"]
        stream["stage"] = item.get("stage")
        stream["ci"] = ci_value(item)
        if research:
            stream["kind"] = "research"
            stream["progress"] = []
            research_streams.append(stream)
        else:
            bars = []
            for spec in template_section["progress"]:
                bar = progress_from_template(spec, counts)
                if bar is not None:
                    bars.append(bar)
            stream["progress"] = bars
        streams.append(stream)
    section = {
        "metrics": [],
        "milestones": render_milestones(template_section["milestones"]),
        "progress": [],
        "streams": streams,
        "summary": template_section["summary"],
        "updated": max(included_dates) if included_dates else generated_on,
    }
    total = empty_counts()
    for counts in counted:
        add_counts(total, counts)
    # Zeros from an empty replication book are not a result. One research
    # project then owns the section grid; several research projects keep their
    # metrics on the row, and the section grid stays empty.
    if counted and not counts_all_zero(total):
        section["metrics"] = [metric_from_template(spec, total) for spec in template_section["metrics"]]
        progress = []
        for spec in template_section["progress"]:
            bar = progress_from_template(spec, total)
            if bar is not None:
                progress.append(bar)
        section["progress"] = progress
    elif len(research_streams) == 1:
        section["metrics"] = list(research_streams[0]["metrics"])
        section["progress"] = []
    if section_id == "finance_os":
        section["capabilities"] = template_section["capabilities"]
        section["disclaimer"] = template_section["disclaimer"]
        section["version"] = template_section["version"]
        for capability in section["capabilities"]:
            if not isinstance(capability, dict) or set(capability) != {"label", "summary"}:
                raise ProgressImportError("capability shape is invalid")
            bilingual_pair(capability["label"], "capability.label")
            bilingual_pair(capability["summary"], "capability.summary")
    return section


def import_document(public: dict, template: dict) -> dict:
    if not isinstance(public, dict) or public.get("schema") != PUBLIC_SCHEMA:
        raise ProgressImportError("public schema is not enlightenment.progress_public.v1")
    if set(public) != {"schema", "generated_at", "sections"}:
        raise ProgressImportError("public document has unexpected fields")
    generated_on = as_date(public.get("generated_at"), "generated_at")
    sections = public.get("sections")
    if not isinstance(sections, list):
        raise ProgressImportError("public sections are invalid")
    by_id: dict[str, dict] = {}
    for section in sections:
        if not isinstance(section, dict) or section.get("id") not in SECTION_ORDER:
            raise ProgressImportError("unknown section")
        if section["id"] in by_id:
            raise ProgressImportError("public section is repeated")
        by_id[section["id"]] = section
    template_sections = load_template(template)
    snapshot: dict[str, Any] = {"generated_at": generated_on}
    for section_id in SECTION_ORDER:
        snapshot[section_id] = build_section(
            section_id, by_id.get(section_id), template_sections[section_id], generated_on
        )
    return snapshot


def dump_snapshot(snapshot: dict) -> str:
    return json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def check_snapshot(snapshot: dict, text: str, hashes: set[str]) -> None:
    try:
        validate_schema(snapshot)
        for name in SECTION_ORDER:
            validate_section(name, snapshot[name])
        if set(snapshot) != {"generated_at", *SECTION_ORDER}:
            raise ProgressImportError("homepage document has unexpected fields")
        assert_no_leaks(text, snapshot, set(), [], NORMALIZED_MIN_LENGTH)
    except SnapshotError as exc:
        raise ProgressImportError(safe_snapshot_error(exc)) from exc
    assert_clean(snapshot, hashes)
    assert_text_clean(text, hashes)


def _bilingual_ok(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == {"en", "zh"}
        and all(isinstance(value[lang], str) and value[lang].strip() for lang in ("en", "zh"))
    )


def _milestones_ok(items: Any) -> bool:
    if not isinstance(items, list) or not items:
        return False
    for item in items:
        if not isinstance(item, dict) or set(item) != {"date", "status", "label"}:
            return False
        if item["status"] not in {"done", "active", "planned"} or not DATE_RE.match(str(item.get("date", ""))):
            return False
        if not _bilingual_ok(item.get("label")):
            return False
    return True


def _capabilities_ok(items: Any) -> bool:
    if not isinstance(items, list) or not items:
        return False
    for item in items:
        if not isinstance(item, dict) or set(item) != {"label", "summary"}:
            return False
        if not _bilingual_ok(item.get("label")) or not _bilingual_ok(item.get("summary")):
            return False
    return True


def _has_figures(section: dict) -> bool:
    return bool(section.get("metrics") or section.get("progress") or section.get("streams"))


def preserve_curated(snapshot: dict, previous: Any) -> dict:
    """Keep published prose, and keep figures the public file did not replace.

    Section summaries and the finance disclaimer are curated. Capability cards,
    milestones and project rows are kept only when the import leaves them empty.
    Metrics and progress bars are kept only when the import also leaves the
    project rows empty, so a research section does not regain the old zeros.
    """
    if not isinstance(previous, dict):
        return snapshot
    for section_id in SECTION_ORDER:
        old = previous.get(section_id)
        new = snapshot.get(section_id)
        if not isinstance(old, dict) or not isinstance(new, dict):
            continue
        figures_were_empty = not _has_figures(new)
        if _bilingual_ok(old.get("summary")):
            new["summary"] = {"en": old["summary"]["en"], "zh": old["summary"]["zh"]}
        if not new.get("milestones") and _milestones_ok(old.get("milestones")):
            new["milestones"] = old["milestones"]
        # Once the import has project rows, the old eight cells are stale.
        # Putting them back would hide a research project's own metrics.
        if (
            not new.get("metrics")
            and not new.get("streams")
            and isinstance(old.get("metrics"), list)
            and old["metrics"]
        ):
            new["metrics"] = old["metrics"]
        if (
            not new.get("progress")
            and not new.get("streams")
            and isinstance(old.get("progress"), list)
            and old["progress"]
        ):
            new["progress"] = old["progress"]
        if not new.get("streams") and isinstance(old.get("streams"), list) and old["streams"]:
            new["streams"] = old["streams"]
        if figures_were_empty and isinstance(old.get("updated"), str) and DATE_RE.match(old["updated"]):
            new["updated"] = old["updated"]
        if section_id != "finance_os":
            continue
        if not new.get("capabilities") and _capabilities_ok(old.get("capabilities")):
            new["capabilities"] = old["capabilities"]
        if _bilingual_ok(old.get("disclaimer")):
            new["disclaimer"] = {"en": old["disclaimer"]["en"], "zh": old["disclaimer"]["zh"]}
        if not str(new.get("version") or "").strip() and isinstance(old.get("version"), str) and old["version"].strip():
            new["version"] = old["version"].strip()
    return snapshot


def check_merged(snapshot: dict, text: str, hashes: set[str]) -> None:
    """Structure and hashed-name check after curated fields are copied back.

    The holdings filter is intentionally not repeated here. Curated cards on
    the published snapshot use those words for public filings.
    """
    try:
        validate_schema(snapshot)
        for name in SECTION_ORDER:
            validate_section(name, snapshot[name])
        if set(snapshot) != {"generated_at", *SECTION_ORDER}:
            raise ProgressImportError("homepage document has unexpected fields")
    except SnapshotError as exc:
        raise ProgressImportError(safe_snapshot_error(exc)) from exc
    for line in text.splitlines():
        if line_hits(line, hashes):
            raise ProgressImportError("leak: private_name")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("public_file", type=Path, help="path to a progress_public.v1 JSON file")
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--hashes", type=Path, default=DEFAULT_HASHES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        public_text = args.public_file.read_text(encoding="utf-8")
        template_text = args.template.read_text(encoding="utf-8")
        hashes = load_hashes(args.hashes)
        assert_text_clean(public_text, hashes)
        assert_text_clean(template_text, hashes)
        public = json.loads(public_text)
        template = json.loads(template_text)
        assert_clean(public, hashes)
        assert_clean(template, hashes)
        snapshot = import_document(public, template)
        text = dump_snapshot(snapshot)
        check_snapshot(snapshot, text, hashes)
        if args.output.is_file():
            try:
                previous = json.loads(args.output.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                previous = None
            snapshot = preserve_curated(snapshot, previous)
            text = dump_snapshot(snapshot)
            check_merged(snapshot, text, hashes)
    except FileNotFoundError:
        print("error: input file is missing", file=sys.stderr)
        return 1
    except (json.JSONDecodeError, ValueError):
        print("error: input file is not valid", file=sys.stderr)
        return 1
    except ProgressImportError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    args.output.write_bytes(data)
    try:
        shown = args.output.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        shown = args.output.name
    projects = sum(len(snapshot[name]["streams"]) for name in SECTION_ORDER)
    print(f"wrote {shown}: {len(data)} bytes, as of {snapshot['generated_at']}, privacy checks passed")
    print(f"projects={projects}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
