## Sheet
spreadsheet_url: https://docs.google.com/spreadsheets/d/REPLACE_ME
sheet_name: Sample Feature

---

# QA Agent Config (sample)
스프린트 시작 시 값 업데이트. sprint은 KST 기준 현재 주차로 자동 계산.

## Jira 필드
server_env: dev
release_version: 0.0.0
bug_type: New Feature
reproducibility: Always
test_type: Feature

---

## 티켓 설정
squad_name: SampleSquad
feature_name: Sample Feature
squad_env: squad-sample

---

## Test Account
test_account_id: qa+sample@example.com
test_account_pwd:            # 실제 값은 .env(TEST_ACCOUNT_PWD)에서 주입

---

## Assignee (Jira accountId)
assignee_ios: 000000:sample
assignee_aos: 000000:sample
assignee_web: 000000:sample
assignee_be: 000000:sample

---

## Epic (Parent Issue)
epic_ios:
epic_aos:
epic_web:
epic_be:

---

## Device Info
aos_version: 1.0.0
device_model_aos: Galaxy Sxx
os_version_aos: 14
ios_version: 1.0.0
device_model_ios: iPhone xx
os_version_ios: 17
