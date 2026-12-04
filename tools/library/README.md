# The question pass

The operator's procedure that gives every librarian question a verdict and an answer (D-290). Until the librarian may
decide a second class itself, the pass clears the queue at the start of an operator session. D-291 plans it as a
weekly scheduled pass, which needs its threat model and the one-way-door review before its first unattended run.
The tools here are the procedure of the first pass (2026-12-04), made generic.

| File | What it does |
|---|---|
| `export.sh`, `export.sql` | The read-only export through ssh (`default_transaction_read_only=on`) |
| `qpass.py` | Triage, verifier inputs, the verdict check, the link file, the answers (stdlib only) |
| `VERIFIER-BRIEF.md` | The brief of the verifier readers |
| `REFUTER-BRIEF.md` | The brief of the refuter |
| `apply_links.sh` | One project's link file through `hlm links backfill`: a dry run, then the apply |

The pass directory holds private memory content (item texts, project names). Keep it under the gitignored
`docs/private/` (for example `docs/private/librarian-review/pass-<date>/`) or in a scratch directory. It never goes
under `tools/`.

## Isolation: whose memory a pass may read
A pass reads item texts by direct SQL, which bypasses the product's isolation rule (D-275), so `export.sh` applies
the rule itself. One pass covers one isolation group:
- by default the default group: the projects of every account and `librarian_cross_project = exclude` projects
  are left out, and so is any question that names an item of another group; only their counts are printed and
  written to `export-manifest.json`;
- `--account NAME --decision D-NNN` exports that one account instead, and only when a decision records that Cemal
  allowed the operator to read that account (D-292 does for the second account, in an attended pass). Without
  such a decision an account's questions stay with the account.

The first pass (2026-12-04) had no such filter and read another account's items before the rule was checked; the lesson is in
memory, and this section is the fix.

## The procedure

Every `qpass.py` command takes `--dir <pass dir>`. `P=tools/library/qpass.py`, `D=<pass dir>`.

1. **Export** (read-only). The default is `--statuses open`. `--statuses open,expired` also exports expired
   questions; the tool does not know which of them an earlier pass already classified (the expired backlog was
   classified once, on 2026-12-04, and its answers are kept privately), so use it only for a first clean-up.
   `HLM_OPS_STATE=<deploy state> bash tools/library/export.sh $D --statuses open` writes
   `questions-full.jsonl` and `withdrawn-pairs.jsonl`.
2. **Triage by code.** Run `python3 $P triage --dir $D --skip-project <disposable test project>`. Each question gets
   one class, and the first match wins:
   - `test_project`;
   - `not_a_pair`;
   - `settled:older_closed`;
   - `settled:older_superseded_whole` (a live whole link);
   - `settled:pair_linked_part` (the pair is already linked);
   - `settled:span_revised` (the older item was revised and the librarian's quote is gone);
   - `settled:pair_withdrawn` (the pair was verified in an earlier pass);
   - `verify`.

   The older side is the dst of the proposal's `supersedes` action, else the item with the earlier `valid_from`.
3. **Inputs.** Run `python3 $P inputs --dir $D` (with `--chunk-chars`, default 125000, about 35k tokens per reader).
   It writes `input-NN.jsonl` with the CURRENT texts of both items and `input-index.json`.
4. **Verifiers.** Start one fresh-context reader per input file under `VERIFIER-BRIEF.md`. Each writes
   `verdicts-NN.jsonl`. The readers get the file and the brief only: no memory tools, no repositories, no network.
5. **Check.** Run `python3 $P check --dir $D`. It merges the verdicts into `merged.jsonl` and checks every quoted span
   verbatim against the texts. It also lists the second-look pairs (a current fact as the older side judged not
   stale) and prints the precision tables per kind pair. Exit 2 means a missing, malformed or mismatched verdict, or
   a finding whose span is not verbatim: re-run that reader.
6. **The operator's hand check.** Use `python3 $P show findings|reread|undecided|n <n...> [--full] --dir $D`.
   - Read every finding.
   - Read every second-look pair.
   - Check the source repository where the texts cannot settle a pair.

   Write `decisions.json` (schema below).
7. **Refuter.** Run `python3 $P links --dir $D`, which applies the code rules and prints what fails them. Then run
   `python3 $P refute-input --dir $D`, which writes `refute-input.jsonl`.
   - A reader on ANOTHER model judges it under `REFUTER-BRIEF.md` and writes `refute-verdicts-1.jsonl`.
   - A span refused only for its width may be narrowed in `decisions.json`. Send it as a second round with
     `refute-input --only <n...> --out refute-input-2.jsonl`.
   - At most two rounds (D-125).
8. **The link files.** Run `python3 $P links --dir $D --refuter refute-verdicts-1.jsonl [refute-verdicts-2.jsonl]`.
   It writes `links-proposals.jsonl`, `links/<slug>.jsonl` and `links-report.json`. Add `--max-per-project N` to
   stop when a project would get more links than that.
9. **Apply, per project.** Run `bash tools/library/apply_links.sh <slug> $D/links/<slug>.jsonl`. This copies the
   file into the api container, does the dry run, and stops. Add `--apply` after reading the dry run. The apply
   writes one event per project. Rollback is `hlm links backfill --project <slug> --revert`, and it is PROJECT-WIDE:
   it ends every live backfill link of the project, not one apply's.
10. **Writer corrections.** The link tool refuses a pair whose items live in different projects. Such a pair gets a
    correction written in the item's own project, recorded under `writer_correction`.
11. **Answers.** Run `python3 $P finalize --dir $D`. It writes `answers.jsonl`: exactly one class and action per
    exported question. It also writes `withdraw/<slug>.ids`: the open questions answered in this pass, minus the
    held ones. It fails, and writes nothing, when a finding has no decision or a question to verify has no verdict.
    Then withdraw per project:
    `bash tools/migrate/withdraw.sh <slug> $D/withdraw/<slug>.ids <count> --reason 'question pass <date>'`.
12. **Digest for Cemal.** Write up the counts, every applied link with both clues, and everything refused, held or
    listed (below).

Answer classes:
- `TEST_PROJECT`
- `SETTLED_SINCE`
- `NOT_STALE`
- `LINK_PROPOSAL` (a refines or link proposal: no truth claim)
- `FINDING` (with its action: the link, the covering link, the writer correction or the fix elsewhere)
- `FINDING_HELD`
- `TITLE_STALE`
- `NOT_APPLIED` (with the reason)

## decisions.json

Each key is a pair number `n` from the inputs, written as a string. Each `n` may appear in one list only, and a
held project takes no decisions.

```json
{
  "hold_projects": ["<slug>"],
  "links": {"12": {"scope": "part", "older_span": "optional override", "newer_quote": "optional override",
                   "reverse": false, "allow_whole": false, "allow_lesson": false,
                   "evidence": "what the operator checked (goes to the refuter)", "why": "..."}},
  "refused": {"19": "why it is not stale"},
  "title_only": {"42": "only the title is stale"},
  "covered_by": {"64": 62},
  "writer_correction": {"94": "what the correction did"},
  "fixed_elsewhere": {"83": "e.g. the doc line is fixed and reaches memory with the doc sync"},
  "held": {"138": "the question for Cemal"},
  "generator": "optional", "model": "optional", "prompt_version": "optional"
}
```

What each key does:
- **`hold_projects`**: findings there become `FINDING_HELD`, and none of their questions is withdrawn. Use it for
  projects whose findings Cemal wants listed rather than written. (Another account is not exported at all unless named, see
  "Isolation".)
- **`links`**: by default the spans are the verifier's `span_old` and `span_new`. `reverse` means the verifier's
  "newer" side is the outdated one.
- **`covered_by`**: names another pair whose link marks the same span.

The hard rules of `links` are code, and each has a test:
- A part span must occur verbatim in the older item's current BODY (a title is not enough).
- The newer quote must occur verbatim in the newer item's current body.
- `whole` scope is refused unless `allow_whole` is set.
- An older `lesson` is refused unless `allow_lesson` is set.
- A pair whose heads are not both in the question's project is not emitted. It is reported as needing a writer
  correction, and so is a pair whose export lacks the heads' `project_ids`.
- A closed item is refused.
- A held project gets no link.

**Refuter filter.** Each record carries a `key` (a hash of the pair, scope, span and quote), and the refuter copies
it back. With `--refuter`, a record is emitted only when two things hold:
- at least one verdict CONFIRMs its exact key;
- no verdict for the same `n` refuses it with the same key or with no key. A refusal is a REFUTE or an UNSURE.

So asking again about an unchanged record cannot overrule a refusal, and a refusal of a wider span does not block
its narrowed successor. Without `--refuter`, the records are written with `refuter_confirmed: false`, and
`apply_links.sh` refuses them.

## The apply rule

- **Only what all three accept is written.** The three are the verifier, the operator's hand check and the refuter
  (D-201). The lesson: a wide span marks true statements outdated.
- **Part scope with the single outdated statement.** Whole scope is not used: an item usually also holds statements
  that are still true.
- **A stale title with a correct body gets no link.** A link would mark the corrected body outdated. `revise`
  cannot change a title, so the item is listed for Cemal.
- **A finished to-do is fulfilled, not false.** "Next job: X" is not contradicted by "X is done". Supersession does
  not fit, so the item is listed.
- **D-282: decided, planned, on a branch, merged but not released, or parked is not in effect.** The present
  statement holds until the change is live.
- **An older lesson is not linked.** A lesson stays as a rule; its own writer revises it.

## Listed for Cemal, not written

- two current facts that disagree when the texts cannot settle which is right;
- stale titles (the body is right);
- to-dos and waiting notes that are done;
- pairs that need a writer correction in another project, when the operator did not make it;
- findings in held projects and held pairs (the question for Cemal in `held`);
- everything the refuter refused or left unsure.

## Lessons of the first pass (2026-12-04)

- **The refuter matters.** It refused 8 of the operator's 25 hand-checked proposals and left 1 open. Two came back
  with narrower spans and passed a second round. Its reasons:
  - the item already annotated the statement as over;
  - a different condition or measure, not the changed one;
  - a finished to-do;
  - a fix that was merged but not released;
  - a span wide enough to include true statements.
- **Read with both full texts.** Verifier inputs carry the current text of both items. The spans are checked by
  code, and a span that is not verbatim counts as the reader's error.
- **Read the second-look list.** A current fact as the older side judged not stale deserves a second look by the
  operator.
- **Two readers on one span may disagree.** When two verifiers judged the same span differently, the operator read
  it again. In that pass, it was a dated snapshot with a curator note: not stale.
- **Cross-project pairs.** The link tool refuses them, rightly. Only a writer correction in the item's own project
  is left.
- **Lesson-to-lesson contradiction proposals are mostly noise** (1 real of 17 open ones).
- **Question-tier proposals whose older item is a fact are mostly real.** They are the candidate for a class C2
  (D-291), to be measured before the librarian may apply them.
- **Expiry hid real findings.** No question may leave the queue unread (D-290).
