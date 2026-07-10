---
description: spec.md 내부 정합성 검사 — Scope/Out of Scope ↔ App/Web QA 체크포인트 충돌 확인
---
<!-- 사용 예: /check-spec-internal tradfi-phase2
     → 해당 피쳐 spec.md 한 파일 안에서 스펙 열거(Scope·Out of Scope) vs
        QA 체크포인트(App·Web) 간 모순·커버리지 갭·범위 위반·용어 불일치·크로스레퍼런스 오류 보고 (read-only) -->
Use the check-spec-internal skill on feature `$ARGUMENTS`: read only `features/$ARGUMENTS/spec.md`
and cross-check its `## Scope` + `## Out of Scope` against `## App (QA 체크포인트)` +
`## Web (QA 체크포인트)`. Report conflicts by category (contradictions, out-of-scope violations,
coverage gaps, terminology drift, broken cross-references/numbering, TBU asymmetry) with quotes +
line numbers. Read-only — propose fixes, do not edit. (인자 없으면 최근 수정된 feature 사용.)
