# Decisions

## Local-first execution

Use a local FastAPI service, React and SQLite. GitHub stores source and documentation. No paid services or cloud backend are required. Reuse an existing stack if repository inspection supports it.

## Streaming and historical data

Finnhub is the initial candidate for qualified personal use. Verify the user's entitlement before enabling live mode. Use a single upstream connection, with the current free-plan limit of 50 symbols as an upper bound. Keep historical bars separate because the stock-candles endpoint is marked premium. CSV import is the fallback until a suitable zero-cost source is verified.

## Universe provenance

S&P 500 membership requires a dated source and may involve data rights. Accept a validated user-provided file until a permitted source is established. Use clearly marked synthetic or sample symbols for tests. A small demo list is incomplete and must be labelled as such.

## Privacy and security

Use loopback binding, restricted origins and backend-only tokens. Exclude local environment files, databases and personal data from Git. Retain provider data only as permitted. No broker connection or order execution is in scope.

## Research and AI

Make metrics reproducible and show assumptions and missing values. Future forecasts are scenarios with uncertainty. Add Ollama only after the underlying data and calculations are reliable.

## Repository workflow

Use this repository as the shared record for ChatGPT Work and Copilot. Track implementation tasks in issues and review changes in pull requests.

## Implemented research modules

The terminal includes deterministic technical measures, transparent factor scores, a FIFO ledger, DCF sensitivity, backtests, bootstrap forecasts and wealth scenarios. The local Ollama adapter is optional. Provider access still requires local validation.

## Copilot cost control

Keep Copilot instructions and review tasks in the repository. Do not start a paid coding agent or review without checking the account's allowance and spending controls. GitHub documents [code review eligibility](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/code-review) and [individual billing](https://docs.github.com/en/copilot/concepts/billing-and-usage/individuals/billing).

## Alpaca IEX option

Add a documented free Basic IEX market-data adapter with a 30-symbol limit, read-only snapshot and history endpoints, and one authenticated stream. Use explicit IEX labels. Google Finance pages do not establish an API entitlement. A local connectivity check requires the user's private Alpaca credentials.
