# What it does: Holds the project's folder layout in one place. Every other
#   script sources this file and then refers to the objects it defines, so no
#   path is ever written twice. Also creates the output folders on first use.
# Reads: nothing. Environment variables CC4A_SHARED_DIR and CC4A_OUT_DIR if
#   they are set (in .Renviron).
# Writes: creates the outputs/ folders if they do not exist.
# Flags: none. This file is sourced, not run.
#
# Sourced with:
#   root <- rprojroot::find_root(rprojroot::has_file("CC4A.Rproj"))
#   source(file.path(root, "R/00_shared/paths.R"))

# ---- repo root ---------------------------------------------------------

# Found from this file's own location, so it works from RStudio, from
# Rscript, and from a working directory anywhere inside the repo.
CC4A_ROOT <- rprojroot::find_root(rprojroot::has_file("CC4A.Rproj"))

# ---- top level folders -------------------------------------------------

DIR_R          <- file.path(CC4A_ROOT, "R")
DIR_CATALOGUES <- file.path(CC4A_ROOT, "catalogues")
DIR_DOCS       <- file.path(CC4A_ROOT, "docs")
DIR_SYNTHESIS  <- file.path(DIR_DOCS, "synthesis")

# Input data, committed with the repo (the 2022 World Bank NbS extraction and
# its cleaned copy). Point CC4A_DATA_DIR elsewhere to read it from another
# folder.
DIR_DATA <- if (nzchar(Sys.getenv("CC4A_DATA_DIR"))) {
  Sys.getenv("CC4A_DATA_DIR")
} else {
  file.path(CC4A_ROOT, "data")
}

# The team's shared folder for everything not in git: run output, the PDFs
# and the extraction batches. It is the "Cost, Adoption & Credit systematic
# review" folder in the project's OneDrive (Technical Development), synced to
# each person's computer; each person sets its local path as CC4A_SHARED_DIR
# in .Renviron (py/paths.py reads the same setting). Unset, everything stays
# inside the clone, as before.
CC4A_SHARED <- Sys.getenv("CC4A_SHARED_DIR")
if (nzchar(CC4A_SHARED) && !dir.exists(CC4A_SHARED)) {
  stop("CC4A_SHARED_DIR is set in .Renviron but the folder is not there: ",
       CC4A_SHARED, ". Is OneDrive syncing it?")
}
DIR_WORK <- if (nzchar(CC4A_SHARED)) CC4A_SHARED else CC4A_ROOT

# Everything the pipeline produces: search, screening, PDFs, logs. In the
# shared folder when CC4A_SHARED_DIR is set; git ignored either way.
# CC4A_OUT_DIR, if set, overrides it.
DIR_OUTPUTS <- if (nzchar(Sys.getenv("CC4A_OUT_DIR"))) {
  Sys.getenv("CC4A_OUT_DIR")
} else {
  file.path(DIR_WORK, "outputs")
}

# ---- output folders, one per step --------------------------------------

DIR_SEARCH     <- file.path(DIR_OUTPUTS, "01_search")
DIR_DEDUP      <- file.path(DIR_OUTPUTS, "02_dedup")
DIR_SCREEN     <- file.path(DIR_OUTPUTS, "03_screen")
DIR_FULLTEXT   <- file.path(DIR_OUTPUTS, "04_fulltext")
DIR_PDF        <- file.path(DIR_FULLTEXT, "pdf")
DIR_EXTRACT    <- file.path(DIR_OUTPUTS, "05_extract")
DIR_HARMONISE  <- file.path(DIR_OUTPUTS, "06_harmonise")
DIR_PUBLISH    <- file.path(DIR_OUTPUTS, "07_publish")
DIR_REVIEW     <- file.path(DIR_OUTPUTS, "review")
DIR_LOGS       <- file.path(DIR_OUTPUTS, "logs")

CC4A_DIRS <- c(
  DIR_OUTPUTS, DIR_SEARCH, DIR_DEDUP, DIR_SCREEN, DIR_FULLTEXT, DIR_PDF,
  DIR_EXTRACT, DIR_HARMONISE, DIR_PUBLISH, DIR_REVIEW, DIR_LOGS
)

# ---- files the scripts read and write ----------------------------------

# Step 1 search
FILE_SEARCH_RAW    <- file.path(DIR_CATALOGUES, "search_raw.csv")
FILE_SEARCH_LOG    <- file.path(DIR_SEARCH, "search_log.csv")
FILE_SEARCH_COUNTS <- file.path(DIR_SEARCH, "search_counts.csv")
FILE_SEARCH_MATCHED <- file.path(DIR_SEARCH, "search_records_vs_wb2022.csv")
FILE_SEARCH_SUMMARY <- file.path(DIR_SEARCH, "search_summary.xlsx")
# Every abstract lookup R/01_search/fill_abstracts.R has tried, and what it
# found. Read back by the search, so a new search keeps the abstracts found.
FILE_ABSTRACT_LOOKUP <- file.path(DIR_SEARCH, "abstract_lookup.csv")

# Step 2 dedup
FILE_DEDUP_CLEAN   <- file.path(DIR_DEDUP, "records_deduped.csv")
FILE_DEDUP_REPORT  <- file.path(DIR_DEDUP, "duplicate_register.csv")

# Step 3 screen
FILE_SCREEN        <- file.path(DIR_SCREEN, "screen_scope.csv")
FILE_SCREEN_RULED  <- file.path(DIR_SCREEN, "screen_ruled.csv")
FILE_SCREEN_UNSURE <- file.path(DIR_REVIEW, "screen_unsure.csv")
FILE_SCREEN_OVERRIDES <- file.path(DIR_CATALOGUES, "screen_overrides.csv")
FILE_SCREEN_PROMPT   <- file.path(DIR_CATALOGUES, "screening_prompt.md")
# Each searched record tagged with the defined practices (vocab_practices.csv)
# its title or abstract names, by R/03_screen/tag_practices.R.
FILE_RECORD_PRACTICES <- file.path(DIR_SCREEN, "record_practices.csv")
# Included records checked against the practice definitions by a GPT model,
# by R/03_screen/classify_practices.R.
FILE_PRACTICE_CHECK <- file.path(DIR_SCREEN, "practice_check.csv")
# Rewritten after every batch while screening runs: open it to watch progress.
FILE_SCREEN_PROGRESS <- file.path(DIR_SCREEN, "progress.txt")
FILE_SCREEN_HUMAN_SAMPLE <- file.path(DIR_REVIEW, "screen_calibration_for_person.csv")
# The random QC sample for a person (blind), and the model's decisions for it.
FILE_SCREEN_QC_SAMPLE <- file.path(DIR_REVIEW, "screen_qc_sample.csv")
FILE_SCREEN_QC_KEY    <- file.path(DIR_SCREEN, "screen_qc_key.csv")
# One calibration file per model, so models can be compared.
screen_calibration_file <- function(model) {
  file.path(DIR_SCREEN, paste0("calibration_", gsub("[^A-Za-z0-9.-]", "_", model), ".csv"))
}

# Step 4 fetch
# The included records with their defined practices and outcome folder, by
# R/04_fetch/list_included.R. Read by the fetch and the Zotero upload.
FILE_INCLUDED      <- file.path(DIR_FULLTEXT, "included_records.csv")
FILE_FETCH_INDEX   <- file.path(DIR_FULLTEXT, "fulltext_index.csv")
# Each record's Zotero item, attachment and collections, by
# R/04_fetch/zotero_upload.R, so a stopped upload resumes.
FILE_ZOTERO_ITEMS  <- file.path(DIR_FULLTEXT, "zotero_items.csv")

# Step 5 extract
# Full-text extraction rounds, one JSON per paper (docs/synthesis/
# fulltext_extraction_rules.md): the 30-paper pilot, and the five 2022 World
# Bank papers re-extracted under rules 0.2.0 with their comparison to 2022.
DIR_EXTRACT_PILOT  <- file.path(CC4A_ROOT, "extractions", "fulltext_pilot")
DIR_EXTRACT_V02    <- file.path(CC4A_ROOT, "extractions", "fulltext_v02")
FILE_PILOT_PAPERS  <- file.path(DIR_EXTRACT_PILOT, "pilot_papers.csv")
FILE_COMPARE_WB2022 <- file.path(DIR_EXTRACT_V02, "compare_wb2022.csv")
# The extraction batches (py/batch.py): one folder and workbook per batch,
# and one status row per paper, read by R/04_fetch/zotero_status.R. In the
# shared folder when CC4A_SHARED_DIR is set, not in git.
DIR_EXTRACT_BATCHES <- file.path(DIR_WORK, "extractions", "fulltext")
FILE_EXTRACT_STATUS <- file.path(DIR_EXTRACT_BATCHES, "status.csv")
# The merged workbooks of checked batches plus the 2022 WB cost rows
# (py/batch.py merge), named by their batches: merge_001-002.xlsx ...
DIR_EXTRACT_MERGES <- file.path(DIR_EXTRACT_BATCHES, "merges")
# Included records whose tagged practices are all out of scope: not extracted,
# moved to "2. Rejected" in Zotero (py/batch.py scope).
FILE_SCOPE_EXCLUDED <- file.path(DIR_EXTRACT_BATCHES, "scope_excluded.csv")
# Records screened again when shaded perennials came into scope (24 Nov 2026),
# for R/03_screen/screen_scope.R --rescreen=.
FILE_RESCREEN_SHADED <- file.path(DIR_SCREEN, "rescreen_shaded_perennials.csv")
FILE_EXTRACT_RAW   <- file.path(DIR_EXTRACT, "extracted_verbatim.csv")
FILE_EXTRACT_AUDIT <- file.path(DIR_EXTRACT, "verification_report.csv")

# Step 6 harmonise
FILE_HARMONISED    <- file.path(DIR_HARMONISE, "extracted_harmonised.csv")
FILE_VOCAB_CACHE   <- file.path(DIR_CATALOGUES, "vocab_decisions.csv")
FILE_VOCAB_PROPOSED <- file.path(DIR_REVIEW, "proposed_vocab_terms.csv")

# Step 7 publish
FILE_PARAMETER_DB  <- file.path(DIR_PUBLISH, "cc4a_parameters_latest.xlsx")
FILE_COST_REPORT   <- file.path(DIR_PUBLISH, "cost_report.csv")

# Controlled vocabularies and the keyword list
FILE_VOCAB_PRACTICES <- file.path(DIR_CATALOGUES, "vocab_practices.csv")
FILE_VOCAB_UNITS     <- file.path(DIR_CATALOGUES, "vocab_units.csv")
# Each practice code's row in the practice register (TNC and Alliance, v0.2),
# checked by py/check_register.py.
FILE_CROSSWALK_REGISTER <- file.path(DIR_CATALOGUES, "crosswalk_register.csv")
FILE_KEYWORDS        <- file.path(DIR_CATALOGUES, "keyword_list.R")

# The OpenAlex search terms: one row per practice, outcome or geography block,
# with the boolean string in the keyword column. Read by step 1.
FILE_KEYWORDS_XLSX   <- file.path(DIR_SYNTHESIS, "key-words.xlsx")

# The 2022 World Bank NbS extraction. Its Refs sheet lists the references
# already screened, which step 1 checks new search results against.
FILE_WB2022 <- file.path(DIR_DATA, "wb_nbs_extraction_2022.xlsx")

# The 2022 extraction cleaned for CC4A by R/00_prep/clean_wb2022.R: every
# extractor's sheet combined, practices mapped to CC4A practices with
# catalogues/map_wb2022_practices.csv, and filtered to rows with one.
# Committed in data/ alongside the original.
FILE_WB2022_CC4A <- file.path(DIR_DATA, "wb_nbs_extraction_2022_cc4a.xlsx")
FILE_MAP_WB2022  <- file.path(DIR_CATALOGUES, "map_wb2022_practices.csv")
# Sub-practice rules for the WB rows in the merged cost data (py/wb2022.py).
FILE_MAP_WB2022_SUB <- file.path(DIR_CATALOGUES, "map_wb2022_subpractices.csv")

# Rendered reports that are shared with the team, committed with the repo.
# The progress report covers every step so far: the 2022 World Bank data,
# the OpenAlex search, the screening, and what comes next.
DIR_REPORTS <- file.path(DIR_DOCS, "reports")
FILE_PROGRESS_RMD  <- file.path(DIR_R, "progress_report", "progress_report.Rmd")
FILE_PROGRESS_HTML <- file.path(DIR_REPORTS, "progress_report.html")

# The extraction schema, the one definition of every table and field, and
# the Excel template built from it by R/00_shared/build_template.R. Both are
# part of the protocol, so they live in docs/synthesis/ rather than here.
FILE_SCHEMA   <- file.path(DIR_SYNTHESIS, "extraction_schema.csv")
FILE_TEMPLATE <- file.path(DIR_SYNTHESIS, "extraction_template.xlsx")

# The hand checked gold set used to score the pipeline in step 7.
FILE_GOLD_SET <- file.path(DIR_CATALOGUES, "gold_set.csv")

# ---- scope of the review -----------------------------------------------

# Publication window applied by R/03_screen/screen_rules.R. Widening the
# review is a two number change here, followed by a rerun of the rules. No
# record is screened again by a model. The protocol admits 1990 onwards, and
# long term trials of any date (docs/synthesis/03, section 1.4), so the
# screening rules exempt stream 2 records from YEAR_MIN.
YEAR_MIN <- 1990
YEAR_MAX <- 2026

# Africa. Used to filter the OpenAlex result set in step 1 and checked again
# in the screening rules. ISO 3166-1 alpha-2, 54 member states plus Western
# Sahara.
AFRICA_ISO2 <- c(
  "DZ", "AO", "BJ", "BW", "BF", "BI", "CV", "CM", "CF", "TD", "KM", "CG",
  "CD", "CI", "DJ", "EG", "GQ", "ER", "SZ", "ET", "GA", "GM", "GH", "GN",
  "GW", "KE", "LS", "LR", "LY", "MG", "MW", "ML", "MR", "MU", "MA", "MZ",
  "NA", "NE", "NG", "RW", "ST", "SN", "SC", "SL", "SO", "ZA", "SS", "SD",
  "TZ", "TG", "TN", "UG", "EH", "ZM", "ZW"
)

# ---- make sure the output folders exist --------------------------------

invisible(lapply(CC4A_DIRS, dir.create, recursive = TRUE, showWarnings = FALSE))
