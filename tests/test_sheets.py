import pytest
from app.sheets import (
    parse_tcs, first_platform_col, platform_result_col, auto_na_platforms,
    tc_id_col, fill_ids,
)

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


def test_aos_header_maps_to_android():
    headers = ["Domain", "Title", "iOS", "AOS", "Web", "BE Actual Result"]
    assert platform_result_col(headers, "Android") == 3
    assert first_platform_col(headers) == 2
    # A platform present only as an "Actual Result" column is not a result column
    assert platform_result_col(headers, "BE") is None


def test_parse_tcs_splits_tc_columns_from_platforms():
    parsed = parse_tcs(VALUES)
    assert parsed["tc_columns"] == ["Domain", "Title", "Expected"]
    assert parsed["rows"][0]["row"] == 1
    assert parsed["rows"][0]["cells"] == ["Trade", "Login", "home"]
    assert len(parsed["rows"]) == 2


def test_parse_tcs_extracts_platform_scope():
    headers = ["Title", "iOS", "AOS", "Web", "moWeb", "BE", "Platform"]
    values = [
        headers,
        ["T1", "", "", "", "", "", "App"],
        ["T2", "", "", "", "", "", "Web"],
        ["T3", "", "", "", "", "", "App+Web"],
    ]
    parsed = parse_tcs(values)
    assert [r["scope"] for r in parsed["rows"]] == ["App", "Web", "App+Web"]


def test_parse_tcs_scope_blank_when_no_platform_column():
    parsed = parse_tcs(VALUES)  # HEADERS has no trailing "Platform" column
    assert parsed["rows"][0]["scope"] == ""


def test_tc_id_col_detection():
    assert tc_id_col(["Domain", "Priority", "TC ID", "iOS"]) == 2
    assert tc_id_col(["Domain", "Priority", "iOS"]) is None


def test_fill_ids_assigns_sequential_to_blanks_only():
    existing = ["TC-001", "", "TC-002", ""]
    filled, changed = fill_ids(existing)
    assert filled == ["TC-001", "TC-003", "TC-002", "TC-004"]  # continues past max existing
    assert changed == [1, 3]


def test_fill_ids_starts_at_001_when_all_blank():
    filled, changed = fill_ids(["", ""])
    assert filled == ["TC-001", "TC-002"]
    assert changed == [0, 1]


def test_parse_tcs_attaches_tc_id():
    headers = ["Title", "TC ID", "iOS", "Web"]
    values = [headers, ["Login", "TC-007", "", ""]]
    parsed = parse_tcs(values)
    assert parsed["rows"][0]["tc_id"] == "TC-007"
    assert parsed["rows"][0]["row"] == 1  # row still tracked for the sheet mirror


def test_auto_na_platforms_mapping():
    assert auto_na_platforms("App") == ["Web", "moWeb"]
    assert auto_na_platforms("Web") == ["iOS", "Android"]
    assert auto_na_platforms("App+Web") == []
    assert auto_na_platforms("") == []
    assert auto_na_platforms("  App  ") == ["Web", "moWeb"]  # tolerant of whitespace
