"""Fetch the exchange rates and US prices that convert values to USD.

What it does: downloads from the World Bank's open API (no key) the official
exchange rate, local currency units per US dollar, period average
(PA.NUS.FCRF), for each country named in catalogues/currencies.csv, and the
US consumer price index (FP.CPI.TOTL, 2010 = 100), and writes them as
catalogues, so every merge converts with the same, dated numbers. Rerun to
refresh; the files say when they were fetched.
Reads: catalogues/currencies.csv
Writes: catalogues/fx_lcu_per_usd.csv  (country, year, lcu_per_usd, fetched)
        catalogues/us_cpi.csv          (year, cpi_2010_100, fetched)
Run with:
  uv run python py/fetch_fx.py
"""

import csv
import json
import urllib.request
from datetime import date

from paths import ROOT

CURRENCIES = ROOT / "catalogues" / "currencies.csv"
FX = ROOT / "catalogues" / "fx_lcu_per_usd.csv"
CPI = ROOT / "catalogues" / "us_cpi.csv"
API = "https://api.worldbank.org/v2/country/{}/indicator/{}?format=json&per_page=10000&date=1985:2030"


def fetch(countries: str, indicator: str, tries: int = 3) -> list[dict]:
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(API.format(countries, indicator), timeout=60) as r:
                meta, data = json.load(r)
            break
        except (TimeoutError, OSError) as e:
            if attempt == tries:
                raise SystemExit(f"World Bank API failed for {indicator}: {e}")
            print(f"{indicator}: {e}; trying again")
    if not data:
        raise SystemExit(f"World Bank API returned nothing for {indicator}: {meta}")
    return [d for d in data if d["value"] is not None]


def main():
    with CURRENCIES.open(encoding="utf-8", newline="") as f:
        countries = sorted({r["wdi_country"] for r in csv.DictReader(f) if r["wdi_country"]})
    today = date.today().isoformat()
    fx = fetch(";".join(countries), "PA.NUS.FCRF")
    with FX.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(("country", "year", "lcu_per_usd", "fetched"))
        for d in sorted(fx, key=lambda d: (d["countryiso3code"], d["date"])):
            w.writerow((d["countryiso3code"], d["date"], d["value"], today))
    cpi = fetch("USA", "FP.CPI.TOTL")
    with CPI.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(("year", "cpi_2010_100", "fetched"))
        for d in sorted(cpi, key=lambda d: d["date"]):
            w.writerow((d["date"], d["value"], today))
    print(f"{len(fx)} exchange rates for {len(countries)} countries -> {FX}")
    print(f"{len(cpi)} years of US CPI -> {CPI}")


if __name__ == "__main__":
    main()
