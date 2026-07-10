# QA Agent Ver.2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an interactive local web app that pulls TCs from a Google Sheet, records per-platform results, and creates/tracks Jira tickets through a modal with config-driven auto-fill.

**Architecture:** FastAPI backend serving Jinja2 templates + vanilla JS. Reuses Ver.1's Jira REST v2 and gspread logic. SQLite is the source of truth for results and tickets; results are mirrored back to the sheet. A background task refreshes ticket statuses every 5 minutes.

**Tech Stack:** Python 3.11+, FastAPI, uvicorn, Jinja2, gspread, google-auth, requests, python-dotenv, deepl, deep-translator, python-multipart. Tests: pytest, responses.

## Global Constraints

- **Platforms (exact, ordered):** `iOS, Android, Web, moWeb, BE`
- **Results (exact):** `Pass, Fail, Pending, N/A, Block`
- **Modal opens only on** `Fail` **or** `Block` (other results just save).
- **TC identity:** the sheet **row number** (1-based data row, header excluded), scoped by feature.
- **Jira:** REST API v2, Basic auth (`JIRA_EMAIL:JIRA_TOKEN` base64), all requests `verify=False`.
- **Jira project key:** `QA`. **Bug issuetype id:** `10143`.
- **Sprint:** `w<ISO-week>` computed in KST (UTC+9), lowercase key / uppercase in summary.
- **Never commit** `.env`, `google-credentials.json`, `.claude/settings.local.json` (already in `.gitignore`).
- **Config format:** `key: value`, one per line, `#` starts a comment (whole-line or inline).
- **iOS tickets:** translate summary/precondition/procedure/expected/actual to English (DeepL → Google Translate fallback).

---

### Task 1: Project scaffold + config_loader

**Files:**
- Create: `requirements.txt`, `.env.example`, `CLAUDE.md`, `app/__init__.py`, `app/config_loader.py`
- Test: `tests/test_config_loader.py`, `tests/__init__.py`

**Interfaces:**
- Produces:
  - `load_config(path: str) -> dict[str, str]` — parses one `config.md`.
  - `list_features(features_dir: str) -> list[str]` — sorted feature folder names that contain `config.md`.
  - `feature_config_path(features_dir: str, feature: str) -> str`
  - `feature_spec_path(features_dir: str, feature: str) -> str`

- [ ] **Step 1: Create `requirements.txt`**

```
fastapi==0.111.0
uvicorn[standard]==0.30.1
jinja2==3.1.4
python-multipart==0.0.9
gspread==6.1.2
google-auth==2.30.0
requests==2.32.3
python-dotenv==1.0.1
deepl==1.18.0
deep-translator==1.11.4
pytest==8.2.2
responses==0.25.3
```

- [ ] **Step 2: Create `.env.example`**

```
JIRA_URL=https://your-domain.atlassian.net
JIRA_EMAIL=you@prex.io
JIRA_TOKEN=your-api-token
CREDENTIALS_FILE=google-credentials.json
DEEPL_API_KEY=your-deepl-key
FEATURES_DIR=features
DB_PATH=data/qa.db
```

- [ ] **Step 3: Create `tests/__init__.py` and `app/__init__.py`** (both empty files).

- [ ] **Step 4: Write the failing test** — `tests/test_config_loader.py`

```python
import os
from app.config_loader import load_config, list_features, feature_config_path


def test_load_config_parses_key_value_and_strips_inline_comments(tmp_path):
    cfg = tmp_path / "config.md"
    cfg.write_text(
        "# header comment\n"
        "release_version: 3.28.1   # inline comment\n"
        "squad_name: GrowthProduct\n"
        "\n"
        "empty_line_ignored\n"
    )
    result = load_config(str(cfg))
    assert result["release_version"] == "3.28.1"
    assert result["squad_name"] == "GrowthProduct"
    assert "empty_line_ignored" not in result


def test_list_features_returns_only_dirs_with_config(tmp_path):
    (tmp_path / "feat-a").mkdir()
    (tmp_path / "feat-a" / "config.md").write_text("squad_name: X\n")
    (tmp_path / "feat-b").mkdir()  # no config.md
    assert list_features(str(tmp_path)) == ["feat-a"]


def test_feature_config_path_joins_correctly(tmp_path):
    p = feature_config_path(str(tmp_path), "feat-a")
    assert p == os.path.join(str(tmp_path), "feat-a", "config.md")
```

- [ ] **Step 5: Run test to verify it fails**

Run: `python -m pytest tests/test_config_loader.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.config_loader'`

- [ ] **Step 6: Write `app/config_loader.py`**

```python
import os


def load_config(path):
    config = {}
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                key, _, value = line.partition(":")
                value = value.split("#")[0].strip()  # strip inline comment
                config[key.strip()] = value
    return config


def feature_config_path(features_dir, feature):
    return os.path.join(features_dir, feature, "config.md")


def feature_spec_path(features_dir, feature):
    return os.path.join(features_dir, feature, "spec.md")


def list_features(features_dir):
    if not os.path.isdir(features_dir):
        return []
    names = []
    for name in os.listdir(features_dir):
        if os.path.isfile(feature_config_path(features_dir, name)):
            names.append(name)
    return sorted(names)
```

- [ ] **Step 7: Run test to verify it passes**

Run: `python -m pytest tests/test_config_loader.py -v`
Expected: PASS (3 passed)

- [ ] **Step 8: Create `CLAUDE.md`**

```markdown
# QA Agent Ver.2

Interactive local web app for QA test execution. Pulls TCs from Google Sheets, records
per-platform results (iOS/Android/Web/moWeb/BE), and creates/tracks Jira tickets via a modal
with config-driven auto-fill.

## Structure
- `app/` — FastAPI backend (routes, sheets, jira, store, translate, poller, config_loader)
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
- `config.md` uses `key: value` format (inline `#` comments allowed).
- Platforms: iOS, Android, Web, moWeb, BE. Results: Pass, Fail, Pending, N/A, Block.
```

- [ ] **Step 9: Commit**

```bash
git add requirements.txt .env.example CLAUDE.md app/ tests/
git commit -m "feat: project scaffold + config_loader"
```

---

### Task 2: Local store (SQLite)

**Files:**
- Create: `app/store.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Produces:
  - `Store(db_path: str)` — creates tables on init.
  - `.set_result(feature, row, platform, result) -> None` — upsert.
  - `.get_results(feature) -> dict[tuple[int, str], str]` — keyed by `(row, platform)`.
  - `.add_ticket(feature, row, platform, jira_key, url, status) -> None`
  - `.get_tickets(feature) -> list[dict]` — each `{jira_key, row, platform, url, status}`.
  - `.all_tickets() -> list[dict]` — every ticket across features (for the poller); includes `feature`.
  - `.update_ticket_status(jira_key, status) -> None`

- [ ] **Step 1: Write the failing test** — `tests/test_store.py`

```python
from app.store import Store


def test_set_and_get_result_upserts(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.set_result("feat", 1, "iOS", "Fail")
    s.set_result("feat", 1, "iOS", "Pass")  # overwrite
    assert s.get_results("feat")[(1, "iOS")] == "Pass"


def test_add_and_get_tickets_allows_multiple_per_cell(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", 2, "Web", "QA-1", "http://j/QA-1", "Ready")
    s.add_ticket("feat", 2, "Web", "QA-2", "http://j/QA-2", "Ready")
    tickets = [t for t in s.get_tickets("feat") if t["row"] == 2]
    assert {t["jira_key"] for t in tickets} == {"QA-1", "QA-2"}


def test_update_ticket_status_and_all_tickets(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", 3, "BE", "QA-9", "http://j/QA-9", "Ready")
    s.update_ticket_status("QA-9", "Closed")
    all_t = s.all_tickets()
    assert all_t[0]["status"] == "Closed"
    assert all_t[0]["feature"] == "feat"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_store.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.store'`

- [ ] **Step 3: Write `app/store.py`**

```python
import os
import sqlite3
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))


def _now():
    return datetime.now(KST).isoformat()


class Store:
    def __init__(self, db_path):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        self._init_tables()

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        with self._conn() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS results (
                    feature TEXT NOT NULL, row INTEGER NOT NULL, platform TEXT NOT NULL,
                    result TEXT NOT NULL, updated_at TEXT NOT NULL,
                    PRIMARY KEY (feature, row, platform))"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS tickets (
                    jira_key TEXT PRIMARY KEY, feature TEXT NOT NULL, row INTEGER NOT NULL,
                    platform TEXT NOT NULL, url TEXT NOT NULL, status TEXT,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"""
            )

    def set_result(self, feature, row, platform, result):
        with self._conn() as c:
            c.execute(
                """INSERT INTO results (feature, row, platform, result, updated_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(feature, row, platform)
                   DO UPDATE SET result=excluded.result, updated_at=excluded.updated_at""",
                (feature, row, platform, result, _now()),
            )

    def get_results(self, feature):
        with self._conn() as c:
            rows = c.execute(
                "SELECT row, platform, result FROM results WHERE feature=?", (feature,)
            ).fetchall()
        return {(r["row"], r["platform"]): r["result"] for r in rows}

    def add_ticket(self, feature, row, platform, jira_key, url, status):
        now = _now()
        with self._conn() as c:
            c.execute(
                """INSERT OR REPLACE INTO tickets
                   (jira_key, feature, row, platform, url, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (jira_key, feature, row, platform, url, status, now, now),
            )

    def get_tickets(self, feature):
        with self._conn() as c:
            rows = c.execute(
                "SELECT jira_key, row, platform, url, status FROM tickets WHERE feature=?",
                (feature,),
            ).fetchall()
        return [dict(r) for r in rows]

    def all_tickets(self):
        with self._conn() as c:
            rows = c.execute(
                "SELECT jira_key, feature, row, platform, url, status FROM tickets"
            ).fetchall()
        return [dict(r) for r in rows]

    def update_ticket_status(self, jira_key, status):
        with self._conn() as c:
            c.execute(
                "UPDATE tickets SET status=?, updated_at=? WHERE jira_key=?",
                (status, _now(), jira_key),
            )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_store.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit**

```bash
git add app/store.py tests/test_store.py
git commit -m "feat: SQLite store for results and tickets"
```

---

### Task 3: Translation helper

**Files:**
- Create: `app/translate.py`
- Test: `tests/test_translate.py`

**Interfaces:**
- Produces: `translate_to_english(text: str) -> str` — returns input unchanged if empty; DeepL first, Google Translate on any DeepL error/quota.

- [ ] **Step 1: Write the failing test** — `tests/test_translate.py`

```python
from unittest.mock import patch
import app.translate as tr


def test_empty_text_returned_unchanged():
    assert tr.translate_to_english("") == ""
    assert tr.translate_to_english("   ") == "   "


def test_falls_back_to_google_when_deepl_raises():
    with patch.object(tr, "_deepl_translate", side_effect=Exception("quota")), \
         patch.object(tr, "_google_translate", return_value="hello") as g:
        assert tr.translate_to_english("안녕") == "hello"
        g.assert_called_once_with("안녕")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_translate.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.translate'`

- [ ] **Step 3: Write `app/translate.py`**

```python
import os


def _deepl_translate(text):
    import deepl
    translator = deepl.Translator(os.getenv("DEEPL_API_KEY"))
    usage = translator.get_usage()
    if usage.character.count >= usage.character.limit:
        raise Exception("DeepL quota exhausted")
    return translator.translate_text(text, target_lang="EN-US").text


def _google_translate(text):
    from deep_translator import GoogleTranslator
    return GoogleTranslator(source="auto", target="en").translate(text)


def translate_to_english(text):
    if not text or not text.strip():
        return text
    try:
        return _deepl_translate(text)
    except Exception:
        return _google_translate(text)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_translate.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add app/translate.py tests/test_translate.py
git commit -m "feat: iOS translation helper with DeepL->Google fallback"
```

---

### Task 4: Jira client

**Files:**
- Create: `app/jira.py`
- Test: `tests/test_jira.py`

**Interfaces:**
- Consumes: `translate_to_english` from `app.translate` (Task 3).
- Produces:
  - `get_current_sprint() -> str` — `w<isoweek>` in KST.
  - `build_summary(config, platform, clean_title, sprint) -> str`
  - `build_payload(config, tc: dict, platform: str, expected: str, actual: str="") -> dict` — full Jira create payload (translates iOS fields).
  - `create_ticket(config, tc, platform, expected, actual="") -> dict | None` — returns `{jira_key, url, status}` or `None`.
  - `get_status(jira_key) -> str | None`
  - `close_ticket(jira_key) -> bool` — transition id `61`.
  - `attach_file(jira_key, filename, fileobj) -> bool`
  - `tc` dict keys used: `title, precondition, procedure, expected, priority`.

- [ ] **Step 1: Write the failing test** — `tests/test_jira.py`

```python
import os
import responses
import app.jira as jira

CONFIG = {
    "squad_name": "GrowthProduct", "feature_name": "TradFi",
    "squad_env": "squad-tradfi", "release_version": "3.28.1",
    "server_env": "Luke", "assignee_web": "acc-web", "epic_web": "QA-100",
    "reproducibility": "Always", "bug_type": "New Feature", "test_type": "Feature",
}
TC = {"title": "[x] Login works", "precondition": "logged out",
      "procedure": "tap login", "expected": "home shown", "priority": "P2"}


def _set_env():
    os.environ["JIRA_URL"] = "https://jira.test"
    os.environ["JIRA_EMAIL"] = "you@prex.io"
    os.environ["JIRA_TOKEN"] = "tok"


def test_build_summary_strips_bracket_prefix_and_formats():
    s = jira.build_summary(CONFIG, "Web", "Login works", "w27")
    assert s == "[W27][Web][GrowthProduct][TradFi] Login works"


def test_build_payload_sets_project_and_epic_and_expected():
    _set_env()
    p = jira.build_payload(CONFIG, TC, "Web", "home shown")["fields"]
    assert p["project"]["key"] == "QA"
    assert p["issuetype"]["id"] == "10143"
    assert p["customfield_10014"] == "QA-100"        # epic
    assert p["customfield_10208"] == "home shown"    # expected
    assert p["priority"]["name"] == "P2"


@responses.activate
def test_create_ticket_returns_key_and_url():
    _set_env()
    responses.add(responses.POST, "https://jira.test/rest/api/2/issue",
                  json={"key": "QA-555"}, status=201)
    responses.add(responses.POST, "https://jira.test/rest/api/2/issue/QA-555/comment",
                  json={}, status=201)
    responses.add(responses.GET, "https://jira.test/rest/api/2/issue/QA-555",
                  json={"fields": {"status": {"name": "Ready"}}}, status=200)
    result = jira.create_ticket(CONFIG, TC, "Web", "home shown")
    assert result["jira_key"] == "QA-555"
    assert result["url"] == "https://jira.test/browse/QA-555"
    assert result["status"] == "Ready"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_jira.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.jira'`

- [ ] **Step 3: Write `app/jira.py`**

```python
import os
import re
import base64
import requests
from datetime import datetime, timezone, timedelta
from app.translate import translate_to_english

requests.packages.urllib3.disable_warnings()

# Per-platform static fields sourced from config.md
PLATFORM_KEYS = {
    "iOS":     {"version": "ios_version", "device": "device_model_ios", "os": "os_version_ios",
                "assignee": "assignee_ios", "epic": "epic_ios", "label": "iOS"},
    "Android": {"version": "aos_version", "device": "device_model_aos", "os": "os_version_aos",
                "assignee": "assignee_aos", "epic": "epic_aos", "label": "Android"},
    "Web":     {"version": None, "device": None, "os": None,
                "assignee": "assignee_web", "epic": "epic_web", "label": "Web"},
    "moWeb":   {"version": None, "device": None, "os": None,
                "assignee": "assignee_web", "epic": "epic_web", "label": "moWeb"},
    "BE":      {"version": None, "device": None, "os": None,
                "assignee": "assignee_be", "epic": "epic_be", "label": "BE"},
}


def _base():
    return os.getenv("JIRA_URL")


def _headers():
    token = base64.b64encode(f"{os.getenv('JIRA_EMAIL')}:{os.getenv('JIRA_TOKEN')}".encode()).decode()
    return {"Authorization": f"Basic {token}", "Content-Type": "application/json"}


def get_current_sprint():
    kst = timezone(timedelta(hours=9))
    return f"w{datetime.now(kst).isocalendar()[1]}"


def _strip_prefix(title):
    return re.sub(r"^(\[.*?\]\s*)+", "", title or "").strip()


def build_summary(config, platform, clean_title, sprint):
    label = PLATFORM_KEYS[platform]["label"]
    return f"[{sprint.upper()}][{label}][{config.get('squad_name','')}][{config.get('feature_name','')}] {clean_title}"


def _steps_to_produce(config, precondition, procedure):
    lines = [f"* env : {config.get('squad_env','')}"]
    m = re.search(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]+\s*/\s*\S+", precondition or "")
    if m:
        lines.append(f"* test account : {m.group().strip()}")
    else:
        tid, pwd = config.get("test_account_id", ""), config.get("test_account_pwd", "")
        lines.append(f"* test account : {tid} / {pwd}" if tid and pwd else "* test account : ")
    if precondition:
        lines.append(f"* precondition : {precondition}")
    lines.append("")
    if procedure:
        lines.append(procedure)
    return "\n".join(lines)


def build_payload(config, tc, platform, expected, actual=""):
    keys = PLATFORM_KEYS[platform]
    sprint = get_current_sprint()
    title = tc.get("title", "")
    precondition = tc.get("precondition", "")
    procedure = tc.get("procedure", "")
    priority = tc.get("priority") or "P3"
    clean_title = _strip_prefix(title)

    if platform == "iOS":
        precondition = translate_to_english(precondition)
        procedure = translate_to_english(procedure)
        expected = translate_to_english(expected)
        actual = translate_to_english(actual)
        clean_title = translate_to_english(clean_title)

    fields = {
        "project": {"key": "QA"},
        "issuetype": {"id": "10143"},
        "summary": build_summary(config, platform, clean_title, sprint),
        "priority": {"name": priority},
        "customfield_10199": {"value": sprint},
        "customfield_10201": {"value": keys["label"]},
        "customfield_10200": {"value": "QA"},
        "customfield_10205": {"value": config.get("reproducibility", "Always")},
        "customfield_10206": _steps_to_produce(config, precondition, procedure),
        "customfield_10207": actual,
        "customfield_10208": expected,
        "customfield_10236": {"value": config.get("bug_type", "New Feature")},
        "customfield_10238": {"value": config.get("test_type", "Feature")},
        "customfield_10237": {"value": config.get("year", "2026")},
        "customfield_10221": {"value": config.get("server_env", "")},
        "customfield_10215": config.get(keys["version"], "") if keys["version"] else "",
        "customfield_10203": config.get(keys["device"], "") if keys["device"] else "",
        "customfield_10204": config.get(keys["os"], "") if keys["os"] else "",
        "customfield_10219": config.get("release_version", ""),
        "customfield_10014": config.get(keys["epic"], ""),
        "customfield_10210": 0,
    }
    assignee = config.get(keys["assignee"], "")
    if assignee:
        fields["assignee"] = {"accountId": assignee}
    return {"fields": fields}


def get_status(jira_key):
    r = requests.get(f"{_base()}/rest/api/2/issue/{jira_key}?fields=status",
                     headers=_headers(), verify=False)
    if r.status_code == 200:
        return r.json()["fields"]["status"]["name"]
    return None


def close_ticket(jira_key):
    r = requests.post(f"{_base()}/rest/api/2/issue/{jira_key}/transitions",
                      headers=_headers(), json={"transition": {"id": "61"}}, verify=False)
    return r.status_code == 204


def attach_file(jira_key, filename, fileobj):
    token = base64.b64encode(f"{os.getenv('JIRA_EMAIL')}:{os.getenv('JIRA_TOKEN')}".encode()).decode()
    headers = {"Authorization": f"Basic {token}", "X-Atlassian-Token": "no-check"}
    r = requests.post(f"{_base()}/rest/api/2/issue/{jira_key}/attachments",
                      headers=headers, files={"file": (filename, fileobj)}, verify=False)
    return r.status_code == 200


def create_ticket(config, tc, platform, expected, actual=""):
    payload = build_payload(config, tc, platform, expected, actual)
    r = requests.post(f"{_base()}/rest/api/2/issue", headers=_headers(), json=payload, verify=False)
    if r.status_code != 201:
        return None
    key = r.json()["key"]
    requests.post(f"{_base()}/rest/api/2/issue/{key}/comment",
                  headers=_headers(), json={"body": "/qa-auto-gen"}, verify=False)
    return {"jira_key": key, "url": f"{_base()}/browse/{key}", "status": get_status(key) or "Ready"}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_jira.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit**

```bash
git add app/jira.py tests/test_jira.py
git commit -m "feat: Jira client (create/status/close/attach) ported from Ver.1"
```

---

### Task 5: Sheets reader + result mirror

**Files:**
- Create: `app/sheets.py`
- Test: `tests/test_sheets.py`

**Interfaces:**
- Consumes: `PLATFORM_KEYS` platform names from `app.jira` conceptually; uses the Global-Constraints platform list.
- Produces:
  - `PLATFORMS = ["iOS", "Android", "Web", "moWeb", "BE"]`
  - `first_platform_col(headers) -> int` — index of the earliest header exactly matching a platform name (case-insensitive). Raises `ValueError` if none.
  - `platform_result_col(headers, platform) -> int | None` — index of the header matching that platform, else `None`.
  - `parse_tcs(values: list[list[str]]) -> dict` — `{"tc_columns": [headers...], "rows": [{"row": n, "cells": [...]}, ...]}` where `tc_columns` are headers `[0, first_platform_col)` and `cells` are the matching values. `row` is 1-based data-row number.
  - `open_worksheet(config) -> gspread.Worksheet` — uses `CREDENTIALS_FILE`, `config['spreadsheet_url']`, `config['sheet_name']`.
  - `read_tcs(config) -> dict` — `open_worksheet` + `get_all_values` + `parse_tcs`.
  - `mirror_result(config, row, platform, result) -> None` — writes `result` into the platform's result column at that data row (header row = row 1, so sheet row = `row + 1`).

- [ ] **Step 1: Write the failing test** — `tests/test_sheets.py`

```python
import pytest
from app.sheets import parse_tcs, first_platform_col, platform_result_col

HEADERS = ["Domain", "Title", "Expected", "iOS", "Android", "Web", "moWeb", "BE"]
VALUES = [
    HEADERS,
    ["Trade", "Login", "home", "Pass", "", "Fail", "", ""],
    ["Trade", "Logout", "login", "", "", "", "", ""],
]


def test_first_platform_col_finds_ios():
    assert first_platform_col(HEADERS) == 3


def test_platform_result_col_case_insensitive():
    assert platform_result_col(HEADERS, "moWeb") == 6
    assert platform_result_col(HEADERS, "nope") is None


def test_parse_tcs_splits_tc_columns_from_platforms():
    parsed = parse_tcs(VALUES)
    assert parsed["tc_columns"] == ["Domain", "Title", "Expected"]
    assert parsed["rows"][0]["row"] == 1
    assert parsed["rows"][0]["cells"] == ["Trade", "Login", "home"]
    assert len(parsed["rows"]) == 2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_sheets.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.sheets'`

- [ ] **Step 3: Write `app/sheets.py`**

```python
import os
import gspread
from google.oauth2.service_account import Credentials

PLATFORMS = ["iOS", "Android", "Web", "moWeb", "BE"]
_PLATFORM_LOWER = {p.lower() for p in PLATFORMS}

_SCOPES = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]


def first_platform_col(headers):
    for i, h in enumerate(headers):
        if h.strip().lower() in _PLATFORM_LOWER:
            return i
    raise ValueError("No platform column found in sheet headers")


def platform_result_col(headers, platform):
    for i, h in enumerate(headers):
        if h.strip().lower() == platform.lower():
            return i
    return None


def parse_tcs(values):
    if not values:
        return {"tc_columns": [], "rows": []}
    headers = values[0]
    split = first_platform_col(headers)
    tc_columns = headers[:split]
    rows = []
    for idx, raw in enumerate(values[1:], start=1):
        cells = [raw[c] if c < len(raw) else "" for c in range(split)]
        rows.append({"row": idx, "cells": cells})
    return {"tc_columns": tc_columns, "rows": rows}


def open_worksheet(config):
    creds = Credentials.from_service_account_file(os.getenv("CREDENTIALS_FILE"), scopes=_SCOPES)
    gc = gspread.authorize(creds)
    sh = gc.open_by_url(config["spreadsheet_url"])
    return sh.worksheet(config["sheet_name"])


def read_tcs(config):
    ws = open_worksheet(config)
    return parse_tcs(ws.get_all_values())


def mirror_result(config, row, platform, result):
    ws = open_worksheet(config)
    headers = ws.row_values(1)
    col = platform_result_col(headers, platform)
    if col is None:
        return
    ws.update_cell(row + 1, col + 1, result)  # header is sheet row 1
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_sheets.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit**

```bash
git add app/sheets.py tests/test_sheets.py
git commit -m "feat: sheets reader with header-based platform column detection + result mirror"
```

---

### Task 6: FastAPI app + web UI

**Files:**
- Create: `app/main.py`, `templates/index.html`, `static/app.js`, `static/styles.css`
- Test: `tests/test_main.py`

**Interfaces:**
- Consumes: `config_loader`, `store.Store`, `sheets`, `jira` (Tasks 1–5).
- Produces (routes):
  - `GET /` → renders `index.html` (feature dropdown).
  - `GET /api/features` → `{"features": [...]}`.
  - `GET /api/tc?feature=<f>` → `{tc_columns, rows, platforms, results, tickets}` where `results` is `{"<row>|<platform>": "Pass"}` and `tickets` is `{"<row>|<platform>": [{jira_key,url,status}]}`.
  - `POST /api/result` (JSON `{feature,row,platform,result}`) → stores + mirrors; returns `{"open_modal": bool}` (true when result in {Fail, Block}).
  - `POST /api/ticket` (multipart: `feature,row,platform,expected,actual` + `files`) → creates ticket, attaches files, stores; returns the ticket dict.
  - `POST /api/poll` → triggers `poller.refresh_all` (Task 7) and returns `{"updated": n}`.
- Uses module-level `STORE = Store(os.getenv("DB_PATH", "data/qa.db"))` and `FEATURES_DIR = os.getenv("FEATURES_DIR", "features")`.
- Helper `cell_key(row, platform) -> str` returns `f"{row}|{platform}"` (also used by `app.js`).

- [ ] **Step 1: Write the failing test** — `tests/test_main.py`

```python
import os
from unittest.mock import patch
from fastapi.testclient import TestClient


def _client(tmp_path):
    os.environ["DB_PATH"] = str(tmp_path / "qa.db")
    os.environ["FEATURES_DIR"] = str(tmp_path / "features")
    os.makedirs(os.path.join(os.environ["FEATURES_DIR"], "feat"), exist_ok=True)
    with open(os.path.join(os.environ["FEATURES_DIR"], "feat", "config.md"), "w") as f:
        f.write("spreadsheet_url: http://s\nsheet_name: Sheet1\n")
    import importlib, app.main
    importlib.reload(app.main)
    return TestClient(app.main.app)


def test_features_endpoint_lists_feature(tmp_path):
    c = _client(tmp_path)
    assert c.get("/api/features").json()["features"] == ["feat"]


def test_post_result_pass_does_not_open_modal(tmp_path):
    c = _client(tmp_path)
    with patch("app.main.sheets.mirror_result"):
        r = c.post("/api/result", json={"feature": "feat", "row": 1, "platform": "iOS", "result": "Pass"})
    assert r.json() == {"open_modal": False}


def test_post_result_fail_opens_modal(tmp_path):
    c = _client(tmp_path)
    with patch("app.main.sheets.mirror_result"):
        r = c.post("/api/result", json={"feature": "feat", "row": 1, "platform": "iOS", "result": "Fail"})
    assert r.json() == {"open_modal": True}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_main.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.main'`

- [ ] **Step 3: Write `app/main.py`**

```python
import os
from dotenv import load_dotenv
from fastapi import FastAPI, Request, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import config_loader, sheets, jira
from app.store import Store

load_dotenv()

FEATURES_DIR = os.getenv("FEATURES_DIR", "features")
STORE = Store(os.getenv("DB_PATH", "data/qa.db"))
MODAL_RESULTS = {"Fail", "Block"}

app = FastAPI(title="QA Agent Ver.2")
templates = Jinja2Templates(directory="templates")
if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")


def cell_key(row, platform):
    return f"{row}|{platform}"


def _feature_config(feature):
    return config_loader.load_config(config_loader.feature_config_path(FEATURES_DIR, feature))


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/features")
def api_features():
    return {"features": config_loader.list_features(FEATURES_DIR)}


@app.get("/api/tc")
def api_tc(feature: str):
    config = _feature_config(feature)
    data = sheets.read_tcs(config)
    results = {cell_key(r, p): v for (r, p), v in STORE.get_results(feature).items()}
    tickets = {}
    for t in STORE.get_tickets(feature):
        tickets.setdefault(cell_key(t["row"], t["platform"]), []).append(
            {"jira_key": t["jira_key"], "url": t["url"], "status": t["status"]}
        )
    return {"tc_columns": data["tc_columns"], "rows": data["rows"],
            "platforms": sheets.PLATFORMS, "results": results, "tickets": tickets}


@app.post("/api/result")
async def api_result(request: Request):
    body = await request.json()
    feature, row = body["feature"], int(body["row"])
    platform, result = body["platform"], body["result"]
    STORE.set_result(feature, row, platform, result)
    try:
        sheets.mirror_result(_feature_config(feature), row, platform, result)
    except Exception:
        pass  # local store is authoritative; mirror is best-effort
    if result == "Pass":
        for t in STORE.get_tickets(feature):
            if t["row"] == row and t["platform"] == platform and t["status"] not in ("Closed", "Not Issue"):
                if jira.close_ticket(t["jira_key"]):
                    STORE.update_ticket_status(t["jira_key"], "Closed")
    return {"open_modal": result in MODAL_RESULTS}


@app.post("/api/ticket")
async def api_ticket(feature: str = Form(...), row: int = Form(...), platform: str = Form(...),
                     expected: str = Form(...), actual: str = Form(""),
                     title: str = Form(""), precondition: str = Form(""),
                     procedure: str = Form(""), priority: str = Form("P3"),
                     files: list[UploadFile] = File(default=[])):
    config = _feature_config(feature)
    tc = {"title": title, "precondition": precondition, "procedure": procedure,
          "expected": expected, "priority": priority}
    result = jira.create_ticket(config, tc, platform, expected, actual)
    if not result:
        return JSONResponse({"error": "Jira ticket creation failed"}, status_code=502)
    for f in files:
        jira.attach_file(result["jira_key"], f.filename, f.file)
    STORE.add_ticket(feature, row, platform, result["jira_key"], result["url"], result["status"])
    return result


@app.post("/api/poll")
def api_poll():
    from app import poller
    return {"updated": poller.refresh_all(STORE)}
```

- [ ] **Step 4: Write `templates/index.html`**

```html
<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>QA Agent Ver.2</title>
  <link rel="stylesheet" href="/static/styles.css" />
</head>
<body>
  <header>
    <h1>QA Agent Ver.2</h1>
    <select id="feature-select"></select>
    <button id="poll-btn">Refresh status</button>
  </header>
  <main><table id="tc-table"><thead></thead><tbody></tbody></table></main>

  <div id="modal" class="hidden">
    <div class="modal-box">
      <h2>Create Jira ticket</h2>
      <div id="modal-meta"></div>
      <label>Expected Result<textarea id="m-expected"></textarea></label>
      <label>Actual Result<textarea id="m-actual"></textarea></label>
      <label>Attachments<input type="file" id="m-files" multiple /></label>
      <div class="modal-actions">
        <button id="m-cancel">Cancel</button>
        <button id="m-confirm">Create ticket</button>
      </div>
    </div>
  </div>
  <script src="/static/app.js"></script>
</body>
</html>
```

- [ ] **Step 5: Write `static/styles.css`**

```css
* { box-sizing: border-box; }
body { font-family: -apple-system, system-ui, sans-serif; margin: 0; color: #1a1a1a; }
header { display: flex; gap: 12px; align-items: center; padding: 12px 20px; border-bottom: 1px solid #ddd; }
main { padding: 12px 20px; overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th, td { border: 1px solid #e0e0e0; padding: 6px 8px; text-align: left; vertical-align: top; }
th { background: #f5f5f7; position: sticky; top: 0; }
.result-select { width: 100%; }
.result-Pass { background: #e6f4ea; }
.result-Fail { background: #fce8e6; }
.result-Block { background: #fde7cf; }
.ticket-chip { display: inline-block; margin: 2px 2px 0 0; padding: 1px 6px; border-radius: 10px;
  background: #eef; font-size: 11px; text-decoration: none; color: #1a1a6a; }
.status-hot { background: #fff2b2; font-weight: 600; }  /* Ready to Test / Ready to QA */
.add-ticket { font-size: 11px; cursor: pointer; color: #666; }
.hidden { display: none; }
#modal { position: fixed; inset: 0; background: rgba(0,0,0,.4); display: flex;
  align-items: center; justify-content: center; }
.modal-box { background: #fff; padding: 20px; border-radius: 8px; width: 480px; max-width: 90vw; }
.modal-box label { display: block; margin: 10px 0; font-size: 13px; }
.modal-box textarea { width: 100%; min-height: 60px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px; }
```

- [ ] **Step 6: Write `static/app.js`**

```javascript
const RESULTS = ["", "Pass", "Fail", "Pending", "N/A", "Block"];
const HOT = ["Ready to Test", "Ready to QA"];
let state = { feature: null, data: null };

const key = (row, p) => `${row}|${p}`;

async function loadFeatures() {
  const { features } = await (await fetch("/api/features")).json();
  const sel = document.getElementById("feature-select");
  sel.innerHTML = features.map(f => `<option>${f}</option>`).join("");
  if (features.length) { state.feature = features[0]; await loadTCs(); }
}

async function loadTCs() {
  state.data = await (await fetch(`/api/tc?feature=${encodeURIComponent(state.feature)}`)).json();
  render();
}

function render() {
  const d = state.data;
  const thead = document.querySelector("#tc-table thead");
  const tbody = document.querySelector("#tc-table tbody");
  thead.innerHTML = "<tr>" + d.tc_columns.map(c => `<th>${c}</th>`).join("") +
    d.platforms.map(p => `<th>${p}</th>`).join("") + "</tr>";
  tbody.innerHTML = d.rows.map(r => {
    const tcCells = r.cells.map(c => `<td>${escape(c)}</td>`).join("");
    const platCells = d.platforms.map(p => cellHtml(r.row, p)).join("");
    return `<tr>${tcCells}${platCells}</tr>`;
  }).join("");
}

function cellHtml(row, p) {
  const k = key(row, p);
  const result = state.data.results[k] || "";
  const tickets = state.data.tickets[k] || [];
  const opts = RESULTS.map(v => `<option ${v === result ? "selected" : ""}>${v}</option>`).join("");
  const chips = tickets.map(t => {
    const hot = HOT.includes(t.status) ? "status-hot" : "";
    return `<a class="ticket-chip ${hot}" href="${t.url}" target="_blank">${t.jira_key} (${t.status || "?"})</a>`;
  }).join("");
  return `<td class="result-${result}">
    <select class="result-select" onchange="onResult(${row}, '${p}', this.value)">${opts}</select>
    <div>${chips}</div>
    <span class="add-ticket" onclick="openModal(${row}, '${p}')">+ ticket</span></td>`;
}

async function onResult(row, p, result) {
  const res = await (await fetch("/api/result", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ feature: state.feature, row, platform: p, result })
  })).json();
  await loadTCs();
  if (res.open_modal) openModal(row, p);
}

let modalCtx = null;
function openModal(row, p) {
  modalCtx = { row, platform: p };
  const tc = state.data.rows.find(r => r.row === row);
  document.getElementById("modal-meta").textContent =
    `Row ${row} · ${p} · ${tc ? tc.cells.join(" / ") : ""}`;
  document.getElementById("m-expected").value = "";
  document.getElementById("m-actual").value = "";
  document.getElementById("m-files").value = "";
  document.getElementById("modal").classList.remove("hidden");
}

function closeModal() { document.getElementById("modal").classList.add("hidden"); }

async function confirmTicket() {
  const tc = state.data.rows.find(r => r.row === modalCtx.row);
  const cols = state.data.tc_columns;
  const get = name => { const i = cols.indexOf(name); return i >= 0 ? tc.cells[i] : ""; };
  const fd = new FormData();
  fd.append("feature", state.feature);
  fd.append("row", modalCtx.row);
  fd.append("platform", modalCtx.platform);
  fd.append("expected", document.getElementById("m-expected").value);
  fd.append("actual", document.getElementById("m-actual").value);
  fd.append("title", get("Title"));
  fd.append("precondition", get("Pre-condition") || get("Precondition"));
  fd.append("procedure", get("Procedure"));
  fd.append("priority", get("Priority") || "P3");
  for (const f of document.getElementById("m-files").files) fd.append("files", f);
  const btn = document.getElementById("m-confirm");
  btn.disabled = true;
  const res = await fetch("/api/ticket", { method: "POST", body: fd });
  btn.disabled = false;
  if (!res.ok) { alert("Ticket creation failed"); return; }
  closeModal();
  await loadTCs();
}

function escape(s) { const d = document.createElement("div"); d.textContent = s; return d.innerHTML; }

document.getElementById("feature-select").addEventListener("change", e => {
  state.feature = e.target.value; loadTCs();
});
document.getElementById("poll-btn").addEventListener("click", async () => {
  await fetch("/api/poll", { method: "POST" }); await loadTCs();
});
document.getElementById("m-cancel").addEventListener("click", closeModal);
document.getElementById("m-confirm").addEventListener("click", confirmTicket);
loadFeatures();
```

- [ ] **Step 7: Run test to verify it passes**

Run: `python -m pytest tests/test_main.py -v`
Expected: PASS (3 passed)

- [ ] **Step 8: Commit**

```bash
git add app/main.py templates/ static/ tests/test_main.py
git commit -m "feat: FastAPI app + web UI (TC table, result flow, ticket modal)"
```

---

### Task 7: Background status poller

**Files:**
- Create: `app/poller.py`
- Modify: `app/main.py` (start the poller on app startup)
- Test: `tests/test_poller.py`

**Interfaces:**
- Consumes: `Store` (Task 2), `jira.get_status`, `jira.close_ticket` (Task 4).
- Produces:
  - `refresh_all(store: Store) -> int` — for each tracked ticket, fetch status via `jira.get_status`, update store; returns count of tickets whose status changed.
  - `start_background(store: Store, interval: int = 300) -> None` — launches a daemon thread looping `refresh_all` every `interval` seconds.

- [ ] **Step 1: Write the failing test** — `tests/test_poller.py`

```python
from unittest.mock import patch
from app.store import Store
import app.poller as poller


def test_refresh_all_updates_changed_status(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", 1, "iOS", "QA-1", "http://j/QA-1", "Ready")
    with patch.object(poller.jira, "get_status", return_value="In Progress"):
        changed = poller.refresh_all(s)
    assert changed == 1
    assert s.all_tickets()[0]["status"] == "In Progress"


def test_refresh_all_skips_unchanged(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", 1, "iOS", "QA-1", "http://j/QA-1", "Ready")
    with patch.object(poller.jira, "get_status", return_value="Ready"):
        assert poller.refresh_all(s) == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_poller.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.poller'`

- [ ] **Step 3: Write `app/poller.py`**

```python
import time
import threading
from app import jira


def refresh_all(store):
    changed = 0
    for t in store.all_tickets():
        try:
            status = jira.get_status(t["jira_key"])
        except Exception:
            continue
        if status and status != t["status"]:
            store.update_ticket_status(t["jira_key"], status)
            changed += 1
    return changed


def start_background(store, interval=300):
    def _loop():
        while True:
            try:
                refresh_all(store)
            except Exception:
                pass
            time.sleep(interval)

    threading.Thread(target=_loop, daemon=True).start()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_poller.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Wire poller into `app/main.py`** — add after `STORE = Store(...)`:

```python
from app import poller


@app.on_event("startup")
def _start_poller():
    poller.start_background(STORE, interval=300)
```

- [ ] **Step 6: Run the full test suite**

Run: `python -m pytest -v`
Expected: PASS (all tests green)

- [ ] **Step 7: Commit**

```bash
git add app/poller.py app/main.py tests/test_poller.py
git commit -m "feat: 5-min background status poller wired into app startup"
```

---

### Task 8: .claude/ scaffold + starter feature

**Files:**
- Create: `.claude/settings.json`, `.claude/rules/jira-api.md`, `.claude/rules/sheets.md`,
  `.claude/skills/add-feature/SKILL.md`, `.claude/commands/new-feature.md`,
  `.claude/commands/sync-sheet.md`, `.claude/commands/poll-status.md`,
  `.claude/agents/tc-reviewer.md`, `.claude/hooks/block-secrets.sh`,
  `.claude/hooks/format-on-save.sh`, `.claude/workflows/feature-kickoff.js`,
  `.claude/agent-memory/.gitkeep`, `features/example/config.md`, `features/example/spec.md`

**Interfaces:** none (dev-time helpers + example data).

- [ ] **Step 1: Create `.claude/hooks/block-secrets.sh`** (executable)

```bash
#!/usr/bin/env bash
# Pre-commit-style guard: refuse staging of secret files.
set -euo pipefail
BLOCKED="\.env$|google-credentials\.json$|settings\.local\.json$"
staged=$(git diff --cached --name-only 2>/dev/null || true)
if echo "$staged" | grep -Eq "$BLOCKED"; then
  echo "BLOCKED: attempt to commit a secret file (.env / google-credentials.json / settings.local.json)" >&2
  exit 1
fi
exit 0
```

Then: `chmod +x .claude/hooks/block-secrets.sh`

- [ ] **Step 2: Create `.claude/hooks/format-on-save.sh`** (executable)

```bash
#!/usr/bin/env bash
# Format a Python file if black is available; no-op otherwise.
set -euo pipefail
file="${1:-}"
[ -z "$file" ] && exit 0
case "$file" in
  *.py) command -v black >/dev/null 2>&1 && black -q "$file" || true ;;
esac
exit 0
```

Then: `chmod +x .claude/hooks/format-on-save.sh`

- [ ] **Step 3: Create `.claude/settings.json`**

```json
{
  "permissions": {
    "allow": ["Bash(python -m pytest:*)", "Bash(uvicorn:*)", "Bash(git:*)"],
    "deny": ["Read(.env)", "Read(google-credentials.json)"]
  },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{ "type": "command", "command": ".claude/hooks/block-secrets.sh" }]
      }
    ]
  }
}
```

- [ ] **Step 4: Create `.claude/rules/jira-api.md`**

```markdown
---
description: Jira REST v2 field IDs and payload rules for QA tickets
globs: app/jira.py
---

# Jira API rules

- Base: REST API v2, Basic auth (base64 `JIRA_EMAIL:JIRA_TOKEN`), all requests `verify=False`.
- Project key `QA`; Bug issuetype id `10143`; close transition id `61`.
- Custom fields: 10199 Week, 10201 Platform, 10200 Detect Source, 10205 Issue Frequency,
  10206 Steps to Produce, 10207 Actual Result, 10208 Expected Result, 10236 Issue Category,
  10238 Test Type, 10237 Year, 10221 Server Env, 10215 Client Version, 10203 Device/Browser,
  10204 OS Version, 10219 Release Version, 10014 Epic Link, 10210 QA Round.
- iOS tickets: translate summary/precondition/procedure/expected/actual to English.
- After create, POST comment `/qa-auto-gen`.
```

- [ ] **Step 5: Create `.claude/rules/sheets.md`**

```markdown
---
description: Google Sheet TC schema and column detection
globs: app/sheets.py
---

# Sheet rules

- Header row is row 1 (fixed). Data rows are 1-based excluding the header.
- Platform result columns are detected by a header cell matching a platform name exactly
  (case-insensitive): iOS, Android, Web, moWeb, BE.
- TC text columns are all columns before the first platform column.
- Results mirrored to the sheet: written into the platform's result column at `sheet_row = row + 1`.
```

- [ ] **Step 6: Create `.claude/skills/add-feature/SKILL.md`**

```markdown
---
name: add-feature
description: Scaffold a new features/<name>/ folder with config.md + spec.md templates
---

# Add feature

To add a QA feature:
1. Create `features/<name>/config.md` from the template below (fill Jira + sheet values).
2. Create `features/<name>/spec.md` with the feature's test scope.
3. The app's feature dropdown picks it up automatically (any folder under `features/` with a `config.md`).

## config.md template
```
spreadsheet_url:
sheet_name:
server_env:
release_version:
squad_name:
feature_name:
squad_env:
test_account_id:
test_account_pwd:
assignee_ios:
assignee_aos:
assignee_web:
assignee_be:
epic_ios:
epic_aos:
epic_web:
epic_be:
```
```

- [ ] **Step 7: Create the three command files**

`.claude/commands/new-feature.md`:
```markdown
---
description: Scaffold a new features/<name>/ folder (config.md + spec.md)
---
Use the add-feature skill to scaffold `features/$ARGUMENTS/` with config.md + spec.md templates.
```

`.claude/commands/sync-sheet.md`:
```markdown
---
description: Reload TCs for a feature from its Google Sheet
---
Call `GET /api/tc?feature=$ARGUMENTS` (or reload the browser) to pull the latest TCs from the sheet.
```

`.claude/commands/poll-status.md`:
```markdown
---
description: Force an immediate Jira status refresh
---
POST to `/api/poll` to refresh every tracked ticket's Jira status now instead of waiting 5 minutes.
```

- [ ] **Step 8: Create `.claude/agents/tc-reviewer.md`**

```markdown
---
name: tc-reviewer
description: Reviews a feature spec.md and flags missing or weak test cases
tools: Read, Grep, Glob
---

You review QA test-case specs. Given a `features/<name>/spec.md`, list:
- Uncovered flows or states (empty/error/loading, permissions, edge inputs).
- Platforms (iOS/Android/Web/moWeb/BE) a scenario should but doesn't mention.
- Vague expected results that can't be objectively verified.
Return a concise bulleted report. Do not modify files.
```

- [ ] **Step 9: Create `.claude/workflows/feature-kickoff.js`**

```javascript
export const meta = {
  name: 'feature-kickoff',
  description: 'From a feature spec.md, draft a config.md and a TC checklist',
  phases: [{ title: 'Draft' }],
};
phase('Draft');
const spec = args && args.spec ? args.spec : 'features/example/spec.md';
const out = await agent(
  `Read ${spec}. Draft (1) a filled config.md using the add-feature template and (2) a ` +
  `bulleted TC checklist covering iOS/Android/Web/moWeb/BE. Return both as markdown.`
);
return out;
```

- [ ] **Step 10: Create `.claude/agent-memory/.gitkeep`** (empty file).

- [ ] **Step 11: Create the example feature** — `features/example/config.md`

```
spreadsheet_url: https://docs.google.com/spreadsheets/d/REPLACE_ME
sheet_name: Sheet1
server_env: Luke
release_version: 3.28.1
bug_type: New Feature
reproducibility: Always
test_type: Feature
squad_name: GrowthProduct
feature_name: Example
squad_env: squad-example
test_account_id: jiseon+t1@prex.io
test_account_pwd: CHANGEME
assignee_ios:
assignee_aos:
assignee_web:
assignee_be:
epic_ios:
epic_aos:
epic_web:
epic_be:
```

And `features/example/spec.md`:
```markdown
# Example feature spec
Replace this with the real feature scope. The app lists any `features/<name>/` folder
that contains a `config.md` in its dropdown.
```

- [ ] **Step 12: Verify hooks are executable and settings.json is valid JSON**

Run: `test -x .claude/hooks/block-secrets.sh && test -x .claude/hooks/format-on-save.sh && python -c "import json; json.load(open('.claude/settings.json'))" && echo OK`
Expected: `OK`

- [ ] **Step 13: Commit**

```bash
git add .claude/ features/
git commit -m "feat: .claude scaffold (rules, skills, commands, agents, hooks, workflows) + example feature"
```

---

## Self-Review

**Spec coverage:**
- Web app pulls sheet + displays → Tasks 5, 6 ✓
- 5 platforms incl. moWeb → Global Constraints, Tasks 4/5/6 ✓
- Result set + Fail/Block modal → Task 6 (`MODAL_RESULTS`) ✓
- Config auto-fill → Tasks 1, 4 (`build_payload`) ✓
- Expected typed in modal → Task 6 (`/api/ticket` `expected`) ✓
- Ticket chip with key + URL in cell → Task 6 (`cellHtml`) ✓
- Multiple tickets per TC → Task 2 (tickets table PK on jira_key), Task 6 (`tickets` list per cell) ✓
- File/video attach → Task 4 (`attach_file`), Task 6 (`/api/ticket` files) ✓
- 5-min status poll + highlight Ready to Test/QA → Task 7 + Task 6 (`status-hot`) ✓
- Local store + sheet mirror → Tasks 2, 5 ✓
- iOS translation → Tasks 3, 4 ✓
- Auto-close on Pass → Task 6 (`/api/result` Pass branch) ✓
- Per-feature config.md + spec.md under features/<name>/ → Tasks 1, 8 ✓
- Full .claude/ scaffold → Task 8 ✓

**Placeholder scan:** No TBD/TODO in code steps; every code step shows full content. `features/example/config.md` uses `REPLACE_ME` for the sheet URL — intentional example data, not a plan placeholder.

**Type consistency:** `cell_key`/`key` format `"{row}|{platform}"` consistent between `main.py` and `app.js`. `create_ticket` returns `{jira_key, url, status}` consumed unchanged by `/api/ticket` and stored via `add_ticket(feature,row,platform,jira_key,url,status)`. `refresh_all(store)` signature matches its call in `/api/poll` and `start_background`. `PLATFORMS` defined once in `sheets.py`, reused by `main.py`.
