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
        r = c.post("/api/result", json={"feature": "feat", "tc_id": "TC-001", "row": 1,
                                        "platform": "iOS", "result": "Pass"})
    assert r.json() == {"open_modal": False}


def test_post_result_fail_opens_modal(tmp_path):
    c = _client(tmp_path)
    with patch("app.main.sheets.mirror_result"):
        r = c.post("/api/result", json={"feature": "feat", "tc_id": "TC-001", "row": 1,
                                        "platform": "iOS", "result": "Fail"})
    assert r.json() == {"open_modal": True}
