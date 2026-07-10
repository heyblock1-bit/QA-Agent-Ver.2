---
name: find-duplicate-tcs
description: Scan a feature's TCs for duplicates and merge candidates — identical or near-identical title/precondition/procedure/expected — and propose which to merge or keep.
---

# Find duplicate TCs

Surface redundant test cases so the suite stays lean.

## Inputs
- **feature**: which `features/<name>/`. Reads that feature's TCs.

## Procedure
1. Read the feature's TCs (`app/sheets.read_tcs`).
2. Normalize each TC's Title / Pre-condition / Procedure / Expected result (trim, lowercase,
   collapse whitespace) for comparison.
3. Flag:
   - **Exact duplicates** — same normalized title + procedure + expected.
   - **Near-duplicates / merge candidates** — same intent, differing only in trivial wording or
     one platform/parameter (e.g., two TCs identical except App vs Web scope).
4. For each cluster, list the rows (row number + title) and recommend keep-vs-merge, explaining
   why they overlap.

## Notes
- **Read-only**: propose merges; do not delete or edit TCs without explicit confirmation.
- When two TCs differ only by platform scope, prefer recommending a single TC with the broader
  `Platform` value over deleting one.
