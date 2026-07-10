import os
from app import jira, config_loader, sheets


def _cell(row, col_index, *names):
    for name in names:
        if name in col_index:
            return row["cells"][col_index[name]]
    return ""


def sync_fields(store, features_dir):
    """Push changed sheet-sourced fields (summary + Steps to Produce) to linked tickets.

    Reads each feature's sheet once, maps tc_id → current TC, and updates each ticket whose
    title/precondition/procedure changed. Expected/Actual (modal-entered) are never touched.
    Returns the number of tickets updated.
    """
    synced = 0
    by_feature = {}
    for t in store.all_tickets():
        by_feature.setdefault(t["feature"], []).append(t)

    for feature, ftickets in by_feature.items():
        config_path = config_loader.feature_config_path(features_dir, feature)
        if not os.path.isfile(config_path):
            continue
        config = config_loader.load_feature_config(features_dir, feature)
        try:
            data = sheets.read_tcs(config)
        except Exception:
            continue
        tc_by_id = {r["tc_id"]: r for r in data["rows"]}
        col_index = {name: i for i, name in enumerate(data["tc_columns"])}
        for t in ftickets:
            row = tc_by_id.get(t["tc_id"])
            if not row:
                continue
            tc = {
                "title": _cell(row, col_index, "Title"),
                "precondition": _cell(row, col_index, "Pre-condition", "Precondition"),
                "procedure": _cell(row, col_index, "Procedure"),
            }
            try:
                if jira.update_ticket_fields(config, tc, t["platform"], t["jira_key"]):
                    synced += 1
            except Exception:
                continue
    return synced


def refresh_all(store):
    """Re-fetch each tracked ticket's Jira status; update the store. Returns #changed.

    Called on demand — by the /api/poll endpoint, which the web page hits every 5 minutes
    while open (client-side polling) and when the user clicks "Refresh status".
    """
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
