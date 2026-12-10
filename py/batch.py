"""Batches for the full text extraction: pick them, log them, merge them.

What it does: the corpus is extracted 30 papers at a time, each batch in its
own folder with its own workbook, so a person can check one batch at a time.
  new      picks the next batch from the included records that have a PDF and
           are not in any batch yet, the outcome folders in FOLDER_ORDER
           (Costs first), shuffled within a folder with a fixed seed so a
           batch mixes practices. Writes batch_NNN/papers.csv and logs the
           papers in status.csv as "assigned". --pilot makes a batch of the
           30 pilot papers instead (they are left out of the normal batches
           until then), --size sets the batch size. It first runs
           py/check_register.py and stops if the practice codes have drifted
           from the practice register.
  update   reads a batch's extraction files into status.csv: decision,
           exclude reason, outcomes and practices found, rows per table. An
           included paper that is out of scope as a whole
           (py/check_extraction.py paper_out_of_scope) is logged as excluded,
           reason practice_out_of_scope.
           A paper whose decision changes is set to sync to Zotero again.
  qc       marks a batch as checked by a person (--by initials). Papers a
           person still has to deal with (a supplementary table to find, a
           value to settle) get a short reason in status.csv's needs_person
           column; R/04_fetch/zotero_status.R tags them "needs a person".
  scope    lists the included records not in any batch whose tagged practices
           are all out of scope in catalogues/vocab_practices.csv (scope other
           than in_scope; "none" and "other" tags do not count either way), with
           or without a PDF, in scope_excluded.csv. They are not extracted; new
           skips them and R/04_fetch/zotero_status.R moves them to the outcome
           folder's "2. Rejected". Rerun after any scope change; records that
           are back in scope drop off the list.
  merge    stacks the sheets of the checked batches' workbooks
           (batch_NNN.xlsx, as the person left them) into one workbook, with
           a first column "source" (CC4A 2026 or WB 2022) and a batch column.
           --all takes unchecked batches too. The 2022 World
           Bank cost rows (py/wb2022.py) are added to cost_return with batch
           "wb2022" and wb_* columns; a WB study our merged batches have
           extracted is left out (sheet wb2022_left_out, with every other WB
           row not taken and why). The WB data has no adoption or carbon
           rows. --no-wb leaves the WB rows out. The workbook is named by the
           batches in it: merges/merge_001-002.xlsx for batches 1 and 2,
           merge_001-050.xlsx later; a gap shows (merge_001-003_005.xlsx) and
           _no_wb marks a merge without the WB rows. A rerun over the same
           batches overwrites its file. A README sheet comes first: for each
           tab, every column's meaning and content (catalogues/merge_readme.csv)
           and what this merge holds in it. cost_return gets US dollar columns
           after value_con (py/usd.py): at the year's average rate and in
           constant 2020 USD. A for_a_person tab lists every point the
           resolver agent left for a person (left_for_a_person.md), one row
           each, with empty decision columns; decisions already typed into
           the previous merge's tab are carried over (matched on the issue
           text), so a new merge does not lose them.
The batches, status.csv and the run output are in the shared folder
(py/paths.py, CC4A_SHARED_DIR), not in git; the pilot list is in git.
Reads: outputs/04_fulltext/included_records.csv
       outputs/04_fulltext/fulltext_index.csv
       extractions/fulltext_pilot/pilot_papers.csv
       extractions/fulltext/batch_NNN/*.json and batch_NNN.xlsx
       catalogues/vocab_practices.csv (scope)
       data/wb_nbs_extraction_2022_cc4a.xlsx and
       catalogues/map_wb2022_subpractices.csv (merge, through py/wb2022.py)
       catalogues/merge_readme.csv (merge: the README sheet)
       extractions/fulltext/left_for_a_person.md (merge: the for_a_person tab)
       extractions/fulltext/merges/merge_*.xlsx (merge: the latest one's
       for_a_person decisions, carried over)
       catalogues/currencies.csv, fx_lcu_per_usd.csv, us_cpi.csv (merge:
       US dollar columns, through py/usd.py)
Writes: extractions/fulltext/status.csv
        extractions/fulltext/scope_excluded.csv (scope)
        extractions/fulltext/batch_NNN/papers.csv
        extractions/fulltext/merges/merge_NNN-NNN.xlsx (merge; named by
        merge_name, e.g. merge_001-002.xlsx)
Run with:
  uv run python py/batch.py new
  uv run python py/batch.py update 1
  uv run python py/batch.py qc 1 --by NJ
  uv run python py/batch.py scope
  uv run python py/batch.py merge
"""

import argparse
import csv
import json
import random
import re
import sys
from datetime import date

import openpyxl

from check_extraction import in_scope_practices, paper_out_of_scope
from check_register import check as check_register
from wb2022 import EXTRA_COLUMNS as WB_COLUMNS
from wb2022 import LABEL as WB_LABEL
from wb2022 import SOURCE as WB_SOURCE
from usd import COLUMNS as USD_COLUMNS
from usd import convert as to_usd
from wb2022 import cost_rows as wb_cost_rows

from paths import EXTRACT_BATCHES, EXTRACT_PILOT, FETCH_INDEX, INCLUDED, ROOT

PILOT = EXTRACT_PILOT / "pilot_papers.csv"
DIR = EXTRACT_BATCHES
STATUS = DIR / "status.csv"
SCOPE_EXCLUDED = DIR / "scope_excluded.csv"
VOCAB = ROOT / "catalogues" / "vocab_practices.csv"

BATCH_SIZE = 30
SEED = 2026
FOLDER_ORDER = (
    "Costs, returns and incentives",
    "Multiple outcomes",
    "Adoption",
    "Carbon finance",
    "Outcome unclear",
)
PAPER_COLUMNS = (
    "record_id",
    "outcome_folder",
    "practices",
    "publication_year",
    "doi",
    "title",
)
STATUS_COLUMNS = (
    "record_id",
    "batch",
    "outcome_folder",
    "status",
    "assigned_on",
    "decision",
    "exclude_reason",
    "outcomes_found",
    "practices_confirmed",
    "n_cost_return",
    "n_adoption",
    "n_carbon",
    "needs_person",
    "qc_by",
    "qc_on",
    "zotero_synced",
)
SCOPE_COLUMNS = (
    "record_id",
    "outcome_folder",
    "practices",
    "has_pdf",
    "excluded_on",
    "zotero_synced",
)
NOT_A_PRACTICE = {"none", "other", ""}
# The first column of every merged sheet: where the row comes from.
CC4A_SOURCE = "CC4A 2026"
# Sheets whose columns must match across batches in merge.
# What each column of the merged workbook means (the README sheet).
README_DICT = ROOT / "catalogues" / "merge_readme.csv"
DATA_SHEETS = ("papers", "cost_return", "adoption", "carbon", "qc")
# What the resolver agent could not settle, batch by batch (merge: for_a_person).
LEFT_FOR_A_PERSON = DIR / "left_for_a_person.md"
PERSON_COLUMNS = (
    "item_id",
    "batch",
    "record_ids",
    "issue",
    "decision",
    "decided_by",
    "decided_on",
    "note",
)
# Filled in by a person in the merged workbook; carried over to the next merge.
PERSON_DECISION = ("decision", "decided_by", "decided_on", "note")


def read_csv(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, columns):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def batch_name(n):
    return f"batch_{int(n):03d}"


def cmd_new(args):
    problems = check_register()
    if problems:
        sys.exit(
            "Practice codes out of step with the register "
            "(py/check_register.py):\n  " + "\n  ".join(problems)
        )
    status = read_csv(STATUS)
    taken = {r["record_id"] for r in status} | {
        r["record_id"] for r in read_csv(SCOPE_EXCLUDED)
    }
    pilot = {r["record_id"] for r in read_csv(PILOT)}
    with_pdf = {r["record_id"] for r in read_csv(FETCH_INDEX) if r["status"] == "ok"}
    records = [
        r
        for r in read_csv(INCLUDED)
        if r["record_id"] in with_pdf and r["record_id"] not in taken
    ]
    if args.pilot:
        chosen = [r for r in records if r["record_id"] in pilot]
    else:
        records = [r for r in records if r["record_id"] not in pilot]
        rng = random.Random(SEED)
        chosen = []
        for folder in FOLDER_ORDER:
            group = sorted(
                (r for r in records if r["outcome_folder"] == folder),
                key=lambda r: r["record_id"],
            )
            rng.shuffle(group)
            chosen += group
        chosen = chosen[: args.size]
    if not chosen:
        sys.exit("No papers left to assign.")

    n = max((int(r["batch"]) for r in status), default=0) + 1
    out = DIR / batch_name(n)
    write_csv(out / "papers.csv", chosen, PAPER_COLUMNS)
    today = date.today().isoformat()
    status += [
        {
            "record_id": r["record_id"],
            "batch": n,
            "outcome_folder": r["outcome_folder"],
            "status": "assigned",
            "assigned_on": today,
        }
        for r in chosen
    ]
    write_csv(STATUS, status, STATUS_COLUMNS)
    left = len(records) - len(chosen) if not args.pilot else None
    print(f"{batch_name(n)}: {len(chosen)} papers -> {out / 'papers.csv'}")
    for r in chosen:
        print(f"  {r['record_id']}  {r['outcome_folder'][:20]:20}  {r['title'][:70]}")
    if left is not None:
        print(f"{left} papers with a PDF still unassigned (pilot papers not counted)")


def cmd_update(args):
    status = read_csv(STATUS)
    folder = DIR / batch_name(args.batch)
    in_scope = in_scope_practices()
    done = 0
    for r in status:
        if int(r["batch"]) != args.batch:
            continue
        path = folder / f"{r['record_id']}.json"
        if not path.exists():
            continue
        ex = json.loads(path.read_text(encoding="utf-8"))
        before = (r.get("decision") or "", r.get("exclude_reason") or "")
        if ex.get("decision") == "include" and paper_out_of_scope(ex, in_scope):
            ex["decision"], ex["exclude_reason"] = "exclude", "practice_out_of_scope"
        r.update(
            {
                "status": r["status"] if r["status"] == "qc_done" else "extracted",
                "decision": ex.get("decision") or "",
                "exclude_reason": ex.get("exclude_reason") or "",
                "outcomes_found": "; ".join(ex.get("outcomes_found") or []),
                "practices_confirmed": "; ".join(ex.get("practices_confirmed") or []),
                # Rows a person dropped at the check are not counted.
                **{
                    f"n_{t}": sum(not row.get("dropped") for row in ex.get(t) or [])
                    for t in ("cost_return", "adoption", "carbon")
                },
            }
        )
        if before != (r["decision"], r["exclude_reason"]) and before[0]:
            r["zotero_synced"] = ""
        done += 1
    write_csv(STATUS, status, STATUS_COLUMNS)
    total = sum(int(r["batch"]) == args.batch for r in status)
    print(f"{batch_name(args.batch)}: {done} of {total} papers extracted")


def cmd_qc(args):
    status = read_csv(STATUS)
    today = date.today().isoformat()
    n = 0
    for r in status:
        if int(r["batch"]) == args.batch and r["status"] == "extracted":
            r.update(status="qc_done", qc_by=args.by, qc_on=today)
            n += 1
    write_csv(STATUS, status, STATUS_COLUMNS)
    print(f"{batch_name(args.batch)}: {n} papers marked as checked by {args.by}")


def cmd_scope(args):
    in_scope = {r["practice_code"] for r in read_csv(VOCAB) if r["scope"] == "in_scope"}
    in_batch = {r["record_id"] for r in read_csv(STATUS)}
    with_pdf = {r["record_id"] for r in read_csv(FETCH_INDEX) if r["status"] == "ok"}
    before = {r["record_id"]: r for r in read_csv(SCOPE_EXCLUDED)}
    today = date.today().isoformat()
    out = []
    for r in read_csv(INCLUDED):
        tags = {p.strip() for p in r["practices"].split(";")} - NOT_A_PRACTICE
        if r["record_id"] in in_batch or not tags or tags & in_scope:
            continue
        old = before.get(r["record_id"], {})
        out.append(
            {
                "record_id": r["record_id"],
                "outcome_folder": r["outcome_folder"],
                "practices": r["practices"],
                "has_pdf": "yes" if r["record_id"] in with_pdf else "no",
                "excluded_on": old.get("excluded_on") or today,
                "zotero_synced": old.get("zotero_synced", ""),
            }
        )
    back = sorted(set(before) - {r["record_id"] for r in out})
    write_csv(SCOPE_EXCLUDED, out, SCOPE_COLUMNS)
    n_pdf = sum(r["has_pdf"] == "yes" for r in out)
    print(f"{len(out)} records out of scope ({n_pdf} with a PDF) -> {SCOPE_EXCLUDED}")
    if back:
        print(f"{len(back)} back in scope since the last run: {', '.join(back)}")


def cmd_merge(args):
    status = read_csv(STATUS)
    batches = sorted(
        {int(r["batch"]) for r in status if args.all or r["status"] == "qc_done"}
    )
    # Sheet -> (columns in first-seen order, rows as dicts). The data sheets
    # must have the same columns in every batch; the check sheets (to_check,
    # problems, dropped) carry only the columns their rows use, so they are
    # joined by column name.
    sheets: dict[str, tuple[list, list]] = {}
    for n in batches:
        path = DIR / batch_name(n) / f"{batch_name(n)}.xlsx"
        if not path.exists():
            print(f"skipped {batch_name(n)}: no workbook")
            continue
        wb = openpyxl.load_workbook(path)
        for ws in wb.worksheets:
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue
            header = ["source", "batch", *rows[0]]
            cols, data = sheets.setdefault(ws.title, (header, []))
            if ws.title in DATA_SHEETS and header != cols:
                sys.exit(
                    f"{path.name} sheet {ws.title}: columns differ from earlier batches"
                )
            cols += [c for c in header if c not in cols]
            data += [
                dict(zip(header, (CC4A_SOURCE, batch_name(n), *row)))
                for row in rows[1:]
            ]
    merged = openpyxl.Workbook()
    merged.remove(merged.active)
    for title, (cols, data) in sheets.items():
        out = merged.create_sheet(title)
        out.append(cols)
        for row in data:
            out.append([row.get(c) for c in cols])
        out.freeze_panes = "C2"
    if not args.no_wb:
        add_wb(merged, {r["record_id"] for r in status if int(r["batch"]) in batches})
    add_usd(merged)
    name = merge_name(batches, not args.no_wb)
    target = DIR / "merges" / f"{name}.xlsx"
    add_for_a_person(merged, target)
    add_readme(merged, name, batches, not args.no_wb)
    target.parent.mkdir(parents=True, exist_ok=True)
    merged.save(target)
    print(f"merged {len(batches)} batches -> {target}")


def person_items():
    """The points in left_for_a_person.md, one per top-level bullet under a
    "## Batch N" heading; sub-bullets join their parent. Lines in brackets
    ("(nothing)", notes on tooling) are not points."""
    if not LEFT_FOR_A_PERSON.exists():
        return []
    items, batch, open_item = [], None, False
    for line in LEFT_FOR_A_PERSON.read_text(encoding="utf-8").splitlines():
        head = re.match(r"## Batch (\d+)", line)
        # A point is a top-level "- " bullet or a numbered "1. " line.
        point = re.match(r"(?:- |\d+\. )(.*)", line)
        if head:
            batch, open_item = int(head.group(1)), False
        elif batch is not None and point and not point.group(1).startswith("("):
            items.append({"batch": batch_name(batch), "issue": point.group(1).strip()})
            open_item = True
        elif batch is not None and re.match(r"\s+(?:- |\d+\. )", line) and open_item:
            # sub-bullets join their parent, never a point of an earlier batch
            items[-1]["issue"] += "\n" + line.strip()
    count: dict[str, int] = {}
    for it in items:
        count[it["batch"]] = count.get(it["batch"], 0) + 1
        it["item_id"] = f"{it['batch'].replace('batch_', 'b')}-{count[it['batch']]:02d}"
        it["record_ids"] = "; ".join(dict.fromkeys(re.findall(r"W\d{5,}", it["issue"])))
    return items


def add_for_a_person(merged, target):
    """The for_a_person tab: the points left for a person, with the decisions
    already typed into the latest earlier merge (or this merge's own file)
    carried over by issue text."""
    items = person_items()
    if not items:
        return
    earlier = sorted(
        (target.parent).glob("merge_*.xlsx"), key=lambda p: p.stat().st_mtime
    )
    kept: dict[str, dict] = {}
    # Newest merge that has the tab: an old merge opened in Excel is newest by
    # time but has no for_a_person tab, and Excel may hold it locked.
    for path in reversed(earlier):
        try:
            wb = openpyxl.load_workbook(path, read_only=True)
        except PermissionError:
            continue
        found = "for_a_person" in wb.sheetnames
        if found:
            rows = list(wb["for_a_person"].iter_rows(values_only=True))
            for row in rows[1:]:
                r = dict(zip(rows[0], row))
                if any(r.get(c) for c in PERSON_DECISION):
                    kept[r["issue"]] = r
        wb.close()
        if found:
            break
    at = (
        merged.sheetnames.index("qc") + 1
        if "qc" in merged.sheetnames
        else len(merged.sheetnames)
    )
    ws = merged.create_sheet("for_a_person", at)
    ws.append(PERSON_COLUMNS)
    for it in items:
        old = kept.get(it["issue"], {})
        ws.append(
            [old.get(c) if c in PERSON_DECISION else it.get(c) for c in PERSON_COLUMNS]
        )
    ws.freeze_panes = "E2"
    for col, width in zip("ABCDEFGH", (10, 11, 26, 100, 30, 12, 12, 40)):
        ws.column_dimensions[col].width = width
    wrap = openpyxl.styles.Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = wrap
    n_kept = sum(it["issue"] in kept for it in items)
    print(f"for_a_person: {len(items)} points ({n_kept} with decisions carried over)")


def add_readme(merged, name, batches, with_wb):
    """A README sheet first: what the workbook is, then for each tab every
    column's meaning and allowed content (catalogues/merge_readme.csv) and
    what this merge holds in it."""
    entries = read_csv(README_DICT)
    ws = merged.create_sheet("README", 0)
    bold = openpyxl.styles.Font(bold=True)
    intro = [
        f"{name}: the CC4A cost, adoption and carbon data, built {date.today().isoformat()} "
        "by py/batch.py merge.",
        "Batches in it: "
        + ", ".join(batch_name(n) for n in batches)
        + (
            " and the 2022 World Bank cost rows (cost_return only)." if with_wb else "."
        ),
        "Column source says where each row comes from: CC4A 2026 (our extraction, with the "
        "paper's page and quote) or WB 2022 (the 2022 World Bank extraction: no quote or page; "
        "replaced by our rows once a batch extracts that paper).",
        "Rules: docs/synthesis/fulltext_extraction_rules.md. Values are as printed in the "
        "papers: nothing is converted or calculated.",
        "Below, for each tab, what every column means and what it may hold; 'In this merge' "
        "counts the filled cells and lists the values when there are few.",
    ]
    for line in intro:
        ws.append([line])
    for title in merged.sheetnames[1:]:
        sheet = merged[title]
        cols = [c.value for c in sheet[1]]
        values = {
            c: [
                r[i]
                for r in sheet.iter_rows(min_row=2, values_only=True)
                if r[i] not in (None, "")
            ]
            for i, c in enumerate(cols)
        }
        ws.append([])
        ws.append([f"Tab {title}: {sheet.max_row - 1} rows"])
        ws.cell(ws.max_row, 1).font = bold
        ws.append(["column", "meaning", "content", "in this merge"])
        for c in range(1, 5):
            ws.cell(ws.max_row, c).font = bold
        known = {e["column"]: e for e in entries if e["tab"] == title}
        # The check tabs carry the data tabs' columns too; those are described
        # once, on the data tabs, and here by an "(other columns)" line.
        inherits = any(c.startswith("(") for c in known)
        for col in cols:
            e = known.get(col)
            if e is None and inherits:
                continue
            if e is None:
                print(f"README: no entry for {title}.{col} in {README_DICT.name}")
                e = {"meaning": "", "content": ""}
            seen = values.get(col, [])
            distinct = sorted({str(v) for v in seen})
            held = f"{len(seen)} filled" + (
                ": " + " | ".join(distinct) if 0 < len(distinct) <= 12 else ""
            )
            ws.append([col, e["meaning"], e["content"], held])
        for e in entries:
            if e["tab"] == title and e["column"].startswith("("):
                ws.append([e["column"], e["meaning"], e["content"], ""])
    for col, width in zip("ABCD", (24, 50, 90, 50)):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows(min_row=1):
        for cell in row:
            cell.alignment = openpyxl.styles.Alignment(wrap_text=True, vertical="top")


def merge_name(batches, with_wb=True):
    """merge_001-002 for batches 1 and 2; runs of consecutive batches as
    first-last, gaps with _ (merge_001-003_005); _no_wb without the WB rows."""
    runs = []
    for n in sorted(batches):
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    parts = [f"{a:03d}" if a == b else f"{a:03d}-{b:03d}" for a, b in runs]
    return "merge_" + "_".join(parts) + ("" if with_wb else "_no_wb")


def add_usd(merged):
    """US dollar columns (py/usd.py) right after value_con in cost_return."""
    if "cost_return" not in merged.sheetnames:
        return
    ws = merged["cost_return"]
    rows = list(ws.iter_rows(values_only=True))
    header = list(rows[0])
    at = header.index("value_con") + 1
    new_header = header[:at] + list(USD_COLUMNS) + header[at:]
    index = merged.sheetnames.index("cost_return")
    merged.remove(ws)
    out = merged.create_sheet("cost_return", index)
    out.append(new_header)
    done = 0
    for values in rows[1:]:
        row = dict(zip(header, values))
        usd = to_usd(row)
        done += usd["value_trt_usd"] is not None or usd["value_con_usd"] is not None
        out.append([usd[c] if c in usd else row.get(c) for c in new_header])
    out.freeze_panes = "C2"
    print(
        f"USD: {done} of {len(rows) - 1} cost_return rows converted (usd_note says why not)"
    )


def add_wb(merged, extracted):
    """The 2022 World Bank cost rows under the batches' cost_return rows."""
    rows, left_out = wb_cost_rows(extracted)
    if "cost_return" not in merged.sheetnames:
        sys.exit("No cost_return sheet in the merged batches to add the WB rows to.")
    ws = merged["cost_return"]
    width = ws.max_column
    for i, name in enumerate(WB_COLUMNS, width + 1):
        ws.cell(row=1, column=i, value=name)
    header = [c.value for c in ws[1]]
    for r in rows:
        ws.append(
            [
                WB_LABEL if h == "source" else WB_SOURCE if h == "batch" else r.get(h)
                for h in header
            ]
        )
    out = merged.create_sheet("wb2022_left_out")
    cols = ("wb_row", "wb_study_id", "record_id", "title", "country", "reason")
    out.append(cols)
    for r in left_out:
        out.append([r.get(c) for c in cols])
    out.freeze_panes = "A2"
    studies = len({r["wb_study_id"] for r in rows})
    print(
        f"added {len(rows)} WB 2022 cost rows from {studies} studies; "
        f"{len(left_out)} WB rows left out -> sheet wb2022_left_out"
    )


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("--size", type=int, default=BATCH_SIZE)
    p.add_argument("--pilot", action="store_true")
    p = sub.add_parser("update")
    p.add_argument("batch", type=int)
    p = sub.add_parser("qc")
    p.add_argument("batch", type=int)
    p.add_argument("--by", required=True)
    sub.add_parser("scope")
    p = sub.add_parser("merge")
    p.add_argument("--all", action="store_true")
    p.add_argument("--no-wb", action="store_true")
    args = ap.parse_args()
    {
        "new": cmd_new,
        "update": cmd_update,
        "qc": cmd_qc,
        "scope": cmd_scope,
        "merge": cmd_merge,
    }[args.cmd](args)


if __name__ == "__main__":
    main()
