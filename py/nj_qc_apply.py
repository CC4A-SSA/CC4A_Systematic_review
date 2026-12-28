"""Apply a person's QC decisions to the extraction files.

What it does: reads the yellow columns of the QC workbooks made by
  py/nj_qc_sheet.py (nj_decision, nj_value, nj_note) and writes each decision
  into the paper's extraction file, so a later check or merge cannot lose it:
    keep  the row is right: person_checked is set on the row. A row a person
          has checked stays in the data even when its quote is not found, and
          leaves the problems and to_check tabs (py/check_extraction.py).
    fix   each "column = value" in nj_value is written to the row (a bare
          value goes in the kind's default column); the old value goes in the
          row's note in [brackets] with the date, and person_checked is set.
    drop  the row gets a dropped reason; it stays in the file, out of the data.
    add   (qc, missed values only) logged as waiting for an extraction agent.
  On the paper itself (table paper or decision) only keep and fix apply.
  Each decision is applied once and logged in merges/nj_qc_log.csv with the
  old and new value; a decision already in the log is skipped, so a part-done
  workbook can be handed back again and again. Every paper file is copied to
  batch_NNN/nj_qc_before/ before its first change. Afterwards the batches
  touched are checked again (py/check_extraction.py --batch N), status.csv is
  updated and the merge rebuilt (py/batch.py update, merge --all).
Reads: extractions/fulltext/merges/nj_qc_<kind>_<range>.xlsx
       extractions/fulltext/merges/nj_qc_log.csv
       extractions/fulltext/batch_NNN/<record_id>.json
Writes: extractions/fulltext/batch_NNN/<record_id>.json (the decisions)
        extractions/fulltext/batch_NNN/nj_qc_before/<record_id>.json (copy)
        extractions/fulltext/merges/nj_qc_log.csv (appended)
        and, through the rebuild, batch_NNN.xlsx, status.csv, merge_*.xlsx
Flags: --dry          list what would change, write nothing
       --no-rebuild   write the decisions, skip the check and merge
       files          QC workbook names in the merges folder (default: all)

Run with:
  uv run python py/nj_qc_apply.py --dry
  uv run python py/nj_qc_apply.py
"""

import argparse
import collections
import csv
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import openpyxl

from check_extraction import COST_COLUMNS, PROVENANCE, TABLE_COLUMNS, VALUE_FIELDS
from nj_qc_sheet import (KINDS, LOG, LOG_COLUMNS, MERGES, TABLES, item_of, key_of,
                         decided_keys, target)
from paths import EXTRACT_BATCHES, ROOT

# Who checked; goes in person_checked and the note.
CHECKER = "NJ"
TODAY = date.today().isoformat()
# What a column = value line may name on a data row, beyond the columns the
# row already has.
ALLOWED = {t: set(TABLE_COLUMNS[t]) | set(PROVENANCE) | {"dropped"} for t in TABLES}
ALLOWED["cost_return"] |= set(COST_COLUMNS)
EMPTY = {"empty", "none", "null", "(empty)"}


def style_of(raw):
    """How a paper file is written (indent, escaped unicode, final newline), so
    a rewrite changes only the decided fields."""
    return {"indent": 1 if raw.startswith('{\n "') else 2,
            "ensure_ascii": "\\u" in raw, "end": "\n" if raw.endswith("\n") else ""}


def read_sheet(path):
    kind = re.match(r"nj_qc_(problems|qc|to_check)_", path.name).group(1)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[kind]
    rows = ws.iter_rows(values_only=True)
    head = list(next(rows))
    out = []
    for n, r in enumerate(rows, 2):
        d = dict(zip(head, r))
        if d.get("nj_decision") not in (None, ""):
            d["_line"] = n
            out.append(d)
    wb.close()
    return kind, out


def parse_value(text, default):
    """nj_value as [(column, value)]: "col = v; col2 = v2", or a bare value
    for the default column."""
    text = str(text if text is not None else "").strip()
    if not text:
        return []
    parts = [p.strip() for p in text.split(";") if p.strip()]
    if all(re.match(r"^[a-z_][a-z0-9_]*\s*=", p) for p in parts):
        out = []
        for p in parts:
            col, _, v = p.partition("=")
            v = v.strip()
            out.append((col.strip(), None if v.lower() in EMPTY else v))
        return out
    return [(default, text)]


def default_column(kind, d, rec):
    if kind == "qc":
        f = str(d.get("field") or "")
        return f if isinstance(rec, dict) and f in rec else None
    table = d.get("table")
    return VALUE_FIELDS[table][0] if table in VALUE_FIELDS else None


def add_note(rec, text, field="note"):
    old = rec.get(field) or ""
    rec[field] = f"{old} [{text}]".strip()


def mark_checked(rec, text):
    old = rec.get("person_checked") or ""
    if text in old.split(" | "):
        return
    rec["person_checked"] = f"{old} | {text}" if old else text


def plan(kind, d, ex, file_name):
    """What one decision does: (changes to make as a function, log rows, error)."""
    decision = str(d["nj_decision"]).strip().lower()
    note = str(d.get("nj_note") or "").strip()
    table, row = d.get("table"), d.get("row")
    base = {"kind": kind, "batch": d.get("batch"), "record_id": d.get("record_id"),
            "table": table or "", "row": key_of(kind, d)[4], "item": item_of(kind, d),
            "decision": decision, "note": note, "applied_on": TODAY, "file": file_name}
    if decision not in KINDS[kind]["options"]:
        return None, [], f"decision {decision!r} is not one of {KINDS[kind]['options']}"
    if decision == "add":
        if d.get("kind") != "missed":
            return None, [], "add is only for a missed value"
        return (lambda: None), [base | {"column": "", "old": "", "new": "to extract"}], None
    if ex is None:
        return None, [], "the paper's extraction file is not there"
    rec = target(ex, table, row)
    if rec is None:
        return None, [], f"{table} row {row} is not in the file"
    if rec == "table" or (kind == "qc" and d.get("kind") == "missed"):
        if decision != "keep":
            return None, [], "a finding on a whole table or a missed value takes keep (or add); " \
                             "fix the rows one by one"
        return (lambda: None), [base | {"column": "", "old": "", "new": ""}], None
    paper = rec is ex or table == "sampling"
    data_row = table in TABLES
    who = f"{CHECKER} {TODAY}"
    if data_row and rec.get("dropped") and decision != "drop":
        return None, [], f"the row is already dropped ({str(rec['dropped'])[:80]}); " \
                         "to bring it back, say so to Claude"

    if decision == "drop":
        if not data_row:
            return None, [], "only a data row can be dropped; to exclude the paper use " \
                             "fix with decision = exclude; exclude_reason = ..."
        reason = f"{who} QC: {note or 'dropped at person QC'}"

        def do():
            rec["dropped"] = reason
        return do, [base | {"column": "dropped", "old": rec.get("dropped") or "", "new": reason}], None

    if decision == "keep":
        def do():
            if data_row:
                mark_checked(rec, f"{who}: kept" + (f"; {note}" if note else ""))
        return do, [base | {"column": "", "old": "", "new": ""}], None

    # fix
    changes = parse_value(d.get("nj_value"), default_column(kind, d, rec))
    if not changes:
        return None, [], "fix needs nj_value"
    for col, _ in changes:
        if col is None:
            return None, [], "a bare nj_value needs a finding on one column; write column = value"
        if data_row and col not in rec and col not in ALLOWED[table]:
            return None, [], f"{col!r} is not a column of {table}"
        if paper and col not in rec:
            return None, [], f"{col!r} is not a field of the paper's {table or 'file'}"
    logs = [base | {"column": c, "old": "" if rec.get(c) is None else str(rec.get(c)),
                    "new": "" if v is None else v} for c, v in changes]

    def do():
        said = "; ".join(f"{c} {rec.get(c)!r} -> {v!r}" for c, v in changes)
        for c, v in changes:
            rec[c] = v
        text = f"{who} QC: {said}" + (f"; {note}" if note else "")
        if data_row:
            add_note(rec, text)
            mark_checked(rec, f"{who}: fixed")
        elif table == "locations":
            add_note(rec, text)
        else:
            add_note(ex, text, "notes")
    return do, logs, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="QC workbook names in the merges folder")
    ap.add_argument("--dry", action="store_true", help="list what would change, write nothing")
    ap.add_argument("--no-rebuild", action="store_true", help="skip the check and merge")
    args = ap.parse_args()
    paths = [MERGES / f for f in args.files] if args.files else \
        sorted(MERGES.glob("nj_qc_*_*.xlsx"))
    done = decided_keys()
    papers, styles, touched, logs, errors = {}, {}, set(), [], []
    counts = collections.Counter()
    for path in paths:
        try:
            kind, rows = read_sheet(path)
        except PermissionError:
            sys.exit(f"{path.name} is open in Excel with unsaved changes or locked; save and close it.")
        for d in rows:
            if key_of(kind, d) in done:
                counts["already applied"] += 1
                continue
            batch, rid = str(d.get("batch") or ""), str(d.get("record_id") or "")
            if (batch, rid) not in papers:
                f = EXTRACT_BATCHES / batch / f"{rid}.json"
                raw = f.read_text(encoding="utf-8") if f.exists() else None
                papers[(batch, rid)] = json.loads(raw) if raw else None
                styles[(batch, rid)] = style_of(raw or "")
            do, log, err = plan(kind, d, papers[(batch, rid)], path.name)
            if err:
                errors.append(f"{path.name} line {d['_line']} ({rid} {d.get('table')} "
                              f"row {d.get('row')}): {err}")
                continue
            if not args.dry:
                do()
            done.add(key_of(kind, d))
            logs += log
            touched.add((batch, rid))
            counts[f"{kind} {d['nj_decision']}"] += 1

    for k, n in sorted(counts.items()):
        print(f"{k}: {n}")
    for e in errors:
        print("NOT APPLIED", e)
    adds = [r for r in logs if r["new"] == "to extract"]
    if adds:
        print(f"{len(adds)} missed values to extract (logged as 'to extract'):")
        for r in adds:
            print(f"  {r['batch']} {r['record_id']}: {r['item'][:80]}")
    if args.dry:
        print("dry run: nothing written")
        return
    if not logs:
        print("nothing new to apply")
        return

    for batch, rid in sorted(touched):
        f = EXTRACT_BATCHES / batch / f"{rid}.json"
        before = EXTRACT_BATCHES / batch / "nj_qc_before" / f"{rid}.json"
        if not before.exists():
            before.parent.mkdir(exist_ok=True)
            shutil.copy2(f, before)
        s = styles[(batch, rid)]
        f.write_text(json.dumps(papers[(batch, rid)], ensure_ascii=s["ensure_ascii"],
                                indent=s["indent"]) + s["end"], encoding="utf-8")
    new = not LOG.exists()
    with LOG.open("a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, LOG_COLUMNS)
        if new:
            w.writeheader()
        w.writerows(logs)
    print(f"{len(logs)} decisions logged in {LOG.name}; {len(touched)} paper files written")

    if args.no_rebuild:
        return
    batches = sorted({int(b.split("_")[1]) for b, _ in touched})
    py = [sys.executable]
    for n in batches:
        subprocess.run(py + [str(ROOT / "py" / "check_extraction.py"), "--batch", str(n)],
                       check=True, stdout=subprocess.DEVNULL)
        subprocess.run(py + [str(ROOT / "py" / "batch.py"), "update", str(n)], check=True,
                       stdout=subprocess.DEVNULL)
    subprocess.run(py + [str(ROOT / "py" / "batch.py"), "merge", "--all"], check=True)
    print(f"checked again: batches {', '.join(map(str, batches))}; merge rebuilt")


if __name__ == "__main__":
    main()
