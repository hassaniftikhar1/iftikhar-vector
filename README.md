# Iftikhar Vector

## QUANTH · paper research extension

**Windows** — Extract the full ZIP and launch **QUANTH Windows.cmd**. Choose 1 for paper data and Telegram or 3 for demo. [Windows setup](docs/quanth.md).

[Start here](docs/quanth.md) · [Validation and open work](PROJECT_STATUS.md) · [NVIDIA case](docs/quanth-nvda.md)

Run `bash "Start QUANTH.command"` in the extracted repository with Python 3.11+ for the standalone synthetic lab. No npm, account or API billing required. From the full local Vector UI, choose **QUANTH paper lab** in the sidebar. QUANTH uses an isolated simulation database. Neither service places broker orders.

A local-first investment research terminal for Hassan Iftikhar. Explore US equities, monitor a personal watchlist, and examine portfolio risk and long-term scenarios. All analytics are research aids. The application does not execute trades or guarantee returns.

## Run locally

On macOS, download or clone the `feature/local-research-terminal` branch, then double-click `Start Iftikhar Vector.command`. It installs the local dependencies, starts both services and opens the terminal. Python 3.11+ and Node.js 20.19+ must already be installed. If macOS blocks the downloaded script, review it and run `bash "Start Iftikhar Vector.command"` from the repository folder in Terminal. Keep the launcher window open while using the app.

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

## Live data with Alpaca IEX

Alpaca Basic provides a free IEX feed with up to 30 streamed symbols. It covers one exchange, so prices and volume can differ from consolidated US market data. The free account and API key are required. See the [market-data plan](https://docs.alpaca.markets/us/docs/about-market-data-api) and [account setup](https://docs.alpaca.markets/us/docs/getting-started-with-alpaca-market-data). Review your data agreement before use. The application has no order endpoints.

1. Generate keys in the free [Alpaca paper dashboard](https://app.alpaca.markets/). No paid plan is needed for IEX Basic. Keep both keys private.
2. Start the terminal locally and open **Set up live data** on Overview, or **Settings → Connect live market data**.
3. Enter the key ID and secret in the local form and select **Verify and connect**. The backend checks an IEX snapshot, saves the credentials to `backend/.env` with private file permissions and starts the stream. If verification fails, nothing is saved. Environment variables supplied by your shell take precedence on later restarts.
4. Use **Check live feed** in Settings to inspect a snapshot and recent stream trade. The watchlist displays the feed and quote timestamps. Alerts share the 30-symbol limit.

Alternatively, edit `backend/.env` directly with `VECTOR_MODE=live`, `VECTOR_PROVIDER=alpaca`, `ALPACA_API_KEY_ID` and `ALPACA_API_SECRET_KEY`, then restart the backend. To check the account and feed from the repository root, run

```bash
cd backend
python -m vector_app.check_market AAPL --history --stream-seconds 20
```

Stop the terminal's backend before running the stream check so it does not compete for the account's WebSocket connection. This read-only check prints a snapshot, available daily history and a trade if one arrives. No trade during the window can occur outside market hours or for an inactive symbol. Exit code 2 means no trade arrived. A successful snapshot alone does not establish a live stream.

In Settings, fetch up to five years of available IEX daily bars for a ticker. This replaces its local history and uses split adjustment, excluding the current session. IEX history can have gaps. Alternatively set `VECTOR_PROVIDER=finnhub` and `FINNHUB_TOKEN` for the Finnhub adapter, subject to eligibility and its 50-symbol cap. Finnhub company news requires its own token.

For SEC facts and filings, set `SEC_USER_AGENT` to an application name and your contact email. Restart the backend. Fetch facts or filings from their respective pages.

In Settings, import a permitted, dated universe CSV with `symbol,name,sector` columns. The included 12-name sample is illustrative and does not establish current S&P 500 membership. Import daily history with `date,close` and optional `volume,open,high,low` columns. Select the adjustment policy and name the source. OHLC fields must be complete and consistent. Dates use YYYY-MM-DD. Import replaces history for that ticker.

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

## Public interface preview

The optional GitHub Pages preview runs entirely in the browser with synthetic examples. It has no live market data, private portfolio backend, or credential entry. Watchlist edits are stored in the browser. The full terminal and live Alpaca connection still run locally as described above.

The Pages workflow builds the preview from this branch. Enable **Settings → Pages → Build and deployment → GitHub Actions** once in the repository. The deployment URL appears in the workflow run. See [GitHub's publishing instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
