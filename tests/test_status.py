from unittest.mock import patch
from app.store import Store
import app.status as status


def test_refresh_all_updates_changed_status(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", "TC-001", "iOS", "QA-1", "http://j/QA-1", "Ready")
    with patch.object(status.jira, "get_status", return_value="In Progress"):
        changed = status.refresh_all(s)
    assert changed == 1
    assert s.all_tickets()[0]["status"] == "In Progress"


def test_refresh_all_skips_unchanged(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", "TC-001", "iOS", "QA-1", "http://j/QA-1", "Ready")
    with patch.object(status.jira, "get_status", return_value="Ready"):
        assert status.refresh_all(s) == 0


def test_sync_fields_maps_tc_id_to_current_tc(tmp_path, monkeypatch):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", "TC-001", "Web", "QA-1", "url", "Ready")
    fdir = tmp_path / "features"
    (fdir / "feat").mkdir(parents=True)
    (fdir / "feat" / "config.md").write_text("squad_name: GP\nfeature_name: F\n")

    fake = {"tc_columns": ["Title", "Pre-condition", "Procedure"],
            "rows": [{"tc_id": "TC-001", "row": 1, "cells": ["T", "pc", "new proc"], "scope": ""}]}
    monkeypatch.setattr(status.sheets, "read_tcs", lambda cfg: fake)

    seen = []
    monkeypatch.setattr(status.jira, "update_ticket_fields",
                        lambda config, tc, platform, key: seen.append((tc, platform, key)) or True)

    n = status.sync_fields(s, str(fdir))
    assert n == 1
    assert seen[0][0] == {"title": "T", "precondition": "pc", "procedure": "new proc"}
    assert seen[0][1] == "Web"
    assert seen[0][2] == "QA-1"
