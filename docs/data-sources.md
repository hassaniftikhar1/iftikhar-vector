# Data sources

Reviewed 15 December 2026 using public documentation. Recheck terms and account entitlements before enabling a provider. No authenticated API call or live stream was tested during this audit.

| Source | Intended use | Cost and access | Limits and caveats | Decision |
| --- | --- | --- | --- | --- |
| [Finnhub pricing](https://www.finnhub.io/pricing), [API docs](https://finnhub.io/docs/api), [registration](https://finnhub.io/register) | US quotes, trades WebSocket, possible company news | Free tier listed at $0 for personal use, API key required | Pricing lists 60 API calls/minute and 50 WebSocket symbols. Docs specify one WebSocket connection per key. Stock candles are marked premium. Registration requires qualified non-professional use or written approval for professional use. Terms and account entitlements apply. | Candidate for local personal live watchlist. Verify eligibility and access before enabling. Do not redistribute the feed or expose a shared public service without rights. |
| [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [fair access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) | Company filings and XBRL facts | Public data, no API key for these endpoints | SEC states a maximum of 10 requests/second across machines. Declare a descriptive User-Agent with contact information, cache responses and back off on errors. Browser CORS is unsupported. Reported facts require period, unit and filing context. | Use backend access in a later milestone. Default below the maximum. |
| [yfinance project](https://github.com/ranaroussi/yfinance) | Possible personal historical research | Open-source client, upstream access and terms apply | Unofficial Yahoo client. Project describes the Yahoo API as personal-use only. Availability and rights are not guaranteed. | Optional candidate after review of applicable terms. Do not depend on it for a public service or redistribute downloads. |
| User-provided CSV | Historical prices or constituent list | No API cost | User must have rights to use the file. Validate schema, dates, currency, adjustment policy and provenance. | Safe fallback when an approved automated source is unavailable. |
| [S&P DJI index page](https://www.spglobal.com/spdji/en/indices/equity/sp-500/), [licensing](https://www.spglobal.com/spdji/en/about-us/data-index-licensing/) | Index reference and membership provenance | Public reference pages, constituent data licensing may apply | Index is defined at company level and multiple share classes can create more ticker lines than 500. A full reusable, current constituent feed has not been verified. SEC ticker mappings do not establish index membership. | Support a dated, user-provided list. Verify rights before bundling or automating a full list. |

## Operating rules

- Keep credentials in the local backend environment. Verify Finnhub eligibility and access for the user's own key.
- Mark trades, quote snapshots, historical bars and news with their actual source and timestamps. Do not label a cached snapshot live.
- Budget REST requests centrally. Use one upstream stream and respect the current symbol cap.
- Preserve SEC filing accession, filing date, reporting period, units and amendments when mapping facts.
- Store only permitted news metadata and original links. Check each feed's terms before use.
- Verify historical-data entitlements independently of streaming. Record splits, dividend adjustment policy and data availability.
- Review licensing before publishing any dataset. A public code licence does not grant market-data rights.

## Additional implementation notes

- The optional [yfinance client](https://github.com/ranaroussi/yfinance) is disabled by default. It requests up to five years on demand, subject to Yahoo's availability and terms. It has no guaranteed service level. Review the upstream terms before enabling.
- [Ollama API](https://docs.ollama.com/api/introduction) is optional. The application connects to a loopback server and lists installed local models. Model licences and hardware requirements vary. The app does not download models.
- Local CSV imports are treated as USD. Supply only data with appropriate rights, and record its source and adjustment policy. The UI does not currently support other currencies.
- The initial dependency licences were checked from installed package metadata. FastAPI and React use MIT, Uvicorn, HTTPX and websockets use BSD-3-Clause, and TypeScript and Playwright use Apache-2.0. Vite, Vitest and the testing libraries use MIT. Review transitive dependencies when updating lockfiles.

## Alpaca IEX

Verified 15 December 2026 against [Basic plan documentation](https://docs.alpaca.markets/us/docs/about-market-data-api), [market-data setup](https://docs.alpaca.markets/us/docs/getting-started-with-alpaca-market-data), [stream protocol](https://docs.alpaca.markets/us/docs/streaming-market-data), [snapshot endpoint](https://docs.alpaca.markets/us/reference/stocksnapshotsingle), [historical bars](https://docs.alpaca.markets/us/reference/stockbarsingle-1) and [FAQ](https://docs.alpaca.markets/us/docs/market-data-faq).

Basic is $0 with an account and API key pair. IEX real-time trades cover one exchange, with 30 WebSocket symbols and 200 historical API calls per minute. Alpaca documents historical coverage since 2016 and restrictions on recent historical data. The adapter requests IEX only, limits request rate, and excludes the current session from imported daily bars. SIP coverage requires separate entitlement. The paper-only account provides IEX data. Review the applicable data agreement and account eligibility for personal use. Do not redistribute data or operate a shared feed without rights.

Google Finance's [disclaimer](https://www.google.co.uk/googlefinance/disclaimer/) describes third-party and potentially delayed data. Its public display does not grant API or redistribution rights. No Google scraping is used.
