#!/usr/bin/env python3
"""Verify local release artifacts and, optionally, public deployment URLs."""

from __future__ import annotations

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from build_pages import build as build_pages
from build_research_portfolio import build as build_portfolio
from build_site_data import main as build_site_data_main
from site_layout import NAV, SITE_URL

ROOT = Path(__file__).resolve().parents[1]
DATASET_ID = "ShawnChamberlain/open-economic-quant-research-data"
SPACE_ID = "ShawnChamberlain/open-economic-quant-research-observatory"
ROUTES = (
    "economics-2030",
    "courses",
    "replications",
    "research",
    "trove-quant",
    "enlightenment",
    "updated-results",
    "datasets",
    "methods",
    "dashboards",
    "comparisons",
    "daily-reports",
    "about",
)
# Primary nav except Home. The same six paths are the homepage directory
# in build_pages.page_home. Public Finance is a seventh published top-level
# page (build_pages.page_public_finance); it is linked from Individual Research
# and is not in that directory.
HOME_SECTIONS = tuple(path.strip("/") for _key, path, _en, _zh in NAV if path)
STAGED_SECTIONS = HOME_SECTIONS + ("public-finance",)
# Open Economic & Quant pages under Individual Research. They are not homepage
# sections, and the staged site still has to keep each index.html.
OEQ_SECTIONS = tuple(route for route in ROUTES if route not in HOME_SECTIONS)
# Repository paths that the exclusion staging step must not publish.
STAGING_EXCLUDED = (
    ".github",
    "AUTH_HANDOFF.md",
    "DEPLOYMENT_REPORT.md",
    "README.md",
    "apps",
    "build",
    "content",
    "docs",
    "final_publish_checklist.md",
    "manifests",
    "scripts",
)
PUBLIC_FINANCE_FILES = (
    "index.html",
    "tariffs-as-a-commodity-tax-paper.pdf",
    "tariffs-as-a-commodity-tax-slides.pdf",
)
EXPECTED_SLUGS = {
    "casuallab",
    "macroeconomics",
    "realestate",
    "tariff-incidence",
    "microstructure",
    "em-factor-timing",
    "polymarket-factors",
    "crypto-factors",
}
PUBLIC_URLS = (
    "https://yangxiaoshawn.github.io/",
    "https://yangxiaoshawn.github.io/projects/casuallab/",
    "https://yangxiaoshawn.github.io/projects/macroeconomics/",
    "https://yangxiaoshawn.github.io/projects/realestate/",
    "https://yangxiaoshawn.github.io/projects/tariff-incidence/",
    "https://yangxiaoshawn.github.io/projects/microstructure/",
    "https://yangxiaoshawn.github.io/projects/em-factor-timing/",
    "https://yangxiaoshawn.github.io/projects/polymarket-factors/",
    "https://yangxiaoshawn.github.io/projects/crypto-factors/",
    "https://yangxiaoshawn.github.io/public-finance/",
    "https://yangxiaoshawn.github.io/public-finance/tariffs-as-a-commodity-tax-paper.pdf",
    "https://yangxiaoshawn.github.io/public-finance/tariffs-as-a-commodity-tax-slides.pdf",
    "https://yangxiaoshawn.github.io/assets/data/microstructure_backtest_reference.json",
    "https://yangxiaoshawn.github.io/robots.txt",
    "https://yangxiaoshawn.github.io/sitemap.xml",
    "https://github.com/YangXiaoShawn/open-economic-quant/tree/main/CasualLab",
    "https://github.com/YangXiaoShawn/open-economic-quant/tree/main/Macroeconomics",
    "https://github.com/YangXiaoShawn/open-economic-quant/tree/main/RealEstate",
    "https://github.com/YangXiaoShawn/open-economic-quant/tree/main/TariffIncidence",
    "https://github.com/YangXiaoShawn/open-economic-quant/tree/main/Microstructure",
    "https://github.com/YangXiaoShawn/open-economic-quant/tree/main/EMFactorTiming",
    "https://github.com/YangXiaoShawn/open-economic-quant/tree/main/PolymarketFactors",
    "https://github.com/YangXiaoShawn/open-economic-quant/tree/main/CryptoFactors",
    "https://huggingface.co/datasets/ShawnChamberlain/open-economic-quant-research-data",
    "https://huggingface.co/spaces/ShawnChamberlain/open-economic-quant-research-observatory",
)


CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\u3000-\u303f\uff00-\uffef]")
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class LangAudit(HTMLParser):
    """Collect visible text that contains Chinese outside a lang="zh-Hans" element.

    The site is bilingual: every Chinese string sits in its own lang="zh-Hans" element next to
    its English twin. Attribute values (alt text, data-title-zh) are not visible text.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, str | None]] = []
        self.stray: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID_TAGS:
            return
        self.stack.append((tag, dict(attrs).get("lang")))

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                return

    def lang(self) -> str:
        for _, lang in reversed(self.stack):
            if lang:
                return lang
        return "en"

    def handle_data(self, data):
        if CJK.search(data) and not self.lang().lower().startswith("zh"):
            self.stray.append(data.strip()[:40])


def stray_chinese(path: Path) -> list[str]:
    """Chinese text outside its language container, for one public artifact."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix in {".html", ".htm"}:
        audit = LangAudit()
        audit.feed(text)
        audit.close()
        return audit.stray
    if path.suffix == ".json":
        found: list[str] = []

        def walk(node, key=None):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(v, k)
            elif isinstance(node, list):
                for item in node:
                    walk(item, key)
            # "alias" is the import matching key (shown only through its bilingual label).
            elif isinstance(node, str) and key not in ("zh", "alias") and CJK.search(node):
                found.append(node[:40])

        walk(json.loads(text))
        return found
    return [line[:40] for line in text.splitlines() if CJK.search(line)]


def check_staging(staging: Path) -> list[str]:
    """Homepage and published section index.html files exist; repo docs do not."""
    if not staging.is_absolute():
        staging = (Path.cwd() / staging).resolve()
    failures: list[str] = []
    if not (staging / "index.html").is_file():
        failures.append(f"staged homepage missing: {staging / 'index.html'}")
    for route in (*STAGED_SECTIONS, *OEQ_SECTIONS):
        path = staging / route / "index.html"
        if not path.is_file():
            failures.append(f"staged section missing: {route}/index.html")
    for name in STAGING_EXCLUDED:
        if (staging / name).exists():
            failures.append(f"staged site includes excluded path: {name}")
    return failures


def section_urls() -> tuple[str, ...]:
    """Homepage and the published section pages, read-only."""
    pages = (f"{SITE_URL}/",)
    pages += tuple(f"{SITE_URL}/{route}/" for route in (*STAGED_SECTIONS, *OEQ_SECTIONS))
    return pages


def online_status(url: str) -> int:
    request = Request(url, headers={"User-Agent": "observatory-deployment-verifier"})
    try:
        with urlopen(request, timeout=20) as response:
            return response.status
    except HTTPError as exc:
        return exc.code
    except URLError:
        return 0


def online_json(url: str):
    request = Request(url, headers={"User-Agent": "observatory-deployment-verifier"})
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--hf-only", action="store_true", help="Verify the pinned Hugging Face release without checking Pages or GitHub URLs.")
    parser.add_argument("--staging", type=Path, help="Staged site directory. Require the homepage and each published section index.html, and reject excluded repository paths.")
    args = parser.parse_args()
    build_portfolio(check=True)
    build_pages(check=True)
    import sys as _sys
    _orig_argv = _sys.argv[:]
    try:
        _sys.argv = ["build_site_data.py", "--check"]
        build_site_data_main()
    finally:
        _sys.argv = _orig_argv
    required = [
        ROOT / "index.html",
        ROOT / "404.html",
        ROOT / "robots.txt",
        ROOT / "sitemap.xml",
        ROOT / "feed.xml",
        ROOT / "assets" / "css" / "portfolio.css",
        ROOT / "assets" / "css" / "site.css",
        ROOT / "assets" / "css" / "trove.css",
        ROOT / "assets" / "js" / "site.js",
        ROOT / "assets" / "data" / "progress.json",
        ROOT / "assets" / "brand" / "trove" / "trove-lockup.png",
        ROOT / "assets" / "data" / "research_details.json",
        ROOT / "assets" / "data" / "research_stories.json",
        ROOT / "assets" / "data" / "daily_trading_monitor.json",
        ROOT / "assets" / "data" / "evidence.json",
        ROOT / "assets" / "data" / "microstructure_backtest_reference.json",
        ROOT / "assets" / "data" / "projects.json",
        ROOT / "assets" / "og-visual-2026.png",
        ROOT / "projects" / "casuallab" / "index.html",
        ROOT / "projects" / "macroeconomics" / "index.html",
        ROOT / "projects" / "realestate" / "index.html",
        ROOT / "projects" / "tariff-incidence" / "index.html",
        ROOT / "projects" / "microstructure" / "index.html",
        ROOT / "projects" / "em-factor-timing" / "index.html",
        ROOT / "projects" / "polymarket-factors" / "index.html",
        ROOT / "projects" / "crypto-factors" / "index.html",
        ROOT / "apps" / "space" / "app.py",
        ROOT / "apps" / "space" / "README.md",
        ROOT / "apps" / "space" / "index.html",
        ROOT / "apps" / "space" / "styles.css",
        ROOT / "apps" / "space" / "portfolio.css",
        ROOT / "apps" / "space" / "app.js",
        ROOT / "apps" / "space" / "evidence.json",
        ROOT / "apps" / "space" / "microstructure_backtest_reference.json",
        ROOT / "apps" / "space" / "favicon.svg",
        ROOT / "apps" / "space" / "catalog" / "Microstructure.json",
        ROOT / "apps" / "space" / "catalog" / "EMFactorTiming.json",
        ROOT / "apps" / "space" / "catalog" / "PolymarketFactors.json",
        ROOT / "apps" / "space" / "catalog" / "CryptoFactors.json",
    ]
    required.extend(ROOT / route / "index.html" for route in ROUTES)
    required.extend(ROOT / "public-finance" / name for name in PUBLIC_FINANCE_FILES)
    missing = [str(path.relative_to(ROOT)) for path in required if not path.exists()]
    failures = [f"missing {path}" for path in missing]

    catalog_path = ROOT / "assets" / "data" / "projects.json"
    if catalog_path.exists():
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        if {item.get("slug") for item in catalog.get("projects", [])} != EXPECTED_SLUGS:
            failures.append("generated catalog does not contain exactly the eight published projects")

    evidence_path = ROOT / "assets" / "data" / "evidence.json"
    if evidence_path.exists():
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        portfolio = evidence.get("portfolio", {})
        portfolio_projects = portfolio.get("projects", {})
        if set(portfolio_projects) != EXPECTED_SLUGS or set(evidence.get("projects", {})) != EXPECTED_SLUGS:
            failures.append("evidence catalog does not contain exactly the eight published projects")
        if sum(item.get("files", 0) for item in portfolio_projects.values()) != portfolio.get("total_files"):
            failures.append("portfolio project file counts do not sum to total_files")
        if sum(portfolio.get("categories", {}).values()) != portfolio.get("total_files"):
            failures.append("portfolio category counts do not sum to total_files")
        for slug, item in portfolio_projects.items():
            if sum(item.get(category, 0) for category in ("code", "data", "reports", "tests")) != item.get("files"):
                failures.append(f"portfolio category counts do not sum for {slug}")
        for slug, project in evidence.get("projects", {}).items():
            for field in ("question", "method", "finding", "note", "chart_caption", "source"):
                if not str(project.get(field, "")).strip():
                    failures.append(f"evidence story omits {field} for {slug}")
            metric_ids = {item.get("id") for item in project.get("metrics", [])}
            if not project.get("series") or project.get("default_metric") not in metric_ids:
                failures.append(f"evidence series or default metric is invalid for {slug}")
            for row in project.get("series", []):
                if not metric_ids.issubset(row):
                    failures.append(f"evidence series omits a metric for {slug}")
                    break
        micro = evidence.get("projects", {}).get("microstructure", {})
        if micro.get("headline", {}).get("value") != "144" or micro.get("default_metric") != "gross_edge_bps":
            failures.append("microstructure evidence does not lead with the audited scenario grid")
        tariff = evidence.get("projects", {}).get("tariff-incidence", {})
        if tariff.get("default_metric") != "customs" or not tariff.get("reference", {}).get("customs_bound"):
            failures.append("tariff evidence does not lead with the customs-value bound")
        space_evidence = ROOT / "apps" / "space" / "evidence.json"
        if space_evidence.exists() and json.loads(space_evidence.read_text(encoding="utf-8")) != evidence:
            failures.append("website and Space evidence catalogs differ")

    reference_path = ROOT / "assets" / "data" / "microstructure_backtest_reference.json"
    space_reference_path = ROOT / "apps" / "space" / "microstructure_backtest_reference.json"
    if reference_path.exists() and space_reference_path.exists():
        reference = json.loads(reference_path.read_text(encoding="utf-8"))
        space_reference = json.loads(space_reference_path.read_text(encoding="utf-8"))
        if space_reference != reference:
            failures.append("website and Space microstructure reference summaries differ")
        scenarios = reference.get("scenarios", [])
        overview = reference.get("overview", {})
        if len(scenarios) != 144 or overview.get("scenario_count") != 144:
            failures.append("microstructure reference summary does not contain exactly 144 scenarios")
        if overview.get("gross_positive_count") != 110 or overview.get("net_positive_count") != 0:
            failures.append("microstructure reference summary has unexpected gross/net positive counts")
        if {row.get("fee_edge_bps") for row in scenarios} != {4.0}:
            failures.append("microstructure reference summary does not preserve the frozen 4 bp fee")
        if any(abs(row.get("gross_pnl_usdt", 0) - row.get("fees_usdt", 0) - row.get("net_pnl_usdt", 0)) > 2e-6 for row in scenarios):
            failures.append("microstructure reference summary violates gross minus fees equals net P&L")
        if any(reference.get("claim_boundary", {}).values()):
            failures.append("microstructure reference summary authorizes a prohibited claim")
        if reference.get("provenance", {}).get("source_commit") != "b918673405226467d6e5c2fa1f2fac59cca19d03":
            failures.append("microstructure reference summary source commit changed unexpectedly")
        disclaimer = str(reference.get("disclaimer", "")).lower()
        if "research reference only" not in disclaimer or "not live trading" not in disclaimer or "must not be summed" not in disclaimer:
            failures.append("microstructure reference summary is missing required public warnings")

    home_path = ROOT / "index.html"
    if home_path.exists() and "assets/og-visual-2026.png" not in home_path.read_text(encoding="utf-8"):
        failures.append("homepage does not reference the current social preview")

    for path in required:
        if path.exists() and path.suffix in {".html", ".md", ".json", ".txt", ".xml"}:
            stray = stray_chinese(path)
            if stray:
                failures.append(
                    f"{path.relative_to(ROOT)} has Chinese text outside a lang=\"zh-Hans\" element: {stray[0]!r}"
                )

    section_online = section_urls() if args.online else ()
    if args.online:
        for url in PUBLIC_URLS:
            status = online_status(url)
            if status < 200 or status >= 400:
                failures.append(f"public URL returned {status}: {url}")
        for url in section_online:
            status = online_status(url)
            if status < 200 or status >= 400:
                failures.append(f"section URL returned {status}: {url}")
    if args.staging:
        failures.extend(check_staging(args.staging))
    if args.online or args.hf_only:
        try:
            from huggingface_hub import HfApi
            from huggingface_hub.hf_api import RepoFile

            evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
            revision = evidence["dataset_revision"]
            local_microstructure_catalog = json.loads(
                (ROOT / "apps" / "space" / "catalog" / "Microstructure.json").read_text(encoding="utf-8")
            )
            api = HfApi()
            remote_nodes = api.list_repo_tree(
                DATASET_ID,
                path_in_repo="Microstructure",
                repo_type="dataset",
                revision=revision,
                recursive=True,
                expand=False,
            )
            remote_microstructure_catalog = sorted(
                (
                    {
                        "type": "file",
                        "path": node.path,
                        "size": node.size,
                        "category": next(
                            item["category"]
                            for item in local_microstructure_catalog
                            if item["path"] == node.path
                        ),
                    }
                    for node in remote_nodes
                    if isinstance(node, RepoFile)
                ),
                key=lambda item: item["path"],
            )
            if remote_microstructure_catalog != local_microstructure_catalog:
                failures.append("remote Dataset Microstructure tree differs from the 133-file release catalog")

            space_base = f"https://huggingface.co/spaces/{SPACE_ID}/resolve/main"
            remote_space_catalog = online_json(f"{space_base}/catalog/Microstructure.json")
            if remote_space_catalog != local_microstructure_catalog:
                failures.append("remote Space Microstructure catalog differs from the release catalog")
            remote_space_evidence = online_json(f"{space_base}/evidence.json")
            if remote_space_evidence != evidence:
                failures.append("remote Space evidence does not match the website or pinned Dataset revision")
            remote_space_reference = online_json(f"{space_base}/microstructure_backtest_reference.json")
            if remote_space_reference != reference:
                failures.append("remote Space microstructure reference differs from the verified local summary")
            status_url = f"https://huggingface.co/datasets/{DATASET_ID}/resolve/{revision}/Microstructure/STATUS.md"
            if online_status(status_url) != 200:
                failures.append("pinned Microstructure STATUS evidence is not available from the Dataset")
        except Exception as exc:
            failures.append(f"Hugging Face release-integrity check failed: {type(exc).__name__}: {exc}")

    if failures:
        raise SystemExit("Verification failed:\n- " + "\n- ".join(failures))
    print(
        f"verify-ok local={len(required)} "
        f"online={len(PUBLIC_URLS) if args.online else 0} "
        f"sections_online={len(section_online)} "
        f"staging_sections={len(STAGED_SECTIONS) + len(OEQ_SECTIONS) if args.staging else 0} "
        f"hf_integrity={int(args.online or args.hf_only)}"
    )


if __name__ == "__main__":
    main()
