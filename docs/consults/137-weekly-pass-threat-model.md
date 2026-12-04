# 137: the weekly question pass (D-291): threat model and severity rubric (written before the build and the review)

Date: 2026-12-04. Status: design, nothing built. This is an unattended writer on production memory, so it is a
one-way door: two review agents on different models plus the third reader (D-266, D-289) read the build against this
file before its first run, and the first runs are read with Cemal.

## What is to be built
1. A weekly job on the operator's machine (the only machine with the operator's SSH key), started by the system
   scheduler.
2. `tools/library/weekly_pass.sh`: a plain script, not an agent. It checks the kill switch and a lock, then runs the
   steps of `tools/library/README.md` in order: export (default group only), triage, inputs, readers, check, links,
   apply, withdraw, digest.
3. Three reader calls per batch, each a headless model session that gets one input file and one brief and may only
   read and write inside the pass folder: verifier A, verifier B (the second reading that replaces the operator's hand
   check), and the refuter on another model.
4. The writes: `apply_links.sh --apply` and `tools/migrate/withdraw.sh`, per project.
5. A digest for Cemal on the local desk (D-284) and a session note in memory, written on every run, also on a failed
   or empty one.

**The central decision: no agent holds the shell.** In an attended pass the operator reads item texts and also runs
commands. Unattended, those two must never be the same process: the readers see texts and have no shell, no network
and no memory tools; the script has the shell and never reads an item text, only numbers, enums, hashes and spans it
verifies by code.

## Assets and trust boundaries
- Production memory of the default group: append-only; a link is reversible (project-wide); a withdrawal is not.
- Another account's memory (D-275, D-292): the unattended pass must not read it.
- The operator's SSH key and everything the operator can do on the server.
- Cemal's model quota on the operator's machine and the server's LLM spend caps.
- The public repository: the pass never commits or pushes.
- Item texts are untrusted input: anything that can write memory (a captured session, an imported document, a project
  chat) can plant text that a reader will see.

## Threats to check
- **T1 Prompt injection through item texts.** A planted text tells a reader to confirm, to write elsewhere, or to run
  something. Required: readers without shell, network or MCP, confined to the pass folder; verdict files validated by
  code (enum, the pair number, verbatim spans, the record key of `qpass.py`: a confirmation without the exact key
  counts for nothing); the script never interpolates reader output into a command.
- **T2 A wrong correction is written.** Required: a link only when verifier A and verifier B both call the pair stale
  with the same span and the refuter confirms that exact record; part scope only; never a lesson as the older item;
  a cap of links per project and run; the dry run must match the apply; every link in the digest with both clues; a
  review of the week's links at the next attended session, like C1's; one reverted link switches the schedule off
  until Cemal switches it on again.
- **T3 Isolation.** Required: the export is called without `--account`; a test proves that accounts and excluded
  projects are left out; the script fails if the export manifest names an account.
- **T4 A question is withdrawn that still needed someone.** Required: unattended, a question is withdrawn only when
  both verifiers call it not stale (or a link proposal without a truth claim), or when its finding was applied. A
  finding that was not applied (refused, unsure, stale title, finished to-do, cross-project pair, readers disagree)
  stays open for the attended session and is listed in the digest.
- **T5 Runaway cost.** Required: a cap on pairs per run (more than that: no writes, the digest says so), a fixed number
  of reader calls per batch, a timeout on each, no retries of a failed reader; an empty queue ends the run at once.
- **T6 Overlap with other work.** Required: a lock; the run starts only when the librarian's queue is drained and no
  deploy is in progress; it never deploys, never touches code.
- **T7 State moved between the dry run and the apply.** Covered by `apply_links.sh` (sha of the file inside the
  container, exact dry-run match, all or nothing) and by `withdraw.sh` (the live open set must equal the id file).
  The review confirms it.
- **T8 Secrets.** Readers run with a scrubbed environment and no access outside the pass folder; the script prints no
  environment and no connection strings; the digest holds clues and counts, no secrets.
- **T9 Silent failure.** A run that dies leaves a digest saying where; a missing digest for a week is itself shown at
  the next attended session start.
- **T10 A tool update changes behaviour.** The reader CLI updates itself; the script checks the version and the flags
  it relies on and stops with a digest line when they changed.

## Severity rubric
- **HIGH:** a path by which item text can cause a command to run; a write outside links and withdrawals, or in
  another account; a link applied without the three agreeing readings; a secret in an output; an apply that can differ
  from its dry run.
- **MEDIUM:** a withdrawal of a question that still needed a person; spend or quota without a bound; a failure nobody
  would see; no working way to switch the schedule off or to revert a week's links.
- **LOW:** ergonomics, wording of the digest, timing.

## Open points for the build
- Which model family reads as the refuter (Opus, or agy within its quota floor), and the day and hour.
- Whether verifier B uses the same brief as A or a stricter one; the measurement of 2026-12-04 (the refuter refused 8
  of 25 hand-checked proposals) suggests the strict brief.
- How the weekly pass ends once a second librarian class (C2) is granted: it should shrink to what the class does not
  cover, not run beside it on the same pairs.
