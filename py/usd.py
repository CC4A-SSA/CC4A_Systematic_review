"""Cost and return values in US dollars, for the merged workbook.

What it does: for a cost_return row whose outcome_unit starts with a
currency code (catalogues/currencies.csv) and whose measurement_year names
calendar years, converts value_trt and value_con to
  *_usd      US dollars at the average official rate of those years
             (World Bank PA.NUS.FCRF, local currency per USD); a value over
             several years or seasons (2019..2020, 2019.1..2020.2) uses the
             mean of the years' rates, a season its start year
  *_usd2020  the same in constant 2020 US dollars, deflated with the US
             consumer price index (mean over the same years), so costs from
             different years can be compared
The unit keeps its denominator: "XOF thousand/farm/year" becomes
"USD/farm/year" (thousand and million are multiplied out, written before or
after the code: "000 NGN/ha", "KES '000/ha"). EUR uses the World Bank's euro
area rate (EMU, from 1999). Values already in
USD get the same columns (no rate). A new-currency code on values from before
its redenomination (GHS before 2007, ZMW before 2013: old_code in
currencies.csv) is read as the old currency, said in usd_note. Nothing is
converted, and usd_note says
why, for ratios, per cent, labour and other non-money units, a currency not
stated, model years (Y1), no year, or a year with no rate. Decided by Namita,
1 Dec 2026. The printed values are never changed.
Reads: catalogues/currencies.csv, catalogues/fx_lcu_per_usd.csv,
       catalogues/us_cpi.csv (py/fetch_fx.py)
Writes: nothing. Imported by py/batch.py.
"""

import csv
import re
from statistics import mean

from paths import ROOT

COLUMNS = ("value_trt_usd", "value_con_usd", "value_trt_usd2020", "value_con_usd2020",
           "usd_unit", "usd_rate", "usd_years", "usd_note")
BASE_YEAR = 2020
SCALE = {"": 1, "thousand": 1e3, "000": 1e3, "1000": 1e3, "'000": 1e3, "million": 1e6}
# The scale is printed after the code ("XOF thousand/ha", "KES '000/ha") or
# before it ("000 NGN/ha", "thousand UGX/acre", "million GHC/ha").
UNIT = re.compile(r"^(?:(thousand|million|1000|000)\s+)?([A-Z]{3})"
                  r"(?:\s*('000)|\s+(thousand|million))?(?![A-Za-z])(.*)$")


def _read(name):
    with (ROOT / "catalogues" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


CURRENCIES = {r["currency"]: r for r in _read("currencies.csv")}
RATES = {(r["country"], int(r["year"])): float(r["lcu_per_usd"])
         for r in _read("fx_lcu_per_usd.csv")}
CPI = {int(r["year"]): float(r["cpi_2010_100"]) for r in _read("us_cpi.csv")}


def years(code) -> list[int]:
    """Calendar years a measurement_year code covers: 2019 -> [2019];
    2019.1 -> [2019]; 2019..2021 and 2019.1..2021.2 -> [2019, 2020, 2021].
    Model years (Y1) and empty -> []."""
    m = re.fullmatch(r"(\d{4})(?:\.\d)?(?:\.\.(\d{4})(?:\.\d)?)?", str(code or "").strip())
    if not m:
        return []
    first = int(m.group(1))
    last = int(m.group(2) or first)
    return list(range(first, last + 1))


def number(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return None


def convert(row: dict) -> dict:
    """The COLUMNS for one cost_return row."""
    out = dict.fromkeys(COLUMNS)
    unit = (row.get("outcome_unit") or "").strip()
    m = UNIT.match(unit)
    if not m or m.group(2) not in CURRENCIES:
        out["usd_note"] = f"not a money unit ({unit or 'no unit'})"
        return out
    code, rest = m.group(2), m.group(5)
    scale = SCALE[m.group(1) or m.group(3) or m.group(4) or ""]
    ys = years(row.get("measurement_year"))
    if not ys:
        out["usd_note"] = f"no calendar year ({row.get('measurement_year') or 'empty'})"
        return out
    cur = CURRENCIES[code]
    # A new-currency code on values from before the redenomination (GHS in
    # 2001) is the old currency mislabelled: the amounts are old units.
    old = cur["old_code"]
    if old and max(ys) < int(cur["old_before_year"]):
        out["usd_note"] = (f"{code} before {cur['old_before_year']} read as {old} "
                           f"(divided by {CURRENCIES[old]['divide_by']})")
        code, cur = old, CURRENCIES[old]
    if code == "USD":
        rate = 1.0
    else:
        missing = [y for y in ys if (cur["wdi_country"], y) not in RATES]
        if missing:
            out["usd_note"] = f"no {code} rate for {', '.join(map(str, missing))}"
            return out
        rate = mean(RATES[(cur["wdi_country"], y)] for y in ys) * float(cur["divide_by"])
        out["usd_rate"] = round(rate, 4)
    deflate = None
    if all(y in CPI for y in ys):
        deflate = CPI[BASE_YEAR] / mean(CPI[y] for y in ys)
    out["usd_unit"] = "USD" + rest.strip() if rest.strip().startswith("/") else (
        "USD" + (" " + rest.strip() if rest.strip() else ""))
    out["usd_years"] = f"{ys[0]}" if len(ys) == 1 else f"{ys[0]}-{ys[-1]}"
    for arm in ("trt", "con"):
        v = number(row.get(f"value_{arm}"))
        if v is None:
            continue
        usd = v * scale / rate
        out[f"value_{arm}_usd"] = round(usd, 2)
        if deflate:
            out[f"value_{arm}_usd2020"] = round(usd * deflate, 2)
    if not deflate:
        out["usd_note"] = "no US CPI for the year; constant 2020 USD not given"
    return out
