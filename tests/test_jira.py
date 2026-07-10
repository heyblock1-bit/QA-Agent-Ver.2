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


def test_moweb_uses_mweb_platform_option_and_web_assignee():
    _set_env()
    p = jira.build_payload(CONFIG, TC, "moWeb", "home shown")["fields"]
    assert p["customfield_10201"] == {"value": "mWeb"}   # Jira option is "mWeb", not "moWeb"
    assert p["assignee"] == {"accountId": "acc-web"}      # shares the Web assignee
    assert p["customfield_10014"] == "QA-100"             # shares the Web epic
    assert p["summary"].startswith("[W")                 # title still reads [..][moWeb]..
    assert "[moWeb]" in p["summary"]


@responses.activate
def test_update_ticket_fields_pushes_only_changed_and_never_expected_actual():
    _set_env()
    import json
    responses.add(responses.GET, "https://jira.test/rest/api/2/issue/QA-1",
                  json={"fields": {"summary": "OLD SUMMARY", "customfield_10206": "old steps"}},
                  status=200)
    responses.add(responses.PUT, "https://jira.test/rest/api/2/issue/QA-1", status=204)
    tc = {"title": "[x] Fixed procedure", "precondition": "pc", "procedure": "1. new step"}
    changed = jira.update_ticket_fields(CONFIG, tc, "Web", "QA-1")
    assert changed is True
    put_call = [c for c in responses.calls if c.request.method == "PUT"][0]
    body = json.loads(put_call.request.body)["fields"]
    assert "summary" in body                     # title/summary changed
    assert "customfield_10206" in body           # Steps to Produce (procedure) changed
    assert "customfield_10207" not in body       # Actual Result never touched
    assert "customfield_10208" not in body       # Expected Result never touched


@responses.activate
def test_update_ticket_fields_no_put_when_unchanged():
    _set_env()
    summary, steps = jira._title_and_steps(CONFIG, {"title": "T", "precondition": "p", "procedure": "s"}, "Web")
    responses.add(responses.GET, "https://jira.test/rest/api/2/issue/QA-2",
                  json={"fields": {"summary": summary, "customfield_10206": steps}}, status=200)
    changed = jira.update_ticket_fields(CONFIG, {"title": "T", "precondition": "p", "procedure": "s"}, "Web", "QA-2")
    assert changed is False
    assert not [c for c in responses.calls if c.request.method == "PUT"]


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
