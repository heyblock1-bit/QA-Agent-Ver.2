---
name: check-spec-internal
description: Cross-check a single spec.md's Scope + Out of Scope (스펙 열거) against its App / Web QA 체크포인트 (TC 가이드라인) for internal conflicts — contradictions, coverage gaps, out-of-scope violations, terminology drift, and broken cross-references.
---

# Check spec internal conflicts

`spec.md` 안에서 **스펙을 열거하는 영역**과 **QA 체크포인트 영역**이 서로 어긋나는지 대조한다.
시트의 TC와는 무관하며(그건 `check-spec-conflicts`), **문서 한 개 내부의 정합성**만 본다.

## Inputs
- **feature**: 어느 `features/<name>/`. `features/<name>/spec.md` **한 파일만** 읽는다. (인자가 없으면 최근 수정된 feature 사용)

## 대상 4개 섹션
- 스펙 열거: `## Scope` (요약표 + `### N.` 상세), `## Out of Scope`
- QA 가이드라인: `## App (QA 체크포인트)`, `## Web (QA 체크포인트)`

## Procedure
1. `features/<name>/spec.md`를 읽고 위 4개 섹션의 헤더 위치(라인)를 찾아 각 블록 텍스트를 분리한다.
2. Scope 요약표의 각 행(`| N | 구분 | Feature | 요약 |`)과 상세 `### N.` 섹션을 매칭해 **스코프 항목 목록**을 만든다.
3. App/Web QA의 각 최상위 항목(예: `**1. Home 탭**`, `**2. Market Page**`, 이모지 컴포넌트)을 **체크포인트 목록**으로 만든다.
4. 아래 카테고리별로 대조하고, 각 발견에 **양쪽 인용 + 라인 번호 + 심각도(🔴/🟡)** 를 붙여 보고한다.

## Conflict 카테고리
1. **🔴 모순 (Contradiction)** — 같은 대상에 대해 Scope와 QA(또는 App vs Web)가 **다른 값/동작**을 명시.
   - 예: 제거 탭 개수(2 vs 3), 정렬 기준(marketCap vs 24h volume), 탭/카드 개수, 개수 상한(max N), 랜딩 경로.
2. **🔴 Out of Scope 위반** — `Out of Scope`에 "안 한다"고 적힌 항목을 Scope/QA가 **확인·구현하려** 함. (이번 프로젝트 Web Market 사례)
3. **🟡 커버리지 갭 (Scope → QA)** — Scope에 있는 스코프 항목인데 대응하는 App/Web QA 체크포인트가 **없음**. (단, "§1에 통합" 처럼 명시적으로 흡수된 건 제외)
4. **🟡 역커버리지 (QA → Scope)** — QA 체크포인트엔 있는데 Scope에 **근거 항목이 없음** (스코프 누락 의심).
5. **🟡 용어 불일치 (Terminology drift)** — 같은 개념을 **다른 이름**으로. 알려진 예: Trending↔Spotlight · Section↔탭 · subsections↔sub-filter · Inline banner↔Promotion banner. 새로 발견되는 동의어도 보고.
6. **🟡 크로스레퍼런스 / 넘버링** — `→ §N 참조` 또는 `#N 참조`가 **존재하지 않는 섹션**을 가리킴 · 요약표 번호 ↔ 상세 `### N.` 번호 불일치 · QA 섹션 번호 중복/누락.
7. **🟡 TBU 비대칭** — 한쪽(Scope 또는 QA)은 값이 확정인데 다른 쪽은 **TBU/TBD**로 남아 있어 동기화가 필요한 항목.

## Output 형식
- 카테고리별로 묶고, 🔴부터. 발견이 없으면 "✅ 충돌 없음"으로 그 카테고리 표기.
- 각 항목: `- [카테고리] 한 줄 요약 · Scope: "..." (Lxx) ↔ QA: "..." (Lyy) → 제안`

## Notes
- **Read-only**: 보고만 하고 `spec.md`를 **수정하지 않는다**. 수정은 사용자가 결정.
- App QA와 Scope는 번호 매핑이 1:1이 아닐 수 있음(App은 순차, Scope는 전체 항목). 번호가 아니라 **의미(feature/컴포넌트)** 로 매칭할 것.
- 큰 파일이면 4개 섹션 블록만 추출해 비교(전체 재요약 금지).
