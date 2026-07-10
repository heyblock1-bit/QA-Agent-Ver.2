---
name: add-feature
description: Start a new QA feature — scaffold features/<slug>/ (config.md + spec.md) inheriting stable fields from the latest feature, and create its 4 Jira epics.
---

# Add feature

The argument is the feature's **display name** (used as `feature_name` and in epic titles). The
folder is a slugified version (e.g. "TradFi Phase2" → `features/tradfi-phase2/`).

## Do it (one command)
```
python -m app.feature_setup "<Feature Name>"
```
This:
1. Creates `features/<slug>/config.md` by **copying the most recent feature's config**, then
   clearing the per-feature fields (`spreadsheet_url`, `sheet_name`, `epic_ios/aos/web/be`) and
   setting `feature_name` to the given name. Everything else (server_env, squad, assignees, device
   info, test account…) is inherited. Falls back to a blank template if no feature exists yet.
2. Creates a `features/<slug>/spec.md` stub.
3. Adds a **new tab named `<Feature Name>`** to the master spreadsheet (`MASTER_SPREADSHEET_URL`),
   copying the header row from an existing tab, and writes `spreadsheet_url` + `sheet_name` into the
   config. Skipped (with a message) if `MASTER_SPREADSHEET_URL` is not set; existing tab is reused.
4. Creates **4 Jira epics** (iOS / Android / Web / BE) titled `[week][platform][squad] <name>` and
   writes the keys into `epic_*`. moWeb reuses the Web epic. Any epic already set is skipped.

⚠️ Steps 3–4 write to the real spreadsheet and Jira — run only when genuinely starting the feature.

## Retry epics only
If epic creation failed partway (folder already exists), re-run just the epic step:
```
python -m app.feature_setup --epics <slug>
```

## After scaffolding
With `MASTER_SPREADSHEET_URL` set, `spreadsheet_url` + `sheet_name` are filled automatically and the
new tab already has the header row — just add TCs to that tab. The app's feature dropdown picks the
feature up automatically. (If the master URL wasn't set, fill `spreadsheet_url` + `sheet_name` by hand.)
