# agent_analysis.py — Claude API call for strategic M&A analysis

import json
import anthropic
from dotenv import load_dotenv
load_dotenv()
from config import STREAMCO_PROFILE, MIN_STRATEGIC_SCORE


client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-5-20250929"

OUTPUT_SCHEMA = """{
  "strategic_fit_score": <integer 1-10>,
  "product_fit": "<one sentence: how the product integrates with StreamCo>",
  "geo_value": "<one sentence: geographic expansion value>",
  "risks": ["<risk 1>", "<risk 2>", "<risk 3>"],
  "recommendation": "<ADVANCE | REJECT>",
  "rationale": "<2-3 sentences justifying the recommendation>"
}"""

SYSTEM_PROMPT = f"""You are a senior M&A analyst at StreamCo, evaluating potential acquisition targets.

ACQUIRER PROFILE:
{STREAMCO_PROFILE}

Your job is to evaluate acquisition targets on strategic fit. You will receive a structured
company profile and must return a JSON object matching EXACTLY this schema:

{OUTPUT_SCHEMA}

Rules:
- strategic_fit_score must be an integer from 1 (poor fit) to 10 (exceptional fit)
- recommendation must be exactly "ADVANCE" or "REJECT"
- Scores of {MIN_STRATEGIC_SCORE} or above → ADVANCE; below {MIN_STRATEGIC_SCORE} → REJECT
- Be specific and grounded — reference StreamCo's stated priorities
- Return ONLY valid JSON. No markdown fences, no extra text.
"""


def _build_user_prompt(company: dict) -> str:
    m = company["metrics"]

    def fmt_pct(v):
        return f"{v * 100:.1f}%" if v is not None else "N/A"

    def fmt_usd(v):
        return f"${v:,.0f}" if v is not None else "N/A"

    def fmt_x(v):
        return f"{v:.2f}x" if v is not None else "N/A (cash-flow positive)"

    def fmt_mo(v):
        return f"{v:.1f} months" if v is not None else "N/A (cash-flow positive)"

    return f"""ACQUISITION TARGET PROFILE

Company: {company['company_name']}
Sector: {company['sector']}
Description: {company['description']}
Headquarters: {company['headquarters']}
Countries Operating: {company['countries_operating']}

FINANCIAL SUMMARY
  Current ARR:      {fmt_usd(company['current_arr'])}
  YoY ARR Growth:   {fmt_pct(m['yoy_growth'])}
  EBITDA Margin:    {fmt_pct(m['ebitda_margin'])}
  Cash Runway:      {fmt_mo(m['cash_runway_months'])}
  Burn Multiple:    {fmt_x(m['burn_multiple'])}

PRODUCT CHARACTERISTICS
  Subscription Model:   {'Yes' if company['subscription_model'] else 'No'}
  API Integrations:     {'Yes' if company['api_integrations'] else 'No'}
  Content Library Size: {company['content_library_size']:,} titles (0 = no owned content)

Evaluate this company's strategic fit for StreamCo and return the JSON schema."""


def analyze_company(company: dict) -> dict:
    """
    Call the Claude API to get a strategic analysis of the company.

    Returns the parsed JSON response dict, augmented with the raw response text
    under the key '_raw_response' for debugging.

    Raises ValueError if the API returns unparseable JSON.
    """
    user_prompt = _build_user_prompt(company)

    message = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw = message.content[0].text.strip()

    # Strip markdown fences if the model wraps the JSON
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Agent returned non-JSON for {company['company_name']}:\n{raw}"
        ) from exc

    result["_raw_response"] = raw
    return result


def is_strategic_advance(analysis: dict) -> bool:
    return analysis.get("recommendation", "REJECT").upper() == "ADVANCE"
