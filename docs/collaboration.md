# ChatGPT Work and GitHub Copilot

Use GitHub issues, branches and pull requests as the shared record. Neither tool can see the other's private conversations.

1. Read `AGENTS.md`, `.github/copilot-instructions.md` and the relevant documentation.
2. Assign one focused issue to Copilot if the account has an eligible plan and available allowance. Review plan and billing settings before starting. Copilot agent usage can consume AI credits.
3. Ask Copilot to change only the assigned scope, run the checks and report results.
4. Share the pull request with ChatGPT Work for review of correctness, data provenance, privacy and tests.
5. Resolve findings on a dedicated branch and merge after review. Avoid simultaneous edits to the same files.

The current implementation is on a review branch. The next Copilot task is to review the live-watchlist provider boundary and add mocked reconnect, stale quote and rate-limit tests without using paid APIs or secrets. Report results in the pull request.
