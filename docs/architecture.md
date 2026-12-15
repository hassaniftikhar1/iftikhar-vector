# Architecture

## Scope

Iftikhar Vector runs as a single-user application on the local computer. Milestone 1 delivers a searchable universe and a configurable live US-stock watchlist. The public repository contains code and documentation. Provider credentials and personal records stay local.

## Components

| Component | Responsibility |
| --- | --- |
| React, TypeScript and Vite | Search, watchlist, quote display and connection status |
| FastAPI | Local REST endpoints, browser WebSocket and provider lifecycle |
| Market-data adapter | Normalize provider quotes and trades, enforce entitlements, reconnect and report errors |
| SQLite | Local watchlist and settings, with portfolio records added later |
| Universe import | Validate a user-supplied constituent list with source and as-of date |

Use one upstream Finnhub WebSocket per API key. The backend distributes normalized updates to local clients. Enforce the verified symbol limit on the union of active subscriptions. Track subscriptions and replay them after reconnecting with bounded exponential backoff and jitter.

## Proposed local interface

| Route | Purpose |
| --- | --- |
| GET /api/v1/status | Provider configuration and connection state, without secrets |
| GET /api/v1/symbols?q= | Search the imported universe |
| GET, PUT /api/v1/watchlist | Read or replace the local watchlist |
| WS /api/v1/quotes | Stream normalized quote updates and connection events |

Validate symbols and limit sizes on the server. A trade event supplies a last price and event time. Fetch previous close and session fields separately when available and permitted. Compute change only when the relevant reference close is known. Keep reference timestamps and session definitions visible. Never infer total daily volume from an incomplete trade stream.

## Data flow and freshness

Normalize each event with symbol, price, currency, provider, event timestamp, receipt timestamp and data status. Reject invalid or out-of-order events where appropriate. Display connection health and quote age separately. An open socket can have no recent trades. Market-session labels must account for exchange time zones and holidays, or indicate that the session is unknown.

Keep streaming quotes in memory initially. Persist provider data only when its terms allow it. Store watchlist preferences locally. Avoid logging tokens or full authenticated URLs. Make demo mode explicit and keep fixtures isolated from live mode.

## Security

Bind to localhost by default. Allow only the configured local frontend origin for HTTP and WebSocket requests. Validate input, limit request sizes and avoid wildcard CORS. Protect state-changing endpoints against cross-origin requests. Keep API keys in a backend-only environment file excluded from Git. Do not send portfolio data to a provider.

## Extension points

Historical prices, SEC filings, news and future Ollama inference use separate adapters. Each adapter exposes provenance and unavailable states. Add valuation, scoring and backtests after validating their required inputs. Ollama is optional and receives only data the user has chosen to share with the local model.
