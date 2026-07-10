import pytest
from app import translate_sheet, config_loader


class FakeWS:
    def __init__(self, title, values):
        self.title = title
        self.id = abs(hash(title)) % 1000
        self._values = values
        self.updated = None

    def get_all_values(self):
        return [list(r) for r in self._values]

    def update_cells(self, cells):
        self.updated = cells


class FakeSpreadsheet:
    def __init__(self, source):
        self._source = source
        self._ws = [source]

    def worksheets(self):
        return self._ws

    def worksheet(self, name):
        return next(w for w in self._ws if w.title == name)

    def duplicate_sheet(self, source_sheet_id, new_sheet_name):
        new = FakeWS(new_sheet_name, self._source.get_all_values())
        self._ws.append(new)
        return new


def _feature(tmp_path):
    fdir = tmp_path / "features"
    (fdir / "feat").mkdir(parents=True)
    (fdir / "feat" / "config.md").write_text("spreadsheet_url: http://s\nsheet_name: Sheet1\n")
    return str(fdir)


HEADERS = ["TC ID", "Title", "Pre-condition", "Procedure", "Expected result", "iOS"]
ROW = ["TC-001", "한글제목", "사전조건", "절차", "기대결과", "Pass"]


def test_make_english_sheet_translates_only_free_text(tmp_path, monkeypatch):
    fdir = _feature(tmp_path)
    src = FakeWS("Sheet1", [HEADERS, ROW])
    sh = FakeSpreadsheet(src)
    monkeypatch.setattr(translate_sheet.sheets, "open_spreadsheet", lambda config: sh)
    monkeypatch.setattr(translate_sheet, "translate_to_english", lambda t: "EN:" + t)

    eng_name, n = translate_sheet.make_english_sheet(fdir, "feat")
    assert eng_name == "Sheet1 (ENG)"
    assert n == 4  # Title, Pre-condition, Procedure, Expected result

    eng_ws = sh.worksheet("Sheet1 (ENG)")
    updated = {(c.row, c.col): c.value for c in eng_ws.updated}
    # data row is sheet row 2; columns are 1-based
    assert updated[(2, 2)] == "EN:한글제목"     # Title (col index 1 → col 2)
    assert updated[(2, 5)] == "EN:기대결과"     # Expected result (col index 4 → col 5)
    assert (2, 1) not in updated                # TC ID not translated
    assert (2, 6) not in updated                # iOS result not translated


def test_make_english_sheet_stops_if_eng_exists(tmp_path, monkeypatch):
    fdir = _feature(tmp_path)
    src = FakeWS("Sheet1", [HEADERS, ROW])
    sh = FakeSpreadsheet(src)
    sh._ws.append(FakeWS("Sheet1 (ENG)", [HEADERS]))  # already exists
    monkeypatch.setattr(translate_sheet.sheets, "open_spreadsheet", lambda config: sh)

    with pytest.raises(FileExistsError):
        translate_sheet.make_english_sheet(fdir, "feat")
