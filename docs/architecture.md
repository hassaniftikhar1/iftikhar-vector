# Architecture

Iftikhar Vector runs on the user's computer. GitHub stores source and documentation. The local browser talks to FastAPI through Vite's loopback proxy. SQLite stores settings, imported history, universe membership, filing facts, transactions and alerts.

| Component | Responsibility |
| --- | --- |
| React and TypeScript | Navigation, charts, research views, forms and source labels |
| FastAPI | Validated local REST routes and browser quote WebSocket |
| Provider adapters | Finnhub quotes and news, SEC EDGAR, opt-in Yahoo history, local Ollama |
| SQLite | Local records and provenance, with no hosted database |
| Calculation modules | Deterministic indicators, scores, FIFO ledger, risk and scenarios |

## Data flow

A single Finnhub WebSocket receives trades for the union of the watchlist and armed alerts. The backend normalizes events and sends local clients updates. REST snapshots supply previous close and session fields and mark other holdings. The REST gate limits calls. Reconnects use bounded exponential backoff. A connected socket can still have stale quotes.

The quote envelope records source, currency, event time, receipt time and mode. Streaming prices older than two minutes are marked stale. Snapshots older than 20 minutes are marked stale. Historical and synthetic values remain labelled. Prices are held in memory; imported history and explicitly fetched SEC facts are stored locally.

## Boundaries

HTTP and WebSocket requests check loopback hosts and permitted origins. Secrets are loaded from the local backend environment. Provider requests never include portfolio records. Opting into local AI can include the portfolio in the context sent to the loopback Ollama server. Do not expose either service externally.

The API provides status, universe and watchlist endpoints, quote streaming, history imports, company facts and news, portfolio and alerts, and calculation endpoints for valuation, backtests, forecasts and wealth. Provider failures produce explicit errors. The demo uses deterministic synthetic records.
