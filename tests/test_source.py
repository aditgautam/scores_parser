from pathlib import Path
from urllib import error

import pytest

from competition_suite_parser.errors import ParserError
from competition_suite_parser.source import fetch_html, is_url, parse_source, parse_source_json

RAW = Path(__file__).parent.parent / "data" / "raw"


class FakeHeaders:
    def __init__(self, charset: str | None = "utf-8"):
        self.charset = charset

    def get_content_charset(self) -> str | None:
        return self.charset


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200, charset: str | None = "utf-8"):
        self.body = body
        self.status = status
        self.headers = FakeHeaders(charset)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def getcode(self) -> int:
        return self.status

    def read(self) -> bytes:
        return self.body


def test_is_url_accepts_http_and_https():
    assert is_url("https://recaps.competitionsuite.com/example.htm")
    assert is_url("http://recaps.competitionsuite.com/example.htm")


def test_is_url_rejects_local_paths():
    assert not is_url("data/raw/CompetitionSuite_2025_finals.html")
    assert not is_url("/tmp/CompetitionSuite_2025_finals.html")


def test_fetch_html_reads_http_response(monkeypatch):
    def fake_urlopen(req, timeout):
        assert req.full_url == "https://recaps.competitionsuite.com/example.htm"
        assert timeout == 5
        return FakeResponse("hello".encode())

    monkeypatch.setattr("competition_suite_parser.source.request.urlopen", fake_urlopen)

    assert fetch_html("https://recaps.competitionsuite.com/example.htm", timeout=5) == "hello"


def test_fetch_html_rejects_non_url():
    with pytest.raises(ParserError) as exc:
        fetch_html("data/raw/file.html")

    assert exc.value.code == "INVALID_URL"


def test_fetch_html_wraps_network_errors(monkeypatch):
    def fake_urlopen(req, timeout):
        raise error.URLError("offline")

    monkeypatch.setattr("competition_suite_parser.source.request.urlopen", fake_urlopen)

    with pytest.raises(ParserError) as exc:
        fetch_html("https://recaps.competitionsuite.com/example.htm")

    assert exc.value.code == "FETCH_ERROR"


def test_parse_source_accepts_local_path():
    performances = parse_source(RAW / "CompetitionSuite_2025_finals.html")

    assert len(performances) == 23
    assert performances[0]["ensemble_name"] == "Ayala HS"


def test_parse_source_json_wraps_performances():
    output = parse_source_json(RAW / "CompetitionSuite_2025_finals.html", pretty=True)

    assert '"performances": [' in output
    assert "Pulse Percussion" in output
