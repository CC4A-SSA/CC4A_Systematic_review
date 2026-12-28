# Runbook: one full-text extraction batch

How batches 62 to 83 were run, written down so someone other than Namita can
run the next one the same way. A batch is 30 papers. It takes one Claude
Code session of a few hours, plus checking.

Batches are extracted by Claude Code agents, not by a script calling a
model. The scripts pick the papers, check the agents' work and gather it.
The agents read the PDFs and write the data.

Before you start, read `CLAUDE.md`, `docs/synthesis/CLAUDE.md` and
`docs/synthesis/fulltext_extraction_rules.md` (the rules: what is extracted,
and every judgement call settled so far, by batch). Set `CC4A_SHARED_DIR` in
`.Renviron` (README §3). Only one person runs a batch at a time: OneDrive
does not merge two copies of a file.

## The steps

| # | Step | Who | Writes |
|---|---|---|---|
| 1 | `uv run python py/batch.py new` picks the next 30 papers with a PDF | script | `batch_NNN/papers.csv`, status.csv rows "assigned" |
| 2 | Extract: five extractor agents, six papers each | agents | `batch_NNN/<record_id>.json`, `batch_NNN/reports/ex_A.md` to `ex_E.md` |
| 3 | `uv run python py/check_extraction.py --batch N` | script | `batch_NNN/batch_NNN.xlsx` |
| 4 | Second reader: agents that did not extract the paper read it again | agents | `batch_NNN/qc/<record_id>.json` |
| 5 | Check again (step 3), so the findings are in the workbook | script | `batch_NNN.xlsx` |
| 6 | Resolve: one agent settles every problem and finding | agent | edits the JSONs; `batch_NNN/decisions.md`; a `## Batch N` section in `left_for_a_person.md` |
| 7 | Check again (step 3), then `uv run python py/batch.py update N` | script | `batch_NNN.xlsx`, status.csv |
| 8 | `uv run python py/batch.py merge --all` | script | `merges/merge_001-NNN.xlsx` |
| 9 | `Rscript R/04_fetch/zotero_status.R` | script | papers moved to "1. Extracted" or "2. Rejected" in Zotero |

`merge` needs `--all`: without it only batches marked checked by a person
(`batch.py qc N --by XX`) are merged, which today is batches 1 and 2.

All paths below are inside the shared folder: `extractions/fulltext/` for
the batches, `outputs/04_fulltext/pdf/` for the PDFs.

## Prompts

Open Claude Code at the repo root and give it these, one step at a time.
Replace `NNN` and `N`. Read what each step reports before going on.

### Step 2: extract

```
Run the extraction for batch NNN (extractions/fulltext/batch_NNN/papers.csv,
in the shared folder), the way batches 62 to 83 were run.

Read CLAUDE.md, docs/synthesis/CLAUDE.md and
docs/synthesis/fulltext_extraction_rules.md first, all of it, including every
"Settled" block: they are the precedents.

Split the 30 papers into five groups of six and give each to its own agent
(extractors A to E). Each extractor, for each paper:
- reads the PDF (outputs/04_fulltext/pdf/<record_id>.pdf) as page text with
  `uv run python py/page_text.py <record_id> all`, and looks at the page
  images for tables and figures;
- screens it (rules section 2) and, if included, extracts every value for
  cost_return, adoption and carbon, plus locations and sampling (section 3);
- copies every quote from the page text, never retypes it; gives the PDF
  page (page 1 = first page of the file);
- writes batch_NNN/<record_id>.json in the format of section 5, with
  rules_version set to the latest version in the rules' Versions table;
- writes its judgement calls, paper by paper, with the batch whose rule it
  followed, to batch_NNN/reports/ex_<letter>.md.

Do not edit any other batch. Then run
`uv run python py/check_extraction.py --batch N` and tell me the counts.
```

### Step 4: second reader

```
Second reading of batch NNN. Give each paper that was included, and a
sample of the excluded ones, to an agent that did not extract it. Each reads
the PDF and the paper's JSON against docs/synthesis/fulltext_extraction_rules.md
and writes batch_NNN/qc/<record_id>.json in the format batch 83's qc files
use:
  record_id, checked_by "qc_agent", verdict (ok | minor_fixes |
  wrong_decision), decision_ok (true/false), decision_note, summary,
  rows_checked {cost_return, adoption, carbon},
  issues: [{table, row (counted from 0), field, extracted, should_be, page,
            why, severity: error | query}],
  missed: [{table, page, locator, what}]
It reports; it does not edit the paper's JSON. Then run
`uv run python py/check_extraction.py --batch N`.
```

### Step 6: resolve

```
Resolve batch NNN, as batches 62 to 83 were resolved. Go through every row
on the problems sheet of batch_NNN/batch_NNN.xlsx and every finding on its
qc sheet. For each: check the PDF, then fix the row in the paper's JSON, keep
it as extracted, or drop it (set "dropped" to the reason; never delete a
row). Rows with person_checked set were confirmed by a person: leave them.
Write each decision, with the precedent batch it follows, to
batch_NNN/decisions.md (batch 83's file is the model). Put what you cannot
settle in a "## Batch N" section of extractions/fulltext/left_for_a_person.md.
A new general rule goes into the "Settled" blocks of
fulltext_extraction_rules.md, dated, naming the paper that raised it.
Back up every JSON before you change it. Then rerun the checks and
`uv run python py/batch.py update N`, and tell me what is left.
```

## Checks before you trust a batch

- The checker's summary at step 7: no `quote_not_found` left, and every
  other problem either fixed or explained in `decisions.md`.
- Open two or three papers and compare a few rows with the PDF yourself.
- Compare the first batch you run with batch 83's folder: the same files,
  the same kind of notes, about the same share of papers included.

## After the batches: QC by a person

`py/nj_qc_sheet.py` builds the QC workbooks from the latest merge (one per
kind: `problems`, `qc`, `to_check`), and `py/nj_qc_apply.py` writes the
decisions typed into them back into the JSONs. Both are described in the
README's tour of `py/`.
