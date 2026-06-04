import argparse
import json
import sys
from pathlib import Path

from .parser import parse_document


def main() -> None:
    ap = argparse.ArgumentParser(prog="cs-parse", description="Parse a CompetitionSuite recap HTML file.")
    ap.add_argument("file", help="Path to the HTML file")
    ap.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    ap.add_argument("--debug", action="store_true", help="Print parser progress to stderr")
    ap.add_argument("--out", metavar="PATH", help="Write JSON to file instead of stdout")
    args = ap.parse_args()

    path = Path(args.file)
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)

    html = path.read_text(encoding="utf-8")
    performances = parse_document(html, source_file=str(path), debug=args.debug)

    result = {"performances": performances}
    indent = 2 if args.pretty else None
    output = json.dumps(result, indent=indent, ensure_ascii=False)

    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        if args.debug:
            print(f"[cli] wrote {len(performances)} performances to {args.out}", file=sys.stderr)
    else:
        print(output)
