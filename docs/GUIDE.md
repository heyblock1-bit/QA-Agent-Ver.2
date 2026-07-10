# QA Agent Ver.2 — 사용 가이드

QA 테스트 실행을 위한 로컬 웹 앱입니다. Google Sheets의 TC(Test Case)를 불러와 플랫폼별 결과(Pass/Fail 등)를 기록하고, 실패 시 **Jira 티켓을 모달로 생성·추적**합니다. Ver.1(헤드리스 폴링 에이전트)을 인터랙티브 웹 앱으로 재작성한 버전입니다.

> 이 문서는 크게 두 부분입니다. **(A) 웹 앱** — 매일 QA를 수행하는 화면. **(B) Claude Code 도구** — TC 준비·유지보수를 돕는 커맨드/스킬/훅. 둘은 별개 표면입니다.

---

## 1. 한눈에 보는 구조

```
QA Agent Ver.2/
├── app/                  # FastAPI 백엔드
│   ├── main.py           # 라우트 + 웹 UI 서빙
│   ├── sheets.py         # 시트 읽기 + 결과 미러링 + TC ID 자동부여
│   ├── jira.py           # 티켓 생성/상태/종료/첨부/필드동기화/Epic
│   ├── store.py          # SQLite (결과·티켓 저장, tc_id 기준)
│   ├── status.py         # 티켓 상태 갱신 + 시트→티켓 필드 동기화
│   ├── translate.py      # iOS 영문 번역 (DeepL→Google)
│   ├── translate_sheet.py# 영문 TC 시트 생성
│   ├── feature_setup.py  # 새 피쳐 스캐폴딩 + Epic 생성
│   └── config_loader.py  # config.md 파싱 (+ .env 시크릿 오버레이)
├── features/<이름>/       # 피쳐 1개 = config.md + spec.md
├── templates/, static/   # 웹 UI (HTML/CSS/JS)
├── data/                 # SQLite DB + 임시 업로드 (git 제외)
└── .claude/              # Claude Code 도구 (커맨드/스킬/훅/룰/에이전트)
```

---

## 2. 설치 & 실행

```bash
cd "QA Agent Ver.2"
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # Jira/Google 자격증명 채우기
# google-credentials.json (서비스 계정) 파일을 프로젝트 루트에 배치
.venv/bin/uvicorn app.main:app --reload
```

브라우저에서 **http://127.0.0.1:8000** 접속.

**`.env` 필수 항목**

| 키 | 설명 |
|---|---|
| `JIRA_URL` / `JIRA_EMAIL` / `JIRA_TOKEN` | Jira REST 인증 |
| `CREDENTIALS_FILE` | Google 서비스계정 JSON 경로 (기본 `google-credentials.json`) |
| `DEEPL_API_KEY` | iOS 티켓 영문 번역용 |
| `TEST_ACCOUNT_PWD` | QA 테스트 계정 비밀번호 (config.md 대신 여기서 관리) |
| `FEATURES_DIR` / `DB_PATH` | 기본값 `features` / `data/qa.db` |

> `.env`, `google-credentials.json` 은 **절대 커밋 금지** (`.gitignore` + block-secrets 훅으로 이중 보호).

---

## 3. 핵심 개념

- **피쳐(feature)**: `features/<이름>/` 폴더 하나. 그 안에 `config.md`(Jira 자동입력 값 + 시트 URL/탭)와 `spec.md`(스펙)가 들어감. 웹 앱 상단 드롭다운에서 선택.
- **TC ID**: 각 TC의 **고유 식별자**(`TC-001`…). 시트 첫 컬럼에 앱이 자동 부여. 결과·티켓은 이 ID로 연결되므로 **행 추가/삭제/재정렬/내용수정을 해도 안 깨짐**.
- **플랫폼(5종)**: iOS, Android, Web, moWeb, BE
- **결과(5종)**: Pass, Fail, Pending, N/A, Block
- **소스 오브 트루스**: 결과·티켓은 로컬 SQLite에 저장하고, 결과는 시트에도 미러링(사람이 읽기 좋게).

---

## 4. 사용 흐름 (웹 앱)

1. **피쳐 선택** — 상단 `Feature` 드롭다운에서 작업할 피쳐 선택. 해당 시트의 TC가 표로 로드됨. (마지막 선택은 자동 기억)
2. **TC 확인** — 왼쪽에 TC 텍스트 컬럼(Title/Pre-condition/Procedure/Expected result/Priority), 오른쪽에 플랫폼별 결과 컬럼.
3. **결과 입력** — 각 플랫폼 셀의 드롭다운에서 결과 선택. 색 알약(pill)으로 표시됨:
   - 🟢 Pass · 🔴 Fail · 🟠 Block · ⚪ Pending · ⚪ N/A
   - 결과는 즉시 저장되고 시트에도 반영됨.
4. **Fail / Block → Jira 티켓 모달** — 결과를 **Fail 또는 Block**으로 선택하면 티켓 생성 모달이 뜸. (`+ ticket` 버튼으로 수동으로 열 수도 있음)
5. **모달 작성** — 대부분 필드는 `config.md`에서 **자동 입력**됨. 직접 입력하는 건 **Expected Result**(+선택적으로 Actual Result), 그리고 **첨부 파일**(이미지/동영상).
6. **티켓 생성** — `티켓 생성` 클릭 → Jira에 실제 티켓 생성 + 파일 첨부 → 해당 셀에 **티켓 칩**(`QA-xxxxx · 상태`, 클릭 시 Jira로 이동)이 붙음. **한 셀에 여러 티켓** 가능.
7. **상태 자동 추적** — 열려 있는 동안 **5분마다** 각 티켓의 Jira 상태를 갱신. `Ready to Test` / `Ready to QA` 상태면 칩이 **노란색으로 하이라이트**됨. 즉시 갱신하려면 상단 `↻ Refresh`.

---

## 5. 웹 UI 기능 상세

| 기능 | 설명 |
|---|---|
| **Feature 드롭다운** | 작업 피쳐 전환 (localStorage 기억) |
| **Group by 드롭다운** | 선택 컬럼(Domain/Section/Component/Feature/Priority) 기준으로 행 정렬 + 그룹별 파스텔 색칠 |
| **상세 컬럼 토글** | TC ID/Domain/Section/Component/Feature 표시 on/off (기본 숨김) |
| **moWeb 토글 / BE 토글** | 자주 안 쓰는 두 플랫폼 컬럼 표시 on/off (기본 숨김 → 텍스트 컬럼 넓게) |
| **↻ Refresh** | 티켓 상태 즉시 갱신 + 시트 변경분을 티켓에 반영 |
| **결과 pill** | 상태별 색상으로 가독성 ↑ |
| **티켓 칩** | 셀당 여러 개, Jira 링크 + 상태 배지, Ready 상태 하이라이트 |

> 모든 토글·선택 상태는 브라우저에 저장되어 새로고침해도 유지됩니다. 정적 파일은 `no-cache`라 코드 변경 시 하드 리프레시 없이 반영됩니다.

---

## 6. 자동으로 일어나는 일들

- **TC ID 자동 부여**: 시트에 `TC ID` 컬럼이 없으면 맨 앞에 자동 생성하고, 새 행에는 `TC-NNN`을 순차 부여(로드 시).
- **Platform 스코프 → 자동 N/A**: 시트의 `Platform` 컬럼 값에 따라 해당 없는 플랫폼을 N/A로 자동 표시 (사용자가 바꿀 수 있는 기본값).
  - `App` → Web·moWeb = N/A
  - `Web` → iOS·Android = N/A
  - `App+Web` → 자동 N/A 없음
- **결과 → 시트 미러링**: 입력한 결과를 시트의 해당 플랫폼 컬럼에도 기록.
- **iOS 티켓 영문화**: iOS 티켓 생성 시 제목/사전조건/절차/기대결과/실제결과를 영어로 번역(DeepL→Google).
- **Pass 시 자동 종료**: 결과를 Pass로 바꾸면 그 셀의 열린 티켓을 Jira에서 Closed로 전환.
- **시트→티켓 필드 동기화**: 상태 갱신(5분/Refresh) 때 시트의 제목·Pre-condition·Procedure가 바뀌었으면 티켓의 Summary·Steps to Produce도 갱신. **Expected/Actual(모달 입력)은 절대 안 건드림.**
- **AOS 별칭**: 시트 헤더가 `AOS`면 Android로 인식.

---

## 7. Claude Code 커맨드 (`/명령어`)

프로젝트 폴더에서 `claude` 실행 후 사용하는 단축 명령입니다.

| 커맨드 | 하는 일 |
|---|---|
| `/new-feature <이름>` | 새 피쳐 스캐폴딩(config.md+spec.md, 이전 config 상속·피쳐별 필드 비움) + **Jira Epic 4개(iOS/AOS/Web/BE) 자동 생성** |
| `/translate-sheet <피쳐>` | 한국어 TC 시트를 복제해 `<이름> (ENG)` 탭 생성 + 자유텍스트 컬럼 영문 번역 |
| `/group-tcs [기준컬럼]` | TC를 기준 컬럼으로 그룹핑·정렬 후 그룹별 연한 색 칠 (시트/웹앱) |
| `/check-spec <피쳐>` | TC를 `spec.md`와 대조해 모순·커버리지 갭·오래된 TC 리포트 |
| `/dedup-tcs <피쳐>` | 중복·병합 후보 TC 탐지 후 keep/merge 제안 |
| `/sync-sheet <피쳐>` | 시트에서 최신 TC 다시 불러오기 |
| `/poll-status` | 티켓 상태 즉시 갱신 + 시트 변경분 티켓 반영 |

**예시**
```
/new-feature TradFi Phase2        → features/tradfi-phase2/ + Epic 4개
/translate-sheet tradfi-phase1.5  → "…(ENG)" 탭 생성 + 번역
/group-tcs Component              → Component별 그룹 색칠
```

---

## 8. Claude Code 스킬 (skills)

커맨드가 호출하는 "방법론" 문서입니다. 각 커맨드의 실제 절차를 담고 있어, 커맨드 없이도 Claude가 상황에 맞게 사용합니다.

| 스킬 | 역할 |
|---|---|
| `add-feature` | 새 피쳐 폴더 스캐폴딩 + Epic 생성 절차 (`/new-feature`가 사용) |
| `translate-sheet` | 영문 TC 시트 생성 절차 (`/translate-sheet`) |
| `group-tcs` | 그룹핑·정렬·색칠 절차 + 파스텔 팔레트 (`/group-tcs`) |
| `check-spec-conflicts` | TC↔spec 대조 판단 기준 (`/check-spec`) |
| `find-duplicate-tcs` | 중복 TC 판단 기준 (`/dedup-tcs`) |

---

## 9. 훅 (hooks)

특정 순간에 자동 실행되는 스크립트입니다.

| 훅 | 시점 | 역할 |
|---|---|---|
| `block-secrets.sh` | Bash 실행 전(PreToolUse) | `.env` / `google-credentials.json` / `settings.local.json` 스테이징을 **차단** (시크릿 커밋 방지) |
| `format-on-save.sh` | 파일 저장 시 | `black`이 있으면 Python 파일 자동 포맷 (없으면 무시) |

---

## 10. 그 외 `.claude/` 구성

- **rules/** — Claude가 특정 파일을 다룰 때만 켜지는 규칙.
  - `jira-api.md`: Jira 커스텀 필드 ID·페이로드 규칙 (jira.py 작업 시)
  - `sheets.md`: 정규 시트 헤더 스키마·컬럼 감지 규칙 (sheets.py 작업 시)
- **agents/** — `tc-reviewer`: spec.md 대비 누락·약한 TC를 검토하는 전용 에이전트.
- **workflows/** — `feature-kickoff.js`: spec.md에서 config 초안 + TC 체크리스트를 뽑는 오케스트레이션.
- **settings.json** — 권한(deny: .env/creds 읽기) + block-secrets 훅 연결.
- **agent-memory/** — 에이전트가 학습한 내용을 스스로 저장하는 공간.

---

## 11. 시트(TC) 정규 스키마

헤더는 아래 순서로 고정입니다 (이름 기반 감지라 위치가 조금 달라도 동작).

| # | 헤더 | 역할 |
|---|---|---|
| 0 | TC ID | **식별자** — `TC-NNN`, 앱이 자동 부여 |
| 1–4 | Domain / Section / Component / Feature | TC 분류 텍스트 |
| 5–8 | Title / Pre-condition / Procedure / Expected result | TC 본문 (모달 자동입력에 사용) |
| 9 | Priority | 우선순위 (P1~P4) |
| 10–19 | iOS / AOS / Web / moWeb / BE + 각 Ticket | 플랫폼 결과 컬럼 (Ticket 컬럼은 앱이 안 씀) |
| 20 | Severity | (앱 미사용) |
| 21 | Platform | App / Web / App+Web → 자동 N/A 규칙에 사용 |

---

## 12. 새 피쳐 시작하기 (권장 흐름)

1. `claude` 실행 후 `/new-feature TradFi Phase2`
   → `features/tradfi-phase2/` 생성 + Jira Epic 4개 생성 + `epic_*` 자동 기록
2. 생성된 `config.md`에 **`spreadsheet_url`, `sheet_name`** 채우기
3. (선택) `/generate-tc` 등으로 TC 작성 → 시트에 반영
4. 웹 앱 새로고침 → 드롭다운에 새 피쳐 등장 → QA 시작
5. (선택) TC 정리 후 `/translate-sheet tradfi-phase2`로 영문 TC 시트 생성

---

## 13. 보안 & 주의사항

- **시크릿은 `.env`에만**: Jira 토큰, Google 자격증명, `TEST_ACCOUNT_PWD`. 커밋 금지(훅이 차단).
- **`config.md`의 비밀번호**: 실제 값 대신 placeholder를 두고, 실제 값은 `.env`의 `TEST_ACCOUNT_PWD`에서 읽음.
- **git 저장소**: `github.prex.sh/jiseon/QA-Agent-Ver.2` (SSH). 커밋 후 `git push`로 반영.
- **`verify=False`**: Jira 요청은 내부망 대상이라 TLS 검증을 끈 상태(Ver.1에서 이어받음). 필요 시 옵션화 가능.

---

## 14. 자주 겪는 문제

| 증상 | 원인/해결 |
|---|---|
| TC가 안 보임 | 드롭다운이 잘못된/빈 피쳐를 가리킴 → 올바른 피쳐 선택. 시트 URL/탭 확인 |
| 특정 플랫폼 결과가 시트에 안 써짐 | 시트에 그 플랫폼 결과 컬럼이 없음 (로컬엔 저장됨) |
| 새 행 TC ID가 안 붙음 | 페이지 새로고침/Refresh 시 부여됨 (실시간 아님) |
| iOS 티켓 번역 안 됨 | `DEEPL_API_KEY` 확인 (쿼터 소진 시 Google로 폴백) |
| CSS/UI 변경이 반영 안 됨 | 정적 파일 no-cache 적용됨. 그래도 안 되면 하드 리프레시(⌘⇧R) |

---

*문서 최종 업데이트 기준: 웹 UI 리디자인 + 컬럼 토글까지 반영.*
