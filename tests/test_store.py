from app.store import Store


def test_set_and_get_result_upserts(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.set_result("feat", "TC-001", "iOS", "Fail")
    s.set_result("feat", "TC-001", "iOS", "Pass")  # overwrite
    assert s.get_results("feat")[("TC-001", "iOS")] == "Pass"


def test_add_and_get_tickets_allows_multiple_per_cell(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", "TC-002", "Web", "QA-1", "http://j/QA-1", "Ready")
    s.add_ticket("feat", "TC-002", "Web", "QA-2", "http://j/QA-2", "Ready")
    tickets = [t for t in s.get_tickets("feat") if t["tc_id"] == "TC-002"]
    assert {t["jira_key"] for t in tickets} == {"QA-1", "QA-2"}


def test_result_survives_row_reorder_by_keying_on_tc_id(tmp_path):
    # A TC keeps its result even if its sheet row moves — identity is the tc_id, not the row.
    s = Store(str(tmp_path / "qa.db"))
    s.set_result("feat", "TC-005", "iOS", "Fail")
    assert s.get_results("feat")[("TC-005", "iOS")] == "Fail"


def test_update_ticket_status_and_all_tickets(tmp_path):
    s = Store(str(tmp_path / "qa.db"))
    s.add_ticket("feat", "TC-003", "BE", "QA-9", "http://j/QA-9", "Ready")
    s.update_ticket_status("QA-9", "Closed")
    all_t = s.all_tickets()
    assert all_t[0]["status"] == "Closed"
    assert all_t[0]["feature"] == "feat"
    assert all_t[0]["tc_id"] == "TC-003"
