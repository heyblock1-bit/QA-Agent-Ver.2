---
description: Jira REST v2 field IDs and payload rules for QA tickets
globs: app/jira.py
---

# Jira API rules

- Base: REST API v2, Basic auth (base64 `JIRA_EMAIL:JIRA_TOKEN`), all requests `verify=False`.
- Project key `QA`; Bug issuetype id `10143`; close transition id `61`.
- Custom fields: 10199 Week, 10201 Platform, 10200 Detect Source, 10205 Issue Frequency,
  10206 Steps to Produce, 10207 Actual Result, 10208 Expected Result, 10236 Issue Category,
  10238 Test Type, 10237 Year, 10221 Server Env, 10215 Client Version, 10203 Device/Browser,
  10204 OS Version, 10219 Release Version, 10014 Epic Link, 10210 QA Round.
- iOS tickets: translate summary/precondition/procedure/expected/actual to English.
- After create, POST comment `/qa-auto-gen`.
