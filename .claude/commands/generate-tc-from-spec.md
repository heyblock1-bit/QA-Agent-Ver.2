---
description: spec.md의 App/Web QA 체크포인트를 소스로 TC 생성 (PRD 대신) → Google Sheets 저장
---
<!-- 사용 예: /generate-tc-from-spec tradfi-phase2
     → features/tradfi-phase2/spec.md 의 App/Web (QA 체크포인트)를 TC 소스로 삼아
        유저 플로우 기준으로 유연하게(체크박스 합치기/쪼개기, 1:1 아님) TC 도출,
        tc-generator MCP(Domain 검증·CSV·시트 저장·마인드맵)로 생성.
        TBU/TBD 체크포인트는 스킵하고 말미에 '미생성' 목록으로 보고. -->
Use the generate-tc-from-spec skill for feature `$ARGUMENTS`: read only `features/$ARGUMENTS/spec.md`
(App/Web QA 체크포인트) as the TC source instead of a PRD, expand cross-references (공통 스와이프 원칙,
"→ … 참조", Scope §N) and user/view branches (로그인/로그아웃/VARA, Perpetual/Spot) into preconditions,
skip TBU/TBD items, then reuse the tc-generator MCP flow (get_context_tool for Domain/menu_tree/skillset +
its system_prompt CSV rules, save_tc_tool, mindmap). Read spec.md read-only. (인자 없으면 최근 수정된 feature.)
