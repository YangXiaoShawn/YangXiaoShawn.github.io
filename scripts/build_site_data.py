#!/usr/bin/env python3
"""Generate the public catalog, the Individual Research hub and its Open Economic & Quant pages.

Outputs: assets/data/projects.json, research/ (hub), the Open Economic & Quant pages
(updated-results, daily-reports, datasets, methods, dashboards, comparisons, about),
sitemap.xml and feed.xml. Section pages outside Individual Research come from build_pages.py;
project pages come from build_research_portfolio.py.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from datetime import date
from pathlib import Path

from build_pages import hero, load_progress, prism, section_progress_block
from build_research_portfolio import EVIDENCE, ORDER, SPACE, STORIES, fmt_pct, source_url
from site_i18n_zh import COUNTRY_ZH, MONITOR_NAME_ZH, MONITOR_ZH, STORIES_ZH
from site_layout import SITE_URL, bi, bt, crumbs, esc, page, section

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
MONOREPO = "https://github.com/YangXiaoShawn/open-economic-quant"
HF_DATASET = "https://huggingface.co/datasets/ShawnChamberlain/open-economic-quant-research-data"
HF_SPACE = "https://huggingface.co/spaces/ShawnChamberlain/open-economic-quant-research-observatory"

# slug: English title, Chinese title, English lead (also the meta description), Chinese lead
SECTIONS = {
    "research": (
        "Individual Research", "独立研究",
        "Eight empirical studies in applied economics and quantitative finance, a public-finance working paper, and an October 2026 out-of-sample trading record (archived, through 2026-10-28).",
        "八项应用经济学与量化金融实证研究、一篇公共财政工作论文，以及 2026 年 10 月样本外交易记录（已归档，截至 2026-10-28）。",
    ),
    "updated-results": (
        "Updated Results", "更新结果",
        "Versioned out-of-sample extensions, implementation-shortfall stress tests, and the October 2026 out-of-sample record (archived, through 2026-10-28).",
        "带版本记录的样本外延伸、执行缺口压力测试，以及 2026 年 10 月样本外记录（已归档，截至 2026-10-28）。",
    ),
    "daily-reports": (
        "October 2026 Out-of-Sample Record", "2026 年 10 月样本外记录",
        "CryptoFactors and EMFactorTiming October 2026 out-of-sample record (archived, through 2026-10-28), with pre-registered signal books and the readiness audits from that record.",
        "CryptoFactors 与 EMFactorTiming 的 2026 年 10 月样本外记录（已归档，截至 2026-10-28），含预注册信号簿及该记录中的就绪审计。",
    ),
    "datasets": (
        "Dataset Catalog", "数据集目录",
        "Versioned data on Hugging Face; compact fixtures on GitHub.",
        "完整数据按版本发布在 Hugging Face；精简的测试数据保存在 GitHub。",
    ),
    "methods": (
        "Methods Library", "方法库",
        "The research design behind each study, and the limits of what it can show.",
        "每项研究背后的研究设计，以及它所能说明问题的边界。",
    ),
    "dashboards": (
        "Interactive Dashboards", "交互式看板",
        "Compare metrics, inspect simulation scenarios and browse the public evidence in the interactive Space.",
        "在交互式 Space 中比较指标、查看模拟情景、浏览公开证据。",
    ),
    "comparisons": (
        "Research Comparisons", "研究对比",
        "Matched benchmarks and versioned comparisons across the eight studies.",
        "八项研究中的匹配基准与版本化对比。",
    ),
    "about": (
        "About This Research", "关于这些研究",
        "Eight applied economics and quant projects, built end to end in one open monorepo.",
        "八个应用经济学与量化项目，在同一个开源 monorepo 中端到端完成。",
    ),
}
OEQ_PAGES = ("updated-results", "daily-reports", "datasets", "methods", "dashboards", "comparisons", "about")

# Routes generated elsewhere that belong in the sitemap, in navigation order.
STATIC_ROUTES = ("economics-2030", "courses", "replications", "trove-quant", "enlightenment", "public-finance")

DISPLAY_COPY = {slug: (story["title"], story["finding"]) for slug, story in STORIES.items()}


def _simple_yaml_load(text: str) -> dict:
    """Fallback parser for flat/nested project.yaml files when PyYAML is absent."""
    result: dict = {}
    current_key: str | None = None
    current_subkey: str | None = None
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        line = raw_line.strip()
        if indent == 0 and ":" in line:
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            current_key = k
            current_subkey = None
            if v:
                result[k] = v
            else:
                result[k] = None
        elif indent == 2 and current_key:
            if line.startswith("- "):
                if not isinstance(result.get(current_key), list):
                    result[current_key] = []
                result[current_key].append(line[2:].strip().strip('"').strip("'"))
            elif ":" in line:
                sk, sv = line.split(":", 1)
                sk = sk.strip()
                sv = sv.strip().strip('"').strip("'")
                if not isinstance(result.get(current_key), dict):
                    result[current_key] = {}
                current_subkey = sk
                if sv:
                    result[current_key][sk] = sv
                else:
                    result[current_key][sk] = []
        elif indent == 4 and current_key and current_subkey and line.startswith("- "):
            if not isinstance(result[current_key].get(current_subkey), list):
                result[current_key][current_subkey] = []
            result[current_key][current_subkey].append(line[2:].strip().strip('"').strip("'"))
    return result


def parse_yaml(text: str) -> dict:
    if yaml is not None:
        return yaml.safe_load(text) or {}
    return _simple_yaml_load(text)


def project_paths() -> list[Path]:
    paths = list(ROOT.glob("*/project.yaml"))
    paths.extend(ROOT.glob("projects/*/project.yaml"))
    return sorted({path.resolve() for path in paths})


def load_projects() -> list[dict]:
    projects = []
    for path in project_paths():
        payload = parse_yaml(path.read_text(encoding="utf-8"))
        slug = payload.get("slug")
        if not slug:
            continue
        catalog = payload.get("catalog") or {}
        projects.append(
            {
                "title": payload.get("title", slug),
                "slug": slug,
                "summary": STORIES.get(slug, {}).get("finding", payload.get("summary", "")),
                "research_question": STORIES.get(slug, {}).get("title", payload.get("research_question", "")),
                "research_fields": payload.get("research_fields", []),
                "project_type": payload.get("project_type", "research"),
                "status": payload.get("status", "unknown"),
                "last_updated": str(payload.get("last_updated", "")),
                "field": catalog.get("field", slug),
                "accent": catalog.get("accent", "teal"),
                "tags": catalog.get("tags", payload.get("research_fields", [])),
                "metric": catalog.get("metric", "Reproducible package"),
                "site_url": payload.get("site_url", f"{SITE_URL}/projects/{slug}/"),
                "github_url": payload.get("github_url", ""),
                "dataset_url": payload.get("dataset_url", ""),
                "space_url": payload.get("space_url", ""),
            }
        )
    return sorted(projects, key=lambda item: item["slug"])



# ---------------------------------------------------------------- daily monitor (bilingual)

MONITOR_EN = {
    "arch_kicker": "Unified monorepo architecture",
    "arch_heading": "One codebase. Eight studies.<br>Shared statistical rigor.",
    "arch_lead": 'All eight projects are consolidated in the <a href="https://github.com/YangXiaoShawn/open-economic-quant">open-economic-quant</a> monorepo, sharing a core econometric &amp; portfolio engine (<code>oeq-core v0.2.0</code>) and automated CI verification.',
    "layer1_kicker": "Layer 01 · Shared Engine",
    "layer1_heading": "<code>oeq-core v0.2.0</code> Infrastructure",
    "layer1_lead": "Centralized statistical and portfolio primitives imported across subprojects with 100% unit-test coverage:",
    "layer1_li_shrinkage": "<strong>Shrinkage &amp; Covariance:</strong> Empirical Bayes adaptive cross-sectional shrinkage &amp; Ledoit-Wolf covariance regularization.",
    "layer1_li_inference": "<strong>Inference &amp; Multiple Testing:</strong> Newey-West HAC t-statistics, Politis-Romano stationary bootstrap, White Reality Check, and Deflated Sharpe Ratio (DSR).",
    "layer1_li_execution": "<strong>Execution Shortfall:</strong> Turnover-damped weights, break-even fee solvers, and Almgren-Chriss square-root market impact.",
    "layer2_kicker": "Layer 02 · Eight Subprojects",
    "layer2_heading": "Three Research Pillars",
    "layer2_lead": "Standardized <code>pyproject.toml</code> + <code>src/</code> packages with 48 canonical data &amp; report artifacts:",
    "layer2_li_causal": '<strong>Causal &amp; Policy (01–04):</strong> <a href="{rel_prefix}projects/casuallab/">CasualLab</a>, <a href="{rel_prefix}projects/macroeconomics/">Macroeconomics</a>, <a href="{rel_prefix}projects/realestate/">RealEstate</a>, <a href="{rel_prefix}projects/tariff-incidence/">TariffIncidence</a>.',
    "layer2_li_micro": '<strong>Microstructure &amp; Prediction (05, 07):</strong> <a href="{rel_prefix}projects/microstructure/">Microstructure</a> (144 L2 latency scenarios), <a href="{rel_prefix}projects/polymarket-factors/">PolymarketFactors</a> (4,000 markets).',
    "layer2_li_live": '<strong>Archived factor-timing record (06, 08, through 2026-10-28):</strong> <a href="{rel_prefix}projects/em-factor-timing/">EMFactorTiming</a> (22 EM countries &amp; 49 ETFs), <a href="{rel_prefix}projects/crypto-factors/">CryptoFactors</a> (105 perpetuals).',
    "layer3_kicker": "Layer 03 · Archived October 2026 audit",
    "layer3_heading": "Pinned checks, not a live feed",
    "layer3_lead": "The October 2026 record keeps the checks that <code>verify_monorepo.py</code> and <code>sync_ecosystem.py</code> recorded for GitHub and Hugging Face. It is not refreshed daily.",
    "layer3_li_audit": "<strong>4-part readiness audit (archived, through 2026-10-28):</strong> Execution delay (0m / 1m / 5m / 1h / 24h), realistic 24-perp short hedge with 8h funding, capacity stress ($10k–$5M), and pre-trade bad-print guards.",
    "layer3_li_repro": '<strong>Public Reproducibility:</strong> Pinned <a href="https://huggingface.co/datasets/ShawnChamberlain/open-economic-quant-research-data">HF Dataset</a> ({total_files:,} files) &amp; <a href="https://huggingface.co/spaces/ShawnChamberlain/open-economic-quant-research-observatory">HF Space</a>.',
    "mon_kicker": "October 2026 out-of-sample record (archived, through 2026-10-28)",
    "mon_heading": "Archived day-by-day results.",
    "mon_lead": "Realized out-of-sample returns for 105 crypto perpetuals (Binance Vision + OKX UTC) and 49 US-listed emerging- and developed-market ETFs. This is an October 2026 out-of-sample record (archived, through 2026-10-28), not a live or daily monitor.",
    "kpi_prodb_label": "Crypto Deliverable · Product B",
    "kpi_prodb_value": "+28.41%",
    "kpi_prodb_note": "537-day net return (+0.81 Sharpe) under realistic 24-perp short hedge, 8h funding &amp; 1-min delay ($500k–$1M capacity)",
    "kpi_rev_label": "Crypto High-Volume Reversal",
    "kpi_rev_value": "{rev_mtd:+.2f}%",
    "kpi_rev_note": "October 2026 MTD net return ({rev_sep1:+.2f}% since Sep 1), with {rev_rec:+.2f}% across the last 7 settled days (Oct 21–27)",
    "kpi_em_tilt_label": "EM Shrinkage Factor Tilt",
    "kpi_em_tilt_value": "517–1,720 bp",
    "kpi_em_tilt_note": "Break-even transaction cost in 2026 OOS (+1.98% 2026 YTD tradable ETF excess return vs −5.71% EEM)",
    "kpi_inv_label": "EM Conservative Investment",
    "kpi_inv_value": "{inv_mtd:+.2f}%",
    "kpi_inv_note": "October 2026 MTD spread return (IWD − IWF), providing +3.09% crisis alpha during the Oct 22 equity sell-off",
    "cf_block_heading": "01 · CryptoFactors day-by-day net returns (archived, through 2026-10-28; 105 coins, UTC days)",
    "cf_block_status": "Archived through 2026-10-28 · Binance settled {binance_settled_date} · OKX UTC {okx_utc_date}",
    "cf_note": "Each column reports the net return realized on that UTC day from signals formed at the prior 00:00 UTC close (net of 10 bp round-trip cost for single factors and 15 bp weekly rebalance cost for Product B, including 8h perpetual funding accrual). During the Oct 22–25 deleveraging sell-off (Big-24 EW −7.70%), <strong>Low-Price Range</strong> gained +7.73% over four consecutive positive days and <strong>Product B Beta-Hedged</strong> gained +1.52% on the Oct 22 crash day; during the Oct 26–27 short squeeze, <strong>Taker Buy / Large-Trade OFI</strong> and <strong>High-Volume Reversal</strong> led.",
    "th_strategy": "Strategy / Factor / Benchmark",
    "th_type": "Type",
    "th_since_sep29": "Since Sep 29",
    "th_since_sep01": "Since Sep 01",
    "prereg_summary": "Inspect pre-registered 2026-10-23 fixed-holdings signal book day-by-day ({n_prereg} UTC days)",
    "prereg_book_cell": "Frozen 2026-10-23 Book",
    "th_utc_date": "UTC Date",
    "th_book": "Book",
    "th_btc": "BTC",
    "th_eth": "ETH",
    "th_big24_ew": "Big-24 EW",
    "th_wide105_ew": "Wide-105 EW",
    "th_prodb_long8": "Prod B Long-8",
    "th_prodb_mkt_neutral": "Prod B Mkt-Neutral",
    "th_prodb_top8_bot5": "Prod B Top8-Bot5",
    "th_retail_ls": "Retail L/S",
    "th_funding_ls": "Funding L/S",
    "th_low_price_range_ls": "Low-Price Range L/S",
    "th_reversal_ls": "Reversal L/S",
    "link_cf_csv": "Download CryptoFactors day-by-day CSV ↗",
    "link_cf_audit": "Read the October 2026 readiness audit ↗",
    "em_block_heading": "02 · EMFactorTiming day-by-day returns (archived, through 2026-10-28; 49 US-listed EM/DM ETFs)",
    "em_block_status": "Archived through 2026-10-28 · last US session {us_trading_date}{session_state}",
    "em_state_live": " (archived, not intraday)",
    "em_state_settled": " (archived)",
    "em_note": "Daily factor spreads and country ETF returns across 7 tradable global/EM style factors, 2 composite timing portfolios, and 21 MSCI EM country ETFs. On Thursday Oct 22 (when EEM fell −2.91% and SPY fell −1.18%), all six fundamental/defensive style factors rallied (<strong>Investment</strong> +3.09%, <strong>Low Risk</strong> +1.65%, <strong>Value</strong> +1.03%, <strong>Shrinkage Tilt</strong> +1.27%); across Oct 23–28, <strong>Momentum</strong> rebounded for four consecutive sessions ({mom_last4_str}).",
    "th_factor_spread": "Factor Spread / Timing Portfolio / Benchmark",
    "th_category": "Category",
    "th_ytd_2026": "2026 YTD",
    "cty_summary": "Inspect all 21 MSCI Emerging-Market country ETFs day-by-day ({em_first_day} to {em_last_day})",
    "th_country_etf": "Country ETF",
    "th_universe": "Universe",
    "badge_msci_em_country": "MSCI EM Country",
    "link_em_csv": "Download EMFactorTiming day-by-day CSV ↗",
    "link_em_audit": "Read the EM October 2026 readiness audit ↗",
}
CATEGORY_ZH = {
    "Benchmark": "基准", "Composite": "复合策略", "Deliverable": "交付策略", "Single Factor": "单因子",
    "Market Benchmark": "市场基准", "Style Factor": "风格因子", "Timing Portfolio": "择时组合",
}
MONTHS = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
_INLINE_STYLE = re.compile(r' style="[^"]*"')


def row_name(name: str) -> str:
    """A monitor row name in both languages: strategy names from MONITOR_NAME_ZH,
    country rows such as "KOR (EWY)" from COUNTRY_ZH."""
    zh = MONITOR_NAME_ZH.get(name)
    m = re.fullmatch(r"([A-Z]{3}) \(([A-Z]+)\)", name)
    if zh is None and m and m[1] in COUNTRY_ZH:
        zh = f"{COUNTRY_ZH[m[1]]}（{m[2]}）"
    if zh is None:
        raise SystemExit(f"Missing Chinese monitor row name in site_i18n_zh: {name!r}")
    return bt(name, zh)


def zh_label(label: str) -> str:
    """Chinese form of the monitor's date and period labels, e.g. 'Oct MTD (to Oct 28)'."""
    m = re.fullmatch(r"([A-Z][a-z]{2}) MTD \(to ([A-Z][a-z]{2}) (\d{1,2})\)", label)
    if m:
        return f"{MONTHS[m[1]]} 月初至今（截至 {MONTHS[m[2]]} 月 {m[3]} 日）"
    out = re.sub(r"\b([A-Z][a-z]{2}) (\d{1,2})\b", lambda d: f"{MONTHS[d[1]]}月{d[2]}日" if d[1] in MONTHS else d[0], label)
    return out.replace(" (Settled)", "（已结算）").replace("-", "–")


def monitor_sections(rel_prefix: str, first: int) -> str:
    """Architecture and daily-monitor sections, in the brand layout, with both languages."""
    mon_path = ROOT / "assets/data/daily_trading_monitor.json"
    if not mon_path.exists():
        return ""
    mon = json.loads(mon_path.read_text(encoding="utf-8"))
    cf, em = mon["crypto_factors"], mon["em_factor_timing"]
    cf_by_name = {r["name"]: r for r in cf["rows"]}
    em_by_name = {r["name"]: r for r in em["rows"]}
    rev_row = cf_by_name.get("High-Volume Reversal (REV_hi, Wide-105)", {})
    inv_row = em_by_name.get("Investment / Conservative (IWD - IWF)", {})
    mom_row = em_by_name.get("Momentum (MTUM - SPY)", {})
    prereg = cf.get("preregistered_book_2026_10_23", [])
    common = dict(
        rel_prefix=rel_prefix,
        total_files=EVIDENCE["portfolio"]["total_files"],
        generated_at_utc=esc(mon["generated_at_utc"]),
        rev_mtd=rev_row.get("oct_mtd_pct", 8.35),
        rev_sep1=rev_row.get("since_sep01_pct", 10.50),
        rev_rec=rev_row.get("recent_settled_pct", 3.60),
        inv_mtd=inv_row.get("oct_mtd_pct", 5.99),
        mom_last4_str=", ".join(f"{v:+.2f}%" for v in mom_row.get("daily", [0.83, 1.05, 1.13, 1.06])[-4:]),
        binance_settled_date=esc(cf["latest_binance_settled_date"]),
        okx_utc_date=esc(cf["latest_okx_utc_date"]),
        us_trading_date=esc(em["latest_us_trading_date"]),
        n_prereg=len(prereg),
    )
    state = "em_state_live" if em["latest_is_live"] else "em_state_settled"
    fmt_en = dict(common, session_state=MONITOR_EN[state], em_first_day=esc(em["day_headers"][0]), em_last_day=esc(em["day_headers"][-1]))
    fmt_zh = dict(common, session_state=MONITOR_ZH[state], em_first_day=esc(zh_label(em["day_headers"][0])), em_last_day=esc(zh_label(em["day_headers"][-1])))

    def T(key: str, tag: str = "span", cls: str = "") -> str:
        en = _INLINE_STYLE.sub("", MONITOR_EN[key].format(**fmt_en))
        zh = _INLINE_STYLE.sub("", MONITOR_ZH[key].format(**fmt_zh))
        return bi(en, zh, tag, cls)

    def th(key: str) -> str:
        return f'<th scope="col">{T(key)}</th>'

    def th_label(label: str) -> str:
        return f'<th scope="col">{bt(label, zh_label(label))}</th>'

    def cat(label: str) -> str:
        return f'<span class="badge-cat">{bt(label, CATEGORY_ZH.get(label, label))}</span>'

    def table(head: str, rows: list[str]) -> str:
        return f'<div class="monitor-table-wrap"><table class="monitor-table"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'

    cf_rows = []
    for r in cf["rows"]:
        hl = ' class="row-highlight"' if r["category"] in ("Deliverable", "Composite") else ""
        cells = "".join(fmt_pct(v) for v in r["daily"]) + "".join(
            fmt_pct(r[k]) for k in ("recent_settled_pct", "recent_incl_live_pct", "oct_mtd_pct", "since_sep29_pct", "since_sep01_pct")
        )
        cf_rows.append(f'<tr{hl}><td><strong>{row_name(r["name"])}</strong></td><td>{cat(r["category"])}</td>{cells}</tr>')
    cf_head = (th("th_strategy") + th("th_type") + "".join(th_label(h) for h in cf["day_headers"])
               + th_label(cf["recent_settled_label"]) + th_label(cf["recent_all_label"]) + th_label(cf["oct_label"])
               + th("th_since_sep29") + th("th_since_sep01"))

    prereg_rows = []
    for r in prereg:
        cells = "".join(fmt_pct(r.get(k, 0.0)) for k in (
            "BTC_pct", "ETH_pct", "Big24_EW_pct", "Wide_EW_pct", "ProdB_Long8_pct", "ProdB_MktNeutral_pct",
            "ProdB_Top8_vs_Bot5_pct", "GLS_LS_pct", "FUND_LS_pct", "AMP_LS_pct", "REV_LS_pct"))
        prereg_rows.append(f'<tr><td><strong>{esc(r["date_utc"])}</strong></td><td>{T("prereg_book_cell")}</td>{cells}</tr>')
    prereg_head = "".join(th(k) for k in (
        "th_utc_date", "th_book", "th_btc", "th_eth", "th_big24_ew", "th_wide105_ew", "th_prodb_long8",
        "th_prodb_mkt_neutral", "th_prodb_top8_bot5", "th_retail_ls", "th_funding_ls", "th_low_price_range_ls", "th_reversal_ls"))

    em_rows = []
    for r in em["rows"]:
        hl = ' class="row-highlight"' if r["category"] == "Timing Portfolio" else ""
        cells = "".join(fmt_pct(v) for v in r["daily"]) + "".join(fmt_pct(r[k]) for k in ("recent_cum_pct", "oct_mtd_pct", "ytd_2026_pct"))
        em_rows.append(f'<tr{hl}><td><strong>{row_name(r["name"])}</strong></td><td>{cat(r["category"])}</td>{cells}</tr>')
    em_tail = th_label(em["recent_cum_label"]) + th_label(em["oct_label"]) + th("th_ytd_2026")
    em_days = "".join(th_label(h) for h in em["day_headers"])
    em_head = th("th_factor_spread") + th("th_category") + em_days + em_tail

    cty_rows = []
    for r in em.get("countries", []):
        cells = "".join(fmt_pct(v) for v in r["daily"]) + "".join(fmt_pct(r[k]) for k in ("recent_cum_pct", "oct_mtd_pct", "ytd_2026_pct"))
        cty_rows.append(f'<tr><td><strong>{row_name(r["country_etf"])}</strong></td><td><span class="badge-cat">{T("badge_msci_em_country")}</span></td>{cells}</tr>')
    cty_head = th("th_country_etf") + th("th_universe") + em_days + em_tail

    def layer(n: int, items: tuple[str, ...]) -> str:
        lis = "".join(f"<li>{T(k)}</li>" for k in items)
        return (f'<article class="arch-card"><span class="kicker">{T(f"layer{n}_kicker")}</span>'
                f'<h3>{T(f"layer{n}_heading")}</h3><p>{T(f"layer{n}_lead")}</p><ul>{lis}</ul></article>')

    arch = (
        f'<div class="sec-intro"><span class="kicker">{T("arch_kicker")}</span><h2>{T("arch_heading")}</h2><p>{T("arch_lead")}</p></div>'
        '<div class="arch-grid">'
        + layer(1, ("layer1_li_shrinkage", "layer1_li_inference", "layer1_li_execution"))
        + layer(2, ("layer2_li_causal", "layer2_li_micro", "layer2_li_live"))
        + layer(3, ("layer3_li_audit", "layer3_li_repro"))
        + "</div>"
    )
    kpis = "".join(
        f'<article class="monitor-kpi"><span>{T(f"kpi_{k}_label")}</span><strong>{T(f"kpi_{k}_value")}</strong><small>{T(f"kpi_{k}_note")}</small></article>'
        for k in ("prodb", "rev", "em_tilt", "inv")
    )
    cf_links = (f'<p class="links-row"><a href="{esc(source_url("CryptoFactors/reports/live_readiness_2026_10/crypto_day_by_day_comparison_2026_10_28.csv"))}">{T("link_cf_csv")}</a>'
                f'<a href="{esc(source_url("CryptoFactors/reports/LIVE_READINESS_AUDIT_2026-10.md"))}">{T("link_cf_audit")}</a></p>')
    em_links = (f'<p class="links-row"><a href="{esc(source_url("EMFactorTiming/reports/live_readiness_2026_10/em_day_by_day_comparison_2026_10_28.csv"))}">{T("link_em_csv")}</a>'
                f'<a href="{esc(source_url("EMFactorTiming/reports/LIVE_READINESS_AUDIT_2026-10.md"))}">{T("link_em_audit")}</a></p>')
    archived_badge = bt("Archived", "已归档", "span", "tag")
    monitor = (
        f'<div class="sec-intro">{archived_badge}<span class="kicker">{T("mon_kicker")}</span><h2>{T("mon_heading")}</h2><p>{T("mon_lead")}</p></div>'
        f'<div class="monitor-kpis">{kpis}</div>'
        f'<div class="monitor-block"><div class="monitor-block-head"><h3>{T("cf_block_heading")}</h3><span>{T("cf_block_status")}</span></div>'
        f'<p class="monitor-note">{T("cf_note")}</p>{table(cf_head, cf_rows)}'
        f'<details class="values"><summary>{T("prereg_summary")}</summary>{table(prereg_head, prereg_rows)}</details>{cf_links}</div>'
        f'<div class="monitor-block"><div class="monitor-block-head"><h3>{T("em_block_heading")}</h3><span>{T("em_block_status")}</span></div>'
        f'<p class="monitor-note">{T("em_note")}</p>{table(em_head, em_rows)}'
        f'<details class="values"><summary>{T("cty_summary")}</summary>{table(cty_head, cty_rows)}</details>{em_links}</div>'
        f'<p class="note">{bt("October 2026 out-of-sample record (archived, through 2026-10-28), for research reference only. Not a live monitor and not investment advice.", "2026 年 10 月样本外记录（已归档，截至 2026-10-28），仅供研究参考。不是实时监测，也不构成投资建议。")}</p>'
    )
    numerals = ("I", "II", "III", "IV", "V", "VI")
    return (section(numerals[first], "Architecture", "架构", arch, sid="architecture")
            + section(numerals[first + 1], "Archived record", "已归档记录", monitor, sid="daily-monitor"))


# ---------------------------------------------------------------- Individual Research pages

def study_rows(prefix: str, href=None) -> str:
    rows = []
    for i, slug in enumerate(ORDER, 1):
        s, z = STORIES[slug], STORIES_ZH[slug]
        target = href(slug) if href else f"{prefix}projects/{slug}/"
        rows.append(
            f'<li><a class="index-row" href="{esc(target)}"><span class="index-no">{i:02d}</span><div>'
            f'{bt(s["topic"], z["topic"], "p", "kicker")}{bt(s["title"], z["title"], "h3")}{bt(s["finding"], z["finding"], "p", "finding")}'
            f'</div><span class="index-tag" aria-hidden="true">→</span></a></li>'
        )
    return f'<ol class="index-list">{"".join(rows)}</ol>'


def oeq_rows(prefix: str) -> str:
    rows = []
    for i, slug in enumerate(OEQ_PAGES, 1):
        en, zh, lead_en, lead_zh = SECTIONS[slug]
        rows.append(
            f'<li><a class="index-row" href="{prefix}{slug}/"><span class="index-no">{i:02d}</span><div>'
            f'{bt(en, zh, "h3")}{bt(lead_en, lead_zh, "p")}</div><span class="index-tag" aria-hidden="true">→</span></a></li>'
        )
    return f'<ol class="index-list">{"".join(rows)}</ol>'


def external_links() -> str:
    return (
        '<p class="links-row">'
        f'<a href="{MONOREPO}">{bt("Code on GitHub ↗", "GitHub 代码 ↗")}</a>'
        f'<a href="{HF_DATASET}">{bt("Dataset on Hugging Face ↗", "Hugging Face 数据集 ↗")}</a>'
        f'<a href="{HF_SPACE}">{bt("Interactive Space ↗", "交互式 Space ↗")}</a></p>'
    )


def research_hub() -> str:
    return research_document(load_progress())


def research_document(progress: dict) -> str:
    en, zh, lead_en, lead_zh = SECTIONS["research"]
    body = hero(bt("Yang Xiao · Applied economics & quantitative research", "肖洋 · 应用经济学与量化研究"),
                bt(en, zh), bt(lead_en, lead_zh, "p"), art=prism())
    body += section("I", "Studies", "研究",
                    bi("Each study starts from one question and states its conclusion in plain language; the figures, notes and limits follow on its page.",
                       "每项研究都从一个问题出发，用平实的语言给出结论；图表、研究笔记和局限说明见各自页面。", "p", "sec-intro")
                    + study_rows("../"), sid="studies")
    paper = (
        '<ol class="index-list"><li><a class="index-row" href="../public-finance/"><span class="index-no">WP</span><div>'
        + bt("Public finance · Working paper", "公共财政 · 工作论文", "p", "kicker")
        + bt("Tariffs as a commodity tax", "作为商品税的关税", "h3")
        + bt("Who bore the 2018–2019 tariffs, and do prices come back down when a tariff is removed? Paper and slides.",
             "2018–2019 年的关税由谁承担？关税取消后，价格是否会回落？论文与幻灯片。", "p")
        + '</div><span class="index-tag" aria-hidden="true">→</span></a></li></ol>'
    )
    body += section("II", "Working paper", "工作论文", paper, sid="working-paper")
    body += section("III", "Open Economic & Quant", "开放经济与量化",
                    bi('All eight studies live in one open monorepo, <a href="' + MONOREPO + '">open-economic-quant</a>, with a shared statistics engine, versioned data on Hugging Face, an interactive Space, and an October 2026 out-of-sample record for CryptoFactors and EMFactorTiming (archived, through 2026-10-28).',
                       '八项研究全部收录在同一个开源 monorepo <a href="' + MONOREPO + '">open-economic-quant</a> 中，配有共享的统计引擎、Hugging Face 上的版本化数据、交互式 Space，以及 CryptoFactors 与 EMFactorTiming 的 2026 年 10 月样本外记录（已归档，截至 2026-10-28）。', "p", "sec-intro")
                    + oeq_rows("../") + external_links(), sid="oeq")
    block = section_progress_block(progress.get("individual_research") if isinstance(progress, dict) else None)
    if block:
        body += section("IV", "Progress", "进度", block, sid="progress")
    return page(depth=1, active="research", title_en=en, title_zh=zh, description=lead_en, body=body, path="research/")


def oeq_page(slug: str, projects: list[dict]) -> str:
    en, zh, lead_en, lead_zh = SECTIONS[slug]
    trail = crumbs("../", [("research/", "Individual Research", "独立研究"), ("research/#oeq", "Open Economic & Quant", "开放经济与量化"), (None, en, zh)])
    actions = ""
    parts = ""
    by_slug = {p["slug"]: p for p in projects}
    if slug in ("updated-results", "daily-reports"):
        second = (f'<a class="btn-line" href="../feed.xml">{bt("Subscribe to the update feed", "订阅更新")}</a>' if slug == "daily-reports"
                  else f'<a class="btn-line" href="../research/">{bt("Browse the studies", "浏览各项研究")}</a>')
        actions = f'<a class="btn" href="#daily-monitor">{bt("Jump to the archived tables ↓", "跳到已归档表格 ↓")}</a>' + second
        parts = monitor_sections("../", 0) + section("III", "Studies", "研究", study_rows("../"))
    elif slug == "datasets":
        actions = f'<a class="btn" href="{HF_DATASET}">{bt("Open the full dataset ↗", "打开完整数据集 ↗")}</a>'
        cards = []
        for i, key in enumerate(ORDER, 1):
            s, z, p = STORIES[key], STORIES_ZH[key], by_slug.get(key, {})
            links = f'<a href="../projects/{key}/#data">{bt("Data notes →", "数据说明 →")}</a>'
            if p.get("dataset_url"):
                links += f'<a href="{esc(p["dataset_url"])}">{bt("Dataset ↗", "数据集 ↗")}</a>'
            if p.get("github_url"):
                links += f'<a href="{esc(p["github_url"])}">{bt("Code ↗", "代码 ↗")}</a>'
            cards.append(f'<article class="card"><span class="kicker">{i:02d} · {bt(s["topic"], z["topic"])}</span>{bt(s["title"], z["title"], "h3")}'
                         f'<p class="links-row card-foot">{links}</p></article>')
        parts = section("I", "Data by study", "各研究数据", f'<div class="cards">{"".join(cards)}</div>'
                        + f'<p class="note">{bt("Figures on this site use published aggregates only; licensed loan-level records are not redistributed.", "本站图表仅使用已发表的汇总数据；受许可限制的贷款层面数据不对外分发。")}</p>')
    elif slug == "methods":
        cards = "".join(
            f'<article class="card"><span class="kicker">{i:02d} · {bt(STORIES[k]["topic"], STORIES_ZH[k]["topic"])}</span>'
            f'{bt(STORIES[k]["title"], STORIES_ZH[k]["title"], "h3")}{bt(STORIES[k]["method"], STORIES_ZH[k]["method"], "p")}'
            f'{bt(STORIES[k]["boundary"], STORIES_ZH[k]["boundary"], "p", "note")}'
            f'<p class="card-foot"><a href="../projects/{k}/#method">{bt("Read the research design →", "阅读研究设计 →")}</a></p></article>'
            for i, k in enumerate(ORDER, 1)
        )
        parts = section("I", "Research designs", "研究设计", f'<div class="cards two">{cards}</div>')
    elif slug == "dashboards":
        actions = f'<a class="btn" href="{HF_SPACE}">{bt("Open the live interactive lab ↗", "打开交互式实验室 ↗")}</a>'
        parts = section("I", "Evidence by study", "各研究证据",
                        bi("Each link opens the Space on that study’s evidence panel.", "每个链接都会在 Space 中打开对应研究的证据面板。", "p", "sec-intro")
                        + study_rows("../", href=lambda k: f"{SPACE}?project={k}"))
    elif slug == "comparisons":
        parts = section("I", "Studies", "研究",
                        bi("Every study compares its result against a matched benchmark: a known-truth oracle, a strict real-time rule, never-treated products, a fixed fee hurdle, a shrinkage mean, artifact-free backtests or a frozen post-publication window.",
                           "每项研究都把结果与一个匹配的基准对照：已知真值的基准、严格的实时信息规则、从未加征关税的产品、固定的费用门槛、收缩均值、剔除伪影的回测，或冻结后的发表后窗口。", "p", "sec-intro")
                        + study_rows("../", href=lambda k: f"../projects/{k}/#direct-evidence"))
    elif slug == "about":
        narrative = (
            '<div class="prose">'
            + bi("My work connects applied economics with quantitative research: who responds to an incentive, how data revisions affect a forecast, why mortgage loans stay in place, who bears a tariff, how much edge order flow carries, and whether factor premia hold across emerging markets, prediction markets and crypto perpetuals.",
                 "我的研究把应用经济学与量化研究连接起来：谁会对激励作出反应，数据修订如何影响预测，为什么房贷会被长期保留，关税由谁承担，订单流蕴含多少优势，以及因子溢价能否在新兴市场、预测市场和加密永续合约中成立。", "p")
            + bi(f'All eight studies are consolidated into the <a href="{MONOREPO}">open-economic-quant</a> monorepo, backed by <code>oeq-core v0.2.0</code> (shared Empirical Bayes shrinkage, Ledoit-Wolf covariance, Newey-West HAC, Politis-Romano bootstrap and Deflated Sharpe Ratio primitives). CryptoFactors and EMFactorTiming keep an October 2026 out-of-sample record (archived, through 2026-10-28) for 105 crypto perpetuals and 49 US-listed emerging- and developed-market ETFs.',
                 f'八项研究全部整合在 <a href="{MONOREPO}">open-economic-quant</a> monorepo 中，底层是 <code>oeq-core v0.2.0</code>（共享的经验贝叶斯收缩、Ledoit-Wolf 协方差、Newey-West HAC、Politis-Romano 自助法与紧缩 Sharpe 比率等基础组件）。CryptoFactors 与 EMFactorTiming 保留 2026 年 10 月样本外记录（已归档，截至 2026-10-28），覆盖 105 个加密永续合约和 49 只美国上市的新兴及发达市场 ETF。', "p")
            + bi("Each study starts with its central question and a plain-language conclusion. The figures show the supporting results; the notes explain the research design, assumptions and remaining uncertainty. Exact values and published sources sit beside the charts.",
                 "每项研究都以核心问题和平实的结论开篇。图表展示支撑结果，研究笔记说明研究设计、假设和尚存的不确定性；精确数值与已发表的来源就放在图表旁边。", "p")
            + bi("This website is a guided introduction to the research. The interactive Space lets you compare metrics, inspect simulation scenarios and browse the public evidence. The source repositories contain the methods and reproduction routes.",
                 "本网站是这些研究的导读。交互式 Space 可以比较指标、查看模拟情景、浏览公开证据；源代码仓库包含方法与复现路径。", "p")
            + "</div>"
        )
        parts = section("I", "Questions first", "问题优先", narrative + external_links())
    body = hero(bt("Individual Research · Open Economic & Quant", "独立研究 · 开放经济与量化"), bt(en, zh), bt(lead_en, lead_zh, "p"), actions, crumb=trail) + parts
    return page(depth=1, active="research", title_en=en, title_zh=zh, description=lead_en, body=body, path=f"{slug}/")


# ---------------------------------------------------------------- sitemap, feed, driver

def sitemap(projects: list[dict], release_date: str) -> str:
    routes = ["", "economics-2030/", "courses/", "replications/", "research/", "trove-quant/", "enlightenment/"]
    routes += [f"{slug}/" for slug in OEQ_PAGES]
    routes += [f"{slug}/" for slug in STATIC_ROUTES if f"{slug}/" not in routes]
    routes += [f"projects/{project['slug']}/" for project in projects]
    rows = "\n".join(f"  <url><loc>{SITE_URL}/{route}</loc><lastmod>{release_date}</lastmod></url>" for route in routes)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n'


def feed(projects: list[dict], release_date: str) -> str:
    updated_at = f"{release_date}T00:00:00Z"
    entries = []
    for project in projects:
        entries.append(
            f"""  <entry><title>{html.escape(project['title'])}</title><id>{SITE_URL}/projects/{project['slug']}/</id><link href="{SITE_URL}/projects/{project['slug']}/"/><updated>{updated_at}</updated><summary>{html.escape(project['summary'])}</summary></entry>"""
        )
    return f'''<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Yang Xiao: Research Updates</title><id>{SITE_URL}/</id><link href="{SITE_URL}/feed.xml" rel="self"/><updated>{updated_at}</updated>{''.join(entries)}</feed>
'''


def emit(path: Path, content: str, check: bool) -> bool:
    current = path.read_text(encoding="utf-8") if path.exists() else None
    if current == content:
        return False
    if check:
        raise SystemExit(f"Generated file is stale: {path.relative_to(ROOT)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if generated files are stale.")
    args = parser.parse_args()
    projects = load_projects()
    if not projects:
        raise SystemExit("No project.yaml files were found.")

    changed = 0
    release_date = max((project["last_updated"] for project in projects), default=date.today().isoformat())
    payload = {"generated_at": release_date, "projects": projects}
    changed += emit(ROOT / "assets" / "data" / "projects.json", json.dumps(payload, indent=2, ensure_ascii=True) + "\n", args.check)
    changed += emit(ROOT / "research" / "index.html", research_hub(), args.check)
    for slug in OEQ_PAGES:
        changed += emit(ROOT / slug / "index.html", oeq_page(slug, projects), args.check)
    changed += emit(ROOT / "sitemap.xml", sitemap(projects, release_date), args.check)
    changed += emit(ROOT / "feed.xml", feed(projects, release_date), args.check)
    print(f"catalog-ok projects={len(projects)} changed={changed}")


if __name__ == "__main__":
    main()
