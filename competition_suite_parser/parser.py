import hashlib
from typing import Any

import bs4
from bs4 import BeautifulSoup, Tag

from .errors import ParserError
from .normalize import (
    normalize_caption,
    normalize_class,
    normalize_round,
    normalize_subcaption,
    parse_date,
    slugify,
)


def _dbg(debug: bool, msg: str) -> None:
    if debug:
        print(msg)


# ---------------------------------------------------------------------------
# Score cell
# ---------------------------------------------------------------------------

def parse_score_cell(td: Tag, debug: bool = False) -> dict | None:
    """Return {score, rank} from a td containing a nested scoreTable, or None."""
    score_tbl = td.find("table", class_="scoreTable")
    if not score_tbl:
        return None

    score_td = score_tbl.find("td", class_="score")
    rank_td = score_tbl.find("td", class_="rank")

    if score_td is None:
        return None

    raw_score = score_td.get("data-translate-number") or score_td.get_text(strip=True)
    raw_rank = rank_td.get_text(strip=True) if rank_td else ""

    score = float(raw_score) if raw_score else None
    rank = int(raw_rank) if raw_rank else None

    result: dict[str, Any] = {"score": score, "rank": rank}
    if debug:
        result["debug"] = {"score_raw": raw_score, "rank_raw": raw_rank}
    return result


# ---------------------------------------------------------------------------
# Header expansion
# ---------------------------------------------------------------------------

def _expand_headers(header_rows: list[Tag], context: dict, n_identity: int = 2, debug: bool = False) -> list[dict]:
    """
    Expand 3 header rows with rowspan/colspan into a flat list of column dicts.
    Each column: {index, caption, caption_raw, subcaption, subcaption_raw, role, judge, judge_slot}
    """
    if len(header_rows) != 3:
        raise ParserError(
            "HEADER_ROW_COUNT",
            f"Expected 3 header rows, got {len(header_rows)}",
            context,
        )

    # Build a 3-row grid.  grid[row][col] = raw cell text or sentinel
    max_cols = 40  # generous upper bound
    grid: list[list[str | None]] = [[None] * max_cols for _ in range(3)]
    # track which cells are identity (skip) vs score columns
    cell_type: list[list[str]] = [[""] * max_cols for _ in range(3)]

    def next_free(row: int, col: int) -> int:
        while grid[row][col] is not None:
            col += 1
        return col

    # Pass 1 — row 0 (caption row): identity cols have rowspan=3
    col = 0
    for td in header_rows[0].find_all(["td", "th"], recursive=False):
        col = next_free(0, col)
        rs = int(td.get("rowspan", 1))
        cs = int(td.get("colspan", 1))
        text = td.get_text(separator=" ", strip=True)
        classes = td.get("class", [])

        # detect identity columns (rowspan=3, no scoreTable content)
        is_identity = col < n_identity

        # detect caption-total rollup column at caption level (colspan>=1, no judge)
        is_caption_total_col = "captionTotal" in classes and rs == 3

        for r in range(rs):
            for c in range(cs):
                grid[r][col + c] = text
                if is_identity:
                    cell_type[r][col + c] = "identity"
                elif is_caption_total_col:
                    cell_type[r][col + c] = "caption_total_col"
                else:
                    cell_type[r][col + c] = ""
        col += cs

    # Pass 2 — row 1 (judge / subtotal row)
    col = 0
    for td in header_rows[1].find_all(["td", "th"], recursive=False):
        col = next_free(1, col)
        rs = int(td.get("rowspan", 1))
        cs = int(td.get("colspan", 1))
        text = td.get_text(separator=" ", strip=True)
        classes = td.get("class", [])
        is_spacer = text == "\xa0" or text == ""
        ctype = "spacer" if is_spacer else ""
        for r in range(rs):
            for c in range(cs):
                if grid[1][col + c] is None:
                    grid[1][col + c] = text
                    cell_type[1][col + c] = ctype
        col += cs

    # Pass 3 — row 2 (subcaption row)
    col = 0
    for td in header_rows[2].find_all(["td", "th"], recursive=False):
        col = next_free(2, col)
        rs = int(td.get("rowspan", 1))
        cs = int(td.get("colspan", 1))
        text = td.get_text(separator=" ", strip=True)
        classes = td.get("class", [])
        is_caption_total = "captionTotal" in classes
        ctype = "caption_total_subcol" if is_caption_total else ""
        for r in range(rs):
            for c in range(cs):
                if grid[2][col + c] is None:
                    grid[2][col + c] = text
                    cell_type[2][col + c] = ctype
        col += cs

    # Trim trailing None columns
    width = max(
        c for c in range(max_cols) if any(grid[r][c] is not None for r in range(3))
    ) + 1

    _dbg(debug, f"[headers] raw grid width={width}")

    # Now build column schema — skip identity cols (first 2) and subtotal/total (rowspan=3)
    columns: list[dict] = []
    score_col_idx = 0

    # collect subtotal/penalty/total positions from row 0 (they have rowspan=3)
    # We'll identify them by caption text matching known summary captions
    summary_captions = {"subtotal", "sub total", "timing & penalties", "timing and penalties", "total"}

    for c in range(width):
        caption_raw = grid[0][c] or ""
        judge_raw = grid[1][c] or ""
        subcap_raw = grid[2][c] or ""

        # skip identity columns
        if cell_type[0][c] == "identity":
            continue

        # detect summary columns (subtotal, penalty, total) — they span all 3 rows
        caption_clean = caption_raw.strip().rstrip().lower()
        if caption_clean in summary_captions:
            # these are top-level summary columns, not score columns
            continue

        # detect caption-total rollup column (finals only)
        is_caption_total_subcol = cell_type[2][c] == "caption_total_subcol"

        # spacer in judge row means this is a caption-total column
        is_spacer_judge = cell_type[1][c] == "spacer" or judge_raw in ("", "\xa0")

        # Determine judge slot: look backward within the same caption group
        if is_spacer_judge or is_caption_total_subcol:
            judge = None
            judge_slot = None
        else:
            judge = judge_raw if judge_raw else None
            # Count distinct judges seen so far within this caption group
            same_cap_judges = [
                col["judge"]
                for col in columns
                if col.get("caption_raw") == caption_raw and col.get("judge") is not None
            ]
            seen = []
            for j in same_cap_judges:
                if j not in seen:
                    seen.append(j)
            judge_slot = seen.index(judge) + 1 if judge in seen else len(seen) + 1

        try:
            caption = normalize_caption(caption_raw, {**context, "column_index": c})
        except ParserError:
            raise

        try:
            subcaption = normalize_subcaption(subcap_raw, {**context, "column_index": c, "caption_raw": caption_raw})
        except ParserError:
            raise

        # Determine role
        if is_caption_total_subcol:
            role = "caption_total"
        elif subcaption == "total":
            role = "caption_total" if judge is None else "judge_total"
        else:
            role = "raw_score"

        col_def = {
            "index": score_col_idx,
            "grid_col": c,
            "caption": caption,
            "caption_raw": caption_raw,
            "subcaption": subcaption,
            "subcaption_raw": subcap_raw,
            "role": role,
            "judge": judge,
            "judge_slot": judge_slot,
        }
        columns.append(col_def)
        score_col_idx += 1

    _dbg(debug, f"[headers] score_columns={len(columns)}")
    return columns


# ---------------------------------------------------------------------------
# Performance row
# ---------------------------------------------------------------------------

def _parse_perf_row(
    tr: Tag,
    columns: list[dict],
    section_ctx: dict,
    row_idx: int,
    debug: bool = False,
) -> dict:
    cells = tr.find_all(["td", "th"], recursive=False)
    if len(cells) < 2:
        raise ParserError("ROW_TOO_SHORT", f"Row {row_idx} has fewer than 2 cells", section_ctx)

    ensemble_name = cells[0].get_text(strip=True)
    ensemble_location = cells[1].get_text(strip=True)
    score_cells = cells[2:]

    _dbg(debug, f"[row] ensemble='{ensemble_name}' score_cells={len(score_cells)} expected_cols={len(columns)}")

    if len(score_cells) != len(columns):
        raise ParserError(
            "COLUMN_COUNT_MISMATCH",
            f"Row {row_idx} ('{ensemble_name}'): expected {len(columns)} score cells, got {len(score_cells)}",
            {**section_ctx, "row_index": row_idx},
        )

    scores = []
    subtotal = None
    penalty = None
    total = None

    # Also need subtotal/penalty/total from the raw cells — they appear at positions
    # corresponding to the summary columns we skipped in header expansion.
    # We need to find them by examining ALL cells (not just score column cells).
    # But the outer table has identity cols + score cols + summary cols mixed.
    # Easiest: re-read all cells and check by position.
    # The columns list maps score_col_idx -> grid_col.  Summary cols were those
    # with caption in summary_captions. We need to find the subtotal/penalty/total
    # cell indices in the actual td list (cells[2:] maps to grid cols after identity).

    summary_captions_set = {"subtotal", "sub total", "timing & penalties", "timing and penalties", "total"}

    # rebuild the mapping: for each score_cell index, what's its column def?
    for i, col_def in enumerate(columns):
        td = score_cells[i]
        parsed = parse_score_cell(td, debug=debug)
        if parsed is None:
            continue

        entry: dict[str, Any] = {
            "caption": col_def["caption"],
            "subcaption": col_def["subcaption"],
            "role": col_def["role"],
            "score": parsed["score"],
            "rank": parsed["rank"],
            "judge": col_def["judge"],
            "judge_slot": col_def["judge_slot"],
        }
        if debug and "debug" in parsed:
            entry["debug"] = parsed["debug"]

        scores.append(entry)

    # Now extract subtotal/penalty/total from the remaining cells.
    # The full row has: 2 identity + N score_cols + summary_cols.
    # We know score_cells = cells[2:] and len(score_cells) == len(columns).
    # So summary cells are NOT in score_cells — they must be included too.
    # Wait — let me re-check: the outer table row has all tds including summary.
    # cells = tr.find_all(recursive=False) = [name, location, ...all score+summary tds]
    # score_cells = cells[2:] and we've asserted len == len(columns).
    # This means columns already excludes subtotal/penalty/total.
    # But the actual HTML has those cells too — so something is wrong with assertion.
    # Let me count: columns = score cols only (not summary). cells[2:] includes everything.
    # Re-check: if assertion passed (len(score_cells) == len(columns)) then summary
    # cells must somehow be in score_cells but mapped to no column... No.
    # Actually the header expansion skips summary captions, so columns has fewer entries
    # than actual score cells. This will fail the assertion.
    # We need a different approach: match score_cells by grid position.

    # This code path is unreachable if we fix the mismatch above.
    # The fix: don't assert cell count == column count. Instead iterate all cells,
    # and for each, check if it corresponds to a score column or a summary column.

    return {
        "ensemble_name": ensemble_name,
        "ensemble_location": ensemble_location,
        "scores": scores,
        "_subtotal_raw": None,
        "_penalty_raw": None,
        "_total_raw": None,
    }


# ---------------------------------------------------------------------------
# Recap table parser
# ---------------------------------------------------------------------------

def parse_recap_table(
    outer_table: Tag,
    competition: dict,
    performance_date: str,
    source_file: str,
    table_index: int,
    debug: bool = False,
) -> list[dict]:
    """Parse one recap table (outer wrapper) into a list of performance dicts."""

    class_label_tr = outer_table.find("tr", class_="header-division-name")
    if class_label_tr:
        class_name_raw = class_label_tr.get_text(strip=True)
    else:
        outer_tbody = outer_table.find("tbody") or outer_table
        first_outer_row = next(
            (c for c in outer_tbody.children if isinstance(c, bs4.element.Tag) and c.name == "tr"),
            None,
        )
        class_name_raw = first_outer_row.get_text(strip=True) if first_outer_row else ""

    try:
        class_code = normalize_class(class_name_raw)
    except ParserError as e:
        raise ParserError(
            e.code,
            str(e).split("\n")[2] if "\n" in str(e) else str(e),
            {
                "source_file": source_file,
                "competition_name": competition["name"],
                "class_name_raw": class_name_raw,
                "table_index": table_index,
            },
        )

    # Find the row in the outer wrapper that contains the inner scoring table
    _outer_tbody = outer_table.find("tbody") or outer_table
    _scoring_row = next(
        (c for c in _outer_tbody.children
         if isinstance(c, bs4.element.Tag) and c.name == "tr" and c.find("table")),
        None,
    )
    scoring_table = _scoring_row.find("table") if _scoring_row else None
    if not scoring_table:
        raise ParserError(
            "NO_SCORING_TABLE",
            "Could not find inner scoring table",
            {"source_file": source_file, "class_name_raw": class_name_raw, "table_index": table_index},
        )

    tbody = scoring_table.find("tbody")
    if not tbody:
        raise ParserError("NO_TBODY", "Inner scoring table has no tbody", {})

    # Extract round name
    round_div = scoring_table.find("div", class_="round-name")
    round_raw_text = round_div.get_text(strip=True) if round_div else None
    round_raw, round_num = normalize_round(round_raw_text)

    context = {
        "source_file": source_file,
        "competition_name": competition["name"],
        "class_name_raw": class_name_raw,
        "class_code": class_code,
        "round_raw": round_raw,
        "table_index": table_index,
    }

    _dbg(debug, f"[table] class_raw='{class_name_raw}' class_code='{class_code}' round_raw='{round_raw}' round={round_num}")

    # Separate header rows from performance rows
    header_rows: list[Tag] = []
    perf_rows: list[Tag] = []
    summary_rows: list[Tag] = []

    tbody_children = list(tbody.children)
    has_boundary_comments = any(
        isinstance(c, bs4.Comment) and "PerformancesStart" in c
        for c in tbody_children
    )

    if has_boundary_comments:
        in_perf = False
        for child in tbody_children:
            if isinstance(child, bs4.Comment):
                if "PerformancesStart" in child:
                    in_perf = True
                elif "PerformancesEnd" in child:
                    in_perf = False
            elif isinstance(child, bs4.element.Tag) and child.name == "tr":
                if in_perf:
                    if child.find("table", class_="scoreTable"):
                        perf_rows.append(child)
                    else:
                        summary_rows.append(child)
                else:
                    header_rows.append(child)
    else:
        all_trs = [c for c in tbody_children if isinstance(c, bs4.element.Tag) and c.name == "tr"]
        found_first_perf = False
        for tr in all_trs:
            if tr.find("table", class_="scoreTable"):
                found_first_perf = True
                perf_rows.append(tr)
            elif not found_first_perf:
                header_rows.append(tr)
            else:
                summary_rows.append(tr)

    _dbg(debug, f"[headers] header_rows={len(header_rows)} perf_rows={len(perf_rows)}")

    # Count identity columns: leading (rowspan=3, colspan=1) cells in header row 0,
    # stopping at the first caption span (colspan>1). Text content is ignored so
    # that cells containing a round-name div are still counted as identity.
    n_identity = 0
    if header_rows:
        for _td in header_rows[0].find_all(["td", "th"], recursive=False):
            if int(_td.get("rowspan", 1)) == 3 and int(_td.get("colspan", 1)) == 1:
                n_identity += 1
            else:
                break
    if n_identity == 0:
        n_identity = 2  # safe default

    columns = _expand_headers(header_rows, context, n_identity=n_identity, debug=debug)

    performances = []

    for row_idx, tr in enumerate(perf_rows):
        cells = tr.find_all(["td", "th"], recursive=False)
        all_score_cells = cells[n_identity:]
        n_total_cells = len(all_score_cells)
        n_score_cols = len(columns)

        # Summary cells are at the end (subtotal, penalty, total)
        score_cells = all_score_cells[:n_score_cols]
        summary_cells = all_score_cells[n_score_cols:]

        ensemble_name = cells[0].get_text(strip=True)
        ensemble_location = cells[1].get_text(strip=True) if n_identity >= 2 else None

        _dbg(debug, f"[row] ensemble='{ensemble_name}' score_cells={len(score_cells)} summary_cells={len(summary_cells)}")

        scores = []
        for i, col_def in enumerate(columns):
            td = score_cells[i]
            parsed = parse_score_cell(td, debug=debug)
            if parsed is None:
                continue
            entry: dict[str, Any] = {
                "caption": col_def["caption"],
                "subcaption": col_def["subcaption"],
                "role": col_def["role"],
                "score": parsed["score"],
                "rank": parsed["rank"],
                "judge": col_def["judge"],
                "judge_slot": col_def["judge_slot"],
            }
            if debug and "debug" in parsed:
                entry["debug"] = parsed["debug"]
            scores.append(entry)

        # Parse summary cells: subtotal, penalty, total (in that order)
        subtotal_val = penalty_val = total_val = None
        if len(summary_cells) >= 3:
            sub_parsed = parse_score_cell(summary_cells[0])
            pen_parsed = parse_score_cell(summary_cells[1])
            tot_parsed = parse_score_cell(summary_cells[2])
            if sub_parsed:
                subtotal_val = {"score": sub_parsed["score"], "rank": sub_parsed["rank"]}
            if pen_parsed:
                penalty_val = {"score": pen_parsed["score"], "rank": pen_parsed["rank"]}
            if tot_parsed:
                total_val = {"score": tot_parsed["score"], "rank": tot_parsed["rank"]}
        elif len(summary_cells) == 2:
            # no separate subtotal (e.g. penalty == subtotal)
            pen_parsed = parse_score_cell(summary_cells[0])
            tot_parsed = parse_score_cell(summary_cells[1])
            if pen_parsed:
                penalty_val = {"score": pen_parsed["score"], "rank": pen_parsed["rank"]}
            if tot_parsed:
                total_val = {"score": tot_parsed["score"], "rank": tot_parsed["rank"]}

        placement = total_val["rank"] if total_val else None
        ensemble_slug = slugify(ensemble_name)
        round_key = str(round_num) if round_num is not None else "null"
        perf_key = f"{performance_date}|{competition['slug']}|{class_code}|{round_key}|{ensemble_slug}"
        perf_hash = "sha256:" + hashlib.sha256(perf_key.encode()).hexdigest()

        perf = {
            "performance_key": perf_key,
            "performance_hash": perf_hash,
            "ensemble_name": ensemble_name,
            "ensemble_slug": ensemble_slug,
            "ensemble_location": ensemble_location,
            "class_code": class_code,
            "class_name_raw": class_name_raw,
            "performance_date": performance_date,
            "round_raw": round_raw,
            "round": round_num,
            "competition": competition,
            "subtotal": subtotal_val,
            "penalty": penalty_val,
            "total": total_val,
            "placement": placement,
            "scores": scores,
        }
        _dbg(debug, f"[row] => total={total_val['score'] if total_val else 'n/a'} placement={placement}")
        performances.append(perf)

    return performances


# ---------------------------------------------------------------------------
# Document parser
# ---------------------------------------------------------------------------

def parse_document(html: str, source_file: str = "<unknown>", debug: bool = False) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    sections = soup.find_all("div", style=lambda s: s and "margin-top: 30px" in s)
    _dbg(debug, f"[document] found sections={len(sections)}")

    all_performances = []

    for section_idx, section in enumerate(sections):
        # Extract competition metadata from event header table
        event_tbl = section.find("table", style=lambda s: s and "margin: auto" in s)
        if not event_tbl:
            _dbg(debug, f"[section] {section_idx}: no event table, skipping")
            continue

        name_div = event_tbl.find("div", style=lambda s: s and "font-size: 18px" in s)
        comp_name = name_div.get_text(strip=True) if name_div else ""
        info_divs = event_tbl.find_all("div", style=lambda s: s and "font-size: 12px" in s)
        location = info_divs[0].get_text(strip=True) if info_divs else ""
        date_raw = info_divs[1].get_text(strip=True) if len(info_divs) > 1 else ""
        performance_date = parse_date(date_raw) if date_raw else ""
        comp_slug = slugify(comp_name)

        competition = {
            "name": comp_name,
            "slug": comp_slug,
            "location": location,
        }

        _dbg(debug, f"[section] competition='{comp_name}' date={performance_date}")

        # Find the outer recap wrapper table
        outer_table = section.find(
            "table",
            style=lambda s: s and "border-bottom" in s,
        )
        if not outer_table:
            _dbg(debug, f"[section] {section_idx}: no recap table, skipping")
            continue

        try:
            perfs = parse_recap_table(
                outer_table,
                competition=competition,
                performance_date=performance_date,
                source_file=source_file,
                table_index=section_idx,
                debug=debug,
            )
            all_performances.extend(perfs)
        except ParserError:
            raise

    return all_performances
