# QUANTH • daily paper lab

## Windows 10 and 11 • Telegram paper alerts

1. Install [Python 3.12](https://www.python.org/downloads/windows/) or newer with the Python launcher. Extract the entire branch ZIP to a permanent, private folder under your Windows profile, outside shared and cloud-synced folders.
2. Double-click **QUANTH Windows.cmd**. On first run it creates a virtual environment and installs the time zone database. Choose **3** to try the synthetic dashboard without service keys. Close its console first before switching modes.
3. Choose **1** to activate daily paper monitoring. It reuses existing local Alpaca paper keys or prompts privately. Astra is optional and requires a separately billed OpenAI API key. Keep it off for a zero-API-spend setup.
4. Telegram is selected by default. Use your own bot token and your private chat ID. Start a conversation with your bot first. Approve a test alert and verify delivery. A failed test does not prevent local paper monitoring. To correct settings stop the console, reopen option **1** and select replace. Never share credentials, the configured folder or the database. The private file backend/quanth/.env is plain text protected by your Windows user folder permissions.
5. The first successful data check allows you to enable startup at Windows sign-in. This creates a current-user Startup folder entry and stores a launcher path under LocalAppData/QUANTH. Leave the console minimized and Windows awake and online. Signing out or closing it stops monitoring. Option **2** opens the saved worker. Option **4** checks presence without printing secrets. Option **5** disables future sign-in launches. Keep the project in place or remove startup before moving it.

Open http://127.0.0.1:8765/ on that PC. Verify HISTORICAL EOD and the last session in System. If the market check fails, correct access and retry via option **1**. Missing sessions can require manual reconciliation. New simulated orders require qualifying data and risk approval. Use only one running worker.

## Activate the daily paper worker

Extract the branch to a private, permanent folder outside Downloads or cloud sync. Stop any previous worker first. Run `bash "Activate QUANTH.command"` in the repository root with Python 3.11+. This uses existing local Alpaca paper keys or asks privately in Terminal. Choose optional paid Astra and notification destinations individually. It saves a private environment file and checks the latest completed session before offering Mac login startup. It can submit a new simulated session and send enabled close notifications during that check. No real orders. On Linux the launcher runs in the foreground. For a persistent Linux worker use Compose below.

Use `bash "Activate QUANTH.command" --status` for presence checks without printing credentials. To remove the Mac login worker run `bash "Activate QUANTH.command" --uninstall`. This preserves private settings and the ledger. Login startup requires the Mac to be awake, signed in, and permitted to access the project folder. Use a single scheduler. The browser does not need to stay open.

## Start and stop

On macOS or Linux install Python 3.11 or newer with SQLite and IANA time zones. Extract the complete branch archive. In the directory containing this guide's parent docs folder run

```sh
bash "Start QUANTH.command"
```

Open http://127.0.0.1:8765/ if the browser does not open. The standalone lab needs only the Python standard library. The fixed, seeded demo replays 126 synthetic weekdays once. A red or amber breaker in this replay is intentional. Resume checks does not clear a financial halt. Press Ctrl+C to stop or use `bash "Stop QUANTH.sh"` in the same folder. Run only one scheduler per ledger.

For the full React terminal follow the root README on **this branch**. The private sidebar opens the FastAPI lab at http://127.0.0.1:8000/quanth/ and starts its scheduler on first visit. Use environment variables exported before starting FastAPI. The standalone script additionally loads backend/quanth/.env as shell configuration. Only use a file you wrote and trust. GitHub Pages cannot host the worker.

```sh
export PYTHONPATH=backend
python3 -m unittest discover -s backend/tests -p test_quanth.py -v
python3 -m quanth --once
python3 -m quanth --snapshot private.html
```

The snapshot freezes the selected default NVDA study and ledger for offline review. Keep it private. The CLI honors exported variables. In market mode --once performs one check. A saved snapshot does not poll. The dashboard reloads data every five minutes except on Valuation. System → Check session requests a manual check. Pause blocks commits even during a fetch. Resume, then check. Stopping a server never liquidates holdings.

## Connect a daily research feed

```sh
cp -n backend/quanth/.env.example backend/quanth/.env
chmod 600 backend/quanth/.env
```

Edit the private copy locally. Select QUANTH_MODE=market and set ALPACA_API_KEY_ID and ALPACA_API_SECRET_KEY from the Alpaca paper account. Do not send secrets to chat or git. Use shell quoting around special characters. Restart. A blank market workspace until the first verified close is expected. Check System and Reports for provider, session, receipt time and failure status. Credentials are only used on read requests to Alpaca. Review provider permissions before use.

The worker checks hourly while the host is awake. It takes the newest session at least 45 minutes past the official close in New York. It does not process intraday quotes. An initial run seeds cash and signals, never backfills fictitious historical paper orders. Subsequent runs need exactly the next completed session. Repeating the same day is a no-op. An unexplained gap, invalid data or failed provider check suspends checks. Examine source history and restore a verified ledger before resuming. For a missed session without a reconcilable backup, preserve the original DB and use a new QUANTH_DB path for a fresh forward experiment. Financial breakers permanently block new fills in that ledger while marks continue. Position losses can grow.

Change QUANTH_EUR to 500, 1000, 2500, 5000, 10000, 25000 or 100000. Capital, cost and limit changes isolate histories. Research scenario selection on Strategies only rescales fractional simulations. Limits can be tightened via the example variables. Never store private data in repo-tracked paths.

## Optional outbound services

* QUANTH_ASTRA=1 plus OPENAI_API_KEY enables one [gpt-6.3-astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) Responses request after each newly saved market close. It sends the day, source label and NVDA 20-session distribution. No positions, tokens from other services, or raw text are sent. Store is false. No tools are attached. Model text is escaped and only displayed. Failure leaves deterministic results intact. The optional report does not train models, size positions or change risk policy. Verify project access and API billing separately.
* QUANTH_TELEGRAM=1 plus bot token and chat ID, or QUANTH_EMAIL=1 plus SMTP settings (implicit TLS, port 465), sends close summaries with fill symbols, moves and volume flags, and suspension notices. Only enable for destinations you control. No chat commands. Delivery failures go to System.
* Software and demo require €0 in subscriptions. Hardware, hosting and feeds are separate. At the [listed standard rates](https://developers.openai.com/api/docs/models/gpt-6.3-astra) of $8 and $40 per million input and output tokens, 22 calls with 500 input and 1,400 output tokens each would cost about $1.32 before taxes. This is a usage illustration. Check current prices.

## Persistent deployment

```sh
docker compose -f compose.quanth.yaml up -d --build
docker compose -f compose.quanth.yaml logs -f
docker compose -f compose.quanth.yaml down
```

Create the private .env first. The image copies only application code. Keep the published port on loopback. On a VPS tunnel with `ssh -L 8765:127.0.0.1:8765 user@host`. Never publish the unauthenticated service. The ledger lives in the named volume. Do not use down -v. For a local backup stop the service and copy data/local/quanth.db to an encrypted private location. Restore while stopped, preserving the old file first. For Docker use `docker compose -f compose.quanth.yaml stop` then `docker compose -f compose.quanth.yaml cp quanth:/app/data/local/quanth.db ./quanth-backup.db`. Reverse the copy for restore and verify ownership before restarting. Inspect SQLite PRAGMA integrity_check and latest report.

## Method and assumptions

* Inputs are [Alpaca IEX adjusted daily bars](https://docs.alpaca.markets/us/reference/stockbars), the [market calendar](https://docs.alpaca.markets/us/reference/legacycalendar) and [ECB USD per EUR](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html). Price in EUR equals adjusted USD close divided by reference FX. Carry only the latest prior ECB observation up to four calendar days. Values are adjusted units, not broker shares. Adjustment revisions and the single-venue feed create basis risk. No dividend is separately credited. Common history begins after ARM listing and uses at most four years. A fixed current list is subject to selection and survivorship bias. Calendar completeness, positive finite OHLCV, duplicates and extreme moves are checked. Retry GET failures twice. A price gap over 20% in pending or held assets blocks execution.
* Alpha Vantage, FMP and Twelve Data remain alternatives subject to plan and data rights. The [existing source review](data-sources.md) covers Finnhub, Yahoo and SEC. Use Vector for news and SEC facts. FRED vintage data would be needed before adding historical macro signals. No news, macro or company facts enter QUANTH signals. No text source can call a tool.
* Arithmetic return is P(t)/P(t−1) − 1. Log return is ln of this price ratio. Annualize sample standard deviation by √252. Sharpe uses zero cash yield, Sortino divides by root mean square negative returns including zero for nonnegative days. CAGR uses 252 sessions per year. Calmar divides CAGR by absolute maximum peak loss. VaR is minus the empirical lower quantile and ES is minus the tail mean. Beta uses covariance divided by SPY variance. Arithmetic alpha uses 252 times mean residual. TE is annual active volatility. IR divides annual active mean by TE. Zero-variance ratios are undefined. Proxy ETFs include tracking effects. Cash is unremunerated.
* Twenty-session bands use two sample standard deviations. EMA starts at first close. Simple RSI uses gains over total absolute moves. Regime is descriptive, based on SPY distance from its 200-session average with a ±3% neutral band. Trend uses the 200-day mean, momentum uses 60 days, breakout the previous 20, reversion one standard deviation below the 20-day mean, low volatility a 1.5% daily cutoff. Logistic uses a 55% threshold. All are fixed experiments.
* Online logistic regression predicts next positive EUR return using clipped 1, 5 and 20-session returns scaled by trailing volatility and √h. Update only after the outcome with learning rate .015 and L2 coefficient .01. Warmup 200 sessions, then chronological validation and forward halves. Training continues after each observed label. This is prequential evaluation, not an untouched holdout. Brier is mean squared probability error. No auto-promotion.
* The Monte Carlo engine samples five-session contiguous blocks with replacement from up to 756 returns. Seed 741, 1,200 paths. Forecast quantiles describe simulated outcomes, not confidence in model quality. Event studies count downward crossings from running highs and skip overlaps per threshold and horizon. Seed 311, 400 median bootstrap draws when n ≥ 8. Dependence persists across thresholds and horizons.
* A signal at close t can trade only at t+1 close. Research series start in cash and sell at the final close. Periodic buys divide capital equally every 21 sessions. Entry purchases divide cash by 1 + cost, sales multiply by 1 − cost. The configurable 15 bp one-way assumption represents 5 bp each for FX, spread and slippage with zero fixed commission. No tax, partial-fill or order-book model. Minimum variance uses 300 Frank-Wolfe iterations on the long-only simplex using 126 pre-period returns. Inverse volatility and equal allocation are buy-and-hold comparisons. Research sleeves are unconstrained by paper limits.
* In market mode only the trend rule can propose candidates. Require positive net wealth growth, higher net return and Sharpe than SPY, at least 252 paired returns and positive mean active return after subtracting three standard errors using five-lag Bartlett autocovariances. This exploratory screen mitigates noise without proving significance under repeated selection. The demo bypasses the evidence screen to exercise fills. No machine learning or language model can override it.
* Entry budget = 0.5% NAV divided by max(3%, 2 × daily volatility) plus round-trip friction in the denominator, then divided by 1 + portfolio-weighted positive correlations. Apply remaining cash, 15% name, 35% industry bucket and 0.01% of session EUR turnover caps. Minimum turnover €1m. Require valid volatility and no duplicate position. Caps apply on entry. Marks drift. The 2% daily, 5% rolling five-session and 10% high-water loss locks stop orders, including sales. They do not guarantee loss bounds. No leverage, shorts, derivatives or broker writes.
* DCF uses five growing discounted firm cash flows plus Gordon terminal value at year five, subtracts net debt and divides by shares. All inputs are user assumptions. Discount must exceed terminal growth.
