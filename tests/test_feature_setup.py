import os
from unittest.mock import patch

from app import config_loader, feature_setup


def test_slugify():
    assert feature_setup.slugify("TradFi Phase2") == "tradfi-phase2"
    assert feature_setup.slugify("TradFi Phase 1.5") == "tradfi-phase-1.5"
    assert feature_setup.slugify("  Weird   Name!! ") == "weird-name"


def test_update_config_value_replaces_and_appends(tmp_path):
    cfg = tmp_path / "config.md"
    cfg.write_text("feature_name: Old\nepic_ios: QA-1\n")
    config_loader.update_config_value(str(cfg), "feature_name", "New")
    config_loader.update_config_value(str(cfg), "epic_web", "QA-9")  # new key
    parsed = config_loader.load_config(str(cfg))
    assert parsed["feature_name"] == "New"
    assert parsed["epic_ios"] == "QA-1"
    assert parsed["epic_web"] == "QA-9"


def test_scaffold_inherits_base_but_clears_per_feature_fields(tmp_path):
    fdir = tmp_path / "features"
    base = fdir / "old"
    base.mkdir(parents=True)
    (base / "config.md").write_text(
        "squad_name: GrowthProduct\nassignee_ios: acc-ios\n"
        "feature_name: Old\nspreadsheet_url: http://old\nsheet_name: OldSheet\n"
        "epic_ios: QA-1\nepic_web: QA-3\n"
    )
    slug, config_path = feature_setup.scaffold_feature(str(fdir), "TradFi Phase2")
    assert slug == "tradfi-phase2"
    cfg = config_loader.load_config(config_path)
    assert cfg["squad_name"] == "GrowthProduct"   # inherited
    assert cfg["assignee_ios"] == "acc-ios"       # inherited
    assert cfg["feature_name"] == "TradFi Phase2"  # set from arg
    assert cfg["spreadsheet_url"] == ""            # cleared
    assert cfg["sheet_name"] == ""                 # cleared
    assert cfg["epic_ios"] == ""                   # cleared
    assert cfg["epic_web"] == ""                   # cleared
    spec = open(config_loader.feature_spec_path(str(fdir), slug)).read()
    assert spec.startswith("# TradFi Phase2")
    for section in ["## Figma", "## ERD", "## Out of Scope", "## API",
                    "## Backend 작업 항목", "## App (QA 체크포인트)", "## Web (QA 체크포인트)"]:
        assert section in spec


def test_scaffold_refuses_existing_feature(tmp_path):
    fdir = tmp_path / "features"
    (fdir / "tradfi-phase2").mkdir(parents=True)
    import pytest
    with pytest.raises(FileExistsError):
        feature_setup.scaffold_feature(str(fdir), "TradFi Phase2")


def test_setup_epics_fills_empty_and_skips_filled(tmp_path):
    fdir = tmp_path / "features"
    feat = fdir / "tradfi-phase2"
    feat.mkdir(parents=True)
    (feat / "config.md").write_text(
        "squad_name: GP\nfeature_name: TradFi Phase2\n"
        "epic_ios:\nepic_aos:\nepic_web: QA-EXISTING\nepic_be:\n"
    )
    with patch.object(feature_setup.jira, "get_my_account_id", return_value="acc"), \
         patch.object(feature_setup.jira, "create_epic", side_effect=["QA-10", "QA-11", "QA-13"]):
        created = feature_setup.setup_epics(str(fdir), "tradfi-phase2")
    # Web skipped (already set); iOS/AOS/BE created
    assert created == {"iOS": "QA-10", "Android": "QA-11", "BE": "QA-13"}
    cfg = config_loader.load_config(str(feat / "config.md"))
    assert cfg["epic_ios"] == "QA-10"
    assert cfg["epic_web"] == "QA-EXISTING"  # untouched


class _FakeWS:
    def __init__(self, title, values, id=1):
        self.title = title
        self.id = id
        self._values = values
        self.appended = None

    def row_values(self, n):
        return self._values[n - 1] if n <= len(self._values) else []

    def append_row(self, values, value_input_option=None):
        self.appended = values


class _FakeSpreadsheet:
    def __init__(self, worksheets):
        self._ws = list(worksheets)
        self.added = None
        self.added_index = None
        self.batch = None
        self._next_id = 100

    def worksheets(self):
        return self._ws

    def add_worksheet(self, title, rows, cols, index=None):
        self._next_id += 1
        ws = _FakeWS(title, [], id=self._next_id)
        self._ws.insert(index if index is not None else len(self._ws), ws)
        self.added = ws
        self.added_index = index
        return ws

    def batch_update(self, body):
        self.batch = body


def test_create_feature_sheet_adds_front_tab_copies_style_and_wires_config(tmp_path, monkeypatch):
    fdir = tmp_path / "features"
    (fdir / "tradfi-phase2").mkdir(parents=True)
    (fdir / "tradfi-phase2" / "config.md").write_text("spreadsheet_url:\nsheet_name:\n")

    header = ["TC ID", "Title", "iOS", "Platform"]
    front = _FakeWS("TradFi Phase 1.5", [header, ["TC-001", "x", "", "App"]], id=7)
    sh = _FakeSpreadsheet([front])
    monkeypatch.setattr(feature_setup.sheets, "open_spreadsheet", lambda cfg: sh)
    monkeypatch.setenv("MASTER_SPREADSHEET_URL", "http://master")

    tab, err = feature_setup.create_feature_sheet(str(fdir), "tradfi-phase2", "TradFi Phase2")
    assert err is None and tab == "TradFi Phase2"
    assert sh.added.title == "TradFi Phase2"
    assert sh.added_index == 0                       # inserted at the front
    req = sh.batch["requests"][0]["copyPaste"]       # row 1 copied with formatting
    assert req["pasteType"] == "PASTE_NORMAL"
    assert req["source"]["sheetId"] == 7             # from the frontmost tab
    assert req["destination"]["sheetId"] == sh.added.id
    cfg = config_loader.load_config(str(fdir / "tradfi-phase2" / "config.md"))
    assert cfg["spreadsheet_url"] == "http://master"
    assert cfg["sheet_name"] == "TradFi Phase2"


def test_create_feature_sheet_noop_without_master(tmp_path, monkeypatch):
    monkeypatch.delenv("MASTER_SPREADSHEET_URL", raising=False)
    (tmp_path / "feat").mkdir()
    (tmp_path / "feat" / "config.md").write_text("spreadsheet_url:\n")
    tab, err = feature_setup.create_feature_sheet(str(tmp_path), "feat", "X")
    assert tab is None and "MASTER_SPREADSHEET_URL" in err


def test_build_epic_payload_summary_and_issuetype():
    import os as _os
    _os.environ["JIRA_URL"] = "https://jira.test"
    config = {"squad_name": "GP", "feature_name": "TradFi Phase2", "year": "2026"}
    with patch.object(feature_setup.jira, "get_current_sprint", return_value="w27"):
        p = feature_setup.jira.build_epic_payload(config, "Web", "acc")["fields"]
    assert p["issuetype"]["id"] == "10000"
    assert p["summary"] == "[W27][Web][GP] TradFi Phase2"
    assert p["customfield_10201"] == {"value": "Web"}
