"""Scaffold a new feature folder and create its Jira epics.

CLI: python -m app.feature_setup "TradFi Phase2"
  → features/tradfi-phase2/{config.md,spec.md}, then 4 Jira epics filled into config.
"""
import os
import re
import sys

from app import config_loader, jira, sheets

# Canonical TC sheet header (fallback when the master spreadsheet has no header to copy).
CANONICAL_HEADERS = [
    "TC ID", "Domain", "Section", "Component", "Feature", "Title", "Pre-condition",
    "Procedure", "Expected result", "Priority",
    "iOS", "iOS Ticket", "AOS", "AOS Ticket", "Web", "Web Ticket",
    "moWeb", "moWeb Ticket", "BE", "BE Ticket", "Severity", "Platform",
]

# Per-feature fields cleared on scaffold (everything else is inherited from the base config).
CLEAR_KEYS = ["spreadsheet_url", "sheet_name", "epic_ios", "epic_aos", "epic_web", "epic_be"]

# Epics to create: (Jira Platform label, config key). moWeb reuses the Web epic.
EPIC_PLATFORMS = [("iOS", "epic_ios"), ("Android", "epic_aos"),
                  ("Web", "epic_web"), ("BE", "epic_be")]

SPEC_TEMPLATE = """\
# {name}

## Overview
<!-- 기능 한 줄 요약 / 배경 -->

## Figma
<!-- 디자인 링크 (Figma URL) -->

## ERD
<!-- 데이터 모델 / ERD 링크 -->

## Scope
<!-- 이번 피쳐에서 테스트/구현하는 범위 -->

## Out of Scope
<!-- 이번 피쳐에서 다루지 않는 것 -->

## API
<!-- API 스펙 링크 / 주요 엔드포인트 -->

## Backend 작업 항목
<!-- BE에서 구현·변경해야 할 항목 -->

## App (QA 체크포인트)
<!-- iOS / Android 앱에서 확인할 QA 포인트 -->

## Web (QA 체크포인트)
<!-- Web / moWeb 에서 확인할 QA 포인트 -->

## Notes
<!-- 기타 참고 사항 -->
"""

_BLANK_TEMPLATE = """\
spreadsheet_url:
sheet_name:
server_env:
release_version:
bug_type: New Feature
reproducibility: Always
test_type: Feature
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
"""


def slugify(name):
    s = name.strip().lower()
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"[^a-z0-9.\-]", "", s)
    return re.sub(r"-{2,}", "-", s).strip("-")


def _latest_config(features_dir):
    feats = config_loader.list_features(features_dir)
    if not feats:
        return None
    paths = [config_loader.feature_config_path(features_dir, f) for f in feats]
    return max(paths, key=os.path.getmtime)


def scaffold_feature(features_dir, name):
    """Create features/<slug>/{config.md,spec.md}. Returns (slug, config_path)."""
    slug = slugify(name)
    folder = os.path.join(features_dir, slug)
    config_path = config_loader.feature_config_path(features_dir, slug)
    if os.path.exists(folder):
        raise FileExistsError(f"feature already exists: {folder}")
    os.makedirs(folder)

    base = _latest_config(features_dir)
    content = open(base).read() if base else _BLANK_TEMPLATE
    with open(config_path, "w") as f:
        f.write(content)

    for k in CLEAR_KEYS:
        config_loader.update_config_value(config_path, k, "")
    config_loader.update_config_value(config_path, "feature_name", name)

    with open(config_loader.feature_spec_path(features_dir, slug), "w") as f:
        f.write(SPEC_TEMPLATE.format(name=name))
    return slug, config_path


def _copy_header_row(sh, source, dest, ncols):
    """Copy row 1 (values + color/style) from source worksheet to dest worksheet."""
    sh.batch_update({"requests": [{
        "copyPaste": {
            "source": {"sheetId": source.id, "startRowIndex": 0, "endRowIndex": 1,
                       "startColumnIndex": 0, "endColumnIndex": ncols},
            "destination": {"sheetId": dest.id, "startRowIndex": 0, "endRowIndex": 1,
                            "startColumnIndex": 0, "endColumnIndex": ncols},
            "pasteType": "PASTE_NORMAL",   # values + formatting (color, style)
        }
    }]})


def create_feature_sheet(features_dir, slug, tab_name):
    """Add a '<tab_name>' worksheet to the master spreadsheet as the FIRST tab, copying row 1
    (values + color/style) from the current frontmost tab, and wire the feature's config
    (spreadsheet_url + sheet_name). Returns (tab_name, error_or_None).

    Requires MASTER_SPREADSHEET_URL in the environment; otherwise a no-op.
    """
    master = os.getenv("MASTER_SPREADSHEET_URL")
    if not master:
        return None, "MASTER_SPREADSHEET_URL not set"
    sh = sheets.open_spreadsheet({"spreadsheet_url": master})
    if tab_name not in [ws.title for ws in sh.worksheets()]:
        source = sh.worksheets()[0]                 # current frontmost tab
        row1 = source.row_values(1)
        has_header = any((c or "").strip() for c in row1)
        ncols = len(row1) if has_header else len(CANONICAL_HEADERS)
        ws_new = sh.add_worksheet(title=tab_name, rows=200, cols=max(ncols, 26), index=0)
        if has_header:
            _copy_header_row(sh, source, ws_new, ncols)   # bring color/style too
        else:
            ws_new.append_row(list(CANONICAL_HEADERS), value_input_option="RAW")
    config_path = config_loader.feature_config_path(features_dir, slug)
    config_loader.update_config_value(config_path, "spreadsheet_url", master)
    config_loader.update_config_value(config_path, "sheet_name", tab_name)
    return tab_name, None


def setup_epics(features_dir, slug):
    """Create the 4 platform epics for a feature and write keys into its config.

    Skips any platform whose epic key is already set. Returns {platform: epic_key}.
    """
    config_path = config_loader.feature_config_path(features_dir, slug)
    config = config_loader.load_config(config_path)
    account_id = jira.get_my_account_id()
    created = {}
    for platform, key in EPIC_PLATFORMS:
        if config.get(key):
            continue
        epic = jira.create_epic(config, platform, account_id)
        if epic:
            config_loader.update_config_value(config_path, key, epic)
            created[platform] = epic
    return created


def main():
    from dotenv import load_dotenv
    load_dotenv()
    args = sys.argv[1:]
    features_dir = os.getenv("FEATURES_DIR", "features")

    # Epics-only retry mode: python -m app.feature_setup --epics <slug>
    if args and args[0] == "--epics":
        if len(args) < 2:
            print("usage: python -m app.feature_setup --epics <slug>")
            sys.exit(1)
        created = setup_epics(features_dir, args[1])
        print("epics created:", created if created else "(none)")
        return

    # Sheet-only mode: python -m app.feature_setup --sheet <slug> "<Tab Name>"
    if args and args[0] == "--sheet":
        if len(args) < 3:
            print('usage: python -m app.feature_setup --sheet <slug> "<Tab Name>"')
            sys.exit(1)
        tab, err = create_feature_sheet(features_dir, args[1], " ".join(args[2:]))
        print(f"sheet tab ready: '{tab}'" if tab else f"sheet skipped: {err}")
        return

    name = " ".join(args).strip()
    if not name:
        print('usage: python -m app.feature_setup "<Feature Name>"')
        sys.exit(1)
    slug, path = scaffold_feature(features_dir, name)
    print(f"scaffolded features/{slug}/ (feature_name={name!r})")
    tab, sheet_err = create_feature_sheet(features_dir, slug, name)
    if tab:
        print(f"sheet tab ready: '{tab}' (linked in config)")
    else:
        print(f"sheet skipped: {sheet_err} — fill spreadsheet_url/sheet_name manually")
    created = setup_epics(features_dir, slug)
    print("epics created:", created if created else "(none)")


if __name__ == "__main__":
    main()
