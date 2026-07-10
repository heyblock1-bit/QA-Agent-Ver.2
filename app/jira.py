import os
import re
import base64
import requests
from datetime import datetime
from app.timeutils import KST
from app.translate import translate_to_english

requests.packages.urllib3.disable_warnings()

# Per-platform static fields sourced from config.md.
# `label`         → used in the ticket summary title prefix, e.g. [W27][moWeb]...
# `jira_platform` → value sent to the Jira Platform field (customfield_10201). It must match a
#                   registered option in that field. Note moWeb's option is "mWeb", not "moWeb".
PLATFORM_KEYS = {
    "iOS":     {"version": "ios_version", "device": "device_model_ios", "os": "os_version_ios",
                "assignee": "assignee_ios", "epic": "epic_ios", "label": "iOS", "jira_platform": "iOS"},
    "Android": {"version": "aos_version", "device": "device_model_aos", "os": "os_version_aos",
                "assignee": "assignee_aos", "epic": "epic_aos", "label": "Android", "jira_platform": "Android"},
    "Web":     {"version": None, "device": None, "os": None,
                "assignee": "assignee_web", "epic": "epic_web", "label": "Web", "jira_platform": "Web"},
    "moWeb":   {"version": None, "device": None, "os": None,
                "assignee": "assignee_web", "epic": "epic_web", "label": "moWeb", "jira_platform": "mWeb"},
    "BE":      {"version": None, "device": None, "os": None,
                "assignee": "assignee_be", "epic": "epic_be", "label": "BE", "jira_platform": "BE"},
}


def _base():
    return os.getenv("JIRA_URL")


def _headers():
    token = base64.b64encode(f"{os.getenv('JIRA_EMAIL')}:{os.getenv('JIRA_TOKEN')}".encode()).decode()
    return {"Authorization": f"Basic {token}", "Content-Type": "application/json"}


def get_current_sprint():
    return f"w{datetime.now(KST).isocalendar()[1]}"


def _strip_prefix(title):
    return re.sub(r"^(\[.*?\]\s*)+", "", title or "").strip()


def build_summary(config, platform, clean_title, sprint):
    label = PLATFORM_KEYS[platform]["label"]
    return f"[{sprint.upper()}][{label}][{config.get('squad_name','')}][{config.get('feature_name','')}] {clean_title}"


def _steps_to_produce(config, precondition, procedure):
    """Compose the full Steps to Produce: env + test account 헤더 + precondition + procedure.
    모달이 이 전체를 프리필해 편집할 수 있고, 편집값은 build_payload에서 그대로(steps override) 사용됨."""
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


def build_payload(config, tc, platform, expected, actual="", steps=None):
    keys = PLATFORM_KEYS[platform]
    sprint = get_current_sprint()
    title = tc.get("title", "")
    precondition = tc.get("precondition", "")
    procedure = tc.get("procedure", "")
    priority = tc.get("priority") or "P3"
    clean_title = _strip_prefix(title)
    steps_body = steps or None

    if platform == "iOS":
        precondition = translate_to_english(precondition)
        procedure = translate_to_english(procedure)
        expected = translate_to_english(expected)
        actual = translate_to_english(actual)
        clean_title = translate_to_english(clean_title)
        if steps_body:
            steps_body = translate_to_english(steps_body)

    fields = {
        "project": {"key": "QA"},
        "issuetype": {"id": "10143"},
        "summary": build_summary(config, platform, clean_title, sprint),
        "priority": {"name": priority},
        "customfield_10199": {"value": sprint},
        "customfield_10201": {"value": keys["jira_platform"]},
        "customfield_10200": {"value": "QA"},
        "customfield_10205": {"value": config.get("reproducibility", "Always")},
        # 모달에서 편집한 전체 Steps(steps_body)가 있으면 그대로, 없으면 자동 구성
        "customfield_10206": steps_body if steps_body else _steps_to_produce(config, precondition, procedure),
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


def get_my_account_id():
    r = requests.get(f"{_base()}/rest/api/2/myself", headers=_headers(), verify=False)
    if r.status_code == 200:
        return r.json()["accountId"]
    return None


def build_epic_payload(config, platform, account_id):
    sprint = get_current_sprint()
    summary = f"[{sprint.upper()}][{platform}][{config.get('squad_name','')}] {config.get('feature_name','')}"
    fields = {
        "project": {"key": "QA"},
        "issuetype": {"id": "10000"},                     # Epic
        "summary": summary,
        "customfield_10222": "-",                          # Custom Summary (required)
        "customfield_10199": {"value": sprint},            # Week
        "customfield_10201": {"value": platform},          # Platform
        "customfield_10237": {"value": config.get("year", "2026")},  # Year
        "customfield_10238": {"value": "Feature"},         # Release Type
        "customfield_10219": "TBU",                        # Release Version
    }
    if account_id:
        fields["assignee"] = {"accountId": account_id}
        fields["reporter"] = {"accountId": account_id}
    return {"fields": fields}


def create_epic(config, platform, account_id):
    """Create a QA Epic for a platform. Returns the epic key or None."""
    payload = build_epic_payload(config, platform, account_id)
    r = requests.post(f"{_base()}/rest/api/2/issue", headers=_headers(), json=payload, verify=False)
    if r.status_code == 201:
        return r.json()["key"]
    return None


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


def create_ticket(config, tc, platform, expected, actual="", steps=None):
    payload = build_payload(config, tc, platform, expected, actual, steps)
    r = requests.post(f"{_base()}/rest/api/2/issue", headers=_headers(), json=payload, verify=False)
    if r.status_code != 201:
        return None
    key = r.json()["key"]
    requests.post(f"{_base()}/rest/api/2/issue/{key}/comment",
                  headers=_headers(), json={"body": "/qa-auto-gen"}, verify=False)
    return {"jira_key": key, "url": f"{_base()}/browse/{key}", "status": get_status(key) or "Ready"}


def _norm(text):
    """Normalize for change-detection: trim trailing punctuation/space per line."""
    if not text:
        return ""
    lines = text.replace("\r\n", "\n").split("\n")
    return "\n".join(line.rstrip(" \t.,!?").strip() for line in lines).strip()


def _title_and_steps(config, tc, platform):
    """Compute the sheet-sourced (summary, Steps to Produce) for a TC — iOS is translated."""
    clean_title = _strip_prefix(tc.get("title", ""))
    precondition = tc.get("precondition", "")
    procedure = tc.get("procedure", "")
    if platform == "iOS":
        clean_title = translate_to_english(clean_title)
        precondition = translate_to_english(precondition)
        procedure = translate_to_english(procedure)
    summary = build_summary(config, platform, clean_title, get_current_sprint())
    steps = _steps_to_produce(config, precondition, procedure)
    return summary, steps


def get_ticket_fields(jira_key):
    r = requests.get(f"{_base()}/rest/api/2/issue/{jira_key}?fields=summary,customfield_10206",
                     headers=_headers(), verify=False)
    if r.status_code == 200:
        f = r.json()["fields"]
        return {"summary": f.get("summary", "") or "", "steps": f.get("customfield_10206", "") or ""}
    return None


def update_ticket_fields(config, tc, platform, jira_key):
    """Sync only the sheet-sourced fields (summary + Steps to Produce) to a ticket.

    Never touches Expected Result / Actual Result — those are entered per-ticket in the modal.
    Returns True if a change was pushed.
    """
    summary, steps = _title_and_steps(config, tc, platform)
    current = get_ticket_fields(jira_key)
    if current is None:
        return False
    updates = {}
    if current["summary"] != summary:
        updates["summary"] = summary
    if _norm(current["steps"]) != _norm(steps):
        updates["customfield_10206"] = steps
    if not updates:
        return False
    r = requests.put(f"{_base()}/rest/api/2/issue/{jira_key}?notifyUsers=false",
                     headers=_headers(), json={"fields": updates}, verify=False)
    return r.status_code == 204
