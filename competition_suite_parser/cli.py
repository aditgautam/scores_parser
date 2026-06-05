import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .errors import ParserError
from .source import is_url, parse_batch_manifest, parse_source


def main() -> None:
    ap = argparse.ArgumentParser(
        prog="cs-parse",
        description="Parse a CompetitionSuite recap HTML file or URL.",
    )
    ap.add_argument("source", nargs="?", help="Path to an HTML file or an http(s) URL")
    ap.add_argument("--batch", metavar="PATH", help="Parse an http(s) URL manifest file")
    ap.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    ap.add_argument("--debug", action="store_true", help="Print parser progress to stderr")
    ap.add_argument("--out", metavar="PATH", help="Write JSON to file instead of stdout")
    ap.add_argument("--version", action="version", version=f"cs-parse {__version__}")
    args = ap.parse_args()

    if args.batch and args.source:
        print("Error: use either a single source or --batch, not both", file=sys.stderr)
        sys.exit(1)

    if args.batch:
        if not Path(args.batch).exists():
            print(f"Error: batch manifest not found: {args.batch}", file=sys.stderr)
            sys.exit(1)

        result = parse_batch_manifest(args.batch, debug=args.debug)
        for source in result["sources"]:
            if source["status"] == "invalid":
                print(source["error"], file=sys.stderr)
            elif source["status"] == "error":
                print(
                    f"Error parsing line {source['line']} ({source['source']}): "
                    f"{source['error']}",
                    file=sys.stderr,
                )

        parsed_count = sum(1 for source in result["sources"] if source["status"] == "parsed")
        if parsed_count == 0:
            print("Error: no valid sources were parsed", file=sys.stderr)
            sys.exit(1)
    elif args.source:
        if not is_url(args.source) and not Path(args.source).exists():
            print(f"Error: file not found: {args.source}", file=sys.stderr)
            sys.exit(1)

        try:
            performances = parse_source(args.source, debug=args.debug)
        except ParserError as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(1)

        result = {"performances": performances}
    else:
        ap.error("a source or --batch is required")

    indent = 2 if args.pretty else None
    output = json.dumps(result, indent=indent, ensure_ascii=False)

    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        if args.debug:
            print(
                f"[cli] wrote {len(result['performances'])} performances to {args.out}",
                file=sys.stderr,
            )
    else:
        print(output)


if __name__ == "__main__":
    main()
