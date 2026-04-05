#!/usr/bin/env python3
# main.py — Orchestrates the full M&A screening pipeline

import sys
from ingest import load_companies
from financial_screen import run_financial_screening
from agent_analysis import analyze_company, is_strategic_advance
from report_generator import save_report
from database import initialize_db, insert_rejection, clear_rejections


def fmt_usd(v):
    if v >= 1_000_000:
        return f"${v / 1_000_000:.1f}M"
    return f"${v:,.0f}"


def fmt_pct(v):
    return f"{v * 100:.1f}%" if v is not None else "N/A"


def fmt_burn(v):
    return f"{v:.2f}x" if v is not None else "N/A (CF+)"


def print_header(text: str):
    width = 60
    print("\n" + "=" * width)
    print(f"  {text}")
    print("=" * width)


def main():
    print_header("StreamCo M&A Screening System")

    # ── Setup ─────────────────────────────────────────────────────────────
    initialize_db()
    clear_rejections()  # Fresh run each time

    # ── Step 1: Ingest ────────────────────────────────────────────────────
    print("\n[1/4] Loading companies from CSV...")
    companies = load_companies()
    print(f"      Loaded {len(companies)} companies.")

    # ── Step 2 & 3: Financial Screening ───────────────────────────────────
    print("\n[2/4] Running financial screening...")
    passed, failed = run_financial_screening(companies)

    print(f"\n      Results: {len(passed)} passed / {len(failed)} failed\n")
    print("      ── Financial Screening Results ──")

    for c in passed:
        m = c["metrics"]
        print(f"      PASS  {c['company_name']:<18} ARR={fmt_usd(c['current_arr'])}  "
              f"Growth={fmt_pct(m['yoy_growth'])}  Burn={fmt_burn(m['burn_multiple'])}")

    for c in failed:
        codes = ", ".join(c["financial_reason_codes"])
        print(f"      FAIL  {c['company_name']:<18} → {codes}")
        details = (f"ARR={fmt_usd(c['current_arr'])}, "
                   f"Growth={fmt_pct(c['metrics']['yoy_growth'])}, "
                   f"Burn={fmt_burn(c['metrics']['burn_multiple'])}")
        insert_rejection(
            company_name=c["company_name"],
            stage="FINANCIAL",
            reason_codes=c["financial_reason_codes"],
            details=details,
        )

    if not passed:
        print("\n  No companies passed financial screening. Exiting.")
        sys.exit(0)

    # ── Step 4: Strategic Agent Analysis ──────────────────────────────────
    print(f"\n[3/4] Running strategic analysis on {len(passed)} companies (Claude API)...")
    print("      This may take 10–30 seconds...\n")

    advanced = []
    strategically_rejected = []

    for company in passed:
        name = company["company_name"]
        print(f"      Analyzing {name}...", end=" ", flush=True)

        try:
            analysis = analyze_company(company)
            score = analysis.get("strategic_fit_score", 0)
            rec = analysis.get("recommendation", "REJECT")
            print(f"Score={score}/10  →  {rec}")

            if is_strategic_advance(analysis):
                advanced.append((company, analysis))
            else:
                strategically_rejected.append((company, analysis))
                insert_rejection(
                    company_name=name,
                    stage="STRATEGIC",
                    reason_codes=["LOW_STRATEGIC_FIT"],
                    details=analysis.get("rationale", ""),
                )
        except Exception as e:
            print(f"ERROR: {e}")
            insert_rejection(
                company_name=name,
                stage="STRATEGIC",
                reason_codes=["ANALYSIS_ERROR"],
                details=str(e),
            )

    # ── Step 5: Generate Reports ───────────────────────────────────────────
    print(f"\n[4/4] Generating reports for {len(advanced)} advancing companies...")
    report_paths = []
    for company, analysis in advanced:
        path = save_report(company, analysis)
        report_paths.append((company["company_name"], path))
        print(f"      Saved: {path}")

    # ── Summary ───────────────────────────────────────────────────────────
    print_header("Pipeline Complete — Summary")
    print(f"\n  Total companies evaluated:  {len(companies)}")
    print(f"  Passed financial screening: {len(passed)}")
    print(f"  Advanced (strategic fit):   {len(advanced)}")
    print(f"  Total rejected:             {len(failed) + len(strategically_rejected)}")
    print(f"    - Financial rejections:   {len(failed)}")
    print(f"    - Strategic rejections:   {len(strategically_rejected)}")

    if advanced:
        print("\n  Companies advancing to due diligence:")
        for name, path in report_paths:
            print(f"    ✓  {name}")
        print(f"\n  Reports saved to: output/reports/")

    print(f"\n  Rejection log: output/rejected.db")
    print()


if __name__ == "__main__":
    main()
