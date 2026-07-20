# Structural Hypothesis Research — forced-flow edges, tested honestly

A pre-registered research battery that asks the professional question — **"who is *forced* to
trade?"** — instead of pattern-mining price. Every hypothesis has a structural economic reason to
exist (rebalancing, hedging, benchmark fixes, positioning extremes), and every one is tested with
the same discipline: **frozen spec before code → in-sample test → multiple-testing correction →
one sacred holdout → documented verdict, pass or fail.**

The headline result is a negative one, and that is the point: **of 10 hypotheses tested, 9 were
killed and 1 was borderline.** Rejection is the product.

## The four questions every hypothesis had to pass *before* being coded
1. **Why should it exist?** A named participant is forced to act regardless of price.
2. **Can I observe it?** With data available for free or cheap.
3. **Can I trade it?** On instruments actually accessible to a retail account.
4. **Can I falsify it?** A concrete prediction with pre-registered kill criteria.

## Results (full detail in `RESULTS.md`, specs frozen in `REGISTRY.json`)

| ID | Hypothesis (forced actor) | Verdict |
|----|---------------------------|---------|
| S001 | Turn-of-month rebalancing (pension/payroll flows) | killed |
| S002 | Volatility-regime trend conditioning (vol-target funds) | killed |
| S003 | Options-expiration week (dealer gamma) | killed |
| S004 | London 4pm fix, month-end (benchmark hedgers) | killed |
| S005 | Pre-FOMC drift (de-risking into macro uncertainty) | **borderline** — +26bp/event, t=2.18, bootstrap 98.6%, outlier-robust; **fails Benjamini-Hochberg FDR by 0.0004.** Matches the published Lucca–Moench anomaly. n=36 → observe-only, not tradeable |
| S006 | EIA crude inventory momentum (energy hedgers) | killed |
| S008 | Gold seasonal demand window (physical buyers) | killed |
| S009 | Volume-participation follow-through | killed |
| S010 | COT positioning extremes (12 yrs CFTC data) | killed |
| S011 | Cross-asset relative strength | killed |

The one hypothesis that showed real signal (S005) is the one with decades of academic literature
behind it — exactly what the "structural reason first" thesis predicts. And the pipeline still
refused it: when the test universe grew, the FDR threshold tightened and S005 missed by four
ten-thousandths. The bar rose because more tests were run — automated skepticism scaling with the
search.

## Method notes
- **Pre-registration:** every spec + its kill criteria are frozen in `REGISTRY.json` before the
  test runs. Amendments are timestamped and made only while a test is still PENDING (never after
  seeing a result).
- **Multiple-testing:** Benjamini–Hochberg FDR at q=0.10 across all completed tests.
- **Holdout:** in-sample / out-of-sample split at 2025-01-01 where sample size allows; small-n
  calendar tests are capped at "weak" evidence by design.

## Running it
`python s_tests.py`. Market data is **not** included in this repo (broker-derived / large): index
M15 histories, plus MT5 dumps for FX/oil/gold and the CFTC COT archives. See `REGISTRY.json` for
each test's data source. The value here is the **method and the verdicts**, reproducible from the
frozen specs.

*Part of the Hydra research platform. Companion repo:* **hydra-brain** *(the autonomous version of
this same discipline).*
