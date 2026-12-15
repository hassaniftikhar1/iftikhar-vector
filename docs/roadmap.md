# Roadmap

| Milestone | Deliverable | Acceptance |
| --- | --- | --- |
| 0 | Architecture, source audit, decisions and first task | Documents identify current limits, unresolved rights and the local-first approach |
| 1 | Local live watchlist | Search and edit watchlist, stream permitted symbols through one backend connection, show source and timestamps, recover from disconnects, and pass offline tests |
| 2 | Historical prices and indicators | Import permitted adjusted or unadjusted bars with provenance, calculate tested indicators, show missing data honestly |
| 3 | SEC fundamentals and news | Display filing-linked facts with period and units, and link permitted news metadata to originals |
| 4 | Local portfolio and alerts | Record transactions locally, calculate returns with cash flows and dividends, deduplicate alerts and test calculations |
| 5 | Valuation and research scoring | Show formulas, missing inputs, configurable assumptions and scenario sensitivity |
| 6 | Backtesting and scenarios | Test costs, timing, look-ahead and survivorship limitations, report uncertainty and benchmark results |
| 7 | Optional Ollama assistant | Retrieve local evidence, cite source records, distinguish interpretation from facts and work with AI disabled |

Complete each milestone with tests and updated documentation. Keep future work in the backlog until the preceding dependencies are ready.
