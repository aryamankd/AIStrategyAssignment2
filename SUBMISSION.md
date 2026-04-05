# Assignment Submission: AI-Assisted M&A Screening System

**Course:** [Course Name]
**Student:** [Your Name]
**Date:** 2026-03-30

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Task Classification — Rule-Based vs. Agent](#2-task-classification--rule-based-vs-agent)
3. [Why Not All-Agent?](#3-why-not-all-agent)
4. [Token Usage Analysis](#4-token-usage-analysis)
5. [Sample Output](#5-sample-output)

---

## 1. System Overview

### What It Does

This system automates the first two stages of a mergers & acquisitions (M&A) pipeline for **StreamCo**, a fictional Netflix-like global streaming platform. Given a CSV of acquisition targets, it:

1. Calculates four financial health metrics for each company
2. Applies hard threshold rules to eliminate companies that don't meet minimum financial criteria
3. Calls the Claude API to assess strategic fit for companies that pass financial screening
4. Generates structured Markdown reports for companies that advance, and logs all rejections to a SQLite database

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    companies.csv (6 targets)                     │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 1: Ingest & Normalize  (ingest.py)                        │
│  • Read CSV with csv.DictReader                                  │
│  • Parse numeric fields (strip $ signs, commas, unicode minus)   │
│  • Parse boolean fields ("yes"/"no" → True/False)               │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 2: Calculate Financial Metrics  (financial_screen.py)     │
│  • YoY revenue growth  = (current_arr − prior_arr) / prior_arr  │
│  • EBITDA margin       = ebitda / current_arr                    │
│  • Cash runway         = cash_balance / monthly_burn             │
│  • Burn multiple       = (monthly_burn × 12) / net_new_arr       │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 3: Threshold Screening  (financial_screen.py)             │
│  • Min ARR:            $5M                                       │
│  • Min YoY Growth:     15%                                       │
│  • Max Burn Multiple:  3×                                        │
│  • Min Cash Runway:    6 months                                  │
└──────────────────┬────────────────────────┬─────────────────────┘
                   │                        │
               PASS (4)                 FAIL (2)
                   │                        │
                   │                        ▼
                   │             ┌─────────────────────┐
                   │             │   rejected.db        │
                   │             │   (SQLite)           │
                   │             │   stage = FINANCIAL  │
                   │             └─────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 4: Strategic Analysis Agent  (agent_analysis.py)          │
│  • System prompt: StreamCo acquirer profile + JSON schema        │
│  • User prompt: structured company profile + financials          │
│  • Claude API: claude-sonnet-4-5-20250929                         │
│  • Output: { strategic_fit_score, product_fit, geo_value,        │
│              risks, recommendation, rationale }                  │
└──────────────────┬────────────────────────┬─────────────────────┘
                   │                        │
            ADVANCE (2-3)              REJECT (1-2)
                   │                        │
                   │                        ▼
                   │             ┌─────────────────────┐
                   │             │   rejected.db        │
                   │             │   stage = STRATEGIC  │
                   │             └─────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 5: Report Generation  (report_generator.py)               │
│  • Deterministic Markdown template                               │
│  • Includes financial summary table, AI score, risks, next steps │
│  • Saved to output/reports/<company>_report.md                   │
└─────────────────────────────────────────────────────────────────┘
```

### File Structure

```
ma_screening/
├── data/
│   └── companies.csv          # 6 acquisition targets
├── output/
│   ├── reports/               # Markdown reports for advancing companies
│   └── rejected.db            # SQLite rejection log
├── config.py                  # Thresholds + StreamCo profile
├── ingest.py                  # CSV ingestion and normalization
├── financial_screen.py        # Metric calculations + threshold rules
├── agent_analysis.py          # Claude API integration
├── report_generator.py        # Markdown report templating
├── database.py                # SQLite operations
├── main.py                    # Pipeline orchestrator
├── token_count.py             # Empirical token counting (tiktoken)
├── requirements.txt
└── SUBMISSION.md
```

---

## 2. Task Classification — Rule-Based vs. Agent

The system deliberately separates tasks into two categories: **deterministic rule-based logic** and **AI agent reasoning**. The table below explains each decision.

| Stage | Task | Approach | Justification |
|-------|------|----------|---------------|
| Ingest & Normalize | Parse CSV, convert types | **Rule-based** | Purely mechanical data transformation. No ambiguity — a "$12,000,000" string always means the integer 12000000. An LLM adds zero value and would cost tokens for a deterministic operation. |
| Calculate YoY Growth | `(curr - prior) / prior` | **Rule-based** | Exact arithmetic formula. The result is objectively correct or wrong — there is no "judgment" involved. Errors must be caught deterministically, not probabilistically. |
| Calculate EBITDA Margin | `ebitda / arr` | **Rule-based** | Same reasoning as above — simple division with a defined formula. |
| Calculate Cash Runway | `cash / monthly_burn` | **Rule-based** | Deterministic arithmetic. Edge cases (profitable company → infinite runway) are handled with an explicit `if burn <= 0` branch, not interpreted by an LLM. |
| Calculate Burn Multiple | `(burn × 12) / net_new_arr` | **Rule-based** | Industry-standard formula. No interpretation needed; any deviation from the formula would be a bug, not a feature. |
| Threshold Screening | Min ARR, min growth, max burn | **Rule-based** | These are hard constraints that must be applied consistently and auditably. If a company has $4.9M ARR, it *always* fails — there should be no circumstance where an LLM reasons around this. Rule-based screening also lets us produce specific, defensible reason codes (`BELOW_MIN_ARR`) for rejected companies. |
| Strategic Fit Assessment | Content fit, geo value, competitive positioning | **Agent (Claude)** | This is the core justification for the hybrid approach. Strategic fit cannot be reduced to a formula. It requires contextual reasoning: Does an AI video recommendation engine complement StreamCo's existing stack? Would a CDN optimization tool help in Southeast Asia where StreamCo has infrastructure gaps? These judgments depend on understanding the *meaning* of the company description, the acquirer's strategy, and the interaction between them — exactly the kind of reasoning that LLMs excel at. |
| Risk Identification | Identify acquisition risks | **Agent (Claude)** | Risks are open-ended and context-dependent (integration risk, regulatory risk, key-person risk, competitive risk). No finite set of rules can enumerate all relevant risks for an arbitrary company. The LLM generates risks appropriate to each specific target. |
| Recommendation | ADVANCE or REJECT | **Agent (Claude)** | The final recommendation synthesizes qualitative factors that are defined in natural language (StreamCo's strategic priorities, deal size preferences, integration timeline expectations). This is judgment, not calculation. |
| Report Generation | Format Markdown output | **Rule-based** | Pure templating. Given the structured output from the agent (a dict with defined keys), rendering it into Markdown is deterministic string formatting. Using an LLM here would be non-reproducible and wasteful. |
| Rejection Logging | Write to SQLite | **Rule-based** | Database I/O is a technical operation with no judgment involved. Deterministic, auditable, and reversible. |

### Summary

The dividing line is: **can this output be derived from a formula or lookup table?**

- If yes → rule-based (fast, cheap, auditable, reproducible)
- If no, and it requires reading natural language, synthesizing multiple contextual signals, or exercising judgment → agent

---

## 3. Why Not All-Agent?

One might argue: "Just send every company to Claude and ask it to screen and analyze everything." This section explains why that design is inferior.

### 3.1 Cost

Financial screening eliminates approximately 30–40% of candidates before they reach the agent. Sending every company to Claude for both screening and strategic analysis means paying for token generation on companies that a simple arithmetic check would immediately disqualify. At scale (hundreds of targets per year), this cost compounds:

- **All-agent approach:** Every company consumes ~2,900 tokens regardless of whether it has $1M ARR or $100M ARR.
- **Hybrid approach:** Only companies passing financial thresholds (~60–70%) consume agent tokens.

### 3.2 Latency

Claude API calls take 5–15 seconds each. A pipeline screening 50 companies that all go through the agent sequentially could take 10–12 minutes. The hybrid approach runs deterministic screening in milliseconds, then only waits on the API for the subset that actually needs reasoning.

### 3.3 Auditability and Compliance

M&A processes have legal and compliance implications. When a company is rejected, the acquirer must be able to document *why* with precision. A rule-based rejection produces a clear, defensible code like `BELOW_MIN_ARR` or `HIGH_BURN_MULTIPLE` that directly references a pre-approved investment policy.

An LLM-generated rejection reason like "the company's financial profile does not meet our criteria" is vague, harder to audit, and creates risk if the rejection is ever challenged. Deterministic rules produce deterministic records.

### 3.4 Reliability and Hallucination Risk

LLMs can hallucinate. If Claude misreads a number in the prompt (e.g., interprets $12M as $1.2M) and makes a financial determination based on that misreading, the error is silent and hard to catch. Deterministic arithmetic on structured data will either produce the correct answer or throw a clearly catchable Python exception.

Keeping the LLM isolated to the strategic analysis task — where its input is a structured, already-validated profile — minimizes the surface area for hallucination errors.

### 3.5 Error Propagation

If financial screening were done by an LLM, a mistake in the financial stage would corrupt all downstream stages: the strategic analysis would be based on an incorrectly qualified company, the report would contain incorrect data, and the rejection log would have incorrect entries. The hybrid architecture creates a clean boundary: errors in financial screening are arithmetically verifiable; errors in strategic analysis are independent.

---

## 4. Token Usage Analysis

### 4.1 Token Estimates (Per Company) — Validated with tiktoken

Token counts were measured empirically using `tiktoken` (cl100k_base encoding, which closely approximates Claude's tokenizer). The counting script is included as `token_count.py`.

**System prompt** (StreamCo profile + schema + instructions):
- **Measured: 543 tokens**

**User prompt** (per company, using ContentAI as representative):
- **Measured: 158 tokens**

**Total input tokens per company: 701 tokens**

**Output** (JSON with score, 3 risks, rationale, recommendation):
- Measured from a representative response: **250 tokens**

**Total tokens per company: ~951 tokens** (input + output combined)

> Note: tiktoken's cl100k_base is an approximation of Claude's tokenizer (typically within ±10%). Actual output length varies by company complexity.

---

### 4.2 Scenario A: All-Agent Approach

In this scenario, every company is sent to Claude for both financial screening and strategic analysis. The agent prompt would need to include the full screening rules AND perform the arithmetic AND make the strategic judgment.

**Additional prompt overhead (screening logic in prompt):**
- Screening criteria description: ~100 tokens
- Financial calculations to request: ~80 tokens
- **Extra overhead per company: ~180 tokens**

**Tokens per company (all-agent):** 951 + 180 = **~1,131 tokens**

In a true all-agent scenario, we'd also need to provide the raw financial data *without pre-computing the metrics*, requiring the LLM to calculate them. The prompt would need to include instructions to compute growth rate, burn multiple, etc. This inflates the user prompt further, but we use the conservative 1,131 estimate.

**Daily volume example (10 companies/day):**

| Metric | All-Agent |
|--------|-----------|
| Companies processed | 10 |
| Tokens per company | ~1,131 |
| **Daily total tokens** | **~11,310** |
| Monthly tokens (22 working days) | ~248,820 |

---

### 4.3 Scenario B: Hybrid Approach (Actual Design)

In the hybrid approach, only companies that pass financial screening reach the agent. Based on the sample dataset (4 of 6 pass, ~67%), but in a realistic deal pipeline with stricter criteria, approximately 30–40% pass financial screening.

Using the observed 4/6 = 67% pass rate from the sample data as a conservative upper bound:

**Tokens per company reaching agent: ~951 tokens**

**Daily volume example (10 companies/day, 67% pass rate):**

| Metric | Hybrid Approach |
|--------|----------------|
| Companies processed total | 10 |
| Companies reaching agent | ~7 (67%) |
| Tokens per agent call | ~951 |
| **Daily total tokens** | **~6,371** |
| Monthly tokens (22 working days) | ~140,162 |

**Compared to all-agent (11,310/day):**
- Daily savings: ~4,939 tokens (**44% reduction**)
- Monthly savings: ~108,658 tokens

---

### 4.4 Realistic Pipeline (Stricter 30% Pass Rate)

In a real M&A pipeline with hundreds of inbound targets, strict financial thresholds typically pass only 20–30% of companies. Using a 30% pass rate:

**Daily volume (10 companies/day):**

| Scenario | Companies to Agent | Daily Tokens | Monthly Tokens |
|----------|--------------------|--------------|----------------|
| All-agent | 10 (100%) | 11,310 | 248,820 |
| Hybrid (30% pass) | 3 (30%) | 2,853 | 62,766 |
| **Savings** | **7 fewer API calls** | **−8,457 (75%)** | **−186,054 (75%)** |

**At scale (100 companies/day):**

| Scenario | Daily Tokens | Monthly Tokens | Est. Monthly Cost* |
|----------|-------------|----------------|-------------------|
| All-agent | 113,100 | 2,488,200 | ~$9.33 |
| Hybrid (30% pass) | 28,530 | 627,660 | ~$2.35 |
| **Savings** | **−84,570/day** | **−1,860,540/mo** | **~$6.98/mo (75%)** |

*Estimated at $3.00/1M input tokens + $15.00/1M output tokens for claude-sonnet-4-5-20250929, blended ~$3.75/1M average

### 4.5 Summary

The hybrid approach is justified both qualitatively (auditability, reliability) and quantitatively (cost, latency). Even at modest volumes, pre-filtering with deterministic rules reduces LLM token consumption by **44–75%** (depending on filter pass rate), while improving the quality and defensibility of rejections. The agent is reserved for tasks that genuinely require reasoning — and delivers higher-quality output because its input is pre-validated and structured.

> All token counts in this section were validated using `tiktoken` (cl100k_base). Run `python3 token_count.py` to reproduce.

---

## 5. Sample Output

### 5.1 Financial Screening Results (from pipeline run)

```
Results: 4 passed / 2 failed

── Financial Screening Results ──
PASS  ContentAI          ARR=$12.0M  Growth=45.0%  Burn=1.29x
PASS  StreamEdge         ARR=$8.0M   Growth=30.0%  Burn=1.82x
PASS  CreatorHub         ARR=$20.0M  Growth=60.0%  Burn=0.56x
PASS  DataAudience       ARR=$15.0M  Growth=35.0%  Burn=0.93x
FAIL  NichePlay          → BELOW_MIN_ARR, LOW_GROWTH, HIGH_BURN_MULTIPLE
FAIL  BurnFast           → HIGH_BURN_MULTIPLE
```

**NichePlay** fails on three criteria: its $3M ARR is below the $5M minimum, its 12% growth is below the 15% minimum, and despite being a small company its annual burn ($2.4M) relative to net new ARR ($321K) gives a burn multiple of 7.5× — far above the 3× cap.

**BurnFast** passes the ARR and growth thresholds but fails the burn multiple check: 80% YoY growth is impressive, but the company is burning $600K/month against $2.2M of net new ARR, giving a burn multiple of 3.24× — just over the limit.

### 5.2 Sample Strategic Analysis Output (JSON from Claude)

```json
{
  "strategic_fit_score": 8,
  "product_fit": "ContentAI's video recommendation engine directly augments
    StreamCo's personalization layer and could be applied across StreamCo's
    15,000-title library to improve content discovery and reduce churn.",
  "geo_value": "ContentAI currently operates in 15 countries with significant
    overlap with StreamCo's highest-growth markets in Western Europe and
    North America, providing a tested regional deployment base.",
  "risks": [
    "Integration complexity: merging recommendation models with StreamCo's
     existing data infrastructure may take 18-24 months, exceeding the
     preferred 12-month timeline.",
    "Key-person risk: if core ML engineers depart post-acquisition, the
     proprietary model quality may degrade.",
    "Data privacy compliance: ContentAI's viewer data practices will require
     audit for GDPR and CCPA alignment before full integration."
  ],
  "recommendation": "ADVANCE",
  "rationale": "ContentAI addresses StreamCo's top strategic priority
    (content technology/personalization) with a proven AI approach at a
    scale that justifies integration investment. The 45% YoY growth
    demonstrates market validation. Despite integration timeline risk,
    the strategic value warrants advancement to due diligence."
}
```

### 5.3 Sample Generated Report (excerpt)

```markdown
# M&A Screening Report — ContentAI

**Generated:** 2026-03-30
**Status:** ADVANCE TO DUE DILIGENCE

## Financial Metrics

| Metric         | Value     | Threshold  | Status |
|----------------|-----------|------------|--------|
| Current ARR    | $12.0M    | ≥ $5M      | PASS   |
| YoY ARR Growth | 45.0%     | ≥ 15%      | PASS   |
| EBITDA Margin  | 10.0%     | —          | —      |
| Cash Runway    | 45.0 months | ≥ 6 months | PASS  |
| Burn Multiple  | 1.29x     | ≤ 3x       | PASS   |

## Strategic Analysis (AI-Assisted)

**Strategic Fit Score:** 8/10  ████████░░
...
```

### 5.4 Rejection Database (SQLite)

The `output/rejected.db` table captures all rejections with stage, date, and reason codes:

```
id | company_name | rejection_stage | rejection_date | reason_codes                              | details
---|--------------|-----------------|----------------|-------------------------------------------|--------
1  | NichePlay    | FINANCIAL       | 2026-03-30     | BELOW_MIN_ARR,LOW_GROWTH,HIGH_BURN_MULTIPLE | ARR=$3.0M, Growth=12.0%
2  | BurnFast     | FINANCIAL       | 2026-03-30     | HIGH_BURN_MULTIPLE                        | ARR=$5.0M, Growth=80.0%
3  | DataAudience | STRATEGIC       | 2026-03-30     | LOW_STRATEGIC_FIT                         | [Claude rationale]
```

This structured log enables downstream reporting, tracks which companies were screened each period, and provides the audit trail required for M&A compliance.

---

*End of Submission*
