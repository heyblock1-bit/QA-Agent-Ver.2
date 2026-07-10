import os
import gspread
from google.oauth2.service_account import Credentials

# Sheet header aliases → canonical platform. Real sheets vary (e.g. "AOS" for Android).
# This alias map is the SINGLE SOURCE OF TRUTH for the platform set; PLATFORMS is derived
# from it (insertion order defines display order). jira.PLATFORM_KEYS must stay in sync —
# tests/test_platforms.py enforces that.
PLATFORM_ALIASES = {
    "iOS": {"ios"},
    "Android": {"android", "aos"},
    "Web": {"web"},
    "moWeb": {"moweb", "mo web", "mweb", "m-web"},
    "BE": {"be"},
}
PLATFORMS = list(PLATFORM_ALIASES.keys())
_ALIAS_TO_PLATFORM = {alias: p for p, aliases in PLATFORM_ALIASES.items() for alias in aliases}

# Trailing "Platform" column scopes a TC to a platform family. Platforms that do NOT apply
# are auto-filled as N/A on load (non-destructive default; an explicit result always wins).
AUTO_NA = {
    "App": ["Web", "moWeb"],
    "Web": ["iOS", "Android"],
    # "App+Web": all platforms apply → no auto N/A
}


def auto_na_platforms(scope):
    """Platforms to auto-mark N/A for a given Platform-scope cell value."""
    return AUTO_NA.get((scope or "").strip(), [])


def _platform_scope_col(headers):
    for i, h in enumerate(headers):
        if h.strip().lower() == "platform":
            return i
    return None


TC_ID_HEADER = "TC ID"


def tc_id_col(headers):
    for i, h in enumerate(headers):
        if h.strip().lower() == TC_ID_HEADER.lower():
            return i
    return None


def _next_id_number(existing):
    """Highest numeric suffix among existing TC-NNN ids, + 1 (starts at 1)."""
    n = 0
    for v in existing:
        v = (v or "").strip()
        if v.upper().startswith("TC-"):
            try:
                n = max(n, int(v[3:]))
            except ValueError:
                pass
    return n + 1


def fill_ids(existing):
    """Assign sequential TC-NNN ids to blank entries.

    Returns (filled_list, changed_indices). Existing ids are preserved.
    """
    filled = list(existing)
    nxt = _next_id_number(existing)
    changed = []
    for i, v in enumerate(filled):
        if not (v or "").strip():
            filled[i] = f"TC-{nxt:03d}"
            changed.append(i)
            nxt += 1
    return filled, changed

_SCOPES = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]


def _header_platform(header):
    """Return the canonical platform a header maps to, or None."""
    return _ALIAS_TO_PLATFORM.get(header.strip().lower())


def first_platform_col(headers):
    for i, h in enumerate(headers):
        if _header_platform(h) is not None:
            return i
    raise ValueError("No platform column found in sheet headers")


def platform_result_col(headers, platform):
    for i, h in enumerate(headers):
        if _header_platform(h) == platform:
            return i
    return None


def parse_tcs(values):
    if not values:
        return {"tc_columns": [], "rows": []}
    headers = values[0]
    split = first_platform_col(headers)
    tc_columns = headers[:split]
    scope_col = _platform_scope_col(headers)
    id_col = tc_id_col(headers)
    rows = []
    for idx, raw in enumerate(values[1:], start=1):
        cells = [raw[c] if c < len(raw) else "" for c in range(split)]
        scope = raw[scope_col] if (scope_col is not None and scope_col < len(raw)) else ""
        tc_id = raw[id_col] if (id_col is not None and id_col < len(raw)) else ""
        rows.append({"row": idx, "tc_id": tc_id, "cells": cells, "scope": scope})
    return {"tc_columns": tc_columns, "rows": rows}


def open_spreadsheet(config):
    creds = Credentials.from_service_account_file(os.getenv("CREDENTIALS_FILE"), scopes=_SCOPES)
    gc = gspread.authorize(creds)
    return gc.open_by_url(config["spreadsheet_url"])


def open_worksheet(config):
    return open_spreadsheet(config).worksheet(config["sheet_name"])


def clear_column_validation(ws, col_index):
    """Remove any data-validation (dropdown) from a whole column. col_index is 0-based."""
    ws.spreadsheet.batch_update({"requests": [{
        "setDataValidation": {
            "range": {"sheetId": ws.id, "startRowIndex": 0,
                      "startColumnIndex": col_index, "endColumnIndex": col_index + 1},
            # no "rule" key → clears validation
        }
    }]})


def _insert_tc_id_column(ws):
    """Insert an empty 'TC ID' column as the first column (A / index 0).

    Google Sheets copies a neighbor column's data-validation onto an inserted column, so clear any
    validation to keep TC IDs plain text.
    """
    ws.insert_cols([[TC_ID_HEADER]], 1)  # 1-based col 1 == index 0
    clear_column_validation(ws, 0)


def _write_ids(ws, id_col, filled, changed):
    cells = [gspread.Cell(row=i + 2, col=id_col + 1, value=filled[i]) for i in changed]
    if cells:
        ws.update_cells(cells)


def read_tcs(config):
    ws = open_worksheet(config)
    values = ws.get_all_values()
    if not values:
        return {"tc_columns": [], "rows": []}

    headers = values[0]
    id_col = tc_id_col(headers)
    if id_col is None:                       # first run on this sheet: create the column
        _insert_tc_id_column(ws)
        values = ws.get_all_values()
        headers = values[0]
        id_col = tc_id_col(headers)

    existing = [(row[id_col] if id_col < len(row) else "") for row in values[1:]]
    filled, changed = fill_ids(existing)
    if changed:
        _write_ids(ws, id_col, filled, changed)
        for i in changed:                    # reflect new ids in the in-memory copy
            row = values[i + 1]
            while len(row) <= id_col:
                row.append("")
            row[id_col] = filled[i]

    return parse_tcs(values)


def mirror_result(config, row, platform, result):
    ws = open_worksheet(config)
    headers = ws.row_values(1)
    col = platform_result_col(headers, platform)
    if col is None:
        return
    ws.update_cell(row + 1, col + 1, result)  # header is sheet row 1
