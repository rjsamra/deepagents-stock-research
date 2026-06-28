---
name: equity-research
description: Methodology for comparing two listed equities — metrics, risks, and due diligence.
---

# Equity Research Skill

Use this skill when comparing two stocks for investment research.

## Workflow

1. **Profile** — sector, market cap, valuation multiples, 52-week range
2. **Financials** — revenue, EBITDA/operating margin, net debt, ROE, EPS growth (annual + quarterly)
3. **News & sentiment** — recent headlines, analyst recommendation trends
4. **Annual report themes** — strategy, segment mix, capex, management outlook (from IR/PDF or yfinance fallback)
5. **Risks** — cyclical, regulatory, FX, competitive, company-specific
6. **Synthesis** — comparison table, risk summary, due diligence checklist, balanced memo

## Key metrics to compare

| Metric | Why it matters |
|--------|----------------|
| Revenue growth (YoY) | Top-line momentum |
| EBITDA / operating margin | Profitability quality |
| Net debt / EBITDA | Leverage |
| ROE | Capital efficiency |
| Trailing / forward P/E | Valuation |
| Dividend yield | Income component |
| Beta | Volatility vs market |

## Output standards

- Write all deliverables under `/workspace/output/`
- Cite data source and date for each figure
- Flag missing or stale data explicitly
- **Never** issue a definitive buy/sell/hold recommendation
- Frame trade-offs and list concrete due diligence steps

## Indian auto sector context

- **Tata Motors**: passenger vehicles, commercial vehicles, JLR (luxury); EV push (Nexon, Punch); JLR FX exposure
- **Mahindra**: SUVs, farm equipment, tractors; rural demand sensitivity; EV (BE lineup)

When comparing Tata Motors vs Mahindra, segment mix differences make direct P/E comparison less meaningful — note this in the memo.
