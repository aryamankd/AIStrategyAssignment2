# token_count.py — Empirical token counting using tiktoken
#
# Claude uses a custom tokenizer, but tiktoken's cl100k_base (used by GPT-4)
# provides a close approximation (typically within ±10%). This script counts
# actual tokens in the system prompt and a sample user prompt to validate
# the estimates in SUBMISSION.md.

import tiktoken
from config import STREAMCO_PROFILE, MIN_STRATEGIC_SCORE
from agent_analysis import SYSTEM_PROMPT, _build_user_prompt
from financial_screen import compute_metrics

# Sample company (ContentAI from the dataset)
SAMPLE_COMPANY = {
    "company_name": "ContentAI",
    "sector": "AI/ML",
    "description": "AI-powered video recommendation and personalization engine for streaming platforms",
    "headquarters": "San Francisco CA",
    "current_arr": 12_000_000,
    "prior_arr": 8_275_860,
    "ebitda": 1_200_000,
    "cash_balance": 18_000_000,
    "monthly_burn": 400_000,
    "content_library_size": 0,
    "countries_operating": 15,
    "subscription_model": True,
    "api_integrations": True,
}


def main():
    enc = tiktoken.get_encoding("cl100k_base")

    # Add metrics to sample company
    metrics = compute_metrics(SAMPLE_COMPANY)
    company = {**SAMPLE_COMPANY, "metrics": metrics}

    # Count system prompt tokens
    sys_tokens = len(enc.encode(SYSTEM_PROMPT))

    # Count user prompt tokens
    user_prompt = _build_user_prompt(company)
    user_tokens = len(enc.encode(user_prompt))

    # Estimate output tokens (based on typical JSON response size)
    sample_output = '''{
  "strategic_fit_score": 8,
  "product_fit": "ContentAI's video recommendation engine directly augments StreamCo's personalization layer and could be applied across StreamCo's 15,000-title library to improve content discovery and reduce churn.",
  "geo_value": "ContentAI currently operates in 15 countries with significant overlap with StreamCo's highest-growth markets in Western Europe and North America, providing a tested regional deployment base.",
  "risks": [
    "Integration complexity: merging recommendation models with StreamCo's existing data infrastructure may take 18-24 months, exceeding the preferred 12-month timeline.",
    "Key-person risk: if core ML engineers depart post-acquisition, the proprietary model quality may degrade.",
    "Data privacy compliance: ContentAI's viewer data practices will require audit for GDPR and CCPA alignment before full integration."
  ],
  "recommendation": "ADVANCE",
  "rationale": "ContentAI addresses StreamCo's top strategic priority (content technology/personalization) with a proven AI approach at a scale that justifies integration investment. The 45% YoY growth demonstrates market validation. Despite integration timeline risk, the strategic value warrants advancement to due diligence."
}'''
    output_tokens = len(enc.encode(sample_output))

    total_input = sys_tokens + user_tokens
    total = total_input + output_tokens

    print("=" * 55)
    print("  Token Count Analysis (tiktoken cl100k_base)")
    print("=" * 55)
    print(f"\n  System prompt:        {sys_tokens:>6} tokens")
    print(f"  User prompt:          {user_tokens:>6} tokens")
    print(f"  ─────────────────────────────────")
    print(f"  Total input:          {total_input:>6} tokens")
    print(f"  Estimated output:     {output_tokens:>6} tokens")
    print(f"  ─────────────────────────────────")
    print(f"  Total per company:    {total:>6} tokens")

    print(f"\n  ── Scaling Estimates ──")
    print(f"\n  Hybrid approach (67% pass rate, 10 companies/day):")
    daily_hybrid = int(total * 0.67 * 10)
    print(f"    Daily tokens:       {daily_hybrid:>6}")
    print(f"    Monthly (22 days):  {daily_hybrid * 22:>6}")

    print(f"\n  All-agent approach (100%, 10 companies/day):")
    overhead = 180  # extra tokens for screening instructions
    all_agent_per = total + overhead
    daily_all = all_agent_per * 10
    print(f"    Per company:        {all_agent_per:>6} tokens")
    print(f"    Daily tokens:       {daily_all:>6}")
    print(f"    Monthly (22 days):  {daily_all * 22:>6}")

    savings_pct = (1 - daily_hybrid / daily_all) * 100
    print(f"\n  Hybrid savings:       {savings_pct:.0f}%")
    print()


if __name__ == "__main__":
    main()
