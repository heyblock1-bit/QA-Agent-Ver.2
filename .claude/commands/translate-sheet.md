---
description: Make an English copy of a feature's TC sheet (duplicate + translate free-text columns)
---
<!-- 사용 예: /translate-sheet tradfi-phase1.5
     → "TradFi Phase 1.5_Test (ENG)" 탭 생성 + Title/Pre-condition/Procedure/Expected result 영문 번역 -->
Use the translate-sheet skill for feature `$ARGUMENTS`: run `python -m app.translate_sheet $ARGUMENTS`.
It duplicates the feature's Korean sheet to a `<name> (ENG)` tab and translates the free-text
columns (Title/Pre-condition/Procedure/Expected result) to English. Stops if the ENG tab already
exists.
