import json
from pathlib import Path

import pytest

import build_progress_snapshot as snapshot
import check_forbidden_names as checker
import forbidden_names

ROOT = Path(__file__).resolve().parents[1]
HASHES = ROOT / "config" / "forbidden_name_hashes.txt"

# Public phrases that must keep working. These are not private repository names.
PUBLIC_PHRASES = (
    "Research Bank",
    "research-bank",
    "Mathematical economics",
    "mathematical-economics",
    "polymarket",
    "PolymarketFactors",
    "teaching",
    "DSGE",
    "dsge",
    "Microstructure",
    "Enlightenment Technologies",
    "International trade literature and replication",
    "Market microstructure and high-frequency trading",
    "Macroeconomics literature and replication",
)


def test_hash_file_is_lowercase_digests_only():
    hashes = forbidden_names.load_hashes(HASHES)
    assert len(hashes) == 23
    text = HASHES.read_text(encoding="utf-8")
    for phrase in PUBLIC_PHRASES:
        assert phrase not in text
        assert not forbidden_names.line_hits(phrase, hashes)


def test_separators_between_adjacent_tokens_match(tmp_path):
    hashes = {forbidden_names.digest("foobar")}
    for sample in ("foo-bar", "foo_bar", "foo/bar", "Foo-Bar", "see foo bar now"):
        assert forbidden_names.line_hits(sample, hashes)
    assert not forbidden_names.line_hits("foo and bar", hashes)
    assert not forbidden_names.line_hits("foobarred", hashes)

    longer = {forbidden_names.digest("aabbcc")}
    assert forbidden_names.line_hits("aa-bb-cc", longer)
    assert forbidden_names.line_hits("aa_bb/cc", longer)
    assert not forbidden_names.line_hits("aa bb", longer)


def test_scan_reports_location_without_the_matched_text(tmp_path):
    target = tmp_path / "notes.md"
    target.write_text("intro\nsee foo-bar here\n", encoding="utf-8")
    hashes = {forbidden_names.digest("foobar")}
    text = checker.read_text(target)
    numbers = checker.line_numbers(text, hashes)
    assert numbers == [2]
    report = f"{target.name}:{numbers[0]}"
    assert "foo" not in report
    assert "bar" not in report


def test_platform_config_uses_the_public_id_or_a_hashed_key():
    hashes = {forbidden_names.digest(forbidden_names.normalize_name("violet-crate"))}
    assert snapshot.platform_config({"finance_os": {"ok": 1}, "violet-crate": {"ok": 2}}, hashes) == {"ok": 1}
    assert snapshot.platform_config({"violet-crate": {"ok": 2}, "research_bank": {}}, hashes) == {"ok": 2}
    with pytest.raises(snapshot.SnapshotError, match="missing"):
        snapshot.platform_config({"research_bank": {}}, hashes)
    with pytest.raises(snapshot.SnapshotError, match="ambiguous"):
        snapshot.platform_config(
            {"violet-crate": {"ok": 2}, "other-name": {"ok": 3}},
            hashes | {forbidden_names.digest("othername")},
        )


def test_repository_texts_do_not_match_the_digest_list(capsys):
    assert checker.main([]) == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == "forbidden-name check passed"
    assert captured.err == ""


def test_import_fixture_passes_the_production_digest_list(tmp_path, capsys):
    import import_public_progress as importer

    output = tmp_path / "progress.json"
    code = importer.main([
        str(ROOT / "tests" / "fixtures" / "progress_public_v1.json"),
        "--template", str(ROOT / "tests" / "fixtures" / "progress_template.json"),
        "--hashes", str(HASHES),
        "--output", str(output),
    ])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    document = json.loads(output.read_text(encoding="utf-8"))
    assert document["generated_at"] == "2026-12-20"
