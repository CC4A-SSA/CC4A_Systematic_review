# CC4A: evidence synthesis for carbon crediting practices in Africa

Carbon Credits 4 Adaptation (CC4A), Activity 2 of INV-089367, needs to know
for every practice it might finance: how much it raises yield in a normal
year, how much loss it avoids when drought, heat or flood hits, what it
costs, and how widely it is already used. This repository is the machinery
that reads that evidence out of the literature, checks it, and hands it on
as tables: practice recipes and a loss matrix for the geospatial engine, and
a cost table, adoption tables and a benefit sharing table for Chun Song's net
economic benefit analysis.

**The protocol is `docs/synthesis/`**, the handover pack Pete Steward wrote,
plus an addendum for Chun's requirements. Start with `docs/protocol.md`,
which indexes it. Section 1 below explains how the review runs, in plain
terms. The pipeline is being moved to the protocol in phases (§10); until
then, parts of sections 2 to 9 describe the first design, which covered costs
and adoption only.

**Where the review is**: the progress report,
https://cc4a-ssa.github.io/CC4A_Systematic_review/docs/reports/progress_report.html
(the 2022 World Bank data, the OpenAlex search, the screening with its PRISMA
diagrams and QC, and the next steps). Rebuild it with
`Rscript R/progress_report/render_progress_report.R`.

Contact: Namita Joshi, Alliance Bioversity International and CIAT
(n.joshi@cgiar.org). Namita leads the synthesis; this repository is the copy
of record for the protocol.

## Contents

1. [How the review runs](#1-how-the-review-runs)
2. [The seven steps](#2-the-seven-steps)
3. [What the repository carries](#3-what-the-repository-carries)
4. [A tour of the scripts](#4-a-tour-of-the-scripts)
5. [The extraction schema](#5-the-extraction-schema)
6. [Keywords and search strategy](#6-keywords-and-search-strategy)
7. [Installation and keys](#7-installation-and-keys)
8. [How to run it](#8-how-to-run-it)
9. [Output map](#9-output-map)
10. [Current state](#10-current-state)
11. [Extending it](#11-extending-it)
12. [House rules](#12-house-rules)

## 1. How the review runs

The whole review in one section: what we look for, the route a paper takes
from search to table, who does what, and what is automated today. The detail
behind each part is in the protocol file named in brackets.

### 1.1 Four questions, four searches

The review asks four questions. Each has its own search, its own literature
and its own screening funnel, and they run at the same time.

| Stream | Question | Main sources | Lands in |
|---|---|---|---|
| 1. Practice evidence | For each practice: how much does it raise yield in a normal year, how much loss does it avoid in a drought, heat or flood season, how does it work, what does it cost, how long does it last? | ERA, meta-analyses, field trials, project evaluations, grey literature | Practice recipes; cost table; benefit sharing (`03` §1) |
| 2. Long term trials and datasets | Which trials and datasets ran the practice across years that include bad seasons, so avoided loss can be measured rather than assumed? | ERA's multi-season studies, CGIAR and national long term trials, trial networks | Dataset register (`03` §2) |
| 3. The loss matrix | Without any practice: how much production is lost at moderate, severe and extreme drought, heat or flood, per crop and livestock system? | Managed stress trials, yield and weather studies, crop assessments after droughts | Loss matrix (`03` §3) |
| 4. Adoption | How widely is each practice used, what makes farmers adopt it, how do they respond to payments, and what share of carbon income reaches them? | Household surveys (LSMS-ISA), adoption studies, choice experiments, project and carbon project documents | Adoption, adoption driver and benefit sharing tables (`03` §4, `10`) |

The thirteen practices in scope, their definitions and their boundaries are
in `01-practice-definitions.md`, and as a table the scripts read in
`catalogues/vocab_practices.csv`. Three pilots go first: biochar, AWD rice and
rotational grazing.

### 1.2 The route a paper takes

Every practice goes through the same stages. "AI" means a model run from this
repository, or an AI session following `docs/synthesis/CLAUDE.md`, with every
call logged.

| # | Stage | What happens | Who | Output |
|---|---|---|---|---|
| 0 | Set up the practice | Read its definition (`01`). Build a known includes set: the seed papers plus ERA's trials for it. Test each search string: hit counts, and it must find at least 90% of the known includes | Namita | Tested strings; known includes set |
| 1 | Search | Sources in order: ERA first (it already holds treatment and control means with coordinates), then meta-analyses (to harvest their primary studies), then the database strings per stream, then grey literature and carbon project documents, then citation chasing from the best studies. Every search is logged with its exact string, date and hit count so anyone can rerun it | AI, with Namita choosing sources | Search log; raw records |
| 2 | Remove duplicates | One row per study. Companion papers and the ERA record of the same trial share one `trial_id`, so a trial is never counted twice | Code | Deduplicated records |
| 3 | Screen titles and abstracts | Calibration first: Namita and a second screener each screen the first 100 records; AI screening only becomes routine once they agree (kappa of at least 0.7) and the AI keeps at least 95% of the known includes. Then two independently prompted AI screens. Anything either includes, and every disagreement, goes to Namita. She also checks 150 records both screens excluded | AI twice, Namita decides | Screening log with reasons |
| 4 | Screen full texts | Read the paper; include, or exclude with a reason from the fixed list (not the practice, no comparator, pot trial only, method paper, and so on) | Namita | PRISMA style counts per practice |
| 5 | Extract | The AI fills the extraction template (`extraction_template.xlsx`): one row per study, site season, effect, cost and so on. Every number carries the verbatim text and the page, table or figure it came from. Treatment and control results are taken separately for bad and normal seasons, with coordinates and dates. Null and negative results are kept | AI, Namita spot checks and signs off each batch | Filled template, `quote` rows |
| 6 | Verify | A separate AI session, ideally a different model, that never saw the extraction. Check A: does the quoted text exist where it says? Check B: does it actually support the claim (right arm, right season, right unit)? Check C: read the key numbers blind and compare. Known errors are planted to measure how many the verifier catches. Failures are logged and sent back, never quietly fixed | AI verifier; adjudicator settles disputes; Pete or a reviewer audits 10% | `verification` rows; error rates |
| 7 | Classify seasons | S5 labels each site season as normal, moderate, severe or extreme from its coordinates and dates, against the hazard maps. Extraction never does this | S5 | Classified site seasons |
| 8 | Estimate and grade | S5's pre-specified model turns the season means into buffering and production coefficients. Namita proposes the evidence tier and the mechanism; the reviewer confirms | S5, Namita | Coefficients; proposed tiers |
| 9 | Review and publish | A named reviewer who did not write the recipe signs off its logic. The recipe, loss matrix and tables are released | Reviewer | Practice recipes and tables |

Stages 0 to 6 are the synthesis. Stages 7 to 9 are shared with S5 and the
reviewers. Streams 1 and 3 use all of them. Stream 2 is worked by hand from
ERA and the trial archives rather than by keyword search, and its site lists
go to S5 before any data are requested. Stream 4 stops at stage 6: adoption,
driver and benefit sharing rows need no season classification.


## 2. The seven steps

| Step | Folder | What happens |
|---|---|---|
| 1 | `R/01_search` | Each practice in `docs/synthesis/key-words.xlsx` is searched once per outcome block (practice AND geography AND outcome), in titles and abstracts, inside the publication window. Hits are counted for every combination, records downloaded, and each record checked against the references already screened in the 2022 World Bank NbS extraction. Each row remembers which search found it. |
| 2 | `R/02_dedup` | The result set collapses to one row per study. DOIs settle most of it; a fuzzy title comparison catches the rest. Rows that lose are not deleted, they are registered with the reason. |
| 3 | `R/03_screen` | A model reads title and abstract and answers whether the study is worth downloading: does it carry a number, is the subject an adaptation practice, is it set in Africa, is it inside the window. Code then audits the answer and sends the doubtful cases to a person. |
| 4 | `R/04_fetch` | Full text, chased through Unpaywall, then the DOI, then the publisher, and put into the shared Zotero library by practice and outcome. Downloads are inspected before they are trusted, because a login page saved as a PDF is still a PDF. |
| 5 | `R/05_extract` | A model reads the paper and returns parameter rows in the paper's own words: the number, the unit as written, the page, the sentence. Code then looks for each sentence on the page it was attributed to. Anything it cannot find is discarded. |
| 6 | `R/06_harmonise` | Verified rows are mapped onto the controlled vocabularies and the units are made comparable. Lookup tables do most of it, a cache does the rest, and one batched model call handles the remainder. |
| 7 | `R/07_publish` | The Excel parameter database in schema order, a provenance sheet, a sheet of rows worth a second look, the bill for the run, and the score against the gold set. |

A diagram of this belongs in `docs/workflow_diagram.md`, which currently holds
the same seven steps as a sketch.

What the protocol changes, step by step:

| Step | Change | Protocol |
|---|---|---|
| 1 | ERA first, then databases; grey literature and carbon project documents taken in by hand; strings per stream | `synthesis/03` |
| 3 | Two independent model screens, kappa of at least 0.7 before screening goes routine, recall of at least 95% on a known includes set, a sample of double exclusions checked by a person | `synthesis/03` §0 |
| 5 | Linked tables (source, study, site season, effect, cost, quote) instead of one flat row per parameter; cell means by season with coordinates and dates | `synthesis/02` |
| new | Verification: does the quote exist, does it support the claim, blind re-extraction of key numbers, planted errors; failures logged, never silently fixed | `synthesis/04` |
| 6 | No currency conversion. Currency and price year are recorded as reported; Chun converts | `synthesis/00` D5 |
| 7 | Exports the filled extraction template, which Chun reads directly, and draft recipes | `synthesis/10` §4 |

## 3. What the repository carries

The repository carries scripts and the small tables those scripts read. It
carries no papers, no run output and no credentials.

| Here | Not here |
|---|---|
| `R/`, every script | Downloaded full texts, which land in `outputs/04_fulltext/pdf/` |
| `catalogues/`, the vocabularies, keyword list, gold set and decision cache | Everything under `outputs/`, git ignored and rebuilt by the scripts |
| `extractions/fulltext_pilot/` and `fulltext_v02/`, the pilot and the five 2022 papers | `extractions/fulltext/`, the extraction batches, their workbooks and `status.csv` |
| `docs/protocol.md` and `docs/synthesis/`, the review protocol | `catalogues/search_raw.csv`, the raw result set, rebuilt by step 1 |
| `CLAUDE.md` and `.claude/`, notes for AI coding sessions | API keys, which live in `.Renviron` and are git ignored |

Layout is settled in one file, `R/00_shared/paths.R` (and `py/paths.py` for
the Python scripts). Scripts locate the repository root from their own
position using `rprojroot`, so the clone can sit anywhere and no script has
to change directory to work.

**The files that are not in git live in the team's shared folder**, "Cost,
Adoption & Credit systematic review" under Technical Development in the
project's OneDrive (Alliance - AgLED - Gates Carbon Credits for Adaptation):
`outputs/` (search, screening, the PDFs, logs) and `extractions/fulltext/`
(the batches). Sync that folder to your computer, then give its local path in
`.Renviron`:

```
CC4A_SHARED_DIR="C:/Users/<you>/OneDrive - CGIAR/.../Technical Development/Cost, Adoption & Credit systematic review"
```

R and Python both read it; restart R after setting it. Unset, the scripts use
`outputs/` and `extractions/fulltext/` inside the clone. `CC4A_OUT_DIR`, if
set, still overrides where `outputs/` goes. Two people should not run the same
batch at once: OneDrive keeps both copies of a file written twice, it does not
merge them.

## 4. A tour of the scripts

### R/00_shared

| Script | What it is |
|---|---|
| `paths.R` | Every folder and every file the pipeline touches, named once. Also the publication window (`YEAR_MIN`, `YEAR_MAX`) and the list of African country codes, since both are scope decisions rather than code. Creates the output folders the first time it is sourced. Every other script begins by sourcing it. |
| `utils.R` | The shared plumbing: timestamped logging, flag parsing, a single HTTP fetcher that carries the delay and the retry logic, CSV reading and writing that never guesses a column type, and one canonical way to normalise a DOI or a title before comparing it. |
| `vocab_cache.R` | A memory of every mapping from a verbatim extract to a controlled value. Reruns of step 6 therefore reproduce themselves and cost almost nothing. Each entry is stamped with a fingerprint of the option list it was chosen from, so enlarging a vocabulary expires exactly the decisions it invalidates and leaves the others standing. Corrections made by hand in the cache file are respected. |
| `build_template.R` | Builds `docs/synthesis/extraction_template.xlsx` from the schema CSV: one sheet per table, required fields highlighted, each field's description as a header comment, a drop-down on every enum. Rerun after any change to the schema. `--dry` lists the tables. |
| `install_packages.R` | Installs what the pipeline needs. Run once after cloning. |

### R/01_search

| Script | What it is |
|---|---|
| `openalex_search.R` | Reads the search blocks from `docs/synthesis/key-words.xlsx` (one geography row, outcome rows `outcome1`, `outcome2` ..., one row per practice) and runs practice AND geography AND outcome for every practice and outcome, matched in titles and abstracts with the year window applied server side. Quotes any multi-word term left bare, because OpenAlex reads bare words separately (`carbon credit OR ...` matched 4.6 million works). Walks results with a cursor, rebuilds each abstract, and checks every record against the `Refs` sheet of the 2022 World Bank extraction by DOI, then by title. Writes `outputs/01_search/search_summary.xlsx`: hits and new records per practice x outcome. Picks up where it left off. `--dry` counts hits without downloading, `--practice=` and `--outcome=` narrow the run, `--skip-flagged` drops practices flagged NOT MOVING FORWARD, `--limit=` keeps a trial small. |
| `fill_abstracts.R` | Finds abstracts for the records OpenAlex has none for, so they are not screened on their title alone. Free sources, in order: Europe PMC and Semantic Scholar by DOI, Crossref, the publisher's page the DOI resolves to (its abstract tags; Elsevier refuses automated requests and is skipped), and an exact title match for records without a DOI. Every lookup is recorded in `outputs/01_search/abstract_lookup.csv`, so a rerun tries only what is left, and the search reapplies what was found. `--source=` runs one source, `--limit=` keeps a trial small, `--retry` tries failed lookups again. Then `screen_scope.R --refresh-filled` screens the records that gained an abstract. |

### R/02_dedup

| Script | What it is |
|---|---|
| `dedup_results.R` | DOIs first, then a Jaro-Winkler comparison of titles for rows with no DOI or a disagreeing one. Comparison is blocked by year and first author, which keeps it affordable on a large set. Where two rows describe one study the survivor is chosen by rule: a DOI beats no DOI, an open access link beats none, a longer abstract beats a shorter one. `--threshold=` moves the title distance, `--report` writes the register without touching anything else. |

### R/03_screen

| Script | What it is |
|---|---|
| `screen_scope.R` | The abstract level decision. Returns a verdict of in, out or unsure, a reason, the criterion that failed, the phrase evidencing a cost or adoption figure, the phrase naming the country, a guess at the practice, and a confidence. Picks up where it left off. `--limit=` for a trial, `--shard=k/n` to run in parallel, `--reask=` to revisit a named list, `--dry` to price it first. `--rescreen=<csv>` screens a listed set of records again (as when shaded perennials came into scope), keeping their QC columns. |
| `screen_rules.R` | The audit over those verdicts. Publication year and the Africa check are settled here from the record metadata rather than by the model, which is what makes the window cheap to move: two numbers in `paths.R` and a rerun, with no abstract read twice. A verdict of in whose quoted phrase contains no digit drops to unsure, as does anything the model marked low confidence, and a one word reason goes on the list to be asked again. Entries in `catalogues/screen_overrides.csv` override both the model and the rules. Writes the manual review queue. |
| `tag_practices.R` | Puts every searched record under the defined practices of `catalogues/vocab_practices.csv` whose synonyms its title or abstract names, so counts follow the practices the review defines rather than the 15 broader search keyword groups the screening model saw. Rules only, no cost; capitalised synonyms (AWD, SRI) match case-sensitively, and hay, supplementation and shade trees count only next to a livestock term. Writes `outputs/03_screen/record_practices.csv`, read by the progress report. Rerun after a new search or a synonym change. |
| `classify_practices.R` | The practice check. The included records that name no defined practice are checked again by a GPT model against each practice's definition and exclusions; code keeps those fitting an in scope practice and excludes the rest. Writes `outputs/03_screen/practice_check.csv`, which the progress report applies (a person's QC include stands). `--dry` prices it, `--limit=` for a test, `--max-usd=` caps the spend (default US$3), `--all-included` checks every included record. Picks up where it left off. |

### R/04_fetch

| Script | What it is |
|---|---|
| `list_included.R` | Lists the included records (a person's QC decision overrides the model's; the practice check's exclusions are dropped) with their defined practices and one outcome folder each: Adoption, Costs, returns and incentives, Carbon finance, Multiple outcomes (two or more) or Outcome unclear, from what the screening model read in the abstract. Writes `outputs/04_fulltext/included_records.csv`. |
| `fetch_fulltext.R` | Gets the free full texts of the included records: the open access locations Unpaywall reports for the DOI, the open access URL the search already carried, the DOI itself, then the PDF link the publisher's page declares. A download survives only if the magic bytes say PDF, `pdftools` can open it, it holds real text rather than scanned images, and it runs past a single page. Needs `UNPAYWALL_EMAIL`. `--retry` revisits failures, `--limit=` for a test, `--dry` counts. Picks up where it left off. |
| `zotero_upload.R` | Puts the included records into the shared Zotero group (`ZOTERO_API_KEY`, `ZOTERO_GROUP_ID`) as one item each, in folders CC4A included full text / practice / outcome folder, and uploads the PDFs found. Items still without a PDF are tagged `cc4a_no_pdf_yet` for Zotero desktop's Find Available PDFs and then a person. Keeps `outputs/04_fulltext/zotero_items.csv`, so nothing is added twice. `--dry` prints the folders, `--limit=` for a test, `--pdfs-only` uploads new PDFs only, `--retag` rewrites the `practice:` tags of items already uploaded after a practice is renamed or changes scope. |
| `zotero_status.R` | Shows the full text status in Zotero: each outcome folder gets "1. Extracted" and "2. Rejected", and each paper moves into one as soon as it is extracted, tagged with its batch and, if rejected, the reason. Records never extracted because all their practices are out of scope (`scope_excluded.csv`) go to "2. Rejected" too. `--dry` sends nothing, `--all` resyncs after a decision changes. |

### R/05_extract

| Script | What it is |
|---|---|
| `extract_verbatim.R` | Handles one paper. The page tagged text goes out once, and each parameter family (cost, adoption, carbon share) is asked about after it, so the provider's cache carries the document and the several calls cost barely more than one. Answers come back with a page and a sentence attached, and code then hunts for that sentence: on the cited page, elsewhere in the paper, or nowhere. The last case is thrown out and survives only in the audit file. A list of figures that can never be a parameter (a programme budget, an exchange rate, a yield) is enforced in code. The untouched model response is saved per record, so a disappointing run can be diagnosed without being paid for twice. |
| `run_corpus.R` | Drives the extractor across the corpus, taking only records that passed screening and yielded readable text. `--dry` measures real page sizes and prices the run before any of it is spent, `--practice=` narrows it, `--limit=` trials it, `--redo` forces a repeat. A broken PDF is caught and logged rather than allowed to end the run. |

### py/ (full-text extraction)

Full texts are extracted by Claude Code agents following `docs/synthesis/fulltext_extraction_rules.md`, one JSON per paper under `extractions/<round>/`. These scripts support that work; run them with `uv run python py/<script>.py`.

| Script | What it is |
|---|---|
| `paths.py` | Where the scripts find the files not in git: the shared folder named by `CC4A_SHARED_DIR` (from the environment or `.Renviron`), or the clone when it is unset. Imported by the other scripts. |
| `select_pilot.py` | Chooses the pilot papers: papers with a PDF, spread over the outcome folders and the defined practices, seeded so the same run gives the same papers. Writes `extractions/fulltext_pilot/pilot_papers.csv`. |
| `page_text.py` | Prints the text of PDF pages, so quotes are copied from the text layer, never retyped. |
| `check_extraction.py` | Checks every extracted row: the quote is on its page, every number is in its quote, a table value is its cell's first number, and (rules 0.2 on) each cost and return column holds an allowed value. Gathers the round into one workbook with a problems sheet and a sheet of figure values for a person to check. A row a person has checked (`person_checked`) stays in the data and off both sheets. `--out` names the workbook; `--batch N` checks batch N in the shared folder and writes `batch_NNN.xlsx`. Rows whose practices are all out of scope go to a second workbook, `<name>_out_of_scope.xlsx`. A second reader's findings (`qc/<id>.json`) go on a qc sheet. |
| `batch.py` | Runs the extraction 30 papers at a time: `new` picks the next batch (Costs folder first) after checking the practice codes against the register, `update` logs a batch's results in `extractions/fulltext/status.csv`, `qc` marks a batch checked, `scope` lists the included records whose practices are all out of scope, `merge` stacks the checked batches' workbooks into one workbook for the economics team, named by the batches it holds (`extractions/fulltext/merges/merge_001-002.xlsx`; later `merge_001-050.xlsx`), with the 2022 World Bank cost rows added to `cost_return` (batch `wb2022`; `--no-wb` leaves them out). |
| `nj_qc_sheet.py` | Builds a QC workbook for a person from the latest merge, one per kind: `--kind problems` (rows that failed a check), `qc` (the second reader's findings, each with what the row holds now, whether the resolver applied it, and what the resolver wrote in `decisions.md`) or `to_check` (values read off a figure). Yellow decision columns with a dropdown; items already decided are left out; an existing workbook is never overwritten. `--dry` counts only. |
| `nj_qc_apply.py` | Writes a person's QC decisions from those workbooks into the papers' extraction files (keep and fix set `person_checked`, a fix keeps the old value in the note, drop sets `dropped`), logs each in `merges/nj_qc_log.csv` so it is applied once, copies each file to `nj_qc_before/` first, then checks the batches again and rebuilds the merge. `--dry` lists what would change. |
| `wb2022.py` | The 2022 World Bank cost rows in our `cost_return` columns, for `batch.py merge`: Africa only, practices taken forward in register v0.2 (mapped by `R/00_prep/clean_wb2022.R`), sub-practices from `catalogues/map_wb2022_subpractices.csv`, years repaired and converted to our codes (the WB value kept in `wb_measurement_year`). A WB study our batches have extracted is replaced by our rows. Every WB row left out is listed with its reason. |
| `usd.py` | The US dollar columns of the merged cost_return sheet, for `batch.py merge`: local-currency values at the average official rate of their year(s) (mean over a multi-year value), and in constant 2020 USD (US CPI). The unit keeps its denominator (ETB/ha becomes USD/ha). Pre-redenomination values labelled with the new code (GHS before 2007) are read as the old currency. `usd_note` says why a value is not converted. |
| `fetch_fx.py` | Downloads the World Bank's annual exchange rates (PA.NUS.FCRF) for the currencies in `catalogues/currencies.csv` and the US CPI (FP.CPI.TOTL) into `catalogues/fx_lcu_per_usd.csv` and `catalogues/us_cpi.csv`. Open API, no key; rerun to refresh. |
| `check_register.py` | Fails when the practice codes (`vocab_practices.csv`, `crosswalk_register.csv`) drift from the practice register: an in-scope code without a register ID, a scope that disagrees with the register, a newer register version, or an agreed register practice with no code. `--offline` skips the published register. |

### R/06_harmonise

| Script | What it is |
|---|---|
| `harmonize.R` | Works from the verified rows alone and never reopens a paper. Practice, unit, geography and study design are mapped onto their controlled values: the synonym lists settle most of it, the decision cache settles what it has seen before, and a single batched model call handles the remainder. Units are made comparable here, with local currency converted at the study year rate and deflated to the base year, and with person-days deliberately left as labour rather than priced. Where nothing fits, the row is marked NOT STATED, the cell is left empty, and the unmatched term goes on a list for the team instead of into the data. |

### R/07_publish

| Script | What it is |
|---|---|
| `export_results.R` | Writes the parameter database in schema order, a provenance sheet carrying page, sentence, table reference and the pre-conversion value and unit, and a third sheet of rows that deserve a human glance. Also scores the run field by field against the gold set, so no release goes out without a number attached to its own reliability. |
| `cost_report.R` | What has been spent on model calls and what the remaining corpus would cost, computed from prompt sizes already observed rather than from guesses. `--forecast` prices what is left. Worth running before a full extraction rather than after one. |

### catalogues/

Reference tables, read at run time. No analytical rule is written into a
script.

| File | What it is |
|---|---|
| `keyword_list.R` | The search strings of the protocol (`synthesis/03`) as blocks of terms: one practice block per practice code, then the stress, outcome, cost, loss matrix, adoption, driver, benefit sharing and geography blocks. `KW_SEARCHES` says which blocks each of the eight searches crosses, and which stream it belongs to. |
| `vocab_practices.csv` | The thirteen practices in scope from `synthesis/01`, plus the practices not taken forward or out of scope, so screening can name them. Each has its code (matching `practice_id` in the schema), Crosswalk row, era-aom codes, system, definition, comparator, synonyms, and a boundary note saying where a borderline paper goes instead. |
| `map_wb2022_practices.csv` | How the 2022 World Bank practice columns map to our practices (register v0.2), read by `R/00_prep/clean_wb2022.R`. |
| `map_wb2022_subpractices.csv` | The sub-practice each WB row gets per practice, from the treatment text and the WB residue column; read by `py/wb2022.py`. |
| `merge_readme.csv` | What every column of the merged workbook means and may hold, tab by tab; `py/batch.py merge` writes it into the workbook as its README sheet, with what the merge holds in each column. Add a row here when a column is added. |
| `currencies.csv` | Each currency code, the World Bank country whose exchange rate series it uses (XOF: Senegal, XAF: Cameroon), old-currency divisors (10000 GHC = 1 GHS) and redenomination years. |
| `fx_lcu_per_usd.csv`, `us_cpi.csv` | The annual exchange rates and US CPI used for the USD columns, with the date they were fetched (`py/fetch_fx.py`). |
| `vocab_units.csv` | Unit codes, the dimension each belongs to, what it standardises to, and how the conversion is meant to work. |
| `vocab_decisions.csv` | The harmonisation cache, written by step 6 and reused by it. Corrections made by hand survive the next run. |
| `screen_overrides.csv` | Screening decisions made by a person. They outrank everything else. |
| `gold_set.csv` | Records extracted by hand, used to score the pipeline in step 7. |
| `search_raw.csv` | The raw result set. Git ignored, rebuilt by step 1. |

### docs/

`protocol.md` is the index to the protocol and its amendment log.
`synthesis/` is the protocol itself: Pete's handover pack (`00` to `09`,
the schema CSV and the Excel template) and the Chun addendum (`10`).
`workflow_diagram.md` is where the one page figure will go.
`runbook_extraction_batch.md` is how to run one full-text extraction batch,
with the prompts given to Claude Code at each step.

### outputs/

Git ignored and disposable; the scripts rebuild it. In the shared folder when
`CC4A_SHARED_DIR` is set. One folder per step, plus
`review/` for the queues people work from and `logs/` for the record of what
each run called and what it cost.

### .claude/ and CLAUDE.md

Notes for AI coding sessions on this repository: the standing rules, the
anatomy every script follows, the traps worth knowing, and a walkthrough for
adding a practice. Not needed to run anything.

## 5. The extraction schema

**The schema is `docs/synthesis/extraction_schema.csv`**: 15 linked tables
(source, study, site season, effect, mechanism, cost, characteristic, loss,
adoption, adoption driver, benefit sharing, dataset, quote, verification,
gap), 259 fields, 74 of them core for the pilots. Each field names the table
it lands in. `02-extraction-schema.md` explains it, and the Excel template is
built from the CSV by `R/00_shared/build_template.R`, so the CSV is the one
place a field is changed.

Chun's requirements are among these columns (`synthesis/10` §4): costs by
class including totals, with discount rate and horizon; adoption rates;
adoption drivers and payment response; the share of carbon income to
farmers.

The extraction scripts still carry the first design, described below, until
phase 4 moves step 5 onto the new schema.

These are the columns of the Excel parameter database. The set is defined
once, as `SCHEMA_FIELDS` in `R/05_extract/extract_verbatim.R`, and published
in the order given by `SHEET_PARAMETERS` in
`R/07_publish/export_results.R`.

| Column | What goes in it | Controlled |
|---|---|---|
| `parameter` | `adoption_rate`, `cost_total`, `cost_installation`, `cost_variable`, `carbon_share` | yes, fixed list |
| `definition` | Free text. What is being measured, in the paper's own terms | no |
| `practice` | `agroforestry`, `conservation_agriculture`, `improved_fallows`, `biochar`, `cover_crops`, `drought_tolerant_varieties`, `water_harvesting`, `other` | yes, `vocab_practices.csv` |
| `value` | The number as the paper reports it | no |
| `unit` | `%`, `USD/ha/yr`, `UGX/ha/yr`, `person-days/ha`, `person-days/ha/yr`, `other` | yes, `vocab_units.csv` |
| `geography` | Country or sub-region within Africa | yes, ISO 3166-1 alpha-2 or a named region |
| `literature_doi` | The paper's DOI, taken from the record and never from the model | no |
| `detail` | Sample size, discount rate, study context, currency and year | no |
| `study_design` | `RCT`, `observational`, `DCE`, `meta-analysis`, `review`, `other` | yes, fixed list |
| `sample_size` | Farmers, plots, or studies | no |

Alongside these, every published row carries its origin on the second sheet:
record id, page, the sentence, a table reference where the figure came from
one, the verification status, and the value and unit as they stood before
conversion. Any number in the database can be walked back to a sentence on a
page without opening the pipeline.

Two things here are easy to get wrong. A cost means nothing until the
currency, the study year and the area are all pinned down, so all three are
captured as written and the arithmetic happens later in code. And person-days
are a quantity of labour, not a price: the pipeline refuses to monetise them,
because the wage assumption belongs to the financial model and not to this
review.

## 6. Keywords and search strategy

**The protocol's strings are in `catalogues/keyword_list.R`.** Eight
searches across the streams (practice evidence in bad seasons, across many
seasons, and for costs; the loss matrix for crops and for livestock;
adoption, adoption drivers and benefit sharing), each with its own strings,
sources and inclusion rules: `synthesis/03`. Stream 2 is worked by hand. The
search step itself (phase 3) still follows the first design below. Two
things below change with it. Evidence from outside Africa is admitted for
mechanism, and for effect sizes where African evidence is thin
(`synthesis/01` §1.4), so the Africa filter can no longer be applied to every
query. And OpenAlex becomes one source among several, after ERA.

A query is a cross rather than a phrase. A record has to look like it is about
a practice and like it contains a figure.

```
practice term  AND  (cost term  OR  adoption term  OR  carbon term)
               AND  African country institution tie
               AND  publication year inside the window
```

The blocks live in `catalogues/keyword_list.R`.

| Block | What is in it |
|---|---|
| `KW_PRACTICE` | One group per practice code, carrying every spelling the literature uses: hyphenated, abbreviated, and local (`zai`, `tassa`, `FMNR`) |
| `KW_COST` | Terms that imply a figure: establishment cost, cost per hectare, gross margin, net present value, person-day |
| `KW_ADOPTION` | Adoption rate, uptake, dis-adoption, share of farmers, willingness to pay |
| `KW_CARBON` | Carbon revenue, benefit sharing, payment for ecosystem services, voluntary carbon market |

Three choices are worth explaining.

**Countries are not keywords.** OpenAlex can filter on the country of the
author's institution before anything is downloaded, which beats matching
country names in text for both speed and recall. It is also wrong sometimes:
fieldwork in Kenya written up in Wageningen is tagged NL. That is why
geography is judged from the abstract as well as from the metadata.

**A keyword should imply a number.** `cost per hectare` earns its place;
`sustainability` returns thousands of papers that discuss affordability
without ever quantifying it. Trial a new term alone with `--dry` and look at
the count before committing to it.

**The year window is not a question for the model.** It is applied afterwards
by `screen_rules.R` from the record's own publication year, which is why
extending the review backwards costs two edited numbers and a rerun rather
than a fresh pass over every abstract.

Each query is logged with the string sent, the filters, the date, and the
counts returned and kept, so the search can be repeated and the protocol can
report its funnel without reconstructing it from memory.


