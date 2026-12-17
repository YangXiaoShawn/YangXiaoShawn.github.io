import json
from pathlib import Path

import forbidden_names
import import_public_progress as importer

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "progress_public_v1.json"
TEMPLATE = ROOT / "tests" / "fixtures" / "progress_template.json"
PUBLISHED = ROOT / "assets" / "data" / "progress.json"
PRODUCTION_TEMPLATE = ROOT / "config" / "progress_public_template.json"


def write_hashes(path: Path, names: list[str]) -> None:
    lines = []
    for name in names:
        normalized = "".join(ch for ch in name.lower() if ch.isalnum())
        lines.append(forbidden_names.digest(normalized))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_import(tmp_path: Path, public: Path, capsys):
    hashes = tmp_path / "hashes.txt"
    write_hashes(hashes, ["sentinel-marker"])
    output = tmp_path / "progress.json"
    code = importer.main([
        str(public),
        "--template", str(TEMPLATE),
        "--hashes", str(hashes),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    return code, output, captured.out, captured.err


def values(metrics, label):
    return [metric["value"] for metric in metrics if metric["label"]["en"] == label]


def test_template_lists_every_public_section_and_no_aliases():
    document = json.loads(PRODUCTION_TEMPLATE.read_text(encoding="utf-8"))
    assert document["schema"] == "homepage.progress_template.v1"
    assert [section["id"] for section in document["sections"]] == list(importer.SECTION_ORDER)
    assert document["performance_fields"] == ["annualized_return", "sharpe", "max_drawdown"]
    for section in document["sections"]:
        assert section["entries"] == []
    finance = next(section for section in document["sections"] if section["id"] == "finance_os")
    assert finance["version"] == "v0.5"
    assert finance["capabilities"] == []
    assert set(finance["disclaimer"]) == {"en", "zh"}


def test_import_maps_counts_names_and_performance(tmp_path, capsys):
    published_before = PUBLISHED.read_bytes()
    code, output, stdout, stderr = run_import(tmp_path, FIXTURE, capsys)
    assert code == 0, stderr
    assert "privacy checks passed" in stdout
    assert PUBLISHED.read_bytes() == published_before
    text = output.read_text(encoding="utf-8")
    snapshot = json.loads(text)

    assert snapshot["generated_at"] == "2026-12-20"
    assert set(snapshot) == {"generated_at", *importer.SECTION_ORDER}
    bank = snapshot["research_bank"]
    assert bank["streams"] == []
    assert bank["updated"] == "2026-12-20"
    assert values(bank["metrics"], "Catalogued") == ["7"]
    assert bank["progress"] == [{
        "done": 0,
        "label": {"en": "Reproduced share", "zh": "复现占比"},
        "total": 7,
        "unit": {"en": "items", "zh": "项"},
    }]

    research = snapshot["individual_research"]
    assert [stream["id"] for stream in research["streams"]] == ["east-atlas", "north-ledger"]
    assert research["updated"] == "2026-12-18"
    assert values(research["metrics"], "Catalogued") == ["23"]
    assert values(research["metrics"], "Reproduced") == ["3"]
    assert values(research["metrics"], "Strategies") == ["5"]
    assert values(research["metrics"], "Backtested") == ["3"]
    assert values(research["metrics"], "Paper strategies") == ["1"]
    assert values(research["metrics"], "Live strategies") == ["0"]
    assert [(bar["done"], bar["total"]) for bar in research["progress"]] == [(3, 23), (3, 5)]

    east, north = research["streams"]
    assert east["status"] == "maintained"
    assert east["updated"] == "2026-12-10"
    assert east["label"] == {"en": "East atlas", "zh": "东图"}
    assert values(east["metrics"], "Catalogued") == ["6"]
    assert north["status"] == "active"
    assert north["updated"] == "2026-12-14"
    assert north["label"] == {"en": "North ledger", "zh": "北账"}
    assert values(north["metrics"], "Reproduced") == ["2"]
    assert values(north["metrics"], "Catalogued") == ["4"]
    assert values(north["metrics"], "Annualized return") == ["25%", "12%", "5%"]
    assert values(north["metrics"], "Sharpe ratio") == ["1.1", "0.8", "0.4"]
    assert values(north["metrics"], "Maximum drawdown") == ["-22%", "-15%", "-8%"]
    assert values(north["metrics"], "Annualized volatility") == ["18%"]
    returns = [metric for metric in north["metrics"] if metric["label"]["en"] == "Annualized return"]
    assert [metric["detail"]["en"] for metric in returns] == [
        "Backtest, 2018-01-01 to 2023-12-31",
        "Paper trading, 2026-01-01 to 2026-12-01",
        "Live trading, 2026-06-01 to 2026-12-01",
    ]

    for banned in (
        "unlisted-harbor",
        "sealed-room",
        "folded-brook",
        "missing-ridge",
        "Folded brook",
        "Missing ridge",
        "drop this label",
        "丢弃这段标题",
        "do-not-copy",
        "Scratch",
        "CASH",
        "Cash",
        "现金",
        "33%",
        "11%",
        "1.4",
        "0.7",
        "3.5",
        "2.5",
        "9.5",
        "turnover",
        "benchmark",
        "commission",
        "\"performance\"",
        "\"100\"",
        "\"50\"",
    ):
        assert banned not in text

    assert snapshot["courses"]["metrics"] == []
    assert snapshot["courses"]["streams"] == []
    assert snapshot["finance_os"]["version"] == "v0.5"
    assert snapshot["finance_os"]["capabilities"] == []
    importer.validate_schema(snapshot)
    for name in importer.SECTION_ORDER:
        importer.validate_section(name, snapshot[name])


def test_aggregate_row_rejects_anything_but_counts(tmp_path, capsys):
    public = json.loads(FIXTURE.read_text(encoding="utf-8"))
    public["sections"][0]["aggregate"][0]["label"] = "named aggregate"
    path = tmp_path / "public.json"
    path.write_text(json.dumps(public), encoding="utf-8")
    code, output, _stdout, stderr = run_import(tmp_path, path, capsys)
    assert code == 1
    assert "aggregate item must contain only counts" in stderr
    assert "named aggregate" not in stderr
    assert not output.exists()


def test_amount_field_and_money_text_are_refused(tmp_path, capsys):
    public = json.loads(FIXTURE.read_text(encoding="utf-8"))
    public["sections"][2]["public"][0]["amount"] = 1000000
    path = tmp_path / "amount.json"
    path.write_text(json.dumps(public), encoding="utf-8")
    code, output, _stdout, stderr = run_import(tmp_path, path, capsys)
    assert code == 1
    assert stderr.strip() == "error: leak: money_or_holdings"
    assert "1000000" not in stderr
    assert "amount" not in stderr
    assert not output.exists()

    public = json.loads(FIXTURE.read_text(encoding="utf-8"))
    public["sections"][2]["public"][0]["metrics"][0]["value"] = "预算 100万元"
    path = tmp_path / "money.json"
    path.write_text(json.dumps(public), encoding="utf-8")
    code, output, _stdout, stderr = run_import(tmp_path, path, capsys)
    assert code == 1
    assert stderr.strip() == "error: leak: money_or_holdings"
    assert "100万元" not in stderr
    assert not output.exists()


def test_hashed_name_in_the_public_file_is_refused(tmp_path, capsys):
    public = json.loads(FIXTURE.read_text(encoding="utf-8"))
    public["sections"][2]["public"][1]["public_alias"] = "violet-crate-ult"
    path = tmp_path / "named.json"
    path.write_text(json.dumps(public), encoding="utf-8")
    hashes = tmp_path / "hashes.txt"
    write_hashes(hashes, ["violet-crate-ult"])
    output = tmp_path / "progress.json"
    code = importer.main([
        str(path),
        "--template", str(TEMPLATE),
        "--hashes", str(hashes),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 1
    assert captured.err.strip() == "error: leak: private_name"
    assert "violet" not in captured.err
    assert "crate" not in captured.err
    assert not output.exists()


def test_percent_and_count_formatting():
    assert importer.format_count(1234) == "1,234"
    assert importer.format_percent(0.12) == "12%"
    assert importer.format_percent(-0.08) == "-8%"
    assert importer.format_decimal(1.1) == "1.1"


def test_published_snapshot_still_validates():
    snapshot = json.loads(PUBLISHED.read_text(encoding="utf-8"))
    importer.validate_schema(snapshot)


def _stream(stream_id: str) -> dict:
    return {
        "id": stream_id,
        "label": {"en": stream_id, "zh": stream_id},
        "summary": {"en": "Kept row.", "zh": "保留的行。"},
        "status": "maintained",
        "updated": "2026-12-01",
        "metrics": [],
    }


def test_empty_entries_use_public_aliases(tmp_path, capsys):
    published_before = PUBLISHED.read_bytes()
    hashes = tmp_path / "hashes.txt"
    write_hashes(hashes, ["sentinel-marker"])
    output = tmp_path / "progress.json"
    code = importer.main([
        str(FIXTURE),
        "--template", str(PRODUCTION_TEMPLATE),
        "--hashes", str(hashes),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    assert "projects=4" in captured.out
    assert PUBLISHED.read_bytes() == published_before
    snapshot = json.loads(output.read_text(encoding="utf-8"))
    research = snapshot["individual_research"]
    assert [stream["id"] for stream in research["streams"]] == [
        "north-ledger", "unlisted-harbor", "folded-brook", "east-atlas",
    ]
    for stream in research["streams"]:
        assert stream["alias"] == stream["id"]
        assert stream["label"] == {"en": stream["id"], "zh": stream["id"]}
        assert stream["ci"] == "unknown"
        assert stream["progress"]
        assert any(item["total"] > 0 for item in stream["progress"])
    north = research["streams"][0]
    assert north["stage"] == "paper_trading"
    assert [(bar["done"], bar["total"]) for bar in north["progress"]] == [(2, 4), (2, 3)]
    assert values(research["metrics"], "Catalogued") == ["73"]
    assert values(research["metrics"], "Verified against the source") == ["1"]
    assert values(research["metrics"], "Out of sample") == ["1"]
    text = output.read_text(encoding="utf-8")
    for banned in ("sealed-room", "do-not-copy", "Scratch", "CASH", "33%", "11%", "万元"):
        assert banned not in text
    importer.validate_schema(snapshot)
    for name in importer.SECTION_ORDER:
        importer.validate_section(name, snapshot[name])


def test_template_entry_is_an_allow_list_and_overrides_the_alias(tmp_path, capsys):
    document = json.loads(PRODUCTION_TEMPLATE.read_text(encoding="utf-8"))
    research = next(section for section in document["sections"] if section["id"] == "individual_research")
    research["entries"] = [{
        "id": "east-atlas",
        "alias": "east-atlas",
        "visibility": "public",
        "label": {"en": "East atlas", "zh": "东图"},
        "summary": {"en": "Override summary.", "zh": "覆盖摘要。"},
    }]
    template = tmp_path / "template.json"
    template.write_text(json.dumps(document), encoding="utf-8")
    hashes = tmp_path / "hashes.txt"
    write_hashes(hashes, ["sentinel-marker"])
    output = tmp_path / "progress.json"
    code = importer.main([
        str(FIXTURE),
        "--template", str(template),
        "--hashes", str(hashes),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    snapshot = json.loads(output.read_text(encoding="utf-8"))
    streams = snapshot["individual_research"]["streams"]
    assert [stream["id"] for stream in streams] == ["east-atlas"]
    assert streams[0]["label"] == {"en": "East atlas", "zh": "东图"}
    assert streams[0]["alias"] == "east-atlas"
    text = output.read_text(encoding="utf-8")
    for banned in ("unlisted-harbor", "folded-brook", "sealed-room", "north-ledger"):
        assert banned not in text


def test_curated_copy_survives_an_empty_template(tmp_path, capsys):
    hashes = tmp_path / "hashes.txt"
    write_hashes(hashes, ["sentinel-marker"])
    output = tmp_path / "progress.json"
    previous = {
        "generated_at": "2026-12-12",
        "research_bank": {
            "summary": {"en": "Curated bank introduction.", "zh": "策展的研究库简介。"},
            "milestones": [{
                "date": "2026-10-15",
                "status": "done",
                "label": {"en": "Imported", "zh": "已导入"},
            }],
            "metrics": [{
                "label": {"en": "Catalogued", "zh": "已登记"},
                "value": "999",
            }],
            "progress": [],
            "streams": [_stream("kept-family")],
            "updated": "2026-12-01",
        },
        "individual_research": {
            "summary": {"en": "Curated research introduction.", "zh": "策展的研究简介。"},
            "milestones": [],
            "metrics": [],
            "progress": [],
            "streams": [_stream("gone-family")],
            "updated": "2026-12-01",
        },
        "finance_os": {
            "summary": {"en": "Curated engine introduction.", "zh": "策展的引擎简介。"},
            "disclaimer": {"en": "Curated disclaimer text.", "zh": "策展的声明。"},
            "version": "v0.5",
            "capabilities": [{
                "label": {"en": "Institutional holdings", "zh": "机构持仓"},
                "summary": {"en": "Public filing coverage.", "zh": "公开披露覆盖。"},
            }],
            "metrics": [{
                "label": {"en": "Factors", "zh": "因子"},
                "value": "17",
            }],
            "progress": [],
            "milestones": [],
            "streams": [_stream("kept-module")],
            "updated": "2026-12-03",
        },
    }
    output.write_text(json.dumps(previous), encoding="utf-8")
    code = importer.main([
        str(FIXTURE),
        "--template", str(PRODUCTION_TEMPLATE),
        "--hashes", str(hashes),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    snapshot = json.loads(output.read_text(encoding="utf-8"))
    bank = snapshot["research_bank"]
    assert bank["summary"]["en"] == "Curated bank introduction."
    assert bank["milestones"][0]["label"]["en"] == "Imported"
    assert values(bank["metrics"], "Catalogued") == ["7"]
    assert [stream["id"] for stream in bank["streams"]] == ["kept-family"]
    assert "999" not in output.read_text(encoding="utf-8")
    research = snapshot["individual_research"]
    assert research["summary"]["en"] == "Curated research introduction."
    assert "gone-family" not in output.read_text(encoding="utf-8")
    assert [stream["id"] for stream in research["streams"]][0] == "north-ledger"
    finance = snapshot["finance_os"]
    assert finance["summary"]["en"] == "Curated engine introduction."
    assert finance["disclaimer"]["en"] == "Curated disclaimer text."
    assert finance["capabilities"][0]["label"]["zh"] == "机构持仓"
    assert finance["capabilities"][0]["label"]["en"] == "Institutional holdings"
    assert values(finance["metrics"], "Factors") == ["17"]
    assert [stream["id"] for stream in finance["streams"]] == ["kept-module"]
    assert finance["updated"] == "2026-12-03"
    assert "For research reference only" not in output.read_text(encoding="utf-8")


def test_curated_private_name_is_refused(tmp_path, capsys):
    hashes = tmp_path / "hashes.txt"
    write_hashes(hashes, ["sentinel-marker"])
    output = tmp_path / "progress.json"
    previous = {
        "research_bank": {
            "summary": {"en": "See sentinel-marker.", "zh": "参见 sentinel-marker。"},
        }
    }
    output.write_text(json.dumps(previous), encoding="utf-8")
    before = output.read_bytes()
    code = importer.main([
        str(FIXTURE),
        "--template", str(PRODUCTION_TEMPLATE),
        "--hashes", str(hashes),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 1
    assert captured.err.strip() == "error: leak: private_name"
    assert "sentinel" not in captured.err
    assert output.read_bytes() == before


def test_ratios_and_contract_codes_are_not_paths_and_order_flow_is_not_an_order():
    assert importer.leak_category("Harry Browne 40/30/30 paper track") is None
    assert importer.leak_category("IF/T trend and T/TF carry") is None
    assert importer.leak_category("Order Flow to Price Impact website status") is None
    assert importer.leak_category("订单流与价格冲击网站状态") is None
    assert importer.leak_category("paper/main.tex") == "path"
    assert importer.leak_category("FROZEN.md") == "path"
    assert importer.leak_category("place the orders tomorrow") == "order"
    assert importer.leak_category("委托单") == "order"
    assert importer.leak_category("订单数量") == "order"


def test_display_name_aliases_get_a_stable_page_id(tmp_path, capsys):
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    names = ["宏观论文复现", "Open Economic Quant"]
    research = next(section for section in document["sections"] if section["id"] == "individual_research")
    kept = [item for item in research["public"] if item.get("visibility", "public") == "public"][:2]
    for item, name in zip(kept, names):
        item["public_alias"] = name
    research["public"] = kept
    public = tmp_path / "public.json"
    public.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    hashes = tmp_path / "hashes.txt"
    write_hashes(hashes, ["sentinel-marker"])
    output = tmp_path / "progress.json"
    code = importer.main([
        str(public), "--template", str(PRODUCTION_TEMPLATE), "--hashes", str(hashes), "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    streams = json.loads(output.read_text(encoding="utf-8"))["individual_research"]["streams"]
    assert [stream["alias"] for stream in streams] == names
    assert [stream["label"] for stream in streams] == [
        {"en": "Macro paper replications", "zh": "宏观论文复现"},
        {"en": "Open Economic Quant", "zh": "Open Economic Quant"},
    ]
    ids = [stream["id"] for stream in streams]
    assert all(importer.ID_RE.match(stream_id) for stream_id in ids)
    assert ids == [importer.entry_id(name) for name in names]
    assert importer.entry_id("north-ledger") == "north-ledger"
    assert importer.entry_id("x" * 81) != importer.entry_id("x" * 82)


def _zero_counts():
    return {
        "replication": {
            "catalogued": 0,
            "queued": 0,
            "in_progress": 0,
            "reproduced": 0,
            "verified": 0,
            "failed": 0,
            "not_reproducible": 0,
        },
        "strategy": {
            "total": 0,
            "backtested": 0,
            "oos_validated": 0,
            "paper_trading": 0,
            "live": 0,
        },
    }


def _research_metrics():
    return [
        {
            "key": "targets_total",
            "label": {"en": "Targets", "zh": "目标数"},
            "unit": "count",
            "value": 23,
        },
        {
            "key": "hit_ratio",
            "label": {"en": "Hit rate", "zh": "命中率"},
            "unit": "ratio",
            "value": 0.75,
        },
        {
            "key": "macro_hit",
            "label": {"en": "Macro hit rate", "zh": "宏观命中率"},
            "unit": "ratio",
            "value": 0.8333333333333334,
        },
    ]


def _research_item(alias, *, kind=None):
    item = {
        "public_alias": alias,
        "as_of": "2026-12-09",
        "stage": "maintained",
        "counts": _zero_counts(),
        "metrics": _research_metrics(),
    }
    if kind is not None:
        item["type"] = kind
    return item


def _import_mutated(tmp_path, public, capsys, previous=None):
    hashes = tmp_path / "hashes.txt"
    write_hashes(hashes, ["sentinel-marker"])
    output = tmp_path / "progress.json"
    if previous is not None:
        output.write_text(json.dumps(previous), encoding="utf-8")
    path = tmp_path / "public.json"
    path.write_text(json.dumps(public, ensure_ascii=False), encoding="utf-8")
    code = importer.main([
        str(path),
        "--template", str(PRODUCTION_TEMPLATE),
        "--hashes", str(hashes),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    return code, output, captured


def test_research_project_keeps_its_own_metrics(tmp_path, capsys):
    public = json.loads(FIXTURE.read_text(encoding="utf-8"))
    economics = next(section for section in public["sections"] if section["id"] == "economics_2030")
    economics["public"] = [_research_item("china-macro", kind="research")]
    code, output, captured = _import_mutated(tmp_path, public, capsys)
    assert code == 0, captured.err
    snapshot = json.loads(output.read_text(encoding="utf-8"))
    section = snapshot["economics_2030"]
    assert values(section["metrics"], "Targets") == ["23"]
    assert values(section["metrics"], "Hit rate") == ["75%"]
    assert values(section["metrics"], "Macro hit rate") == ["83.33%"]
    assert values(section["metrics"], "Catalogued") == []
    assert section["progress"] == []
    assert [stream["id"] for stream in section["streams"]] == ["china-macro"]
    stream = section["streams"][0]
    assert stream["kind"] == "research"
    assert stream["progress"] == []
    assert stream["summary"]["en"] == "Public metrics for this research project."
    assert values(stream["metrics"], "Strategies") == []
    # The same zeros-plus-metrics shape is research when type is absent.
    economics["public"] = [_research_item("china-macro")]
    code, output, captured = _import_mutated(tmp_path, public, capsys)
    assert code == 0, captured.err
    again = json.loads(output.read_text(encoding="utf-8"))["economics_2030"]
    assert values(again["metrics"], "Targets") == ["23"]
    assert again["streams"][0]["kind"] == "research"
    # An explicit strategy book keeps the eight count cells, even when they are zero.
    book = _research_item("zero-book", kind="strategy")
    book["metrics"] = [{
        "key": "scratch",
        "label": {"en": "Scratch", "zh": "草稿"},
        "unit": "text",
        "value": "do-not-copy",
    }]
    economics["public"] = [book]
    code, output, captured = _import_mutated(tmp_path, public, capsys)
    assert code == 0, captured.err
    text = output.read_text(encoding="utf-8")
    strategy = json.loads(text)["economics_2030"]["streams"][0]
    assert "kind" not in strategy
    assert values(strategy["metrics"], "Catalogued") == ["0"]
    assert "do-not-copy" not in text


def test_several_research_projects_do_not_restore_old_zeros(tmp_path, capsys):
    public = json.loads(FIXTURE.read_text(encoding="utf-8"))
    economics = next(section for section in public["sections"] if section["id"] == "economics_2030")
    economics["public"] = [_research_item("macro-one"), _research_item("macro-two")]
    previous = {
        "economics_2030": {
            "metrics": [{"label": {"en": "Catalogued", "zh": "已登记"}, "value": "999"}],
            "progress": [{
                "done": 0,
                "total": 8,
                "label": {"en": "Replications reproduced", "zh": "复现完成"},
                "unit": {"en": "items", "zh": "项"},
            }],
            "streams": [],
            "updated": "2026-12-01",
        }
    }
    code, output, captured = _import_mutated(tmp_path, public, capsys, previous)
    assert code == 0, captured.err
    text = output.read_text(encoding="utf-8")
    section = json.loads(text)["economics_2030"]
    assert section["metrics"] == []
    assert section["progress"] == []
    assert [stream["id"] for stream in section["streams"]] == ["macro-one", "macro-two"]
    assert "999" not in text
    assert all(stream["kind"] == "research" for stream in section["streams"])


def test_alias_without_an_english_name_gets_a_neutral_english_label():
    labels = importer.load_alias_labels({"已命名": {"en": "Named", "zh": "已命名"}})
    assert importer.alias_label("已命名", labels) == {"en": "Named", "zh": "已命名"}
    assert importer.alias_label("未命名项目", labels) == {"en": importer.UNNAMED_LABEL_EN, "zh": "未命名项目"}
    assert importer.alias_label("Plain Name", labels) == {"en": "Plain Name", "zh": "Plain Name"}
    for bad in ({"x": {"en": "中文", "zh": "中文"}}, {"x": "only text"}, ["x"]):
        try:
            importer.load_alias_labels(bad)
        except importer.ProgressImportError:
            continue
        raise AssertionError(f"accepted {bad!r}")
