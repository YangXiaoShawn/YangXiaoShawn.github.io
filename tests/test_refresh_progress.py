"""The daily refresh downloads one public file and commits nothing on a 404."""

import io
import re
from email.message import EmailMessage
from pathlib import Path
from urllib.error import HTTPError, URLError

import fetch_public_progress as fetch

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "refresh-progress.yml"
PUBLIC_URL = (
    "https://huggingface.co/datasets/ShawnChamberlain/enlightenment-progress"
    "/resolve/main/progress_public.json"
)


class Response:
    def __init__(self, status: int, body: bytes):
        self.status = status
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_missing_file_exits_without_writing_or_printing_the_body(tmp_path, capsys, monkeypatch):
    output = tmp_path / "progress_public.json"
    hidden = b'{"amount": 1, "note": "do-not-print"}'

    def opener(request, timeout):
        raise HTTPError(request.full_url, 404, "missing", EmailMessage(), io.BytesIO(hidden))

    monkeypatch.setattr(fetch.urllib.request, "urlopen", opener)
    code = fetch.main(["--url", PUBLIC_URL, "--output", str(output)])
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.strip() == "404"
    assert captured.err == ""
    assert "do-not-print" not in captured.out
    assert "amount" not in captured.out
    assert not output.exists()


def test_success_writes_the_body_and_prints_only_the_status(tmp_path, capsys, monkeypatch):
    output = tmp_path / "nested" / "progress_public.json"
    body = b'{"schema":"enlightenment.progress_public.v1"}\n'

    def opener(request, timeout):
        assert timeout == 30
        return Response(200, body)

    monkeypatch.setattr(fetch.urllib.request, "urlopen", opener)
    code = fetch.main(["--output", str(output)])
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.strip() == "200"
    assert body.decode("utf-8") not in captured.out
    assert output.read_bytes() == body


def test_network_failure_is_a_non_200_and_writes_nothing(tmp_path, monkeypatch):
    output = tmp_path / "progress_public.json"

    def opener(request, timeout):
        raise URLError("offline")

    monkeypatch.setattr(fetch.urllib.request, "urlopen", opener)
    assert fetch.fetch(PUBLIC_URL, output, opener=opener) == 0
    assert not output.exists()


def test_workflow_refreshes_without_secrets_and_adds_files_one_by_one():
    text = WORKFLOW.read_text(encoding="utf-8")
    lowered = text.lower()
    assert "secret" not in lowered
    assert not re.search(r"git add\s+(-A|--all|-f|\.(?:\s|$))", text)
    assert 'cron: \'30 2 * * *\'' in text
    assert "hub-updated" in text
    assert "workflow_dispatch:" in text
    assert PUBLIC_URL in text
    assert 'if [ "$status" != "200" ]; then' in text
    assert "::notice::Public progress file was not updated" in text
    assert "exit 0" in text
    header, jobs = text.split("jobs:", 1)
    assert "contents: read" in header
    assert "contents: write" not in header
    assert jobs.count("contents: write") == 1
    assert "actions/checkout@v4" in text
    assert "actions/setup-python@v5" in text
    assert "actions/upload-artifact@v4" in text
    assert "actions/download-artifact@v4" in text
    assert "pytest==8.4.1" in text
    assert "41898282+github-actions[bot]@users.noreply.github.com" in text
    for path in (
        "assets/data/progress.json",
        "index.html",
        "economics-2030/index.html",
        "courses/index.html",
        "replications/index.html",
        "research/index.html",
        "trove-quant/index.html",
        "enlightenment/index.html",
    ):
        assert f"\n          git add {path}\n" in text
    assert "import_public_progress.py" in text
    assert "build_pages.py --check" in text
    assert "build_site_data.py --check" in text
    assert "check_forbidden_names.py" in text
    assert "pytest -q tests" in text
