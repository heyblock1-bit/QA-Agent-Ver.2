"""Create an English copy of a feature's TC sheet.

Duplicates the feature's Korean worksheet to a new "<sheet_name> (ENG)" tab in the same
spreadsheet, then translates the free-text TC columns to English.

CLI: python -m app.translate_sheet <feature-slug>
"""
import os
import sys

import gspread

from app import config_loader, sheets
from app.translate import translate_to_english

# Only these free-text columns are translated (headers/TC ID/results/tickets are left as-is).
FREE_TEXT_HEADERS = [("Title",), ("Pre-condition", "Precondition"), ("Procedure",), ("Expected result",)]


def _col_index(headers, names):
    wanted = {n.lower() for n in names}
    for i, h in enumerate(headers):
        if h.strip().lower() in wanted:
            return i
    return None


def make_english_sheet(features_dir, feature):
    """Duplicate the feature's sheet to '<name> (ENG)' and translate free-text columns.

    Returns (eng_sheet_name, cells_translated). Raises FileExistsError if the ENG tab exists.
    """
    config = config_loader.load_config(config_loader.feature_config_path(features_dir, feature))
    sh = sheets.open_spreadsheet(config)
    src_name = config["sheet_name"]
    eng_name = f"{src_name} (ENG)"

    if eng_name in [ws.title for ws in sh.worksheets()]:
        raise FileExistsError(eng_name)

    source = sh.worksheet(src_name)
    eng_ws = sh.duplicate_sheet(source_sheet_id=source.id, new_sheet_name=eng_name)

    values = eng_ws.get_all_values()
    if not values:
        return eng_name, 0
    headers = values[0]
    target_cols = [i for i in (_col_index(headers, names) for names in FREE_TEXT_HEADERS) if i is not None]

    cells = []
    for r, row in enumerate(values[1:], start=2):  # sheet rows are 1-based; +1 for the header
        for c in target_cols:
            val = row[c] if c < len(row) else ""
            if val.strip():
                translated = translate_to_english(val)
                if translated != val:
                    cells.append(gspread.Cell(row=r, col=c + 1, value=translated))
    if cells:
        eng_ws.update_cells(cells)
    return eng_name, len(cells)


def main():
    from dotenv import load_dotenv
    load_dotenv()
    if len(sys.argv) < 2:
        print("usage: python -m app.translate_sheet <feature-slug>")
        sys.exit(1)
    feature = sys.argv[1]
    features_dir = os.getenv("FEATURES_DIR", "features")
    try:
        eng_name, n = make_english_sheet(features_dir, feature)
    except FileExistsError as e:
        print(f"skipped: worksheet '{e}' already exists (delete it first to regenerate)")
        return
    print(f"created '{eng_name}' and translated {n} cells")


if __name__ == "__main__":
    main()
