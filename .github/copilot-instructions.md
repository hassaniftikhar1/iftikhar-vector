# IFTIKHAR VECTOR development instructions

Build a local-first, zero-spend investment research terminal. Keep original code open source and dependency licences compatible. GitHub hosts source code. The app runs on the user's computer.

Read README.md and the documents in docs/ before changing architecture. Inspect the existing files, Git status and tests. Preserve unrelated work. Implement one scoped task at a time and report the checks actually run.

## Engineering

- Prefer React, TypeScript and Vite for the UI, Python and FastAPI for the local backend, and SQLite for local settings.
- Keep provider-specific code behind adapters. Bind the backend to loopback by default and restrict browser origins.
- Keep API tokens server-side in local environment configuration. Never commit secrets, personal portfolios, databases or provider data without redistribution rights.
- Use deterministic fixtures in tests. Label demo data visibly and never mark it live.
- Record source, event time, retrieval time, currency, units and freshness where applicable. Missing values remain missing.
- Respect provider entitlements, rate limits, usage terms and security requirements. Recheck official documentation before adding a source.
- Show a connected feed separately from the age of the last quote. Handle disconnects, reconnects and subscription limits.
- Explain financial formulas and assumptions. No guaranteed returns or automated trading.

## Collaboration

ChatGPT Work prepares specifications and reviews changes. Copilot implements the scoped task. Use repository documents and pull requests as the shared record. Avoid concurrent edits to the same files. Report changed files, commands, results and unresolved issues at the end of each task.
