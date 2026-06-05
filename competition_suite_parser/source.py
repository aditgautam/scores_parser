import json
from pathlib import Path
from typing import Any, Dict, List, Union
from urllib import error, parse, request

from .errors import ParserError
from .parser import parse_document

DEFAULT_TIMEOUT_SECONDS = 20


def is_url(source: str) -> bool:
    parsed = parse.urlparse(source)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def fetch_html(url: str, timeout: int = DEFAULT_TIMEOUT_SECONDS) -> str:
    if not is_url(url):
        raise ParserError("INVALID_URL", f"Expected http(s) URL, got: {url}", {"source": url})

    req = request.Request(
        url,
        headers={"User-Agent": "competition-suite-parser/0.1"},
    )

    try:
        with request.urlopen(req, timeout=timeout) as response:
            status = getattr(response, "status", None) or response.getcode()
            if status >= 400:
                raise ParserError(
                    "HTTP_ERROR",
                    f"HTTP request failed with status {status}",
                    {"source": url, "status": status},
                )

            body = response.read()
            charset = response.headers.get_content_charset() or "utf-8"
            return body.decode(charset, errors="replace")
    except ParserError:
        raise
    except error.HTTPError as exc:
        raise ParserError(
            "HTTP_ERROR",
            f"HTTP request failed with status {exc.code}",
            {"source": url, "status": exc.code},
        ) from exc
    except error.URLError as exc:
        raise ParserError(
            "FETCH_ERROR",
            f"Could not fetch URL: {exc.reason}",
            {"source": url},
        ) from exc
    except TimeoutError as exc:
        raise ParserError(
            "FETCH_TIMEOUT",
            f"Timed out fetching URL after {timeout} seconds",
            {"source": url, "timeout_seconds": timeout},
        ) from exc


def read_html_source(source: Union[str, Path], timeout: int = DEFAULT_TIMEOUT_SECONDS) -> str:
    source_text = str(source)
    if is_url(source_text):
        return fetch_html(source_text, timeout=timeout)
    return Path(source).read_text(encoding="utf-8")


def parse_source(
    source: Union[str, Path],
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    debug: bool = False,
) -> List[Dict[str, Any]]:
    html = read_html_source(source, timeout=timeout)
    return parse_document(html, source_file=str(source), debug=debug)


def parse_source_json(
    source: Union[str, Path],
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    debug: bool = False,
    pretty: bool = False,
) -> str:
    result = {"performances": parse_source(source, timeout=timeout, debug=debug)}
    indent = 2 if pretty else None
    return json.dumps(result, indent=indent, ensure_ascii=False)


def read_batch_manifest(path: Union[str, Path]) -> List[Dict[str, Any]]:
    entries = []
    for line_number, raw_line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("//"):
            continue

        if is_url(stripped):
            entries.append(
                {
                    "source": stripped,
                    "line": line_number,
                    "valid": True,
                }
            )
        else:
            entries.append(
                {
                    "source": stripped,
                    "line": line_number,
                    "valid": False,
                    "status": "invalid",
                    "error": f"Invalid URL on line {line_number}: {stripped}",
                }
            )
    return entries


def parse_batch_manifest(
    path: Union[str, Path],
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    debug: bool = False,
) -> Dict[str, Any]:
    entries = read_batch_manifest(path)
    performances = []
    sources = []

    for entry in entries:
        source = entry["source"]
        if not entry["valid"]:
            sources.append(
                {
                    "source": source,
                    "line": entry["line"],
                    "status": "invalid",
                    "error": entry["error"],
                }
            )
            continue

        try:
            parsed = parse_source(source, timeout=timeout, debug=debug)
        except ParserError as exc:
            sources.append(
                {
                    "source": source,
                    "line": entry["line"],
                    "status": "error",
                    "error": exc.message,
                }
            )
            continue

        performances.extend(parsed)
        sources.append(
            {
                "source": source,
                "line": entry["line"],
                "status": "parsed",
                "performance_count": len(parsed),
            }
        )

    return {"performances": performances, "sources": sources}


def parse_batch_manifest_json(
    path: Union[str, Path],
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    debug: bool = False,
    pretty: bool = False,
) -> str:
    result = parse_batch_manifest(path, timeout=timeout, debug=debug)
    indent = 2 if pretty else None
    return json.dumps(result, indent=indent, ensure_ascii=False)
