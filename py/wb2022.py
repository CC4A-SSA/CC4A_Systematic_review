"""The 2022 World Bank cost rows, in the columns of our cost_return sheet.

What it does: turns the cleaned 2022 World Bank extraction into cost_return
rows for py/batch.py merge, so the economics team has one cost table.
  - Only rows in Africa (our scope) and with a practice taken forward in
    register v0.2 (R/00_prep/clean_wb2022.R maps them with
    catalogues/map_wb2022_practices.csv).
  - Sub-practices from catalogues/map_wb2022_subpractices.csv: the first rule
    whose condition holds, per practice. Conditions as in the practice map:
    always, flag:<WB column>, text:<regex> (treatment, other practices,
    product), product:<regex>, joined with " & ".
  - WB practice columns that map to no practice taken forward (organic
    fertiliser, fertiliser optimisation, intercropping ...) are named in
    other_practices, with the WB Other_practices text.
  - Measurement_Year: Excel float damage repaired (2016.2017000000001 ->
    2016.2017, 2019.202 -> 2019.2020) and converted to our codes (one year
    2017, season 2018.1, several years 2017..2018, seasons 2019.1..2020.2);
    'Unspecified' is empty. The WB value is kept in wb_measurement_year.
  - A WB study whose DOI is one of our included records is replaced by our
    extraction once a batch has extracted that record (decided by Namita,
    1 Dec 2026): its WB rows are left out and listed.
Reads: data/wb_nbs_extraction_2022_cc4a.xlsx (extracted_cc4a, dropped_rows,
       orig_Lists)
       catalogues/map_wb2022_subpractices.csv
       outputs/04_fulltext/included_records.csv (DOI -> record_id)
Writes: nothing. Imported by py/batch.py.
"""

import csv
import re
import warnings

import openpyxl

from check_extraction import COST_COLUMNS, PRACTICES, in_scope_practices
from paths import INCLUDED, MAP_WB2022_SUB, WB2022_CC4A

SOURCE = "wb2022"
# The source column of the merged workbook.
LABEL = "WB 2022"
# The WB columns that hold a practice, and how they are named in other_practices.
WB_PRACTICE_COLUMNS = ("reduced_tillage", "residue_man/mulch", "organic_fertilizer",
                       "intercropping", "cover_crop/green_manure/improved_fallow",
                       "crop_rotation", "agroforestry", "water_harvesting/erosion_control",
                       "ipm", "biochar", "livestock_diet", "controlled_grazing",
                       "improved_pasture", "fetilizer_reduction/optimization",
                       "fertilizer_controlled_release", "water_reduction/optimization")
TEXT_FIELDS = ("Product", "Treatment_Name", "Other_practices")
# The African countries, as AFRICA_ISO2 in R/00_shared/paths.R (ISO3 here, as the
# WB orig_Lists sheet gives them).
AFRICA_ISO3 = {
    "DZA", "AGO", "BEN", "BWA", "BFA", "BDI", "CPV", "CMR", "CAF", "TCD", "COM", "COG",
    "COD", "CIV", "DJI", "EGY", "GNQ", "ERI", "SWZ", "ETH", "GAB", "GMB", "GHA", "GIN",
    "GNB", "KEN", "LSO", "LBR", "LBY", "MDG", "MWI", "MLI", "MRT", "MUS", "MAR", "MOZ",
    "NAM", "NER", "NGA", "RWA", "STP", "SEN", "SYC", "SLE", "SOM", "ZAF", "SSD", "SDN",
    "TZA", "TGO", "TUN", "UGA", "ZMB", "ZWE", "ESH"}
# WB column -> our column, copied as they are.
COPY = {"Site_Name": "site", "Product": "product", "Product_Con": "product_con",
        "Outcome": "outcome", "Outcome_Unit": "outcome_unit",
        "Treatment_Name_outcome": "treatment_name", "Control_Name_outcome": "control_name",
        "Value_Trt": "value_trt", "Value_Con": "value_con",
        "Value_Trt_Error": "value_trt_error", "Value_Con_Error": "value_con_error",
        "Replicates": "replicates", "Animals_Per_Rep": "animals_per_rep",
        "Discount_Rate": "discount_rate", "Discount_Period": "discount_period",
        "Costs_Unknown": "costs_unknown", "Seeds": "seeds",
        "Nutrient Inputs": "nutrient_inputs", "Labour": "labour",
        "Pest Control Inputs": "pest_control_inputs", "Land (rent)": "land_rent",
        "Equipment Costs": "equipment_costs", "Tax": "tax", "Transport": "transport",
        "Irrigation": "irrigation", "Other": "other_costs", "Value_Loc": "locator"}
ERROR_TYPES = {"SD (Standard Deviation)": "SD", "SE (Standard Error)": "SE"}
# Columns the WB rows add after ours.
EXTRA_COLUMNS = ("wb_study_id", "wb_row", "wb_extractor", "wb_measurement_year",
                 "wb_fit", "wb_mapping", "wb_doi")


def present(v) -> bool:
    return v is not None and str(v).strip() not in ("", "NA")


def norm_doi(doi) -> str:
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", (doi or "").strip().lower())


def holds(when: str, row: dict, text: str) -> bool:
    for part in (p.strip() for p in when.split(" & ")):
        kind, _, arg = part.partition(":")
        ok = {"always": lambda: True,
              "flag": lambda: present(row.get(arg)),
              "text": lambda: re.search(arg, text, re.I) is not None,
              "product": lambda: re.search(arg, row.get("Product") or "", re.I) is not None,
              }.get(kind)
        if ok is None:
            raise SystemExit(f"unknown condition in {MAP_WB2022_SUB.name}: {part}")
        if not ok():
            return False
    return True


def year_code(raw) -> tuple[str, str]:
    """Our measurement_year code for a WB value, and a problem if any."""
    s = str(raw or "").strip()
    if not s or s.lower() == "unspecified":
        return "", ""
    s = s.replace("-", ".")
    # Excel stored "2016.2017" as a number: 2016.2017000000001, 2019.202.
    m = re.fullmatch(r"(\d{4})\.(\d{3}|\d{5,})", s)
    if m:
        s = f"{float(s):.4f}"
    parts = s.split(".")
    tokens, i = [], 0
    while i < len(parts):
        y = parts[i]
        if not re.fullmatch(r"\d{4}", y):
            return "", f"year not read: {raw}"
        if i + 1 < len(parts) and re.fullmatch(r"[12]", parts[i + 1]):
            tokens.append(f"{y}.{parts[i + 1]}")
            i += 2
        else:
            tokens.append(y)
            i += 1
    seasons = {"." in t for t in tokens}
    if len(seasons) > 1:
        return "", f"years and seasons mixed: {raw}"
    if len(tokens) == 1:
        return tokens[0], ""
    return f"{tokens[0]}..{tokens[-1]}", ""


def load():
    """The cleaned WB rows (extracted_cc4a), the rows the cleaner dropped
    (dropped_rows), and the country name -> ISO3 list."""
    warnings.filterwarnings("ignore", module="openpyxl")
    wb = openpyxl.load_workbook(WB2022_CC4A, read_only=True)

    def sheet(name):
        ws = wb[name]
        ws.reset_dimensions()
        return list(ws.iter_rows(values_only=True))

    rows = sheet("extracted_cc4a")
    data = [dict(zip(rows[0], r)) for r in rows[1:] if any(v is not None for v in r)]
    rows = sheet("dropped_rows")
    dropped = [dict(zip(rows[0], r)) for r in rows[1:] if any(v is not None for v in r)]
    lists = sheet("orig_Lists")
    head = lists[0]
    iso = {str(r[0]).strip(): str(r[1]).strip() for r in lists[1:]
           if r[0] and r[1] and head[0] == "Country"}
    wb.close()
    return data, dropped, iso


def cost_rows(replaced: set[str]) -> tuple[list[dict], list[dict]]:
    """WB cost rows in our columns, and the rows left out with the reason.
    replaced: record_ids our batches have extracted."""
    data, dropped, iso = load()
    in_scope = in_scope_practices()
    with MAP_WB2022_SUB.open(encoding="utf-8", newline="") as f:
        sub_rules = list(csv.DictReader(f))
    with INCLUDED.open(encoding="utf-8-sig", newline="") as f:
        doi_to_record = {norm_doi(r.get("doi")): r["record_id"]
                         for r in csv.DictReader(f) if r.get("doi")}

    kept = []
    left_out = [{"wb_row": r.get("wb_row"), "wb_study_id": r.get("StudyID"),
                 "record_id": doi_to_record.get(norm_doi(r.get("DOI")), ""),
                 "title": r.get("Title"), "country": r.get("Country"),
                 "reason": ("not in Africa; " if iso.get(str(r.get("Country") or "").strip())
                            not in AFRICA_ISO3 else "")
                 + f"no practice taken forward ({r.get('drop_reason')})"}
                for r in dropped]
    for r in data:
        country = iso.get(str(r.get("Country") or "").strip(), "")
        record = doi_to_record.get(norm_doi(r.get("DOI")), "")
        why = ""
        if country not in AFRICA_ISO3:
            why = f"not in Africa ({r.get('Country')})"
        elif record and record in replaced:
            why = f"replaced by our extraction of {record}"
        practices = [p for p in (r.get("cc4a_practices") or "").split("; ")
                     if p in in_scope]
        if not why and not practices:
            why = f"no practice taken forward ({r.get('cc4a_mapping')})"
        if why:
            left_out.append({"wb_row": r.get("wb_row"), "wb_study_id": r.get("StudyID"),
                             "record_id": record, "title": r.get("Title"),
                             "country": r.get("Country"), "reason": why})
            continue

        text = " | ".join(str(r.get(f) or "") for f in TEXT_FIELDS)
        out = dict.fromkeys(COST_COLUMNS, None)
        out.update({"record_id": record or f"wb:{r.get('StudyID')}",
                    "title": r.get("Title"), "row": r.get("RowID"),
                    "country": country})
        for wb_col, ours in COPY.items():
            if present(r.get(wb_col)):
                out[ours] = r[wb_col]
        for ours, first in (("treatment_name", "Treatment_Name"),
                            ("control_name", "Control_Name")):
            if not out[ours] and present(r.get(first)):
                out[ours] = r[first]
        loc = str(r.get("Value_Loc") or "").lower()
        out["extraction_method"] = ("table" if loc.startswith("tab") else
                                    "figure" if loc.startswith("fig") else
                                    "text" if loc else None)
        et = r.get("Value_Error_Type")
        out["error_type"] = ERROR_TYPES.get(et, et) if present(et) else None
        notes = []
        for p in practices:
            rule = next(s for s in sub_rules if s["cc4a_practice"] == p
                        and holds(s["when"], r, text))
            out[p] = rule["subpractice"]
            if rule["note"]:
                notes.append(f"{p} = {rule['subpractice']}: {rule['note']}")
        out["practice"] = practices[0]
        # WB practice columns filled that are not a practice taken forward.
        mapped_to = dict(re.findall(r"(\S+) -> (\S+) \[", r.get("cc4a_mapping") or ""))
        others = [c for c in WB_PRACTICE_COLUMNS
                  if present(r.get(c)) and mapped_to.get(c, "(none)") not in in_scope]
        if present(r.get("Other_practices")):
            others.append(str(r["Other_practices"]))
        out["other_practices"] = "; ".join(others) or None
        year, problem = year_code(r.get("Measurement_Year"))
        out["measurement_year"] = year or None
        if problem:
            out["flag"] = "year_unread"
            notes.append(problem)
        notes.insert(0, "From the 2022 World Bank extraction (no quote or page; "
                        f"located by {r.get('Value_Loc') or 'nothing'}); practice from the "
                        f"WB columns ({r.get('cc4a_mapping')})")
        out["note"] = ". ".join(notes)
        out.update({"wb_study_id": r.get("StudyID"), "wb_row": r.get("wb_row"),
                    "wb_extractor": r.get("extractor"),
                    "wb_measurement_year": r.get("Measurement_Year"),
                    "wb_fit": r.get("cc4a_fit"), "wb_mapping": r.get("cc4a_mapping"),
                    "wb_doi": r.get("DOI")})
        kept.append(out)
    assert all(p in PRACTICES for row in kept for p in [row["practice"]])
    return kept, left_out
