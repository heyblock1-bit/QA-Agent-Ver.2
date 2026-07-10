# QA Agent Ver.2

Interactive local web app for QA test execution. Pulls TCs from Google Sheets, records
per-platform results (iOS/Android/Web/moWeb/BE), and creates/tracks Jira tickets via a modal
with config-driven auto-fill.

## Structure
- `app/` — FastAPI backend (routes, sheets, jira, store, translate, status, config_loader)
- `features/<name>/` — one folder per feature: `config.md` (Jira auto-fill + sheet URL) + `spec.md`
- `templates/`, `static/` — web UI
- `data/` — SQLite store + transient uploads (gitignored)

## Run
```bash
pip install -r requirements.txt
cp .env.example .env   # fill in Jira + Google creds
uvicorn app.main:app --reload
```

## Rules
- Never modify/commit `.env`, `google-credentials.json`, `.claude/settings.local.json`.
- Secrets (e.g. `test_account_pwd`) come from `.env` (`TEST_ACCOUNT_PWD`), not the committed config.md.
- `config.md` uses `key: value` format (inline `#` comments allowed).
- Platforms: iOS, Android, Web, moWeb, BE. Results: Pass, Fail, Pending, N/A, Block.
