# Iftikhar Vector

A local-first investment research terminal for Hassan Iftikhar. Explore US equities, monitor a personal watchlist, and examine portfolio risk and long-term scenarios. All analytics are research aids. The application does not execute trades or guarantee returns.

## Run locally

Requirements are Python 3.11+ and Node.js 20.19+ or 22+. No API key is needed for the synthetic demo.

In the repository root, on macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
python -m uvicorn vector_app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In a second terminal

```bash
cd frontend
npm ci
npm run dev
```

Open [the local terminal](http://127.0.0.1:5173). On Windows, use `py -m venv .venv`, `.venv\\Scripts\\Activate.ps1`, and `Copy-Item backend/.env.example backend/.env`. The remaining commands are the same with `python` in place of `python3`.

## Live data

1. Check [data sources](docs/data-sources.md) and your eligibility for Finnhub personal use.
2. Set `FINNHUB_TOKEN` and `VECTOR_MODE=live` in the local `backend/.env`, then restart the backend. A single upstream stream serves the selected watchlist and active alerts, within the 50-symbol cap. Quote snapshots for other holdings are rate limited.
3. For SEC facts and filings, set `SEC_USER_AGENT` to an application name and your contact email. Restart the backend. Fetch facts or filings from their respective pages.
4. In Settings, import a permitted, dated universe CSV with `symbol,name,sector` columns. The included 12-name sample is illustrative and does not establish current S&P 500 membership.
5. Import daily history with `date,close` and optional `volume,open,high,low` columns. Select the adjustment policy and name the source. OHLC fields must be complete and consistent. Dates use YYYY-MM-DD. Import replaces history for that ticker.

The optional unofficial Yahoo adapter requires reviewing its terms, installing `backend/requirements-research.txt`, and setting `YFINANCE_ENABLED=1`. Its Settings action replaces the selected ticker's local history. No third-party data is bundled.

## Portfolio and privacy

The SQLite database defaults to `data/local/vector.sqlite`. Record deposits before buys. The ledger supports long-only FIFO trades, fees, withdrawals and dividends in USD. Back up the database privately. Environment files, databases and local data are ignored by Git. Never publish your portfolio or API key. The services bind to loopback and should not be exposed to the internet.

Alerts run while the backend is active. Browser notifications require an open browser tab and explicit permission. The optional Local AI page connects only to Ollama on `127.0.0.1:11434` and requires an installed local model. It is not needed to run the terminal.

## Checks

```bash
PYTHONPATH=backend python -m unittest discover -s backend/tests -v
cd frontend
npm test
npm run build
```

For browser checks, install Playwright Chromium with `npx playwright install chromium`, then run `npm run test:e2e`. These checks use a temporary demo database. A live Finnhub key, SEC access and Ollama require separate local verification.

## Project record

- [Architecture](docs/architecture.md)
- [Data sources and limits](docs/data-sources.md)
- [Methodology](docs/methodology.md)
- [Roadmap](docs/roadmap.md)
- [Decisions](docs/decisions.md)
- [Copilot collaboration](docs/collaboration.md)
- [Copilot instructions](.github/copilot-instructions.md)

Original code is MIT licensed. Third-party dependencies and data retain their own licences and terms.
