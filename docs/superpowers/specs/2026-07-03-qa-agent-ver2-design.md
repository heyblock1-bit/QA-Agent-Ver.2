# QA Agent Ver.2 — Design

**Date:** 2026-07-03
**Status:** Approved (brainstorming)

## Summary

QA Agent Ver.2 turns Ver.1's headless polling agent into an **interactive local web app**. A tester
opens a web page that pulls Test Cases (TCs) from a Google Sheet, records per-platform results, and
creates Jira tickets through a modal with fields auto-filled from a per-feature `config.md`. Created
tickets appear as linked chips in the matching cell, multiple tickets per TC are supported, files can
be attached at creation, and ticket statuses refresh every 5 minutes with "Ready to Test" / "Ready to
QA" highlighted.

Ver.1 was driven by editing the sheet (headless, auto-create on Fail). Ver.2 is driven by the tester
through a UI. The proven gspread + Jira REST logic from Ver.1 is reused.

## Goals

- View a feature's TCs from its Google Sheet in a web table.
- Record per-platform results: **Pass / Fail / Pending / N/A / Block** across **iOS, Android, Web, moWeb, BE**.
- On **Fail / Block**, open a Jira ticket modal with config-driven auto-fill; the tester types the
  Expected Result and confirms to create the ticket.
- Show created tickets as linked chips (`QA-12345` → Jira URL + status badge) in the matching cell.
- Support **multiple tickets per TC per platform**.
- Attach images/videos to a ticket at creation time.
- Refresh every tracked ticket's status every 5 minutes; highlight "Ready to Test" / "Ready to QA".
- Auto-close a platform's open tickets when its result becomes Pass.
- Translate iOS ticket fields to English on creation (DeepL → Google Translate fallback).

## Non-Goals

- No multi-user auth / concurrency control — this is a local single-tester tool.
- No rewrite of Jira field semantics; reuse Ver.1's payload and custom field IDs.
- No `.claude/rules|skills|hooks` runtime dependency for the app to function (they are dev-time helpers).

## Tech Stack

- **Backend:** FastAPI (Python), reusing Ver.1's `gspread` + Jira REST v2 code.
- **Frontend:** Server-rendered HTML (Jinja2 templates) + vanilla JS/CSS served by FastAPI. No Node build step.
- **Local store:** SQLite (`data/qa.db`).
- **External:** Jira REST API v2, Google Sheets (service account), DeepL / Google Translate.

## Folder Structure

```
QA Agent Ver.2/
├── CLAUDE.md, .env(.example), .gitignore, requirements.txt
├── google-credentials.json          # gitignored
├── .claude/
│   ├── settings.json                 # permissions, hook wiring
│   ├── settings.local.json           # personal (gitignored)
│   ├── rules/       jira-api.md, sheets.md
│   ├── skills/      add-feature/SKILL.md
│   ├── commands/    new-feature.md, sync-sheet.md, poll-status.md
│   ├── agents/      tc-reviewer.md
│   ├── hooks/       block-secrets.sh, format-on-save.sh
│   ├── workflows/   feature-kickoff.js
│   └── agent-memory/                 # agents populate this
├── app/
│   ├── main.py          # FastAPI app + routes
│   ├── sheets.py        # read TCs + mirror results back
│   ├── jira.py          # create / update / status / attach / transition
│   ├── config_loader.py # per-feature config.md parser
│   ├── store.py         # local SQLite: results + tickets
│   ├── translate.py     # iOS DeepL→Google fallback
│   └── poller.py        # 5-min background status refresh
├── features/<feature-name>/  config.md + spec.md
├── templates/  index.html, modal partial
├── static/     app.js, styles.css
└── data/       qa.db, uploaded attachments
```

## Components

Each module has one clear purpose and a narrow interface:

- **`config_loader.py`** — parses a feature's `config.md` (`key: value`, inline `#` comments) into a
  dict. Same format as Ver.1 plus `spreadsheet_url` and `sheet_name`. Also lists available features by
  scanning `features/`.
- **`sheets.py`** — reads a feature's TCs from its sheet (fixed header schema) and mirrors results back
  to the platform result cells. Depends on `google-credentials.json`.
- **`jira.py`** — create ticket, update fields, fetch status, transition (close), attach files. Reuses
  Ver.1's payload and custom field IDs. Depends on `.env` Jira creds.
- **`translate.py`** — iOS-only English translation, DeepL with Google Translate fallback.
- **`store.py`** — SQLite persistence for results and tickets (schema below). Source of truth for
  results and the ticket list per cell.
- **`poller.py`** — background task (started by FastAPI) that every 5 min refreshes tracked ticket
  statuses, applies auto-close on Pass, and updates highlight state.
- **`main.py`** — FastAPI routes + template rendering; wires the modules together.

## Data Model

**TC identity:** the sheet **row number** (headers are fixed and rows are stable) is the key linking
local-store records to sheet rows, scoped by feature.

**Platforms:** `iOS, Android, Web, moWeb, BE`.
**Results:** `Pass, Fail, Pending, N/A, Block`.

**SQLite schema:**

```sql
CREATE TABLE results (
  feature    TEXT NOT NULL,
  row        INTEGER NOT NULL,       -- sheet row number
  platform   TEXT NOT NULL,          -- iOS | Android | Web | moWeb | BE
  result     TEXT NOT NULL,          -- Pass | Fail | Pending | N/A | Block
  updated_at TEXT NOT NULL,
  PRIMARY KEY (feature, row, platform)
);

CREATE TABLE tickets (
  jira_key   TEXT PRIMARY KEY,       -- e.g. QA-12345
  feature    TEXT NOT NULL,
  row        INTEGER NOT NULL,
  platform   TEXT NOT NULL,
  url        TEXT NOT NULL,
  status     TEXT,                   -- last-polled Jira status
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

Multiple tickets per `(feature, row, platform)` are allowed — that is how scenario #8 (multiple
tickets per TC) is satisfied.

## Data Flow

1. App starts → tester picks a feature from the dropdown (populated from `features/`).
2. Backend loads `features/<f>/config.md` and reads that feature's sheet into the TC table.
3. Frontend renders: fixed TC text columns on the left, then the 5 platform columns. Each platform
   cell shows a result selector plus a stack of ticket chips.
4. Tester sets a result → `POST /result` → written to `store` and mirrored to the sheet.
   - If the result is **Fail** or **Block**, the ticket modal opens.
   - A **"+ ticket"** control on each cell opens the modal manually (independent of result value).
5. Modal fields auto-fill from `config.md` (summary prefix, assignee, epic, versions, server env,
   reproducibility, etc. — same fields as Ver.1's payload). **Expected Result** is the one field the
   tester types.
6. Tester attaches images/videos (optional) and confirms → `POST /ticket`:
   - `jira.py` creates the ticket (iOS fields translated to English), attaches files, returns key+url.
   - `store` records the ticket; a linked chip with a status badge appears in the cell.
7. Background `poller.py` every 5 min refreshes each tracked ticket's status; auto-closes tickets whose
   platform result is now Pass; cells/chips in **Ready to Test** / **Ready to QA** are highlighted.

## API Routes (indicative)

- `GET /` — feature dropdown + TC table for the selected feature.
- `GET /features` — list available features.
- `GET /tc?feature=<f>` — TCs + results + tickets for a feature.
- `POST /result` — `{feature, row, platform, result}` → store + mirror to sheet.
- `POST /ticket` — multipart: `{feature, row, platform, expected, ...overrides}` + files → create Jira
  ticket, attach files, store, return `{jira_key, url, status}`.
- `POST /poll` — force an immediate status refresh (also used by `/poll-status` command).

## config.md Format (per feature)

Same `key: value` format as Ver.1 (existing configs port over) plus two per-feature keys:

```
spreadsheet_url: <feature's Google Sheet URL>
sheet_name: <worksheet/tab name>
```

All Ver.1 keys remain: `server_env`, `release_version`, `bug_type`, `reproducibility`, `test_type`,
`squad_name`, `feature_name`, `squad_env`, `test_account_id/pwd`, `assignee_*`, `epic_*`, device info.

## .claude/ Scaffold (dev-time helpers)

Created with working starter content:

- **`rules/jira-api.md`** — Jira REST field IDs + payload rules (from Ver.1's `create_jira_ticket`).
- **`rules/sheets.md`** — fixed header schema + column map.
- **`skills/add-feature/SKILL.md`** — scaffolds a new `features/<name>/config.md` + `spec.md` from a template.
- **`commands/new-feature.md`, `sync-sheet.md`, `poll-status.md`** — slash shortcuts.
- **`agents/tc-reviewer.md`** — reviews a `spec.md` and flags missing/weak test cases.
- **`hooks/block-secrets.sh`** — prevents committing `.env` / `google-credentials.json` (enforces the
  existing CLAUDE.md rule). **`format-on-save.sh`** — formats Python on save.
- **`workflows/feature-kickoff.js`** — from a `spec.md`, drafts a config + a TC checklist.
- **`agent-memory/`** — empty; subagents populate it.
- **`settings.json`** — permissions + hook wiring. **`settings.local.json`** — personal, gitignored.

## Error Handling

- Missing/invalid `google-credentials.json` or `.env` Jira creds → clear startup error, app refuses to
  serve rather than failing silently.
- Jira ticket creation failure → surfaced in the modal with the Jira error; no chip written, no
  partial state stored.
- Translation failure (iOS) → fall back to Korean text and flag the ticket, matching Ver.1 behavior.
- Sheet mirror-write failure → result still saved locally; the sheet mirror is retried and the UI shows
  the local value is authoritative.
- Poller errors on a single ticket → logged and skipped; the loop continues for other tickets.

## Testing Strategy

- Unit: `config_loader` parsing (inline comments, missing keys), `store` CRUD + multi-ticket per cell,
  `jira.py` payload construction (mocked HTTP), `translate.py` fallback path.
- Integration: `POST /result` writes store + mirror (mocked sheet); `POST /ticket` end-to-end with a
  mocked Jira returning a key/url; poller status refresh + auto-close on Pass.
- Manual: load a real feature, record results, create a ticket with an attachment, verify chip + link,
  observe a status refresh cycle.

## Open Questions / Assumptions

- Assumes sheet rows are not reordered mid-session (row number as TC key). If reordering is common, a
  dedicated TC ID column would be more robust — revisit if it becomes a problem.
- Attachment storage: files are streamed to Jira on creation and a copy is kept under `data/` only
  transiently; not a long-term asset store.
