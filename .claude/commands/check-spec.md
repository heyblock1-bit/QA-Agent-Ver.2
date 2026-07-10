---
description: Compare a feature's TCs against its spec.md and report conflicts / gaps
---
<!-- 사용 예: /check-spec tradfi-phase1.5
     → 해당 피쳐의 TC를 spec.md와 대조해 컨플릭·커버리지 갭·오래된 TC 보고 -->
Use the check-spec-conflicts skill to compare feature `$ARGUMENTS`'s TCs against its
`features/$ARGUMENTS/spec.md`, and report contradictions, coverage gaps, and stale TCs. Read-only.
