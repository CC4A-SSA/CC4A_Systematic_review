"""Make a QC workbook for a person to fill in, one per kind of check.

What it does: builds a workbook from one tab of the latest (or a given)
  merged workbook, one row per item, sorted so similar cases sit together,
  with yellow columns nj_decision (a dropdown), nj_value and nj_note, and an
  instructions tab at the front. Each row shows its page, quote and PDF file
  (a link), so the page can be checked straight away. Items already decided
  (in merges/nj_qc_log.csv, written by py/nj_qc_apply.py) are left out, so a
  later workbook holds only what is still open. The kinds:
    problems  rows that failed an automatic check (problems tab)
    qc        the second reader's findings (qc tab), each with what the row
              holds now, whether the resolver changed it, and what the
              resolver wrote about the paper in the batch's decisions.md
    to_check  values read off a figure or a table image (to_check tab), which
              no automatic check can confirm
  The points left for a person stay on the merge's for_a_person tab, which
  carries its decisions over from merge to merge.
Reads: extractions/fulltext/merges/merge_*.xlsx (tabs problems, qc, to_check)
       extractions/fulltext/merges/nj_qc_log.csv (items already decided)
       extractions/fulltext/batch_NNN/<record_id>.json and decisions.md (qc)
Writes: extractions/fulltext/merges/nj_qc_<kind>_<range>.xlsx; never
  overwrites an existing file (a filled-in sheet must not be lost).

Run with:
  uv run python py/nj_qc_sheet.py                     # problems, latest merge
  uv run python py/nj_qc_sheet.py --kind qc
  uv run python py/nj_qc_sheet.py --kind to_check merge_001-083.xlsx
  uv run python py/nj_qc_sheet.py --kind qc --dry     # counts only, writes nothing
"""

import argparse
import csv
import json
import re
import sys

import openpyxl
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from paths import EXTRACT_BATCHES, PDF_DIR

MERGES = EXTRACT_BATCHES / "merges"
# Every decision py/nj_qc_apply.py has applied, one row each.
LOG = MERGES / "nj_qc_log.csv"
LOG_COLUMNS = ("kind", "batch", "record_id", "table", "row", "item", "decision",
               "column", "old", "new", "note", "applied_on", "file")
TABLES = ("cost_return", "adoption", "carbon")

COMMON_INSTRUCTIONS = [
    (
        "nj_value",
        "Only with fix: the correct value, exactly as printed in the paper. "
        "A bare value goes in {default_column}. For another column write column = value, "
        "for example: outcome_unit = ETB/ha. Several changes: separate them with ; "
        "(value_trt = 12.5; value_con = 10.1). Write column = empty to clear a column.",
    ),
    (
        "nj_note",
        "Why, in a few words; with drop it becomes the reason kept on the row. "
        "Start the note with RULE: when your decision should become a general rule for all future batches "
        "(it is then added to the settled rules in docs/synthesis/fulltext_extraction_rules.md). "
        "Example: RULE: a value read off a figure is kept when the quote names the figure.",
    ),
    (
        "Checking the page",
        "pdf opens the paper (shared folder outputs/04_fulltext/pdf). Go to the page in the page column "
        "(page 1 = first page of the file, not the printed page number).",
    ),
    (
        "Do not edit",
        "batch, record_id, table and row (and field, for the qc sheet) identify the item; "
        "they are how your decision finds its row. Sorting and filtering are fine.",
    ),
    (
        "Handing back",
        "Save the file in the merges folder under the same name; it can be part done. "
        "Tell Claude it is ready. py/nj_qc_apply.py writes the decisions into the papers' extraction files "
        "(a fix keeps the old value in the row's note, a drop keeps the row with its reason), "
        "logs each one in merges/nj_qc_log.csv, and rebuilds the batch workbooks and the merge. "
        "A decision is applied once; the next workbook of this kind holds only what is still open.",
    ),
]

KINDS = {
    "problems": {
        "tab": "problems",
        "title": "QC of the extraction problems",
        "what": "Every extracted row that failed an automatic check (problems tab of {merge}). "
        "One row per problem, sorted by problem type, then paper, then row, so similar cases sit together. "
        "Fill it in a bit at a time; nothing is applied until you hand it back.",
        "extra": [
            (
                "Problem types",
                "quote_not_found: the quote is not on the cited page of the PDF text "
                "(the row is out of the data until a person keeps or fixes it). "
                "number_missing: a value is not in its quote. "
                "sign_differs: the value has the other sign from the number in the quote. "
                "value_not_first: the value is not the first number in its table cell (may be the wrong column or an SE). "
                "field_not_allowed: a coded column holds a value the rules do not allow. "
                "The check column gives the detail.",
            ),
        ],
        "decision": (
            "fix = the row is wrong and you give the right value in nj_value. "
            "drop = the row should not be in the data (say why in nj_note). "
            "keep = the row is right as extracted; the check is a false alarm (e.g. OCR text, a value in a figure)."
        ),
        "options": ("fix", "drop", "keep"),
        "default_column": "the value column (value_trt, or value for adoption and carbon)",
        "freeze": "G2",
    },
    "qc": {
        "tab": "qc",
        "title": "QC of the second reader's findings",
        "what": "Every finding of the second reader (an agent that did not extract the paper and checked it "
        "against the PDF), from the qc tab of {merge}. The resolver agent has already been through all of them: "
        "it applied some, changed the row another way for others, and kept the rest as extracted, "
        "writing why in the batch's decisions.md (column resolver_said). "
        "So the question on each line is: is the row right as it is NOW (value_now)? "
        "Findings on rows already dropped are left out. Sorted by kind (errors first), then status (the ones the resolver did not take first), then paper.",
        "extra": [
            (
                "status",
                "kept as extracted: the column still holds what the second reader saw; the resolver did not take the finding. "
                "changed otherwise: the column now holds something other than both (value_now); the resolver acted on it its own way. "
                "applied: the column now holds what the second reader proposed (should_be); usually a quick keep. "
                "several columns: the finding names more than one column; value_now lists them. "
                "whole table: a finding on all of a paper's rows in a table. "
                "missed value: a value the second reader says was not extracted; check decisions.md and the page. "
                "row not found: the row number no longer exists in the file. "
                "Table paper (or decision) means the paper's own fields, locations a site's location, sampling how the households were chosen.",
            ),
            (
                "kind",
                "error: the second reader says the row is wrong. query: open to judgement. "
                "decision: it disagrees with including or excluding the paper. missed: see status.",
            ),
        ],
        "decision": (
            "keep = the row is right as it is now (whether or not the resolver changed it). "
            "fix = it is still wrong; give the right value in nj_value (a bare value goes in the finding's field). "
            "drop = the row should not be in the data (say why in nj_note). "
            "add = only for a missed value that should be extracted: it is listed for an extraction agent, "
            "which reads the page and adds the row with its quote."
        ),
        "options": ("keep", "fix", "drop", "add"),
        "default_column": "the finding's field (when it names one column)",
        "freeze": "H2",
    },
    "to_check": {
        "tab": "to_check",
        "title": "QC of values read off a figure or a table image",
        "what": "Every value the extractor read off a figure or a picture of a table (to_check tab of {merge}). "
        "No automatic check can confirm these: the number is not in the PDF text. "
        "Sorted by paper and page, so one PDF stays open for all its values.",
        "extra": [],
        "decision": (
            "keep = the value is right, read off the page within reading accuracy. "
            "fix = it is wrong; give what you read in nj_value. "
            "drop = the value should not be in the data (unreadable, wrong series; say why in nj_note)."
        ),
        "options": ("keep", "fix", "drop"),
        "default_column": "the value column (value_trt, or value for adoption and carbon)",
        "freeze": "F2",
    },
}

ROW_SHOW = [  # data columns shown for problems and to_check: (column, source(s), width)
    ("batch", "batch", 7),
    ("record_id", "record_id", 14),
    ("table", "table", 11),
    ("row", "row", 6),
    ("page", "page", 6),
    ("pdf", None, 16),
    ("quote", "quote", 60),
    ("locator", "locator", 18),
    ("extraction_method", "extraction_method", 14),
    ("outcome / measure", ("outcome", "measure"), 22),
    ("unit", ("outcome_unit", "unit"), 14),
    ("treatment", "treatment_name", 22),
    ("control", "control_name", 22),
    ("value_trt / value", ("value_trt", "value"), 12),
    ("value_con", "value_con", 12),
    ("value_trt_error", "value_trt_error", 10),
    ("value_con_error", "value_con_error", 10),
    ("country", "country", 10),
    ("note", "note", 50),
    ("title", "title", 40),
]
NJ_SHOW = [("nj_decision", None, 12), ("nj_value", None, 18), ("nj_note", None, 40)]
SHOW = {
    "problems": [("problem_type", None, 18), ("check", None, 34)] + ROW_SHOW + NJ_SHOW,
    "to_check": ROW_SHOW + NJ_SHOW,
    "qc": [
        ("kind", "kind", 9),
        ("status", None, 16),
        ("batch", "batch", 7),
        ("record_id", "record_id", 14),
        ("table", "table", 11),
        ("row", "row", 6),
        ("field", "field", 18),
        ("extracted", "extracted", 22),
        ("should_be", "should_be", 22),
        ("value_now", None, 22),
        ("why", "why", 60),
        ("resolver_said", None, 70),
        ("page", "page", 6),
        ("pdf", None, 16),
        ("row_quote", "row_quote", 50),
        ("title", "title", 40),
    ]
    + NJ_SHOW,
}

CHECKS = ["check_quote", "check_numbers", "check_cell", "check_fields"]
PROBLEM_ORDER = ["quote_not_found", "number_missing", "sign_differs", "value_not_first",
                 "field_not_allowed", "other"]
QC_KIND_ORDER = ["error", "decision", "query", "missed"]
QC_STATUS_ORDER = ["kept as extracted", "changed otherwise", "several columns", "whole table",
                   "missed value", "applied", "row not found"]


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


def item_of(kind, r):
    """What identifies an item within its row: the problem type, the value,
    or the second reader's finding (its field, kind and the start of its reason)."""
    if kind == "problems":
        return r.get("problem_type") or problem(r)[0]
    if kind == "to_check":
        return "value"
    return "|".join(str(r.get(c) or "") for c in ("field", "kind")) + "|" + \
        str(r.get("why") or "")[:60]


def key_of(kind, r):
    row = r.get("row")
    row = str(int(row)) if isinstance(row, (int, float)) else str(row or "")
    return (kind, str(r.get("batch") or ""), str(r.get("record_id") or ""),
            str(r.get("table") or ""), row, item_of(kind, r))


def decided_keys():
    if not LOG.exists():
        return set()
    with LOG.open(encoding="utf-8", newline="") as f:
        return {tuple(r[c] for c in ("kind", "batch", "record_id", "table", "row", "item"))
                for r in csv.DictReader(f)}


def pick(r, src):
    if src is None:
        return ""
    for c in src if isinstance(src, tuple) else (src,):
        v = r.get(c)
        if v not in (None, ""):
            return v
    return ""


def norm(v):
    s = re.sub(r"\s+", " ", str(v if v is not None else "")).strip().lower()
    try:
        return str(float(s.replace(",", "")))
    except ValueError:
        return s


class Papers:
    """The extraction files and decisions.md logs, read once each."""

    def __init__(self):
        self.files, self.logs = {}, {}

    def paper(self, batch, rid):
        k = (batch, rid)
        if k not in self.files:
            p = EXTRACT_BATCHES / batch / f"{rid}.json"
            self.files[k] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
        return self.files[k]

    def resolver_said(self, batch, rid):
        """The top-level bullets of the batch's decisions.md that name the
        paper, with their sub-bullets."""
        if batch not in self.logs:
            p = EXTRACT_BATCHES / batch / "decisions.md"
            blocks, cur = [], None
            for line in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
                if line.startswith("- "):
                    cur = [line]
                    blocks.append(cur)
                elif line.startswith((" ", "\t")) and line.strip() and cur is not None:
                    cur.append(line)
                else:
                    cur = None
            self.logs[batch] = ["\n".join(b) for b in blocks]
        text = "\n".join(b for b in self.logs[batch] if rid in b)
        return text[:3000] + (" ..." if len(text) > 3000 else "")


def target(ex, table, row):
    """The entry a finding (or a decision) is about: a data row, a location,
    the paper's sampling, or the paper itself. None when the row is gone, and
    the string "table" for a finding on a whole data table."""
    n = int(row) if isinstance(row, (int, float)) else None
    if table in TABLES or table == "locations":
        if n is None:
            return "table" if table in TABLES else None
        rows = ex.get(table) or []
        return rows[n - 1] if 1 <= n <= len(rows) else None
    if table == "sampling":
        return ex.get("sampling") or {}
    return ex


def same(now, said):
    """The value now equals what the second reader wrote, which may carry a
    remark after the value ("2016 (same on rows 0-11)")."""
    a, b = norm(now), norm(said)
    if a == b:
        return True
    return bool(a) and b.startswith(a) and not b[len(a)].isalnum()


def qc_status(r, ex):
    """Where a second reader's finding stands now, and the column's value now."""
    if r.get("kind") == "missed":
        return "missed value", ""
    rec = target(ex, r.get("table"), r.get("row")) if ex is not None else None
    if rec is None:
        return "row not found", ""
    if rec == "table":
        return "whole table", ""
    field = str(r.get("field") or "")
    if field not in rec:
        cols = [c for c in re.split(r"[^a-z0-9_]+", field) if c in rec]
        return "several columns", "; ".join(f"{c} = {rec.get(c)}" for c in cols)
    now = rec.get(field)
    if isinstance(now, (list, dict)):
        now = json.dumps(now, ensure_ascii=False)
    if r.get("should_be") not in (None, "") and same(now, r.get("should_be")):
        return "applied", now
    if same(now, r.get("extracted")):
        return "kept as extracted", now
    return "changed otherwise", now


def read_tab(merge, tab):
    ws = openpyxl.load_workbook(merge, read_only=True)[tab]
    rows = ws.iter_rows(values_only=True)
    head = list(next(rows))
    return [dict(zip(head, r)) for r in rows if any(v is not None for v in r)]


def instructions(wb, kind, merge, counts_line):
    spec = KINDS[kind]
    ins = wb.active
    ins.title = "instructions"
    ins.append([spec["title"], ""])
    ins["A1"].font = Font(bold=True, size=14)
    ins.append([])
    body = [("What this is", spec["what"])] + spec["extra"] + \
        [("nj_decision", "Pick from the dropdown. " + spec["decision"])] + COMMON_INSTRUCTIONS
    for h, t in body:
        ins.append([h, t.format(merge=merge.name, default_column=spec["default_column"])])
    ins.append([])
    ins.append(["Items to check", counts_line])
    ins.column_dimensions["A"].width = 20
    ins.column_dimensions["B"].width = 120
    for row in ins.iter_rows(min_row=3):
        row[0].font = Font(bold=True)
        row[0].alignment = Alignment(vertical="top")
        row[1].alignment = Alignment(wrap_text=True, vertical="top")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("merge", nargs="?", help="merged workbook name in the merges folder "
                                              "(default: the latest)")
    ap.add_argument("--kind", choices=list(KINDS), default="problems")
    ap.add_argument("--dry", action="store_true", help="count the items, write nothing")
    args = ap.parse_args()
    spec, show = KINDS[args.kind], SHOW[args.kind]
    if args.merge:
        merge = MERGES / args.merge
    else:
        merge = max(MERGES.glob("merge_*.xlsx"), key=lambda p: p.stat().st_mtime)
    rng = re.search(r"merge_([0-9_-]+?)(_no_wb)?\.xlsx$", merge.name).group(1)
    out = MERGES / f"nj_qc_{args.kind}_{rng}.xlsx"
    if out.exists() and not args.dry:
        sys.exit(f"{out.name} exists already; not overwritten (it may hold decisions).")

    data = read_tab(merge, spec["tab"])
    papers = Papers()
    for r in data:
        if args.kind == "problems":
            r["problem_type"], r["check"] = problem(r)
        elif args.kind == "qc":
            ex = papers.paper(r.get("batch"), r.get("record_id"))
            r["status"], r["value_now"] = qc_status(r, ex)
            r["resolver_said"] = papers.resolver_said(r.get("batch"), r.get("record_id"))
    done = decided_keys()
    n_all = len(data)
    data = [r for r in data if key_of(args.kind, r) not in done]

    def rown(r):
        return int(r["row"]) if isinstance(r.get("row"), (int, float)) else 0

    if args.kind == "problems":
        data.sort(key=lambda r: (PROBLEM_ORDER.index(r["problem_type"]), str(r["record_id"]),
                                 str(r["table"]), rown(r)))
        groups = {t: sum(r["problem_type"] == t for r in data) for t in PROBLEM_ORDER}
    elif args.kind == "qc":
        def at(order, v):
            return order.index(v) if v in order else len(order)
        data.sort(key=lambda r: (at(QC_KIND_ORDER, r.get("kind")),
                                 at(QC_STATUS_ORDER, r["status"]),
                                 str(r["record_id"]), str(r.get("table")), rown(r)))
        groups = {s: sum(r["status"] == s for r in data) for s in QC_STATUS_ORDER}
        for k in QC_KIND_ORDER:
            groups[f"kind {k}"] = sum(r.get("kind") == k for r in data)
    else:
        data.sort(key=lambda r: (str(r["record_id"]), int(r.get("page") or 0),
                                 str(r["table"]), rown(r)))
        groups = {"papers": len({r["record_id"] for r in data})}
    counts_line = f"{len(data)}: " + ", ".join(f"{t} {n}" for t, n in groups.items() if n)
    if n_all > len(data):
        counts_line += f" ({n_all - len(data)} already decided, in {LOG.name}, left out)"
    if args.dry:
        print(f"{out.name} would hold {counts_line}")
        return

    wb = openpyxl.Workbook()
    instructions(wb, args.kind, merge, counts_line)
    ws = wb.create_sheet(args.kind)
    names = [c for c, _, _ in show]
    ws.append(names)
    def value(r, col, src):
        if col == "pdf":
            return f"{r['record_id']}.pdf"
        if col.startswith("nj_"):
            return ""
        v = r.get(col, "") if src is None else pick(r, src)
        # Excel cannot hold control characters.
        return ILLEGAL_CHARACTERS_RE.sub("", v) if isinstance(v, str) else v

    for r in data:
        ws.append([value(r, col, src) for col, src, _ in show])
        pdf = PDF_DIR / f"{r['record_id']}.pdf"
        if pdf.exists():
            cell = ws.cell(ws.max_row, names.index("pdf") + 1)
            cell.hyperlink = pdf.as_uri()
            cell.font = Font(color="0563C1", underline="single")

    yellow = PatternFill("solid", fgColor="FFF2CC")
    for i, (col, _, w) in enumerate(show, 1):
        letter = ws.cell(1, i).column_letter
        ws.column_dimensions[letter].width = w
        ws.cell(1, i).font = Font(bold=True)
        if col.startswith("nj_"):
            for c in ws[letter]:
                c.fill = yellow
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    dcol = ws.cell(1, names.index("nj_decision") + 1).column_letter
    options = ",".join(spec["options"])
    dv = DataValidation(type="list", formula1=f'"{options}"', allow_blank=True,
                        showErrorMessage=True, error=f"Choose {options.replace(',', ', ')}",
                        errorTitle="nj_decision")
    ws.add_data_validation(dv)
    dv.add(f"{dcol}2:{dcol}{max(ws.max_row, 2)}")
    ws.freeze_panes = spec["freeze"]
    ws.auto_filter.ref = ws.dimensions
    wb.save(out)
    print(f"wrote {out} ({counts_line})")


if __name__ == "__main__":
    main()
