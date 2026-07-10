---
description: Force an immediate status refresh + push sheet edits to linked tickets
---
<!-- 사용 예: /poll-status   (인자 없음)
     → 추적 중인 모든 티켓의 Jira 상태를 즉시 갱신하고,
        시트에서 바뀐 제목/Pre-condition/Procedure를 티켓에 반영 (5분 대기 없이) -->
POST to `/api/poll` to (1) refresh every tracked ticket's Jira status and (2) sync sheet-sourced
fields (summary + Steps to Produce) to linked tickets whose title/precondition/procedure changed.
Expected/Actual (modal-entered) are never overwritten. Runs automatically every 5 min while the
web page is open.
