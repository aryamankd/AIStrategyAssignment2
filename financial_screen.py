# financial_screen.py — Metric calculations and threshold screening

from __future__ import annotations
from typing import Optional
from config import THRESHOLDS


# ── Metric Calculations ──────────────────────────────────────────────────────

def calc_yoy_growth(current_arr: float, prior_arr: float) -> Optional[float]:
    """Year-over-year ARR growth rate. Returns None if prior_arr is 0."""
    if prior_arr == 0:
        return None
    return (current_arr - prior_arr) / prior_arr


def calc_ebitda_margin(ebitda: float, current_arr: float) -> Optional[float]:
    """EBITDA as a percentage of ARR. Returns None if ARR is 0."""
    if current_arr == 0:
        return None
    return ebitda / current_arr


def calc_cash_runway(cash_balance: float, monthly_burn: float) -> Optional[float]:
    """
    Months of cash remaining. Returns None if monthly_burn <= 0
    (company is cash-flow positive — runway is effectively infinite).
    """
    if monthly_burn <= 0:
        return None  # profitable or break-even: no finite runway concern
    return cash_balance / monthly_burn


def calc_burn_multiple(net_cash_burn: float, net_new_arr: float) -> Optional[float]:
    """
    Burn multiple = |net cash burn| / net new ARR.
    Returns None if net_new_arr <= 0 (no growth to measure against).
    Returns 0 if the company is cash-flow positive (net_cash_burn <= 0).
    """
    if net_new_arr <= 0:
        return None
    if net_cash_burn <= 0:
        return 0.0
    return net_cash_burn / net_new_arr


def compute_metrics(company: dict) -> dict:
    """
    Given a normalized company dict, compute all four financial metrics
    and return them in a sub-dict keyed 'metrics'.
    """
    arr = company["current_arr"]
    prior_arr = company["prior_arr"]
    ebitda = company["ebitda"]
    cash = company["cash_balance"]
    burn = company["monthly_burn"]

    # Annual cash burn from monthly burn rate
    annual_cash_burn = burn * 12
    net_new_arr = arr - prior_arr

    metrics = {
        "yoy_growth": calc_yoy_growth(arr, prior_arr),
        "ebitda_margin": calc_ebitda_margin(ebitda, arr),
        "cash_runway_months": calc_cash_runway(cash, burn),
        "burn_multiple": calc_burn_multiple(annual_cash_burn, net_new_arr),
    }
    return metrics


# ── Threshold Screening ──────────────────────────────────────────────────────

def screen_company(company: dict, metrics: dict) -> tuple[bool, list[str]]:
    """
    Apply rule-based financial thresholds to a company.

    Args:
        company: normalized company dict
        metrics: pre-computed financial metrics from compute_metrics()

    Returns:
        (passed: bool, reason_codes: list[str])
        reason_codes is empty on pass; contains failure codes on fail.
    """
    reason_codes = []

    # 1. Minimum ARR
    if company["current_arr"] < THRESHOLDS["min_arr"]:
        reason_codes.append("BELOW_MIN_ARR")

    # 2. Minimum YoY growth
    growth = metrics["yoy_growth"]
    if growth is None or growth < THRESHOLDS["min_yoy_growth"]:
        reason_codes.append("LOW_GROWTH")

    # 3. Maximum burn multiple (only applies if company is burning cash)
    burn_multiple = metrics["burn_multiple"]
    if burn_multiple is not None and burn_multiple > THRESHOLDS["max_burn_multiple"]:
        reason_codes.append("HIGH_BURN_MULTIPLE")

    # 4. Minimum cash runway (only penalise if company has a finite runway)
    runway = metrics["cash_runway_months"]
    if runway is not None and runway < THRESHOLDS["min_cash_runway_months"]:
        reason_codes.append("LOW_CASH_RUNWAY")

    passed = len(reason_codes) == 0
    return passed, reason_codes


def run_financial_screening(companies: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Screen all companies.

    Returns:
        (passed_list, failed_list)
        Each item is the original company dict augmented with 'metrics' and
        'financial_reason_codes' keys.
    """
    passed, failed = [], []

    for company in companies:
        metrics = compute_metrics(company)
        company = {**company, "metrics": metrics}  # non-destructive augmentation

        ok, reason_codes = screen_company(company, metrics)
        company["financial_reason_codes"] = reason_codes

        if ok:
            passed.append(company)
        else:
            failed.append(company)

    return passed, failed
