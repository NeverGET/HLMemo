# STATUS — HLMemo (read this first when resuming)
Updated: 2026-12-04. The project is ACTIVE: about ten of Cemal's projects and three of a second account use it daily from two
machines (Claude Code, Codex, agy). The model is hybrid (D-246): project chats write under the protocol, the operator
curates, the librarian observes and applies one class (C1, D-286).

## Where we are (2026-12-04)
- **Production** runs ae27a32 (D-287, D-288) on the one VM, restarted for pending updates on 2026-12-04 (gates pass).
  Since the 11-14 status: relate/v4 is the live relation review (D-285); the librarian applies class C1 by itself in four
  granted projects (D-286); MCP wire names use underscores and agy is a client with brief and capture (D-287, D-288);
  agy (Gemini) reads one-way-door reviews as a third reader (D-289); questions for Cemal go through a local desk (D-284).
- **The librarian, measured on 2026-12-03/04.** C1 applied no link in its first week: every proposal ended at the
  question tier. Nobody answered questions between library sessions: 461 had expired undecided, 80 were open. Cemal's
  ruling (D-290): no question stays undecided. The pass of 2026-12-04 classified all 541, corrected 25 real findings
  (19 reviewed part links, applied only where verifier, operator and refuter agreed) and withdrew 61 open questions;
  the 19 questions in the second account's projects were answered the same evening. The operator had read them
  before checking D-275; Cemal ruled that the corrections stay and that this account is permanent, not a guest
  (D-292): the attended pass serves it as its own isolation group, the scheduled pass does not read it.
  The doc sync then raised 28 questions; the first pass run with `tools/library` answered them the same night.
- **Order agreed on 2026-12-04** (Cemal: "önerdiğin sıra"):
  0. housekeeping: this status, the doc sync, the writer's price entry (valid until 2026-12-31); the weekly
     operator pass of D-291 (scripts under `tools/library/`, then the reviewed schedule);
  1. make the two existing reminder channels dependable: the risk judge (both models timed out in about 31 % of checks
     in 30 days) and the brief's deadline (a brief arrived cut short);
  2. the brief shows this place's and this project's open notes by itself (D-281 step 1);
  3. a second class for the librarian, measured first (BACKLOG, "Library session of 2026-12-04");
  4. the seeded-intention measurement for to-dos and topic-cued reminders, with a numeric bar agreed first;
  then lessons: a real proposal queue that the librarian prepares and Cemal decides, before any autonomy (D-222 holds).
- **Reminder layers (D-281, research 08):** standing rules and lessons are built; place-bound notes exist as data but
  are shown only on request; must-remember, to-dos and topic-cued reminders are not built.
- **Resume** from this section, the newest `D-` entries (D-284..D-292), BACKLOG ("Library session of 2026-12-04",
  "Vision: one session for every project") and the private resume notes.

## Status of 2026-11-14 (kept as written)
- **Production** runs 8766f3a (D-280): accounts with guest isolation (D-274, D-275), encrypted daily backups
  (D-276), the measured relation review with the old pipeline as its shadow (D-277), a second device of the
  owner and the owner account (D-278, D-279), and a background share of the spend caps (D-280).
- **Current goal: the librarian's promotion.** State on 2026-11-14 (BACKLOG, "Librarian check of 2026-11-14";
  D-282, D-283): per distinct pair and with labels that apply D-282, production's live relation review is at .856
  (83 of 97), below the .90 bar. A one-block fix to the relate prompt, measured by replay on the same inputs,
  gives .956 (86 of 90) with no loss of true pairs and the action tier 32 of 32. Next: relate/v4 as an opt-in
  version with a reviewer, confirmation on the next import by replay, then the live switch; after that the code
  for "one class to act" (per-class switch, one proposal per pair, revert, pinning, demotion, gates). The
  librarian stays an observer (D-246) until its own promotion decision.
- **Next after that:** memory that reminds by itself, by the reminder layers of research 08 (D-281; BACKLOG,
  "Vision: one session for every project").
- **Resume** from this section, the newest `D-` entries (D-277..D-283), BACKLOG and the private resume notes.

## Status of 2026-10-27 (kept as written)
- **Production** runs 1816c1e (D-267, deployed 2026-10-27; review 125 clean after two rounds; gates PASS): the
  brief's tokenizer is never downloaded inside the hook, the last good brief stands in for a failed read, the
  digest and skill answer the fourth test-drive round, and `E_NOT_FOUND` names the project of a readable clue
  elsewhere.
- **Usage.** Several owner projects are mapped (digest + brief at session start). Test-drive notes and the
  operator's answers live in `docs/private/test-drive/`; the product side is in BACKLOG ("... test-drive findings").
- **Process.** Reviews by fresh-context agents, two in parallel on different models for one-way doors (D-266).
  Every fix leaves a lesson in memory (owner, 2026-10-22).
- **Open.** Risk judge timeouts; recall at the moment of action (measure first); librarian precision re-measure
  (deferred); the claude-mem ideas (BACKLOG). Network: test IPv4 and IPv6 before ops; both worked from home on
  2026-10-27.
- **Resume** from this section, the newest `D-` entries (D-262..D-267) and the private resume notes.

## Status of 2026-10-03 (kept as written)

## Where we are (2026-10-03)
- **Prod runs ee89c86** (D-239) on the single production VM. It contains:
  - R4.1 (D-221): truncation marker, budget default 6000, list renumbering, the "as of" freshness line;
  - R4.2s (D-233): spend/robustness fixes, unbilled Google 503s settle at $0, settle-once reservations;
  - B3 (D-235): write-time updates and superseded status on reads, forward-only data;
  - `hlm review` (D-238/D-239): the owner-only `hlm.questions` tool behind the owner token.

  The `memory.ask` writer is Gemini 3.8 Flash MEDIUM with the luna fallback (D-203 KEEP). The spend caps are HOUR 3 / DAY 8 / MONTH 60 USD (D-198), and the gates pass 11/11. The owner's Mac reaches the server over IPv6, because Mac IPv4 has been broken since 2026-09-30 (D-202). Deploy and gate commands therefore need the IPv6 SSH config from the state dir (D-221).
- **Memory content:**
  - Project `hlmemo` holds HLMemo's own memory: the re-sync of D-132..D-238 (D-239), plus on 2026-10-03 the auto-memory notes and `docs/research/jev`, for 1,032 current items.
  - The automatic doc→memory sync is designed (D-238) but not built. Until it is, re-import with `hlm import markdown ... --keep-missing` after a dry run.
  - The first migration of owner projects is live in private per-project slugs (D-215/D-216); the details are private. The second migration's blind check failed on the answer path (D-226) and waits for R4.3.
  - The global lessons (D-234/D-236) live in `hlm-global` as resolved/historical lessons with an era tag.
- **Librarian:** ASSIST mode (D-225). It proposes and the owner reviews (`hlm review`); nothing is applied automatically. The active-librarian ceiling was NO-GO for every job (D-224). The open review queue is in the hundreds; drain it with `hlm review --project hlmemo --batch 10`.
- **Agent-side hooks (HLMemo project only):** B1 session capture (D-218) and the AL5 SessionStart brief (D-228, kill switch `HLM_BRIEF=off`).
- **Supersession:** 371 live links (252 explicit + 119 curated) plus B3 write-time updates. A curated link round is in preparation for the stale chains (caps, release state, writer choice): Sonnet drafting agents → a deterministic quote gate → an independent verifier → owner approval → `hlm links backfill`.
- **In flight: R4.3** (D-237, `docs/decisions/R4.3-PLAN.md`).
  - WS-1 (superseder pull-in) is built on `r4.3-ws1`.
  - WS-2 (answer-quality items 2a/2d-iii) is built on `r4.3-ws2`; 2b and 2d-i/ii are cut.
  - Blind reader grading and the paid paired measurement (≥ 3 samples per arm, Gemini cap $7) are pending.
- **Watch:** the risk judge timed out in the risk-check gate on both post-B3 deploys (retrieval-only verdict; the gate still passes), D-239.

## Decisions since the 09-30 status (D-207 ... D-239)
- D-207: B2 redesigned: no naive per-prompt injection; capture first, then the SessionStart brief + PreToolUse risk_check + gated injection.
- D-208 ... D-217: migration template and curation; the importer secret filter is fixed (D-213); the first migration is live and signed off (D-215/D-216).
- D-218: B1 capture installed (HLMemo only). D-219/D-221: R4.1 released and live.
- D-220/D-223: the public repo carries HLMemo product content only; the history is scrubbed, and the repo was recreated.
- D-222: lessons are a one-way door (permanent knowledge). D-224/D-225: active-librarian NO-GO → assist now + lessons v2.
- D-226: the second migration's blind check failed (answer path). D-227: lessons v2 is better but still NO-GO at the strict bars; the owner reviews the drafts.
- D-228: the SessionStart brief is installed. D-229 ... D-231: R4.2 is split; the answer-quality set moves to R4.3.
- D-232/D-233: R4.2s is live. D-234/D-236: 7 global + 5 project lessons accepted, with status and era (Opus 5.5 switch on 2026-09-22).
- D-235: B3 is live (forward-only). D-237: R4.3 plan adopted. D-238/D-239: self-memory re-synced; `hlm review` live.

## Resume pointers
1. `docs/decisions/GOAL-PLAN.md`, `docs/decisions/R4.3-PLAN.md`, then the end of `docs/decisions/DECISIONS.md`.
2. Deploy and gates: `deploy/RUNBOOK.md`. Owner token and review: `docs/review/README.md`. Brief: `docs/brief/README.md`. Capture: `docs/capture/README.md`.
3. Private working notes (owner data, spend ledgers, measurements) live in gitignored `docs/private/`; they are never pushed.
4. Workers: Sonnet 5.5 agents; at most 2-3 workstreams; dual review only for one-way doors, at most 2 rounds (D-125).
5. Test footguns:
   - tests need their own `HLM_TEST_DSN` and fail fast without one, so never point them at the dev DB `hlm`;
   - in a worktree, run Python with `PYTHONPATH=$PWD/src`;
   - tests rewrite `HARDWARE.md`.

# History (older status, kept as written)
## Status of 2026-09-30 (kept as written)
Updated: 2026-09-30 (GOAL-PLAN A2). The project is ACTIVE again (the D-196 pause ended with R4).

## Where we are (2026-09-30)
- **Prod runs R4 (a11f8cf).** `memory.ask` answers with the Gemini 3.8 Flash MEDIUM writer (D-203 KEEP): final test 38/50
  correct (.76), 3/50 contradictions, $0.020/q, p95 31 s. Curated supersession links are applied on prod (252 explicit + 119
  backfill). The owner's Mac reaches `mcp.hlmemo.com` over IPv6 through the new AAAA record: IPv4 from the Mac was broken on
  2026-09-30 (the server exposes the same ports 80/443/22 on both).
- **Git:** `main` carries the prod code line again (r4-rc merged, 9225ae1). Branch `r4.1` (A2 quick defects) is on top of
  f4973e4, not pushed, not deployed.
- **Memory content:** one project (`hlmemo`, 554 items, migrated ad hoc). Nothing has been written to prod memory since
  2026-09-26, so answers about R4 are stale (the "as of" line of A2-3 makes that visible). The project card is still the
  D-015 skeleton, and the librarian has 178 open questions. The librarian runs as observer only.
- **Not in prod:** write-time supersession (D-118, branch `wf-write-updates`), consolidation/decay (W3b/W3c), cross-project
  read (W4a stub), the migration runner (W5a), and any capture or recall hook.

## Decisions since the pause (D-199 ... D-206)
- D-199: R4 review closed after 2 rounds; the owner accepts the residual risk; final-test rule v2.1; Lima rehearsal + pre-push gate before prod.
- D-200: R4 final test on a prod replica: 38/50 correct, 3 contradictions, 1/10 fabricated, $.0201/q, p95 30.8 s (owner call).
- D-201: luna as the writer is 32/50 with 21/60 fallbacks (REVERT under the rule); prod links applied.
- D-202: prod smoke PASS and a real-use session (11 questions): accurate and cited; defects = silent truncation, dropped first list item, no freshness horizon, empty card.
- D-203: the owner KEEPs Gemini 3.8 Flash medium (Google direct; OpenRouter adds a top-up fee; prices double 2027-01-01, profile fails closed after 2026-12-31).
- D-204: the Gemini flex tier is not usable for `memory.ask` (1-15 min latency, preemption, no fallback); offline evals only.
- D-205: budget tension parked (about $67/month at 100 asks/day vs the $60 MONTH cap); Google Tier 1 cap and prepay-balance facts recorded; enable auto-reload.
- D-206: GOAL-PLAN adopted (active, cross-project, proactive memory; "half-learning is worse than not knowing"); hooks only after a measurement; first migrations of a few owner projects.
- A2 (branch r4.1): D-209 truncation flag + marker + budget default 6000, D-210 list renumbering, D-211 `memory_as_of` freshness line, D-212 `billing_or_quota` classification + ops warning.

## GOAL-PLAN phases (docs/decisions/GOAL-PLAN.md)
- **A foundation:** A1 done (r4-rc merged into main). A2 quick defects done on `r4.1` (this refresh is A2-5): needs the owner's
  merge and a deploy (R4.1). A3 not started: write the R4 story (D-192...D-205) into prod `hlmemo` via `memory.call_the_day`,
  fill the project card.
- **B the memory comes to the agent:** not started. B1 capture hook, B2 proactive recall (UserPromptSubmit + PreToolUse
  risk_check), B3 port D-118. Owner: measure first (offline ceiling study), this project only.
- **C cross-project knowledge:** not started. C1 migration runner + template, C2 first projects (listed privately),
  C3 importers, C4 cross-project read.
- **D quality and maintenance:** not started (librarian promotion, consolidation/decay, answer quality .76 to .80, the budget decision).

## Resume pointers
1. `docs/decisions/GOAL-PLAN.md` (the plan and owner decisions), then the end of `docs/decisions/DECISIONS.md` (D-199 ... D-212).
2. Before any prod work: `docs/private/r4/RESUME-FINAL-TEST.md` (private; the R4 test and prod state).
3. Deploy and gates: `deploy/RUNBOOK.md`; R4 plan and rehearsal notes are under `docs/status/` and `docs/private/r4/`.
4. Workers: Sonnet 5.5 agents; at most 2-3 workstreams; dual review only for one-way doors (D-125).
5. Test footguns: run Python with `PYTHONPATH=$PWD/src` in a worktree; integration tests need their own `hlm_test_*` database; tests rewrite `HARDWARE.md`.

Updated: 2026-09-27 — PROJECT PAUSED by the owner (D-196). memory.ask candidate wf-memory-ask 372abdd: adjudicated correct .63, contradiction ~.06; gate (.80) not passed. RESUME: read docs/private/realdata-hlmemo/RESUME-2026-09-27.md (private). Prod unchanged: R3 c98ec0a live (D-129).

## Where we are
- Phase 0 (LLM-free core + deploy tooling) is DONE (D-041..D-044). Production deploy DONE (D-047): Hostinger KVM 2, Vilnius, Ubuntu 26.04, release 912f2d3, Let's Encrypt TLS; all 8 remote gates PASS; G7 claude + codex + agy all PASS against the remote URL (D-048).
- Model strategy (D-050, supersedes D-036/D-043/D-048): Claude (Opus 5.5) subagents implement; codex gpt-6-sol is co-architect + adversarial reviewer; every change gets a neutral verifier + a separate adversarial review.
- Embeddings (D-042): local e5-small for launch; gemini-embedding-2 is a Phase-1 opt-in profile.
- Non-blocking issues: docs/status/BACKLOG.md.

## Operating production
- Local deploy state (secrets, admin token, pinned host key, ssh_config): deploy/.local/153.92.1.166/ (gitignored, 0700). SSH: `ssh -F deploy/.local/153.92.1.166/ssh_config hlm-deploy`. Root/password SSH is disabled; deploy user `hlmdeploy`, key ~/.ssh/hlmemo_deploy_ed25519.
- Upgrade: `bash deploy/scripts/deploy.sh` (see deploy/RUNBOOK.md). Gates: `bash deploy/scripts/remote_gates.sh --url https://mcp.hlmemo.com --admin-token-file deploy/.local/153.92.1.166/admin.token` (add --no-drill to skip the restore over live data).
- The three CLIs on the owner's Mac are registered to production (`hlm` MCP, device g7-<host>, project gates-g7); config backups in deploy/.local/backups/g7-*.

## OVERNIGHT PLAN (owner, 2026-09-23 22:32) — execute on wake (effort xhigh), in roadmap order, skip nothing
Deliverable by morning: a FINAL e2e PROD TEST REPORT (docs/status/E2E-PROD-REPORT.md + summary to the owner).
1. Test the current R1 system; fix/optimize what is found (carried items: D-015 skeleton card on project create, ops status/librarian subcommands, bench-v2 gold adjudication of the 11 ceiling misses).
2. Make the LLM infrastructure + librarian work with the primary models (gpt-6-luna default, deepseek-v4.1-flash fallback; D-066/D-067): W2b (placement/contradiction/cross-project, observer role), the needed W1.5 importer + `hlm export`, the D-067 robustness guards; every gate (G-L*, G-L3 on the 2 vCPU VM, the live gate, Sol review).
3. Librarian tests (bench v2 live gate, real-data corpus A/B); fix/optimize.
4. Only when everything works as promised: release to prod (R2: librarian ON, observer role; llm.env with the OpenRouter key on the server), then import HLMemo's own memory (a TEST import: it will be wiped and redone from scratch in the final release; the controlled "cold-start" supervised librarian training on owner projects is Phase 5 with the owner) and run the first e2e prod test (corpus B dev + sealed where allowed, agent A/B if feasible). Report results, gaps, bugs, improvements.
Owner framing: the librarian's gradual supervised learning (observe → apply) happens during the per-project migration (Phase 5), done by us as the cold-start; end users get the prepared infrastructure. After the report: fallback-model research (pro-tier fallback), evaluate the e2e test, then 3-4 owner projects for supervised librarian training.

### Overnight progress log
- 01:07 run started. D-069: wave 1 launched in parallel (own worktrees/DBs): A = W1.5 import/export + skeleton card + ops status (0007_import); B = W2b+W2c + D-067 guards + ops librarian (0008_librarian_tasks, relink at merge); C = W2d risk_check/register_lesson + preflight; D = W2f hlm bench + bench-v2 gold adjudication + leaderboard.
- 02:06 W2f MERGED (0a2f34f, D-070) after Sol 40 fixes; main unit 424 passed.
- 02:5x W2d done (Sol 41 → fixing; D-071 risk fallback = retrieval-only). W1.5 done (G-I4 0.794 open, D-072) → Sol 42 reviewing. B (W2b/W2c) still running.
- W1.5 MERGED (0202588, D-073), main unit 447 passed, head 0007_import.
- W2d MERGED locally (c07bd7d + post-merge fix e5ceaf4; conflicts in write_service/mcp_server/tools resolved; librarian_priority unified). Sol 43 on W1.5 delta = FIX-NEEDED (forged origin, dup keys in 0007, close links, section remap, mass-close) → A fixing on branch w15-fix2.
- R2 integration TODO: mount llm.env into the api service too (risk_judge and W2e synthesis run in the api; today only the librarian gets it); remove the HLM_LIBRARIAN_ENABLED pin; wire W2b enqueue to batch.librarian_priority (2 lessons, 6 imports, else 3) and record the job in resolved.jobs; relink 0008 → 0007; HLM_PROFILE=openrouter-gpt6-luna in prod llm.env.
- 03:4x W2b/W2c DONE on branch worktree-agent-a06aaf3159b7fb21f (6b49363): G-LIVE-B PASS on luna/deepseek/chain (false-supersede .000); 3 internal Sol rounds (its consults 41/43/44 → renamed at integration); last-round fixes not yet re-reviewed. Integrator G merging it onto main (relink 0008→0007, priority wiring 2/6/3). In parallel: E = W2e synthesis, F = R2 deploy config (llm.env into api, install_llm_env.sh, --librarian gate), A = W1.5 fix2 (Sol 43).
- 04:1x W2b/W2c integration MERGED locally (G: 0008→0007 relink, priorities 2/3/6, 8 tools, G-SURF 2758/3000; G-L3 with librarian ON 340-347 ms). R2 deploy prep MERGED + probes core⊆listed. hlm_test (fallback DB) dropped (was left inconsistent). In flight: main full gates, Sol 48 (R2 go/no-go), hold-out evals G-E-TEMP/G-E-W2b (disposable copy hlm_eval_lib), R2 rehearsal on hlm-2604 (G-L3 on 2 vCPU, import burst, kill switch), E = W2e.
- 05:0x Sol 48 = NO-GO (observer answer mutated data) → D-074 + fixes merged (r2-check-fix, r2-observer-fix); Sol 49 confirming. Main integration run showed 47 connection errors caused by parallel agents' DB activity; the failed tests pass alone (re-run full suite at the end on a quiet DB).
- 05:2x Hold-out librarian gates FAIL (D-076: stale-first 8/15 unchanged, A hit@5 -1.0, B R@5 -1.3, proposal precision strict .42) → R2 ships OBSERVER only. Sol 49 blockers fixed; Sol 50 NO-GO only on promotion stranding (not reachable in R2) → D-077 R2 GO (observer), stranding = Phase-5 prerequisite. W2e DONE (G-LIVE-D luna +16 pts, deepseek +19) → integrating onto main (wrapper synthesize default OFF until hold-out gate) + Sol 51 review. VM R2 rehearsal still running.
- 06:1x R2 VM rehearsal ALL PASS (ref 1de5890; G-L3 on 2 vCPU p95 268/375 ms; import burst p95 217 ms; observer 829 proposals / 0 applied; kill switch; reboot). Evidence merged (dc91b84). W2e: Sol 51+52 fixed (ee4a55d), wrapper synthesize default OFF. Pending: integrator merges W2e; the risk_judge ledger fix (cap cancels mid-HTTP). Then: full gates on the final ref → prod R2 (no second VM pass: the deploy path and compose are unchanged since the rehearsal; decision recorded in the report) → e2e.
- 06:4x **R2 LIVE in production** (25bd465, D-079): remote_gates --librarian 10/10 PASS. E2E test started: HLMemo memory → test project hlmemo-e2e; report → docs/status/E2E-PROD-REPORT.md.
- 06:5x PAUSED by owner (leaving for work). The e2e agent was STOPPED mid-run (it was in the librarian observation window). State: the TEST import into project `hlmemo-e2e` (id 11) is done (outputs in docs/private/realdata-hlmemo/results-e2e/: import-*.json, baseline.json, export-*). The prod librarian (observer) had done 132 librarian_write jobs, 240 queued, spend today $0.198 (day cap $10); it keeps draining while paused (~$0.3 more). An e2e-reader device (ci, hlmemo-e2e:read) auto-expires 8 h after mint. RESUME: (1) wait for or check the backlog drain (`hlm_ops.sh --state deploy/.local/153.92.1.166 status`, `librarian audit --project hlmemo-e2e --json`), verify 0 applied mutations; (2) run steps 5-8 of the e2e brief (corpus-B dev eval with/without --synthesize against hlmemo-e2e, the 20 risk_check scenarios, agent smoke, end-state); (3) fill docs/status/E2E-PROD-REPORT.md sections 1/5/6/7; (4) `deploy.sh --accept-release` once satisfied (it deletes /etc/hlmemo/api.env.pre-w0-* retired-secret backups).
- 08:3x E2E DONE (D-080): report docs/status/E2E-PROD-REPORT.md complete (data docs/status/e2e/2026-09-24/). Overnight plan COMPLETE. Next with the owner (report §7): quick fixes (automemory metadata.type → lessons, lesson splitting, the risk-judge lesson window, test-project isolation from cross-project candidates, librarian concurrency); TR/EN retrieval (per-source cap + query rewriting); librarian judgement + the promotion-stranding fix before any promotion; fallback-model research (pro tier + risk_judge fallback); Phase 5 on 3-4 owner projects; accept-release when the owner is happy; delete hlmemo-e2e before the final migration.
- 09:xx Post-e2e wave (owner: go with the proposed fixes + the English pivot idea): Q = quick fixes (automemory metadata.type → lessons, lesson split, risk-judge window, project isolation policy, cosmetics); J = librarian judgement (the promotion-stranding fix, fact-level supersession, stricter action tier, refine direction, doc_chunk contradiction, concurrency 3, batch staleness re-plan); L = English pivot (D-081/D-082, Sol 53: slice 1 source cap + guarded query rewrite behind flags → hold-out measurement; slice 2 renditions 0009 + client index_en + librarian backfill). accept-release still awaits the owner's OK.
- Next: Sol review + neutral verify per branch (max 2 fix rounds) → wave 2 W2e → integrate (0008→0007 relink) → full gates + G-L3 on the VM with the librarian ON → R2 rehearsal on the VM → R2 prod (llm.env, observer) → HLMemo test import → e2e (corpus B dev) → docs/status/E2E-PROD-REPORT.md.

- 1x:xx Hold-out re-run of librarian v2 (D-087): FAIL both gates (stale-first 8/15 unchanged; G-E-W2b −2.7/−4.8 from the 7cbecc8 read-side rule 3; the c0e3138 read side is neutral). Observer-only stays. In flight: J = dual-review 57 fixes (+ read side must be neutral or better, D-087); L = English pivot slices 1/2; stale-first diagnosis (per-case classification + R-close/R-newer simulation, output docs/private/*/results-librarian-v2/diagnosis-stale-first.md). Next: dual review of J delta → merge J → stale-first design consult on the diagnosis → L review/measure → R3.

- 1x:xx L DONE (branch worktree-agent-a143819e825766fb8: d5c8209 slice 1, d3ce0ac slice 2 + migration 0009; all gates green flags off/on; stress G-L3 at 100% rendition coverage 541/515 ms > 500). Running: dual review 58 (astra-low + 5.6-sol xhigh, prompt docs/consults/58-prompt-l-pivot-dual.md) and the Sol 53 hold-out measurement on pinned d3ce0ac (→ docs/private/*/results-pivot-l/, branch eval-pivot-l).

- 1x:xx D-088/D-089/D-090 recorded. Pivot hold-out: query rewrite passes all Sol 53 thresholds (Turkish 17→26, +8.3 pts); cap OFF; renditions (slice 2 + 0009) deferred out of R3 until translate ≥90% acceptance. J: review 60 fixes (legacy proposal NULL strand, SCC cycles, clause, dump mask, ordering property) + int-r3-j merge with main. L: D-088 fixes + pivot-s1 branch + translate reliability. R3 = int-r3-j + pivot-s1 (rewrite ON) after a delta dual review and a re-measure on final code.

- 1x:xx D-091/D-092 (Nemotron free: not a reviewer, 0–1/12), D-093/D-094 (owner OK: per-task fallbacks glm53-flash / deepseek-flash / qwen-fast risk). int-r3-j @ d15833e (J + main) passed review 61 except 3 narrow items → fixing on int-r3-j-fix. In flight: int-r3-j-fix, L (D-088 fixes + pivot-s1 + translate), F (wf-fallback-per-task from d15833e). R3 = int-r3-j-fix + pivot-s1 (rewrite ON) + F (if ready); then re-measure hold-out on final code → VM rehearsal → prod → e2e re-run; v3 librarian (D-089) after R3 base is on main.

- **PAUSE 2026-09-24 ~16:5x (owner leaving; resume from here).** main = D-096 (J merged, 977af3d+). Resume steps in order: (1) F: branch `wf-fallback-per-task` head e9d7900 (paused cleanly; worktree .claude/worktrees/agent-aca3b1f63c570cab5). DONE: hook HLM_FALLBACK_PROFILE__<TASK> (profile_chain + Provider.chain_for, generic by task name; query_rewrite picks it up), fail-fast, ops status per task, llm.env.example D-094 mapping; lint, unit 591, new integration tests pass; LIVE G-LIVE-C through the wiring PASS (catch 1.000, false-warn max .075, 4 reps, $0.175). REMAINING: full integration suite + gate-release on fresh own DBs, then routine astra-low check from a clean export, merge. (2) L: rebase `pivot-s1` (d47729b) onto main, cherry-pick B1 (964f7ba, language.py only), check query_rewrite against D-086 event policy, run gates (flags off/on) → CRITICAL dual review (privacy: queries go to the LLM) from a clean export → merge. (3) Re-measure the hold-out on final main with HLM_QUERY_REWRITE on (Sol 53 thresholds, D-090) → R3 release notes → VM rehearsal → prod (owner OK for deploy) → e2e re-run. (4) Librarian v3 (D-089) as a new workstream on main. (5) Slice 2 renditions: BACKLOG blockers (G-L3 at full coverage, DF timeout). Rules: reviews from clean `git archive` exports (D-092); every agent uses its own DB; pytest always with HLM_TEST_DSN.

- **RESUMED 2026-09-24 evening.** Running in parallel: F (merge main + full integration + gate-release on wf-fallback-per-task), L (pivot-s1-r3 = main + slice 1 + B1, D-086 check, gates off/on), V3 (wf-librarian-v3 from main per D-089: instrumentation, temporal/direction flag, owner-approved close flag, candidate expansion quotas; G-LIVE-B v2 vs v3). Next: routine check + merge F; critical dual review + merge pivot-s1-r3; hold-out re-measure with rewrite ON on final main → R3.

- 2x:xx F MERGED (D-098). pivot-s1-r3 FIX-NEEDED after dual review 64 → L fixing per D-097 (merge main first). **Owner conditional prod GO for R3 = D-099** (criteria listed there; any miss → stop and report). R3 is code-only since R2 (no alembic / compose / deploy.sh / Dockerfile change). Next: L done → routine check of the delta → merge → hold-out re-measure (rewrite ON) + quiet-machine G-L3 → VM rehearsal (upgrade from R2 state, gates, G-LIVE-C via wiring, rollback drill) → prod → remote gates + e2e re-run. V3 continues in parallel (not in R3).

- 0x:xx (09-25) D-103: v3 ablation = no change (third librarian attempt). D-104: stale-first ceiling pilot (A atomic claims vs B span-bound revision, oracle + real arms) → owner picks the architecture. Running: L (D-102 allow-list gates, R3 blocker), v3 fixes (review 66), pilot tooling (wf-pilot-atomic). R3 still = main + pivot-s1-r3 after D-102 + dual review; then hold-out re-measure, quiet G-L3, VM rehearsal, prod per D-099.

- 0x:xx (09-25) D-105 (v3 review-closed, held off main until R3), D-106 (rewrite → mask-and-translate after review 70), D-107 (interim re-measure on 97344eb FAILS category gate; burst/breaker bug), D-108 (llm.env order for deploy/rollback). main pushed to origin (b3457e9, gitleaks clean). Running: L (D-106 + burst fix + branch weight on pivot-s1-r3), rehearsal agent WAITING for final SHA (VM hlm-2604 at R2 25bd465, checklist docs/status/R3-REHEARSAL.md), pilot evaluator (D-104 arms Base/A0/A-oracle/A-v3/B-oracle on wf-pilot-atomic 16e0a2d + v3 e9b5508). R3 path: L done → release-gating dual review (mask properties + send gate) → final re-measure (eval agent, paced prewarm, branch weight 1.0 and 0.5–0.8) → push SHA → rehearsal → prod per D-099/D-108.

- **PAUSE 2026-09-25 (owner break). OpenRouter credits EXHAUSTED (402) since ~02:32Z — the owner must top up and create a separate PROD key (D-110).** Resume in order: (1) L on pivot-s1-r3 @ eb0bed1: D-106 mask-and-translate + burst/admission (concurrency 4) + branch weight DONE. Old guard removed. Property tests: 2,500 generated + 29 review counterexamples. Live acceptance (before credits ran out): TR 90%, TR without diacritics 90%, DE 100%, 0 placeholder-contract failures. Unit 778; gate-release off/on 7/7, G3 .980, G-L3 p95 ≤380 ms. REMAINING: the full integration suite, flags off and on, on eb0bed1 (stopped at 12% for the pause). (2) Release-gating dual review of the final pivot-s1-r3 (mask properties, send gate, release wiring). (3) R3 re-measure (evaluator; paced prewarm; branch weight 1.0 and 0.5–0.8) against the D-099 thresholds. (4) Push the SHA, then the rehearsal agent runs docs/status/R3-REHEARSAL.md on VM hlm-2604 (at R2 25bd465), with the D-108 llm.env order. (5) Prod per D-099 with the NEW prod key. (6) B-real (wf-b-real from c794456, D-110): implementation continues; its live measurement waits for credits. D-109/D-110: pilot → B (span revision) adopted, A dropped. BACKLOG: spend reconciliation (~$66 billed vs ~$18 reported).

- 1x:xx (09-25) Owner added credits: balance $19.79 (shared with PROD until the separate prod key exists, D-110). Dev spend cap $10 total: L ≤$0.50, B-real ≤$3, rehearsal ≤$3 (incl. the VM R2 backlog), R3 re-measure ≤$0.50; keep ≥$9 for prod. D-112 spend reconcile done (wf-spend-reconcile 1025d37, held until R3).

- 1x:xx (09-25) **D-115/D-116: the R3 final candidate FAILED D-099 criterion 1 (rewrite quality). Owner: R3 ships WITHOUT the rewrite (J+F+env-aware tooling), and the rewrite is SHELVED (pivot-s1-r3 archived). The B-real hold-out FAILED too (2 wrong revisions; the 4th librarian attempt).** Now: L ports the release tooling to branch r3-tooling (manifest-based cutover check, llm.env snapshot/restore in rollback). Then: routine check, merge, an LLM-free retrieval re-check on the final SHA, push, the rehearsal (docs/status/R3-REHEARSAL.md with rewrite OFF), then prod with the NEW prod key (the owner creates it; D-110). In parallel: the B-real diagnosis (judged-none / never-candidate pairs, at most $0.30). Held until after R3: wf-librarian-v3 (D-105), wf-b-real (D-113), wf-spend-reconcile (D-112), wf-pilot-atomic (D-104; A dropped). Balance about $19.

- 1x:xx (09-25) **R3 FINAL = main c98ec0a (J+F+env-aware tooling; pushed)**. D-122/D-123: R3 ships behind a Hostinger snapshot of VM 2002259 only, with an attended deploy and the backup timer paused; tooling hardening (workstream T, review-77 findings) gates R4. Prod key at /etc/hlmemo/openrouter-prod.key (D-121); the owner swaps it into llm.env with caps 10/2/1 (not yet confirmed). Running: the rehearsal agent PHASE 2 on VM hlm-2604 (updates R3-REHEARSAL.md, gates, script rollback + snapshot-restore drills); the evaluator runs the LLM-free retrieval regression check on c98ec0a; the D-118 agent runs its review-76 fixes (R4). Next: when both pass, go to prod per D-099/D-116/D-123 (Hostinger snapshot → deploy → gates → e2e).

- **PAUSE 2026-09-25 evening (owner break).** Read D-125 (retrospective + working rules) first. R3 FINAL = main c98ec0a (no-regression PASS, D-124). Resume in order: (1) The R3 VM rehearsal is paused at a safe point (9b4d886). PASSED: §0 no-schema claim + VM snapshot; §1 R3 on the R2 env (9.7 s downtime); §2 R3 env under the lock, `--release r3` PASS, caps 1/2/10; §3 all 11 remote gates; §4 G-LIVE-C with the primary down (catch ≥.975, false-warn ≤.075). REMAINING: G-LIVE-B (rerun), G-LIVE-D, gate-release + G-L3 on a QUIET host, the observer check, drill (a) script rollback, drill (b) snapshot restore, cleanup. The VM is left at R3 c98ec0a with the R3 env and the rollback pair recorded. On resume: caffeinate + a VM clock check first. Spend $0.76 of $3. (2) If it is clean, prod per D-123: Hostinger snapshot of VM 2002259 ONLY, pause the backup timer, run the attended deploy in D-108/D-119 order, the remote gates plus `check_librarian --release r3`, and the e2e re-check. The owner swaps the prod key (/etc/hlmemo/openrouter-prod.key) and caps 10/2/1 into /etc/hlmemo/llm.env, which the install preserves. (3) D-118 (wf-write-updates @ 8919355): all 5 review-76 fixes are done (7 regression tests fail on 8b54800 and pass now; unit 858; targeted integration 63). PENDING: the full integration suite on a quiet host, then ONE verification (routine astra-low on the fix delta), then the owner risk call. (4) Then D-125 order: dogfood, minimal R4 port of D-118, tooling hardening T (≤2 rounds), the real HLMemo self-migration, then re-scope Phase 3/4. Max 2 active workstreams. Balance ~$19.

- **2026-09-26 00:4x R3 LIVE in production (D-129, c98ec0a)**, behind Hostinger snapshot 377499 (expires 2026-09-26 21:34Z); all gates PASS, no rollback. Prod uses its own key (caps 1/2/10). Open owner items: `--accept-release`; delete the old-key llm.env.bak copies on the VPS. Next (D-125, at most 2 workstreams): (1) the D-118 full integration suite (running), then a minimal R4 port plan; (2) dogfooding: use HLMemo as this project's memory from now on; then tooling hardening T + the project-filtered trigram fix (G-L3), then the real HLMemo self-migration.

- **2026-09-26 NEW GOAL (D-130, owner): the RESEARCH LIBRARIAN.** Memory Map + multi-query + an LLM-to-LLM answer with primary/related source handles. It is read-only. The release self-certifies once the D-130 Production-Ready gate passes on the REAL migrated memory. Running: W-A migrates HLMemo into prod project `hlmemo` (dry-run first, then my go); W-B runs the ceiling prototype V0–V3 on B-dev (≤ $3, 1-day timebox). The D-118 full suite is finishing (then parked). CLAUDE.md now carries the D-125/D-130 rules.

- **2026-09-26 ~01:45 OVERNIGHT (D-133): the owner is asleep; autonomous work toward the D-130 gate.** Plan: W-B result → Memory Map (tree + L2 summaries) → research tool in the server → gate on a dev replica of the migrated memory (sealed B + fresh blind questions) → if it passes: VM rehearsal, a fresh snapshot, self-certified prod release. Dev spend ≤ $6 tonight. Morning report in Turkish with measured results.

- 0x:xx (09-26, overnight) W-B: the map-guided loop is close to the gate (correct .72–.78, source recall .70–.77, faithful .93–.95, p95 ~11 s, $0.002–0.003/q), so it gets BUILT (D-136). Running: the implementer builds `memory.ask` on wf-memory-ask (Memory Map + L2 summaries + completeness pass; ~8 h timebox); the evaluator prepares the gate-v1 harness (judge deepseek-v4-pro pinned) + a current-tree replica `hlm_research_cur`. The PR set (60, blind) is ready; the sealed B is untouched. D-118 is fully green and parked. Dev spend so far tonight about $1.5 of $6.

- 0x:xx (09-26 overnight) Dev progress on the research librarian (strict judge gate v1): correct .25 (V1) → .47 (V3) → .54 (V7) → **.62 (V8)**, faithful → .78, recall .85–.90, abstain .875, p95 19.6 s, $.0036/q. The gate is NOT yet passed (needs .80/.95/.85/.90). Key learnings: D-140 (judge valid; quote/value-check artefacts), D-142 (misses = compression → specificity), D-143 (output caps). The memory.ask server build (wf-memory-ask) is in progress with addenda 1–5. The final gate (PR set + sealed B) is untouched. Spend ~$3.9 of $6.

- **09-27 D-196 PROJECT PAUSED by the owner: resume here.** First read docs/private/realdata-hlmemo/RESUME-2026-09-27.md (branches and heads, DBs, the measurement protocol, open levers in order, known issues, budget, and the archive in docs/private/realdata-hlmemo/archive-2026-09-27/). Nothing is pushed (main is 54 ahead of origin; the feature branches are local only). Prod is untouched (R3 c98ec0a). The local docker stack is STOPPED (volume hlmemo_pgdata kept); resume with `docker compose -p hlmemo start db`.
- **09-27 D-195 FIX PHASE DONE: waiting for the owner's decision on the next levers (resume here).** wf-memory-ask 372abdd (not pushed): validator, map newest-10, K4, opt-in LLM rerank, temporal read fixes; v3.2 not adopted. 121 curated supersession links on test DB hlm_research_final only (event 2209; revert: scratchpad bf/curated/run_apply.sh --revert). The automatic backfill (wf-supersede-backfill) was rejected (precision .69). Adjudicated (blind readers): baseline .58 → final .63 correct, contradiction ~.06; judge v1 said .43 → .44 (it under-scores ~.2 and over-flags contradictions ~4×). The .80 gate is not reached; the writer ceiling with oracle evidence is .78. Next levers: inline superseded-sentence marking, writer strength/completeness, multihop, a new hold-out. Spend $6.35 of $15. Log: scratchpad wrp/trace/NOTES.md.
- **09-27 D-193 MEASUREMENTS DONE: waiting for the owner to confirm the fix order (resume here).** Oracle (eval-oracle 7d1a1fd, never merge): .56 judged → .70 with a correct judge → .76–.80 with the validator + newer-wins fixes = the realistic ceiling. Replay (all gates passed): validator fixes are safe and useful; the simple selection rules ≈ 0; newest-10 map listing 92→125 gold-in-map. Proposed order: measurement (judge, gold, 3-run mean) → validator → map newest-10 (summaries off) → newer-wins ceiling test → ranking ceiling test → writer completeness → re-measure. $2.86/$5 spent. Doc: docs/private/realdata-hlmemo/MEASUREMENTS-2026-09-27.md; scratchpad wrp/trace/{replay,verifyO,NOTES.md}. DB hlm_research_trace_o. Worktree agent-a2359ac13ecf7557f currently has eval-oracle checked out; switch back to wf-memory-ask before fixing.
- **~23:40 (09-26) D-192 TRACE REPORT SENT TO OWNER — resume here (wait for the owner's reply).** The owner asked for a "brain surgery" with deep logging ($5 budget; $2.17 spent). Trace recorder wf-memory-ask 1056129 (HLM_RESEARCH_TRACE_DIR). Three traced pr-dev runs: A .38, A2 (repeat) .50, B (with map summaries) .30. The cause is NOT the writer LLM (1/31). The causes are evidence selection (15/31: cap, hub docs, doc_best, clipping, xref noise), validator drops of correct sentences (7/31), judge misses (6/31, Turkish), a Memory Map that hides the newest decisions (sampling), an inert temporal layer (all 252 links are PHASE0 merged_from), and planner-driven run noise (12/50 flips). All earlier runs lacked map summaries (the harness never started the worker). Report: docs/private/realdata-hlmemo/TRACE-REPORT-2026-09-26.md. Artifacts: scratchpad wrp/trace/ (traces-{A,A2,B}, funnel.py, FUNNEL.md, verify/, NOTES.md, run_trace.sh). DBs: hlm_research_trace_{a,a2,b}. Next, after the owner replies: the proposed order in D-192; steps 2–6 are replayable offline on the saved traces.
- **~21:00 (09-26) FINAL GATE NOT PASSED (D-188) — resume here.** Frozen candidate c800f4b (luna + temporal layer). Sealed B: correct .622, contradiction .067, abstain 1.00, faithful .895. PR set (the current real memory): **correct .30, contradiction .22**, abstain .70, faithful .868. PR categories: multihop 0/5, procedure 2/10, temporal 2/10, recent 11/25. The corpus-B dev set did not represent the real regime, so the tuning overfit dev. The PR set and sealed B are SPENT for this candidate. Codex adjudication is blocked until 09-30 (quota); the owner said to continue without it. Next: an independent question-writer builds a representative dev set `docs/private/realdata-hlmemo/pr-dev/` (multihop, procedure, temporal, recent, unanswerable) from the current memory; then attack those capabilities on it; a new hold-out is needed before the next final. The NotebookLM reference for PR/sealed B is still running.
- **~20:30 (09-26) FINAL GATE RUNNING (resume here).** The protocol is frozen in docs/decisions/FINAL-GATE-PROTOCOL.md (D-187): wf-memory-ask c800f4b, luna low + temporal layer (explicit supersession links, excerpt status and context, pull-in), prose + llm attribution, a $0.01 cap. Sealed B (hlm_research_b_tl) is done; judge: correct .622, abstain 1.00, faithful .895, contradiction .067, recall .948, p95 15 s, $.004/q. Results in docs/private/realdata-hlmemo/results-final-gate/sealedB/. PR set (hlm_research_cur_tl: a copy with 252 explicit links, event 565) is running via scratchpad wrp/final_pr.sh. The NotebookLM reference for PR and sealed B is running (quota may split it across days). Pending: D-165/D-168 codex adjudication plus the C1 rater per set, then the per-set verdict. C7 isolation tests are green at c800f4b.
- **~18:10 (09-26) D-161..D-181 — STRATEGIC FORK (resume here).** memory.ask on wf-memory-ask (HEAD 6188d97) has: prose mode (HLM_RESEARCH_ANSWER_MODE=prose), prompt research/v3.1, item fusion, llm attribution (HLM_RESEARCH_ATTRIBUTION=llm), a writer profile (HLM_RESEARCH_WRITER_PROFILE=openrouter-glm5 via Z.AI with a text protocol, writer timeout 12 s → luna), and breaker-safe timeouts. Consumer gate v2.1 is pre-registered (D-158/D-158a) with codex adjudication protocols (D-165/D-168). Dev results: glm-5 config C2 .80, C3 .859, C4 7/8, C1 1.88 vs NLM 1.91, p95 21 s, $.016/q; luna config C2 .72, C3 .867, C4 8/8, p95 11.5 s. Remaining failures are SUPERSEDED facts stated as current, plus overreach: a memory-layer problem (the temporal/supersession status is not in the answer path; D-118 and librarian-v3 are unmerged). Owner fork (D-181): build the temporal layer into memory.ask, or release conservative. Dev runs need `--caps 2,5,60` and HLM_RESEARCH_MAX_USD ≥ .05 (edit the scratch llm.env.example). Balance about $12.
- **~18:00 (09-26) D-158..D-160 (resume here).** The owner delegated the gate definition to the consumer and topped up $10. Consumer gate v2.1 is pre-registered (D-158/D-158a, consult 81): C2 correct ≥ .80 and ≥ NLM−.05; C3 faithful ≥ .95; C1 blind Claude rater with floors; frozen final protocol. NotebookLM reference (notebook <private notebook>): correct .88, abstain .125, p95 37 s, so memory.ask needs ≥ .83. Findings: select-then-write hurts (D-159, flag off); citing while writing costs about .3; deterministic checks on free prose drop true facts (literal-extraction and polarity false positives) without raising faithfulness. Running offline: V15b (write freely → LLM attribute+verify → hard-literal check) and ORACLE-sel-long (more complete writer). Rater tool: wf-research-proto fba8304 eval/research/consumer_rate.py.
- **~14:00 (09-26) D-157 STRATEGIC PAUSE (resume here).** V14 cite mode (wf-memory-ask 0de703f) is the best profile so far: correct .60, faithful .911 (source scope), abstain .875, recall .90 ✓, p95 12.7 s ✓, $.003/q ✓. The gate is not reached. Next lever: select-then-write (focus the answer on ≤ 5 excerpts; the ORACLE-sel ceiling is .76). It is blocked on the owner: a budget top-up (balance about $10.0, keeping ≥ $9 for prod) and the gate-definition decision. Script: wrp/remeasure_4c5b457.sh.
- **~12:00 (09-26) D-154..D-156, V14 (resume here).** Oracle ceilings on 25 dev questions (strict judge): gold text .84, luna on gold sources .84, and luna with a plain "complete" prompt over memory.ask's own cited sources .76 correct / .922 faithful, against memory.ask's claims+quote contract at .52 / .89. So the contract is the bottleneck (D-155/D-156). V14 "write, then cite" is implemented at wf-memory-ask 06ee11b behind HLM_RESEARCH_ANSWER_MODE=cite (default claims; prompt research/v2; 675 unit, 42 integration tests). The scorer has --faithful-scope source (wf-research-proto 50a429f). End-to-end V14 measurement: scratchpad wrp/remeasure_53f5469.sh, results gate-v1/gate-v1-ASK-06ee11b-cite.md. Budget: about $10.3 left, with >= $9 kept for prod, so about $1 of dev headroom. Owner: gate definition + top-up.
- **~08:00 (09-26) REVIEW 80 + D-153 (resume here).** Review 80 (round 2) closed T1/T2/T4/T5; T6 was fixed by reproducing tests at wf-memory-ask d630a5b (D-152; 3 small residuals await the owner). Re-measuring @d630a5b showed the hardening cost correctness: .58 -> .40 on 33 dev questions, false abstain .20. Cause: the polarity check rejected 12 of 111 TRUE claims, so main claims were dropped and guard abstains followed. The check was tuned on real claims at 85f6f6a: 0/211 memory.ask claims rejected, both reviewer HIGHs still caught. The end-to-end re-measure @85f6f6a is running (scratchpad wrp/remeasure_7f900ba.sh; results in docs/private/.../gate-v1/gate-v1-ASK-85f6f6a.md). B-D006 is excluded from judging because the judge's entail call runs away (6k reasoning tokens, no JSON), and old runs are compared on the same 33. Budget: shared balance about $11.0 before this run, keeping >= $9 for prod. Still open for the owner: the next correctness lever (slots-per-fact + completeness) and the gate definition.
- **06:00 (09-26) OVERNIGHT RESULT (docs/status/OVERNIGHT-2026-09-26.md, D-136..D-151).** memory.ask is built (wf-memory-ask 885c0dc; the review-79 round-1 fixes are in progress). On dev with the strict judge: correct .58 (true), faithful ≈ .91 true (.874 judged), recall .81, abstain 1.00, p95 21 s, $.004/q. The gate (.80/.95/.85/.90/20 s) is NOT reached, so there was no release; prod still runs R3 with the migrated memory. Things that did not help correctness: luna-pro, slot-filling (too narrow). Next lever: slots-per-fact + completeness; the decision is the owner's in the morning. Overnight dev spend about $5.4.

## GOAL (D-051/D-058) — active
Phases 2-5 per docs/decisions/PHASE2-4-ROADMAP.md → gates → incremental releases → final acceptance (HLMemo self-migration, then the corpus-A project) → delete local dev stack + lima VMs.
State 2026-09-23 night: **R1 is LIVE in production** (62ae2b3, D-068): D-055 retrieval, W0a access hardening (ops over SSH, closed registration), W2a librarian foundation (DISABLED). Owner device id 21 `cemals-mb-pro-3` (hlmemo:write); the three CLIs point to production; the repo hlm.toml points to production, project hlmemo. **Dogfood D1 starts in the next chat** (a restart is needed so the MCP connection uses device 21).
Model tiers (D-066/D-067): default gpt-6-luna, fallback deepseek-v4.1-flash; the Phase 5 two-tier luna/luna-pro needs a non-OpenAI pro fallback (bench v2 candidates); LLM robustness requirements D-067.
Next (in order):
1. After a soak: `PATH="$PWD/deploy/.local/153.92.1.166/bin:$PATH" bash deploy/scripts/deploy.sh --accept-release hlm-deploy` (deletes the pre-W0 secret backups on the server).
2. W1.5 importers (markdown/auto-memory/serena/context files; `hlm export`) → the corpus-B dev baseline via the importer.
3. W2b placement/contradiction/cross-project (observer role) + W2f `hlm bench` integration of bench v2; the gold adjudication of the 11 ceiling misses.
4. Before R2 (librarian on): G-L3 on the 2 vCPU VM, Sol review, the live gate on gpt-6-luna.
Operating: device ops `bash deploy/scripts/hlm_ops.sh --state deploy/.local/153.92.1.166 device list|mint|revoke|rotate`; deploy with the full SHA and `--accept-compose-change=<sha256>` when compose.prod.yaml changes. Rollback to pre-W0 is refused (one-way door, D-065).
Rules: implementers never touch the DBs hlm/hlm_verify/hlm_retr (D-056); `ssh -n` in scripts; hold-out sets (docs/private/realdata-*, bench-v2 private) are never shown to implementers.

## Local environment facts
- Dev stack: compose.yaml (project hlmemo). Its image tag `hlmemo:dev` was rebuilt from the fix-auth tree during verification (same code as main now).
- Test DBs on the compose Postgres (hlm_retr = cached G3 embeddings; never truncate). Always run pytest with HLM_TEST_DSN, under bash for ignore lists.
- Worktrees under /Users/cemalkurt/Projects/HLMemo-bake/ are finished; branches merged.
