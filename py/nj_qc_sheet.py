"""Make a QC workbook for a person to fill in from the "problems" tab of a merge.

What it does: copies the problems rows of the latest (or a given) merged
  workbook into a new workbook, one row per problem, sorted by problem type
  then paper so similar cases sit together. Adds nj_decision (a fix / drop /
  keep dropdown), nj_value and nj_note, and an instructions tab at the front.
  Each row shows its page, quote and PDF file (a link), so the page can be
  checked straight away.
Reads: extractions/fulltext/merges/merge_*.xlsx (tab problems)
Writes: extractions/fulltext/merges/nj_qc_problems_<range>.xlsx; never
  overwrites an existing file (a filled-in sheet must not be lost).

Run with:
  uv run python py/nj_qc_sheet.py              # the latest merge
  uv run python py/nj_qc_sheet.py merge_001-062.xlsx
"""

import re
import sys

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from paths import EXTRACT_BATCHES, PDF_DIR

MERGES = EXTRACT_BATCHES / "merges"

# (heading, explanation) for the instructions tab.
INSTRUCTIONS = [
    (
        "What this is",
        "Every extracted row that failed an automatic check (problems tab of {merge}). "
        "One row per problem, sorted by problem type, then paper, then row, so similar cases sit together. "
        "Fill it in a bit at a time; nothing is applied until you hand it back.",
    ),
    (
        "Problem types",
        "quote_not_found: the quote is not on the cited page of the PDF text. "
        "number_missing: a value is not in its quote. "
        "sign_differs: the value has the other sign from the number in the quote. "
        "value_not_first: the value is not the first number in its table cell (may be the wrong column or an SE). "
        "field_not_allowed: a coded column holds a value the rules do not allow. "
        "The check column gives the detail.",
    ),
    (
        "nj_decision",
        "Pick from the dropdown. fix = the row is wrong and you give the right value in nj_value. "
        "drop = the row should not be in the data (say why in nj_note). "
        "keep = the row is right as extracted; the check is a false alarm (e.g. OCR text, a value in a figure).",
    ),
    (
        "nj_value",
        "Only with fix: the correct value, exactly as printed in the paper. "
        "If the fix is to another column than the value (e.g. the unit or the control), write column = value, "
        "for example: outcome_unit = ETB/ha.",
    ),
    (
        "nj_note",
        "Anything the next person or the extraction agents should know. "
        "Start the note with RULE: when your decision should become a general rule for all future batches "
        "(it is then added to the settled rules in docs/synthesis/fulltext_extraction_rules.md). "
        "Example: RULE: a value read off a figure is kept when the quote names the figure.",
    ),
    (
        "Checking the page",
        "pdf opens the paper (shared folder outputs/04_fulltext/pdf). Go to the page in the page column "
        "(page 1 = first page of the file, not the printed page number). The quote is what the extractor copied.",
    ),
    (
        "Columns",
        "batch, record_id, table and row identify the row in the merged workbook; do not edit them. "
        "outcome / measure, unit, treatment, control, value_trt / value and value_con are what was extracted.",
    ),
    (
        "Handing back",
        "Save the file in the merges folder under the same name. Tell Claude it is ready: the decisions "
        "are applied to the batch files, the batch workbooks are rebuilt and the next merge carries them.",
    ),
]

CHECKS = ["check_quote", "check_numbers", "check_cell", "check_fields"]
SHOW = [  # (column in the sheet, column(s) in the problems tab, width)
    ("problem_type", None, 18),
    ("check", None, 34),
    ("batch", "batch", 7),
    ("record_id", "record_id", 14),
    ("table", "table", 11),
    ("row", "row", 6),
    ("page", "page", 6),
    ("pdf", None, 16),
    ("quote", "quote", 60),
    ("locator", "locator", 18),
    ("outcome / measure", ("outcome", "measure"), 22),
    ("unit", ("outcome_unit", "unit"), 14),
    ("treatment", "treatment_name", 22),
    ("control", "control_name", 22),
    ("value_trt / value", ("value_trt", "value"), 12),
    ("value_con", "value_con", 12),
    ("country", "country", 10),
    ("extraction_method", "extraction_method", 14),
    ("note", "note", 50),
    ("title", "title", 40),
    ("nj_decision", None, 12),
    ("nj_value", None, 18),
    ("nj_note", None, 40),
]


def problem(r):
    """The first failed check of a problems row, and its detail."""
    if r.get("check_quote") == "not_found":
        return "quote_not_found", "quote not on page " + str(r.get("page") or "")
    num = r.get("check_numbers") or ""
    if num.startswith("missing"):
        return "number_missing", num
    if num.startswith("sign_differs"):
        return "sign_differs", num
    if r.get("check_cell") == "value_not_first_in_cell":
        return "value_not_first", "value_not_first_in_cell"
    f = r.get("check_fields") or ""
    if f and f != "ok":
        return "field_not_allowed", f
    return "other", "; ".join(f"{c}={r.get(c)}" for c in CHECKS if r.get(c))


def pick(r, src):
    if src is None:
        return ""
    for c in src if isinstance(src, tuple) else (src,):
        v = r.get(c)
        if v not in (None, ""):
            return v
    return ""


def main():
    if len(sys.argv) > 1:
        merge = MERGES / sys.argv[1]
    else:
        merge = max(MERGES.glob("merge_*.xlsx"), key=lambda p: p.stat().st_mtime)
    rng = re.search(r"merge_([0-9-]+)\.xlsx$", merge.name).group(1)
    out = MERGES / f"nj_qc_problems_{rng}.xlsx"
    if out.exists():
        sys.exit(f"{out.name} exists already; not overwritten (it may hold decisions).")

    ws_in = openpyxl.load_workbook(merge, read_only=True)["problems"]
    rows = ws_in.iter_rows(values_only=True)
    head = list(next(rows))
    data = [dict(zip(head, r)) for r in rows if any(v is not None for v in r)]
    for r in data:
        r["_type"], r["_check"] = problem(r)
    order = [
        "quote_not_found",
        "number_missing",
        "sign_differs",
        "value_not_first",
        "field_not_allowed",
        "other",
    ]
    data.sort(
        key=lambda r: (
            order.index(r["_type"]),
            str(r["record_id"]),
            str(r["table"]),
            int(r["row"] or 0),
        )
    )

    wb = openpyxl.Workbook()
    ins = wb.active
    ins.title = "instructions"
    ins.append(["QC of the extraction problems", ""])
    ins["A1"].font = Font(bold=True, size=14)
    ins.append([])
    for h, t in INSTRUCTIONS:
        ins.append([h, t.format(merge=merge.name)])
    counts = {t: sum(r["_type"] == t for r in data) for t in order}
    ins.append([])
    ins.append(
        [
            "Rows to check",
            f"{len(data)}: " + ", ".join(f"{t} {n}" for t, n in counts.items() if n),
        ]
    )
    ins.column_dimensions["A"].width = 20
    ins.column_dimensions["B"].width = 120
    for row in ins.iter_rows(min_row=3):
        row[0].font = Font(bold=True)
        row[0].alignment = Alignment(vertical="top")
        row[1].alignment = Alignment(wrap_text=True, vertical="top")

    ws = wb.create_sheet("problems")
    ws.append([c for c, _, _ in SHOW])
    for r in data:
        vals = []
        for col, src, _ in SHOW:
            if col == "problem_type":
                vals.append(r["_type"])
            elif col == "check":
                vals.append(r["_check"])
            elif col == "pdf":
                vals.append(f"{r['record_id']}.pdf")
            else:
                vals.append(pick(r, src))
        ws.append(vals)
        cell = ws.cell(ws.max_row, [c for c, _, _ in SHOW].index("pdf") + 1)
        pdf = PDF_DIR / f"{r['record_id']}.pdf"
        if pdf.exists():
            cell.hyperlink = pdf.as_uri()
            cell.font = Font(color="0563C1", underline="single")

    yellow = PatternFill("solid", fgColor="FFF2CC")
    for i, (col, _, w) in enumerate(SHOW, 1):
        letter = ws.cell(1, i).column_letter
        ws.column_dimensions[letter].width = w
        ws.cell(1, i).font = Font(bold=True)
        if col.startswith("nj_"):
            for c in ws[letter][1:]:
                c.fill = yellow
            ws.cell(1, i).fill = yellow
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    dcol = ws.cell(1, [c for c, _, _ in SHOW].index("nj_decision") + 1).column_letter
    dv = DataValidation(
        type="list",
        formula1='"fix,drop,keep"',
        allow_blank=True,
        showErrorMessage=True,
        error="Choose fix, drop or keep",
        errorTitle="nj_decision",
    )
    ws.add_data_validation(dv)
    dv.add(f"{dcol}2:{dcol}{ws.max_row}")
    ws.freeze_panes = "G2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(out)
    print(
        f"wrote {out} ({len(data)} rows: "
        + ", ".join(f"{t} {n}" for t, n in counts.items() if n)
        + ")"
    )


if __name__ == "__main__":
    main()
