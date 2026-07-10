---
name: group-tcs
description: Group a feature's TCs by a column, sort rows into those groups, and shade each group with a light pastel color for readability — in the Google Sheet and/or the web app view.
---

# Group TCs

Group a feature's test cases so related TCs sit together and each group gets a distinct
light background, making a long TC list easy to scan.

## Inputs
- **feature**: which `features/<name>/` (defaults to the currently loaded one).
- **group key**: the column to group by — `Component` (default), `Section`, or `Feature`.
  If the user asks for a logical/semantic grouping instead of a single column, cluster TCs by
  related behavior and treat each cluster as a group.

## Procedure
1. Read the feature's TCs (via `app/sheets.read_tcs` or the sheet directly).
2. Group rows by the chosen key (or by logical relatedness if requested).
3. Order groups sensibly (keep the sheet's existing top-to-bottom order of first appearance).
4. Assign each group the next color from the pastel palette below (rotate, repeat if needed).
5. Apply the coloring to the chosen target(s):
   - **Web app**: display-only grouping + shading. Always safe — never changes sheet rows.
   - **Google Sheet**: color each group's rows via a `gspread` batch `format` call
     (`backgroundColor`).

## Row-order safety
Reordering sheet rows is **safe** — results/tickets are keyed by the `TC ID` column, not the row
number, so sorting rows into groups keeps every result/ticket attached to its TC. (Web-app
grouping is display-only and also safe.) Just make sure the sheet has the `TC ID` column populated
first; the app fills it automatically on load.

## Pastel palette (light, easy on the eyes)
Rotate through these `backgroundColor` values (hex; convert to 0–1 RGB for gspread):
`#eef6ff` (blue), `#eefaf0` (green), `#fff7e6` (amber), `#fdeef4` (pink),
`#f3eefb` (purple), `#eefafa` (cyan), `#f4f6f8` (grey).

## Output
Report how many groups were formed, the key used, and where coloring was applied. Do not delete
or rewrite TC content — this skill only groups, orders, and colors.
