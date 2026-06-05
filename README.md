# cs-parse

`cs-parse` is a Python command-line tool for parsing SCPA / CompetitionSuite
recap HTML into structured JSON. CompetitionSuite recap pages are built as
browser-oriented score tables, which makes them awkward to analyze directly;
this tool turns those pages into performance records with captions, judges,
ranks, penalties, totals, and placements.

## Usage

Install the tool with `uv`:

```bash
uv add "git+https://github.com/aditgautam/cs-parse.git"
```

Check the installed CLI version:

```bash
cs-parse --version
```

Parse a local HTML file and print compact JSON to stdout:

```bash
cs-parse data/raw/CompetitionSuite_2025_finals.html
```

If `--out` is omitted, `cs-parse` prints JSON to stdout. This is useful for
shell pipelines and quick inspection.

Parse a local HTML file and write formatted JSON to a file:

```bash
cs-parse data/raw/CompetitionSuite_2025_finals.html \
  --pretty \
  --out parsed_2025_finals.json
```

Parse a CompetitionSuite recap URL:

```bash
cs-parse "https://recaps.competitionsuite.com/6e5d5acf-4079-403d-ac50-3f3687b10c0a.htm" \
  --pretty \
  --out parsed_remote.json
```

Parse a batch manifest of URLs:

```bash
cs-parse --batch season_urls.txt --pretty --out season_parsed.json
```

Batch manifests are UTF-8 text files with one URL per line. Blank lines and
full-line comments beginning with `#` or `//` are ignored:

```text
# 2026 season recaps
https://recaps.competitionsuite.com/6e5d5acf-4079-403d-ac50-3f3687b10c0a.htm

// another comment
https://recaps.competitionsuite.com/example.htm
```

Invalid batch lines are reported to stderr and skipped. Valid URLs continue to
parse.

The current batch baseline in local development parses a 17-URL manifest across
2019, 2025, and 2026 recaps into 612 performances with no duplicate
`performance_key` values.

## Output

Single-source mode writes:

```json
{
  "performances": []
}
```

Batch mode writes:

```json
{
  "performances": [],
  "sources": []
}
```

Each performance includes stable identity fields, score summaries, and one row
per parsed score cell:

```json
{
  "performance_key": "2025-04-05|world_class_championship_finals|psw|null|ayala_hs",
  "performance_hash": "sha256:...",
  "identity_hash": "sha256:...",
  "content_hash": "sha256:...",
  "ensemble_name": "Ayala HS",
  "ensemble_slug": "ayala_hs",
  "ensemble_location": "Chino Hills, CA",
  "class_code": "psw",
  "performance_date": "2025-04-05",
  "competition": {
    "name": "World Class Championship Finals",
    "slug": "world_class_championship_finals",
    "location": "San Bernardino, CA"
  },
  "subtotal": {
    "score": 96.425,
    "rank": 1
  },
  "penalty": {
    "score": 0.0,
    "rank": null
  },
  "total": {
    "score": 96.425,
    "rank": 1
  },
  "placement": 1,
  "scores": [
    {
      "caption": "effect_music",
      "subcaption": "overall",
      "role": "raw_score",
      "score": 97.0,
      "rank": 1,
      "judge": "Judge Name",
      "judge_slot": 1
    }
  ]
}
```

`performance_key` and `identity_hash` describe stable performance identity.
`content_hash` describes the parsed content and can be used by a downstream
ingestion layer to detect changed or corrected recap data.

## Package Boundary

`cs-parse` is the parser layer, not the database layer.

Use this package when you want:

- one HTML file or one recap URL parsed into JSON
- a batch manifest of URLs parsed into one JSON payload
- stable performance records for downstream ingestion

Use a separate ingestion layer when you want:

- SQLite storage
- duplicate protection and overwrite policy
- canonical ensemble merging
- exports for D3, a web UI, or Python analysis

## Larger Ingestion Pipeline

`cs-parse` is intentionally the package layer, not the database layer.

Expected inputs:

- one local CompetitionSuite HTML file
- one CompetitionSuite recap URL
- a text manifest of recap URLs in batch mode

Expected outputs:

- JSON with a `performances` array
- in batch mode, JSON also includes per-source parse statuses

Recommended downstream responsibilities:

- store parsed output in SQLite or another database
- enforce duplicate protection with `performance_key` or `identity_hash`
- compare `content_hash` to detect updates
- manage canonical ensemble identities and manual alias/merge rules
- export database-backed JSON or CSV for D3, web UI, or Python analysis

Keeping database ingestion outside this package makes `cs-parse` reusable as a
small CLI parser while leaving storage policy, duplicate handling, and ensemble
identity reconciliation to the larger project.

## Next Session Idea

If no output file is specified, a future version could automatically write a
named JSON file alongside the source instead of printing to stdout.

One possible naming rule:

```text
{YYYY_MM_DD_[competition_location]}.json
```

Example:

```text
2026_04_11_san_bernardino_ca.json
```

That would make batch or single-source runs easier to archive, while keeping
`--out` as the explicit override for custom paths.

## Validation

Local development checks:

```bash
uv run pytest -q
uv run ruff check .
uv build
```

The parser has been validated against local legacy fixtures and a live 17-URL
manifest containing 2019, 2025, and 2026 recap pages. That baseline currently
parses 612 performances and preserves summary values outside `scores[]`.
