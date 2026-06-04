import argparse
import json
import sys
from pathlib import Path

from .errors import ParserError
from .source import is_url, parse_source


def main() -> None:
    ap = argparse.ArgumentParser(
        prog="cs-parse",
        description="Parse a CompetitionSuite recap HTML file or URL.",
    )
    ap.add_argument("source", help="Path to an HTML file or an http(s) URL")
    ap.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    ap.add_argument("--debug", action="store_true", help="Print parser progress to stderr")
    ap.add_argument("--out", metavar="PATH", help="Write JSON to file instead of stdout")
    args = ap.parse_args()

    if not is_url(args.source) and not Path(args.source).exists():
        print(f"Error: file not found: {args.source}", file=sys.stderr)
        sys.exit(1)

    try:
        performances = parse_source(args.source, debug=args.debug)
    except ParserError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)

    result = {"performances": performances}
    indent = 2 if args.pretty else None
    output = json.dumps(result, indent=indent, ensure_ascii=False)

    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        if args.debug:
            print(f"[cli] wrote {len(performances)} performances to {args.out}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
