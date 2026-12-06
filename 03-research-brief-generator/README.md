# Research Brief Generator

![Research brief generator page](screenshots/app.png)

Produces a one-page market brief on **India's AI market** where every figure links to a cited source, and checks its own work before showing the brief.

## Problem
Market-size numbers are easy to copy wrongly and hard to trace. This tool makes each number traceable to a quote on a source page, and flags where sources disagree instead of picking one silently.

## Approach
- `sources.json` holds 4 sources and 13 claims. Each claim stores the figure, the exact quote it came from and the source URL.
- The brief text is written with placeholders such as `{f1}`. A figure can only appear in the brief through a claim, so an unsourced number cannot be rendered.
- `verify.py` runs 8 automatic checks on every brief (see below).
- `app.py` is a web interface: tick which sources to include, see the brief, see the fact-check, download or print to PDF (fits one A4 page).

## Run
    pip install flask
    python app.py          # open http://127.0.0.1:5000
    python brief.py        # writes brief.html and prints the checks
    python test_brief.py   # writes test_results.txt

## Evidence of checking
`test_results.txt`: 14 tests, all passing. Four are deliberate break tests (uncited number, figure not in its quote, unknown source, wrong unit conversion) which must be caught, and they are.

| Source | How it was read |
|---|---|
| Fortune Business Insights | Page fetched; quotes found in page text |
| IMARC Group | Page fetched; the 2024 all-AI figure came from the page's text excerpt |
| Ken Research | **Search-result excerpt only**, page not opened in full |
| BCG via MIT Sloan Management Review India | **Search-result excerpt only**, BCG's report not opened |

## Findings worth knowing
- Sources disagree a lot. For 2024, Fortune Business Insights (USD 9.51 billion) is 7.6 times IMARC (USD 1,251.8 million). For 2025, Fortune is 1.28 times Ken Research.
- Fortune's and Ken Research's stated CAGRs match their own start and end values (39.0% and 25.0%).
- **IMARC's generative-AI CAGR does not reconcile.** 2025 to 2034 values imply 17.1%, but the stated rate is 14.59%. The stated period is 2026 to 2034, so the gap may be a different base year. I could not confirm this, so the brief flags it rather than explaining it away.

## What failed or is limited
- The first print version ran to 2 pages; I tightened the print layout to fit one.
- Two of four sources are search excerpts. Before using this for a real decision, open those pages and confirm the quotes.
- Figures are commercial forecasts. The brief does not say which is right.
- One topic only. Adding a topic means writing a new `sources.json`.

## Responsible use
No personal data. Every figure is cited and traceable. Nothing is published automatically; a person reviews the brief first.

Built with AI assistance (Claude). Sources were searched and read on 5 December 2026.
