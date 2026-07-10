---
name: translate-sheet
description: Create an English copy of a feature's Korean TC sheet — duplicate it to a "<name> (ENG)" tab and translate the free-text TC columns to English.
---

# Translate sheet (make English TC sheet)

Once a feature's Korean TCs are settled, produce a human-readable English TC sheet.

## Do it
```
python -m app.translate_sheet <feature-slug>
```
This:
1. Reads the feature's `spreadsheet_url` + `sheet_name` from its config.
2. Duplicates that worksheet to a new tab **`<sheet_name> (ENG)`** in the same spreadsheet.
3. Translates only the **free-text columns** — Title, Pre-condition, Procedure, Expected result —
   to English (DeepL → Google Translate fallback). Headers, TC ID, Priority, platform result/ticket
   columns, and Severity/Platform are copied as-is.

## Safety
- If a `<sheet_name> (ENG)` tab already exists, it **stops without overwriting** (protects manual
  edits). Delete that tab first if you want to regenerate.

## Note
Ver.2 already auto-translates iOS ticket fields on creation, so the ENG sheet is **not** required
for Jira tickets — it's for reading/sharing the TCs in English.
