# HLM_BRIEF_FETCH_S: review of the brief fetch-deadline override (2026-12-03)

Tools-only, client-side change (commit 71f00f9), so one review (D-266). First use of the D-289 mechanics outside a
one-way door: agy (Gemini 4 Neon, Medium) on a clean `git archive` export of the commit, file writes and MCP denied,
with a brief written before the review (the change, what is protected, a severity rubric, five explicit questions).
The orchestrator's position before reading the answer: correct; at most LOW findings, the likeliest about the helpers
reading the process environment while `handle()` reads its `env` argument.

| reviewer's severity | finding | triage | fix |
|---|---|---|---|
| MEDIUM | `default_fetcher` gave `open_call_factory` the fetch deadline from the process environment, not the value `handle()` runs under (its `env` argument, or a deadline cut by an explicit wall) | real; LOW by effect: `main()` passes no `env`, so production never differs, and the asyncio deadline still cuts the fetch. Fixed anyway, because a caller that passes `env` got a 6.5 s connect timeout under a 20 s deadline | `fetch_snapshot` publishes its limit in a context variable that `default_fetcher` reads; a replaced `default_fetcher` keeps its three-argument shape. Four tests assert the transport timeout through `handle(env=...)`; removing the read fails all four |

No HIGH, no LOW. The reviewer answered the five questions with runs of its own (the four wall cases, a subprocess
watchdog check at 2.04 s) and named three tests that fail when `handle()` ignores the override; the orchestrator
confirmed that by mutation (3 failed, 52 passed) before the review.

Result after the fix: the six existing brief test files pass unchanged (233) plus 55 new tests; ruff clean; the
live hook returns a brief in both dialects. One round. Review time 3 minutes.
