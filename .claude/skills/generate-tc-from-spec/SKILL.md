---
name: generate-tc-from-spec
description: Generate TCs from a feature's spec.md App/Web QA 체크포인트 (instead of a PRD) — each checkbox becomes a TC candidate, then reuse the tc-generator MCP flow (Domain 검증 · CSV 포맷 · 시트 저장 · 마인드맵) to write them to Google Sheets.
---

# spec.md 기반 TC 생성

전역 `generate-tc`는 PRD/Figma/ERD를 소스로 쓰지만, 이 스킬은 **우리가 직접 작성한
`features/<slug>/spec.md`의 App/Web QA 체크포인트를 TC 소스**로 쓴다. 체크포인트는 이미
"TC 작성용 가이드라인"으로 다듬어져 있다. 단, **체크박스 : TC 는 1:1이 아니다** — 유저 플로우
기준으로 유연하게 묶고/나눈다(아래 2단계 참조).

> ⚙️ tc-generator MCP의 절차·규칙(Domain/menu_tree, `system_prompt`의 CSV 포맷, `save_tc_tool`,
> 마인드맵)은 전역 `generate-tc` 스킬과 **동일**하게 따른다. 이 스킬은 **TC 항목의 출처만**
> PRD → spec.md 체크포인트로 바꾼다.

## Inputs
- **feature** (arg): `features/<slug>/`. 인자 없으면 최근 수정된 feature 사용.
- 선택: 사용자가 Figma/ERD/PR 링크를 추가로 주면 보조 컨텍스트로 함께 사용(없으면 spec.md만).

## Procedure

1. **소스 로드**
   - `features/<slug>/spec.md` 를 읽는다.
   - `features/<slug>/config.md` 에서 `feature_name` · 대상 플랫폼 단서를 읽는다.
   - `## App (QA 체크포인트)` · `## Web (QA 체크포인트)` 두 섹션만 추출한다.
     (`## Scope`/`## Out of Scope`는 근거 참고용으로만 읽고, TC 항목의 1차 소스는 QA 체크포인트)

2. **체크포인트 → TC 후보 도출 (유연 매핑 · 1:1 아님)**
   - 각 최상위 컴포넌트(예: `🧭 Bottom nav`, `📈 Trending`, Web `Market Page` 등)를 그룹으로 본다.
   - 체크박스는 **TC의 재료**일 뿐, 개수를 맞추지 않는다. **유저 플로우 기준**으로 판단:
     - **합치기** — 한 흐름에서 자연히 이어지는 여러 체크박스는 **하나의 TC**로 (별개 TC로 쪼개면 플로우가 어색할 때). 예: "탭 진입 → 리스트 노출 → 정렬 확인"을 한 TC로.
     - **쪼개기** — 한 체크박스라도 검증 스텝이 너무 길거나 분기(케이스)가 많으면 **2개 이상의 TC**로. 예: Trending 개수 케이스(1~5개·0개)를 별개 TC로.
     - **그대로** — 독립적으로 검증 가능한 단위면 1:1로.
   - 판단 기준: "한 명의 테스터가 한 번의 자연스러운 플로우로 확인 가능한가". 억지로 나누지도, 무리하게 뭉치지도 않는다.
   - **교차참조 펼치기**: `→ 공통 스와이프 원칙`, `→ 1. Home > 🖼️ Inline banner 참조`, `(구성 → Scope §2)`
     같은 참조는 해당 위치를 따라가 실제 동작을 TC 본문에 반영한다.
   - **유저 타입**: App §1 Home의 `👤 로그인 기준 / 🚪 로그아웃(차이점) / 🇦🇪 VARA`,
     Web의 Segmented control(Perpetual/Spot)·VARA 등 뷰 분기를 **precondition**으로 반영.
   - **플랫폼 매핑**: `## App` 체크포인트 → iOS/Android, `## Web` 체크포인트 → Web/moWeb.
     (moWeb는 "Web과 동일 적용" 원칙 — 차이가 명시된 곳만 별도 TC)
   - **App 전용/Web 전용 표시 존중**: 예) "Why it moves … App 전용" → Web TC 만들지 않음.

3. **TBU/TBD 스킵**
   - 값이 `TBU`/`TBD`인 체크포인트(VARA 상세, Trending 0개, Search Placeholder API,
     BO Search placeholder/Earnings, Home 영상 등)는 **TC를 만들지 않는다**.
   - 대신 결과 말미에 **"⏳ 미생성 (스펙 미확정)"** 목록으로 모아 사용자에게 보고.

4. **tc-generator 컨텍스트 결합** — 전역 `generate-tc`와 동일하게:
   - `get_context_tool` 호출 (기능명·플랫폼 전달 / PRD 칸엔 `spec.md 기반`이라 명시, 메모에 slug 기입).
   - 반환된 `system_prompt`를 **TC 작성 규칙의 유일한 권위**로 사용(CSV 포맷·필드 규칙 포함).
   - `menu_tree`에서 **유효 Domain 목록**만 사용(임의 생성 금지). 매핑 안 되는 신규 기능은 사용자 확인.
   - `skillset`(도메인 규칙·toast·edge case)을 TC 보강에 활용.
   - Figma 링크가 있으면 `generate-tc`의 Figma 캡처 절차 그대로 수행(선택).

5. **CSV 생성 → 저장 → 요약 → 마인드맵**
   - 체크포인트 근거로 각 TC의 Title/Pre-condition/Procedure/Expected result를 작성
     (`system_prompt`의 CSV 포맷·`\n` 리터럴 규칙 준수).
   - `save_tc_tool` 호출로 시트에 저장.
   - 결과 요약(총 개수·우선순위 분포·`sheet_url`) 출력 + `open <sheet_url>`.
   - 이어서 `generate-tc`의 **마인드맵 생성 절차**를 동일하게 수행.
   - 요약 끝에 3단계에서 모은 **⏳ 미생성(스펙 미확정)** 목록을 붙인다.

## 수정 요청
- 전역 `generate-tc`와 동일: `read_tc_tool` → diff CSV → `save_tc_tool`. 세션 동안 `sheet_url` 유지.

## Notes
- spec.md는 **읽기 전용**으로만 참조한다(이 스킬은 spec.md를 수정하지 않음).
- 어떤 체크포인트에서 어떤 TC가 나왔는지 추적 가능하도록, 필요 시 Procedure/메모에 근거 컴포넌트명을 남긴다.
- spec.md와 시트 TC가 어긋나는지 점검하려면 별도로 `/check-spec-conflicts`(TC↔spec) ·
  `/check-spec-internal`(spec 내부) 사용.
