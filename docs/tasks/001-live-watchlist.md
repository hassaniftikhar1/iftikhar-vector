# Copilot task 001 — Local live watchlist

## Goal

Implement the first end-to-end local watchlist in the intended Iftikhar Vector repository. Read the README, .github/copilot-instructions.md and docs/ first. Inspect Git status and preserve unrelated changes. Reuse a suitable existing stack or scaffold React, TypeScript, Vite and FastAPI in an empty repository.

## Scope

1. Add a backend market-data adapter and a Finnhub implementation gated by a locally configured token and verified account entitlement.
2. Maintain one upstream WebSocket per key. Enforce the current verified symbol cap, up to 50. Support adding and removing subscriptions and replay them after bounded reconnect backoff.
3. Expose local status, symbol search, watchlist and quote-stream endpoints. Validate symbols, restrict origins and bind to loopback.
4. Build a minimal UI with watchlist editing, last price, source, event timestamp and connection status. Show change only when a valid previous close is available. Label stale, unavailable and demo states.
5. Support a dated user-provided universe file with validation. Use a clearly labelled small demo fixture until a permitted full constituent list is supplied.
6. Add a backend-only .env.example, Git exclusions and local run instructions. Use SQLite for local watchlist settings if needed.

## Acceptance checks

- Offline tests cover normalization, missing reference prices, subscription limits, disconnect and reconnect, and invalid input.
- The frontend shows connection and data freshness accurately. Demo data cannot be mistaken for live data.
- The app and tests start without a live token in explicitly labelled demo mode.
- Tokens never appear in frontend bundles, logs or Git. Provider data is not committed.
- Document the command to run the frontend and backend, test results, and any unverified live-account behavior.

## Handoff

Report changed files, commands and results, remaining risks and a concise diff summary. Keep historical charts, portfolio analytics, scoring, forecasts and Ollama outside this task.
