# ingest.py — CSV reading and normalization

import csv
import os
from typing import Any


CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "companies.csv")

# Columns that should be treated as numeric (int or float)
NUMERIC_FIELDS = {
    "current_arr",
    "prior_arr",
    "ebitda",
    "cash_balance",
    "monthly_burn",
    "content_library_size",
    "countries_operating",
}

# Columns that should be treated as booleans ("yes"/"no")
BOOLEAN_FIELDS = {"subscription_model", "api_integrations"}


def _parse_value(key: str, raw: str) -> Any:
    """Convert a raw CSV string to the appropriate Python type."""
    raw = raw.strip()

    if key in BOOLEAN_FIELDS:
        return raw.lower() == "yes"

    if key in NUMERIC_FIELDS:
        # Strip dollar signs, commas, and handle the unicode minus sign (−)
        cleaned = raw.replace("$", "").replace(",", "").replace("−", "-").replace("–", "-")
        try:
            return int(cleaned)
        except ValueError:
            return float(cleaned)

    return raw  # default: plain string


def load_companies(csv_path: str = CSV_PATH) -> list[dict]:
    """
    Read companies.csv and return a list of normalized company dicts.
    Each dict maps column name → parsed Python value.
    """
    companies = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):  # row 1 is header
            try:
                company = {key: _parse_value(key, val) for key, val in row.items()}
                companies.append(company)
            except (ValueError, TypeError) as e:
                print(f"  WARNING: Skipping row {row_num} — parse error: {e}")
                continue
    return companies


if __name__ == "__main__":
    for c in load_companies():
        print(c)
