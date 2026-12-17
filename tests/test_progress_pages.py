"""Build section pages from a fixture import without touching the published snapshot."""

import json
import re
from datetime import date
from pathlib import Path

import build_pages
import build_site_data
import import_public_progress as importer

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "progress_public_v1.json"
TEMPLATE = ROOT / "tests" / "fixtures" / "progress_template.json"
PRODUCTION = ROOT / "config" / "progress_public_template.json"
PUBLISHED = ROOT / "assets" / "data" / "progress.json"
HASHES = ROOT / "config" / "forbidden_name_hashes.txt"
PROFILE = json.loads((ROOT / "content" / "profile.json").read_text(encoding="utf-8"))

PUBLIC_ROWS = {
    "north-ledger": "2026-12-14",
    "unlisted-harbor": "2026-12-19",
    "folded-brook": "2026-12-18",
    "east-atlas": "2026-12-10",
}
AMOUNT_TOKENS = (
    "$",
    "¥",
    "￥",
    "万元",
    "亿元",
    "美元",
    "holdings",
    "positions",
    "amount",
    "nav",
    "turnover",
    "benchmark",
    "commission",
    "33%",
    "11%",
)


def import_snapshot(tmp_path: Path, template: Path, capsys):
    published = PUBLISHED.read_bytes()
    output = tmp_path / "progress.json"
    code = importer.main([
        str(FIXTURE),
        "--template", str(template),
        "--hashes", str(HASHES),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    assert PUBLISHED.read_bytes() == published
    return json.loads(output.read_text(encoding="utf-8"))


def render(progress: dict) -> dict[str, str]:
    return {
        "home": build_pages.page_home(PROFILE, progress),
        "bank": build_pages.page_research_bank(progress),
        "trove": build_pages.page_trove(progress),
        "enlightenment": build_pages.page_enlightenment(progress),
        "economics": build_pages.page_economics_2030(progress),
        "courses": build_pages.page_courses(progress),
        "research": build_site_data.research_document(progress),
    }


def articles(html: str, alias: str) -> list[str]:
    pattern = rf'<article class="board-row" role="row" data-project="{re.escape(alias)}">.*?</article>'
    return re.findall(pattern, html, flags=re.S)


def overview_value(html: str, label: str) -> str:
    match = re.search(
        rf'<strong class="num">([^<]*)</strong><span lang="en">{re.escape(label)}</span>',
        html,
    )
    assert match, label
    return match.group(1)


def test_production_template_pages_list_public_projects(tmp_path, capsys):
    progress = import_snapshot(tmp_path, PRODUCTION, capsys)
    pages = render(progress)
    research = pages["research"]
    for alias, updated in PUBLIC_ROWS.items():
        rows = articles(research, alias)
        assert len(rows) == 1, alias
        assert 'class="bar"' in rows[0]
        assert updated in rows[0]
        assert rows[0].count(f'data-project="{alias}"') == 1
    north = articles(research, "north-ledger")[0]
    for shown in ("25%", "12%", "5%"):
        assert shown in north
    assert "18%" not in north

    blob = "\n".join(pages.values())
    for banned in ("sealed-room", "do-not-copy", "Scratch", "missing-ridge"):
        assert banned not in blob
    boards = "\n".join(re.findall(r'<article class="board-row".*?</article>', blob, flags=re.S))
    lowered = boards.lower()
    for token in AMOUNT_TOKENS:
        assert token.lower() not in lowered

    home = pages["home"]
    assert overview_value(home, "Verified replications") == "1"
    assert overview_value(home, "Backtested") == "3"
    assert overview_value(home, "Out of sample") == "1"
    assert overview_value(home, "Paper") == "1"
    assert overview_value(home, "Live") == "0"
    assert overview_value(home, "Engine") == "v0.5"
    north_row = re.search(r'<tr data-strategy="north-ledger">.*?</tr>', home, flags=re.S)
    assert north_row, "strategy integration table"
    assert 'data-stage="n/a"' in north_row.group(0)
    assert north_row.group(0).count(">n/a<") >= 2
    assert 'class="strategy-integration"' in pages["enlightenment"]
    assert "sealed-room" not in pages["enlightenment"]
    assert 'class="board"' not in pages["economics"]
    assert 'class="board"' not in pages["courses"]
    assert articles(pages["bank"], "north-ledger") == []


def test_allow_list_template_hides_unnamed_projects(tmp_path, capsys):
    progress = import_snapshot(tmp_path, TEMPLATE, capsys)
    pages = render(progress)
    research = pages["research"]
    for alias, updated in {"east-atlas": "2026-12-10", "north-ledger": "2026-12-14"}.items():
        rows = articles(research, alias)
        assert len(rows) == 1
        assert 'class="bar"' in rows[0]
        assert updated in rows[0]
    blob = "\n".join(pages.values())
    for banned in (
        "folded-brook",
        "unlisted-harbor",
        "sealed-room",
        "missing-ridge",
        "Folded brook",
        "并入溪",
        "do-not-copy",
        "Scratch",
    ):
        assert banned not in blob
    north = articles(research, "north-ledger")[0]
    for shown in ("25%", "12%", "5%"):
        assert shown in north
    for hidden in ("18%", "33%", "11%", "turnover", "benchmark", "commission"):
        assert hidden not in north.lower()
    home = pages["home"]
    assert overview_value(home, "Verified replications") == "—"
    assert overview_value(home, "Backtested") == "3"
    assert overview_value(home, "Out of sample") == "—"
    assert overview_value(home, "Paper") == "1"
    assert overview_value(home, "Live") == "0"
    assert overview_value(home, "Engine") == "v0.5"


def _zero_counts():
    return {
        "replication": {
            "catalogued": 0, "queued": 0, "in_progress": 0, "reproduced": 0,
            "verified": 0, "failed": 0, "not_reproducible": 0,
        },
        "strategy": {
            "total": 0, "backtested": 0, "oos_validated": 0, "paper_trading": 0, "live": 0,
        },
    }


def _write_public(tmp_path, public):
    path = tmp_path / "public.json"
    path.write_text(json.dumps(public), encoding="utf-8")
    return path


def test_research_metrics_and_stale_dates(tmp_path, capsys, monkeypatch):
    public = json.loads(FIXTURE.read_text(encoding="utf-8"))
    economics = next(section for section in public["sections"] if section["id"] == "economics_2030")
    economics["public"] = [{
        "public_alias": "china-macro",
        "as_of": "2026-12-12",
        "stage": "maintained",
        "counts": _zero_counts(),
        "metrics": [
            {"key": "targets_total", "label": {"en": "Targets", "zh": "目标数"}, "unit": "count", "value": 23},
            {"key": "hit_ratio", "label": {"en": "Hit rate", "zh": "命中率"}, "unit": "ratio", "value": 0.75},
        ],
    }]
    trove = next(section for section in public["sections"] if section["id"] == "trove_quant")
    trove["public"] = [{
        "public_alias": "one-book",
        "as_of": "2026-12-13",
        "stage": "validating",
        "counts": {
            "replication": _zero_counts()["replication"],
            "strategy": {
                "total": 1, "backtested": 1, "oos_validated": 0, "paper_trading": 0, "live": 0,
            },
        },
    }]
    output = tmp_path / "progress.json"
    code = importer.main([
        str(_write_public(tmp_path, public)),
        "--template", str(PRODUCTION),
        "--hashes", str(HASHES),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    progress = json.loads(output.read_text(encoding="utf-8"))
    monkeypatch.setattr(build_pages, "build_today", lambda: date(2026, 12, 20))
    assert build_pages.is_stale("2026-12-12")
    assert not build_pages.is_stale("2026-12-13")
    assert not build_pages.is_stale("2026-12-14")
    pages = render(progress)
    economics_html = pages["economics"]
    assert 'class="research-metrics"' in economics_html
    assert "Targets" in economics_html and "75%" in economics_html
    assert "Catalogued" not in economics_html
    assert 'class="metrics"' not in economics_html
    row = articles(economics_html, "china-macro")[0]
    assert "Targets" not in row
    assert "board-updated stale" in row
    assert 'class="data-as-of stale"' in economics_html
    book = articles(pages["trove"], "one-book")[0]
    assert "board-updated stale" not in book
    home_row = re.search(r'<tr data-strategy="one-book">.*?</tr>', pages["home"], flags=re.S)
    assert home_row
    assert 'data-stage="backtest"' in home_row.group(0)
    assert ">n/a<" in home_row.group(0)
    assert "sealed-room" not in pages["home"]
    assert "signal is being updated is not a field" in pages["home"]
