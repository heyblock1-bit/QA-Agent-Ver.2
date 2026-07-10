---
description: Google Sheet TC schema and column detection
globs: app/sheets.py
---

# Sheet rules

- Header row is row 1 (fixed). Data rows are 1-based excluding the header.
- **TC identity = the `TC ID` column** (`TC-NNN`), NOT the row number. The app auto-creates a
  `TC ID` column as the first column (A) if missing and fills blank cells with sequential ids on load.
  Results/tickets are keyed by this id, so adding, deleting, reordering rows, or editing TC text
  never desyncs them. The row number is used only for the in-place result mirror.
- Platform result columns are detected by a header cell matching a platform name (via the
  alias map in `app/sheets.py`, case-insensitive). Notably **`AOS` maps to Android**.
- TC text columns are all columns before the first platform column.
- Results mirrored to the sheet: written into the platform's result column at `sheet_row = row + 1`.

## Platform scope → auto N/A

The trailing `Platform` column scopes each TC to a platform family. On load, platforms that
do NOT apply are auto-filled as **N/A**. This is a non-destructive display default: an explicit
stored result always wins, and the user can still change an auto-filled cell to any value.

| Platform value | Auto-set to N/A | Manual |
|----------------|-----------------|--------|
| `App`     | Web, moWeb    | iOS, Android |
| `Web`     | iOS, Android  | Web, moWeb (moWeb = mobile web, part of Web scope) |
| `App+Web` | (none)        | all |

Implemented in `sheets.auto_na_platforms()` + applied in `main.api_tc`. Auto-N/A is not written
back to the sheet or store unless the user explicitly sets it.

## Canonical header schema (fixed contract)

All TC sheets use exactly this header row (verified against *TradFi Phase 1.5_Test*):

| idx | header | role |
|-----|--------|------|
| 0 | TC ID | **identity** — `TC-NNN`, auto-filled by the app (first column) |
| 1 | Domain | TC text |
| 2 | Section | TC text |
| 3 | Component | TC text |
| 4 | Feature | TC text |
| 5 | Title | TC text (modal auto-fill) |
| 6 | Pre-condition | TC text (modal auto-fill) |
| 7 | Procedure | TC text (modal auto-fill) |
| 8 | Expected result | TC text |
| 9 | Priority | TC text (modal auto-fill) |
| 10 | iOS | iOS result |
| 11 | iOS Ticket | (sheet-owned; Ver.2 tracks tickets in its own store) |
| 12 | AOS | Android result |
| 13 | AOS Ticket | (sheet-owned) |
| 14 | Web | Web result |
| 15 | Web Ticket | (sheet-owned) |
| 16 | moWeb | moWeb result |
| 17 | moWeb Ticket | (sheet-owned) |
| 18 | BE | BE result |
| 19 | BE Ticket | (sheet-owned) |
| 20 | Severity | trailing (used by `Platform` scope rule below) |
| 21 | Platform | scopes TC to App / Web / App+Web (see below) |

Columns are detected by header name, so exact indices may shift; the table shows the layout with
`TC ID` as the first column.
