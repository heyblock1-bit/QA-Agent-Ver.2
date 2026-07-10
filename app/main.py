import os
from dotenv import load_dotenv
from fastapi import FastAPI, Request, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import config_loader, sheets, jira, status
from app.store import Store

load_dotenv()

FEATURES_DIR = os.getenv("FEATURES_DIR", "features")
STORE = Store(os.getenv("DB_PATH", "data/qa.db"))
MODAL_RESULTS = {"Fail", "Block"}

app = FastAPI(title="QA Agent Ver.2")
templates = Jinja2Templates(directory="templates")
if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")


@app.middleware("http")
async def revalidate_static(request: Request, call_next):
    # Force browsers to revalidate static assets (cheap 304 via ETag) so CSS/JS edits show
    # up without a hard refresh.
    response = await call_next(request)
    if request.url.path.startswith("/static"):
        response.headers["Cache-Control"] = "no-cache"
    return response


def cell_key(tc_id, platform):
    return f"{tc_id}|{platform}"


def _feature_config(feature):
    return config_loader.load_feature_config(FEATURES_DIR, feature)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/features")
def api_features():
    return {"features": config_loader.list_features(FEATURES_DIR)}


@app.post("/api/ticket-preview")
async def api_ticket_preview(feature: str = Form(...), platform: str = Form("iOS"),
                             precondition: str = Form(""), procedure: str = Form("")):
    """모달 프리필용 — 전체 Steps(env·test account 포함) + 최종 summary prefix 반환.
    summary_prefix = [SPRINT][platform][squad][feature] (제목 앞에 붙는 룰)."""
    config = _feature_config(feature)
    sprint = jira.get_current_sprint()
    label = jira.PLATFORM_KEYS.get(platform, {}).get("label", platform)
    summary_prefix = (f"[{sprint.upper()}][{label}]"
                      f"[{config.get('squad_name','')}][{config.get('feature_name','')}] ")
    return {"steps": jira._steps_to_produce(config, precondition, procedure),
            "summary_prefix": summary_prefix}


@app.get("/api/tc")
def api_tc(feature: str):
    config = _feature_config(feature)
    try:
        data = sheets.read_tcs(config)
    except Exception as e:
        return {"error": f"Could not load sheet for '{feature}': {e}",
                "tc_columns": [], "rows": [], "platforms": sheets.PLATFORMS,
                "results": {}, "tickets": {}}
    # Explicit stored results win; then fill auto-N/A defaults from each TC's Platform scope.
    results = {cell_key(tc_id, p): v for (tc_id, p), v in STORE.get_results(feature).items()}
    for row in data["rows"]:
        for p in sheets.auto_na_platforms(row["scope"]):
            results.setdefault(cell_key(row["tc_id"], p), "N/A")
    tickets = {}
    for t in STORE.get_tickets(feature):
        tickets.setdefault(cell_key(t["tc_id"], t["platform"]), []).append(
            {"jira_key": t["jira_key"], "url": t["url"], "status": t["status"]}
        )
    return {"tc_columns": data["tc_columns"], "rows": data["rows"],
            "platforms": sheets.PLATFORMS, "results": results, "tickets": tickets}


@app.post("/api/result")
async def api_result(request: Request):
    body = await request.json()
    feature = body["feature"]
    tc_id = body["tc_id"]
    row = int(body["row"])          # current sheet row, used only for the best-effort mirror
    platform, result = body["platform"], body["result"]
    STORE.set_result(feature, tc_id, platform, result)
    try:
        sheets.mirror_result(_feature_config(feature), row, platform, result)
    except Exception:
        pass  # local store is authoritative; mirror is best-effort
    if result == "Pass":
        for t in STORE.get_tickets(feature):
            if t["tc_id"] == tc_id and t["platform"] == platform and t["status"] not in ("Closed", "Not Issue"):
                if jira.close_ticket(t["jira_key"]):
                    STORE.update_ticket_status(t["jira_key"], "Closed")
    return {"open_modal": result in MODAL_RESULTS}


@app.post("/api/ticket")
async def api_ticket(feature: str = Form(...), tc_id: str = Form(...), platform: str = Form(...),
                     expected: str = Form(...), actual: str = Form(""),
                     title: str = Form(""), precondition: str = Form(""),
                     procedure: str = Form(""), priority: str = Form("P3"),
                     steps: str = Form(""),
                     files: list[UploadFile] = File(default=[])):
    config = _feature_config(feature)
    tc = {"title": title, "precondition": precondition, "procedure": procedure,
          "expected": expected, "priority": priority}
    result = jira.create_ticket(config, tc, platform, expected, actual, steps or None)
    if not result:
        return JSONResponse({"error": "Jira ticket creation failed"}, status_code=502)
    for f in files:
        jira.attach_file(result["jira_key"], f.filename, f.file)
    STORE.add_ticket(feature, tc_id, platform, result["jira_key"], result["url"], result["status"])
    return result


@app.post("/api/poll")
def api_poll():
    updated = status.refresh_all(STORE)
    synced = status.sync_fields(STORE, FEATURES_DIR)
    return {"updated": updated, "synced": synced}
