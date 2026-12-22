# QUANTH validation record • 22 December 2026

Initial research release on feature/quanth-paper-lab. [Operations and mathematical notes](docs/quanth.md) · [NVIDIA historical study](docs/quanth-nvda.md)

| Phase | Working scope | Remaining work |
|---|---|---|
| 1 Architecture | Python library, standalone service, FastAPI mount, private React navigation | Hosting and uptime verification |
| 2 Inputs | Calendar, IEX bars, ECB FX, SQLite, provider guards | Verify credentials, entitlements, missing-session reconciliation and full-history revisions |
| 3 Statistics | Returns, technicals, risk ratios, correlation, bootstrap | Stationarity, cointegration, conditional volatility, latent regimes |
| 4 Learning | Online logistic learner, chronological scoring | Probability calibration, challengers, promotion controls, drift and rollback |
| 5 Testing strategies | Six rules, hold, periodic investing, ETFs and cash | Locked holdout, nested walk-forward, multiplicity audit, long crisis histories |
| 6 Portfolio | Equal, inverse volatility, minimum variance and separate order checks | More optimizers, partial fills, realistic historical spreads and impact |
| 7 Automation | Hourly checks, daily simulation, persistence, breaker and pause | Reconcile missed sessions, dedicated operations monitor |
| 8 UI | Twelve functional lab views plus existing Vector research tools. Closing reports with trailing periods, optional outbound alerts and Astra | No separate opening report, economic calendar, sentiment model or automated fundamental scenarios |
| 9 Deployment | Mac launcher, CLI, Compose recipe, backup notes, tests | Docker unavailable locally. No always-on host deployed |
| 10 Review | Reproducible self-checks and automated CI | Independent mathematical and security audit outstanding |

## Evidence

Local Python 3.12 unittest discovery for test_quanth.py passed 17 tests. A Node DOM/canvas stub exercised all twelve views. GitHub [run 50939048891](https://github.com/hassaniftikhar1/iftikhar-vector/actions/runs/50939048891) on 087da43 passed backend discovery, frontend tests, production build and the Chromium navigation and pause test. Check the latest PR run for later additions. Local socket binding, outbound provider calls and local Chrome launch were unavailable. No authenticated feed, paid inference, SMTP or Telegram delivery was tested. Do not equate mocked requests with verified connectivity.

Seed 741 synthetic fixture, €1,000, 15 bp one way, 126 replay sessions produced 31 fills and €3.72 fees. The daily circuit breaker halted orders. Existing positions continued to move. Final marked value €1,143.46 is a software check only. In the NVDA-labelled fixture the logistic model had 51.38% directional accuracy on 290 forward labels and Brier 0.25084, worse than 0.25 for a constant half probability. The separate logistic strategy lost 5.59% net while synthetic hold gained 78.86%. No statistically credible real-market advantage has been established. Do not infer investment performance from generated series.

Next verification should use an authorized market-data account and at least two consecutive completed sessions. Confirm calendar, FX, provider coverage, no stale fills and restart continuity. Preserve out-of-sample observations before expanding the model set. There is no live execution endpoint.
