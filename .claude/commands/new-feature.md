---
description: Start a new feature — scaffold config.md + spec.md and create its Jira epics
---
<!-- 사용 예: /new-feature TradFi Phase2
     → features/tradfi-phase2/ 생성(이전 config 상속, 피쳐별 필드는 비움)
        + feature_name="TradFi Phase2"로 iOS/AOS/Web/BE Epic 4개 생성 -->
Use the add-feature skill to start feature `$ARGUMENTS`: run `python -m app.feature_setup "$ARGUMENTS"`.
It scaffolds `features/<slug>/` (inheriting stable config fields), adds a new tab named `$ARGUMENTS`
to the master spreadsheet (`MASTER_SPREADSHEET_URL`, header row copied) and wires spreadsheet_url +
sheet_name, then creates the 4 Jira epics and writes the keys into config. (Writes to the real
spreadsheet + Jira — only run when genuinely starting the feature. Needs MASTER_SPREADSHEET_URL set;
otherwise the sheet step is skipped and you fill spreadsheet_url/sheet_name manually.)
