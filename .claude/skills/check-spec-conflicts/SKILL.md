---
name: check-spec-conflicts
description: Compare a feature's TCs against its spec.md and report conflicts — TCs that contradict the spec, spec behaviors with no TC coverage, and stale TCs referencing removed behavior.
---

# Check spec conflicts

Cross-check a feature's test cases against its written spec to catch drift between what the spec
says and what the TCs verify.

## Inputs
- **feature**: which `features/<name>/`. Reads `features/<name>/spec.md` + that feature's TCs.

## Procedure
1. Read `features/<name>/spec.md` and the feature's TCs (`app/sheets.read_tcs`).
2. For each spec behavior/requirement, find the TC(s) that cover it.
3. Report three categories:
   - **Contradictions** — a TC's Expected result disagrees with the spec.
   - **Coverage gaps** — a spec behavior with no TC.
   - **Stale TCs** — a TC referencing behavior the spec no longer describes.
4. For each finding, cite the spec section and the TC (row + title).

## Notes
- This overlaps the `tc-reviewer` agent — you may dispatch it for the coverage-gap portion.
- **Read-only**: report findings only; never edit spec.md or the sheet. Propose fixes, let the
  user decide.
