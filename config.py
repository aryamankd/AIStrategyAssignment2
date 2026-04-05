# config.py — Thresholds and acquirer profile

# ── Financial screening thresholds ──────────────────────────────────────────
THRESHOLDS = {
    "min_arr": 5_000_000,          # $5M minimum ARR
    "min_yoy_growth": 0.15,        # 15% minimum YoY revenue growth
    "max_burn_multiple": 3.0,      # 3x maximum burn multiple
    "min_cash_runway_months": 6,   # 6 months minimum cash runway
}

# ── Strategic scoring threshold ──────────────────────────────────────────────
MIN_STRATEGIC_SCORE = 6  # Out of 10; below this → strategic reject

# ── StreamCo acquirer profile (injected into agent system prompt) ────────────
STREAMCO_PROFILE = """
StreamCo is a global subscription video-on-demand (SVOD) platform operating in 190 countries
with 280 million subscribers. StreamCo's strategic priorities for M&A are:

1. CONTENT TECHNOLOGY: Tools that improve content discovery, personalization, and
   recommendation quality. Particularly interested in AI/ML approaches that can be
   applied across our 15,000-title library.

2. STREAMING INFRASTRUCTURE: Technologies that reduce delivery costs, improve
   stream quality, reduce buffering, or enable new content formats (live, interactive).

3. CREATOR & CONTENT SUPPLY: Platforms that help us source, develop, or monetize
   content from independent creators — especially in underserved markets.

4. AUDIENCE INTELLIGENCE: Data and analytics tools that improve our understanding
   of viewer behavior, improve retention models, or enable better content investment
   decisions.

5. GEOGRAPHIC EXPANSION: Companies with established presence in regions where
   StreamCo has low penetration (Southeast Asia, Latin America, Middle East, Africa).

StreamCo is NOT interested in:
- Acquiring content libraries outright (we license, not buy)
- Social media or short-form video platforms
- Ad-tech or ad-supported streaming models
- Hardware plays

Ideal acquisition profile: B2B SaaS or platform companies, ideally with existing
media/streaming customers, that can be integrated into StreamCo's tech stack within
12 months. Deal size preference: $50M–$500M.
"""
