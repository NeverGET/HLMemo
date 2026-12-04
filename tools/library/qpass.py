#!/usr/bin/env python3
"""The operator's question pass (D-290, D-291): every librarian question gets a verdict and an answer.

Stdlib only. Every subcommand works in one pass directory (``--dir``); README.md in this folder has the
procedure. Files in the pass directory:

    questions-full.jsonl    the export (export.sh): questions with both items and their current heads
    withdrawn-pairs.jsonl   the export: questions withdrawn in earlier passes (pairs verified before)
    triage.jsonl            triage: one row per question, its class by code
    input-NN.jsonl          inputs: the verifier inputs (current texts of both items), in chunks
    input-index.json        inputs: n -> question, both sides' logical ids and clues
    verdicts-NN.jsonl       written by the verifiers (VERIFIER-BRIEF.md)
    merged.jsonl            check: input + verdict per pair, spans checked verbatim
    decisions.json          written by the operator (schema below)
    refute-*.jsonl          refute-input writes the refuter's input; the refuter writes its verdicts
    links-proposals.jsonl   links: the records for ``hlm links backfill`` (links/<slug>.jsonl per project)
    links-report.json       links: every decided link, emitted or not and why
    answers.jsonl           finalize: one class and action per exported question
    withdraw/<slug>.ids     finalize: the open questions to withdraw (tools/migrate/withdraw.sh)

decisions.json (keys are the pair numbers ``n`` of the inputs, as strings; each ``n`` in one list only):

    {"hold_projects": ["slug"],            # findings there are held for Cemal; nothing there is withdrawn
     "links": {"12": {"scope": "part",     # "part" or "whole" ("whole" needs "allow_whole": true)
                      "older_span": "...", "newer_quote": "...",   # optional overrides of the spans
                      "reverse": false,    # true: the verifier's "newer" side is the outdated one
                      "allow_lesson": false, "evidence": "what the operator checked", "why": "..."}},
     "refused": {"19": "why the operator judges it not stale"},
     "title_only": {"42": "only the title is stale"},
     "covered_by": {"64": 62},             # the same outdated span; covered by the link of n62
     "writer_correction": {"94": "what the writer correction did"},
     "fixed_elsewhere": {"83": "e.g. a doc line fixed; reaches memory with the doc sync"},
     "held": {"138": "what Cemal is asked"},
     "generator": "...", "model": "...", "prompt_version": "..."}   # optional, copied into the records
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

INF = "infinity"
FINDINGS = frozenset({"STALE_CURRENT", "GENUINE_CONTRADICTION"})
NOT_STALE = frozenset({"NO_CONFLICT", "HISTORY_REFUTED", "DUPLICATE"})
LINK_ONLY = frozenset({"REFINES_OK", "REFINES_NO"})
VERDICTS = FINDINGS | NOT_STALE | LINK_ONLY
REFUTER_VERDICTS = frozenset({"CONFIRM", "REFUTE", "UNSURE"})

QUESTIONS = "questions-full.jsonl"
WITHDRAWN = "withdrawn-pairs.jsonl"
TRIAGE = "triage.jsonl"
INDEX = "input-index.json"
MERGED = "merged.jsonl"
DECISIONS = "decisions.json"
PROPOSALS = "links-proposals.jsonl"
LINKS_DIR = "links"
LINKS_REPORT = "links-report.json"
REFUTE_INPUT = "refute-input.jsonl"
ANSWERS = "answers.jsonl"
WITHDRAW_DIR = "withdraw"

DECISION_LISTS = (
    "links",
    "refused",
    "title_only",
    "covered_by",
    "writer_correction",
    "fixed_elsewhere",
    "held",
)
DECISION_KEYS = frozenset({*DECISION_LISTS, "hold_projects", "generator", "model", "prompt_version"})
LINK_KEYS = frozenset(
    {"scope", "older_span", "newer_quote", "reverse", "allow_whole", "allow_lesson", "evidence", "why"}
)
CROSS_PROJECT = "cross-project"


class PassError(Exception):
    """A pass input is missing or inconsistent: the subcommand stops and writes nothing."""


# ------------------------------------------------------------------ files
def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise PassError(f"{path.name}:{i}: not JSON ({exc.msg})") from None
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    tmp.replace(path)


def write_json(path: Path, data: Any) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


def need(d: Path, name: str) -> Path:
    path = d / name
    if not path.is_file():
        raise PassError(f"{name} not found in {d} (run the step that writes it first)")
    return path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_questions(d: Path) -> dict[str, dict[str, Any]]:
    return {q["question_id"]: q for q in read_jsonl(need(d, QUESTIONS))}


def load_inputs(d: Path) -> dict[int, dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    for f in sorted(d.glob("input-*.jsonl")):
        for x in read_jsonl(f):
            out[int(x["n"])] = x
    return out


def load_index(d: Path) -> dict[int, dict[str, Any]]:
    return {int(x["n"]): x for x in json.loads(need(d, INDEX).read_text(encoding="utf-8"))}


def load_merged(d: Path) -> dict[int, dict[str, Any]]:
    return {int(m["n"]): m for m in read_jsonl(need(d, MERGED))}


# ------------------------------------------------------------------ the two items of a question
def head_body(s: dict[str, Any]) -> str:
    """The item's current body: the export sends the head's body only when the head is a later version."""
    head = s.get("head") or {}
    return head["body"] if head.get("body") is not None else (s.get("body") or "")


def head_title(s: dict[str, Any]) -> str:
    return (s.get("head") or {}).get("title") or s.get("title") or ""


def head_vid(s: dict[str, Any]) -> int:
    return int((s.get("head") or {}).get("version_id") or s["version_id"])


def head_closed(s: dict[str, Any]) -> bool:
    return (s.get("head") or {}).get("valid_to", INF) != INF


def sides(q: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """(older, newer) subject of a question, or None when it does not name exactly two items. The older side
    is the dst of the proposal's ``supersedes`` action, else the item with the earlier valid_from."""
    subs = q.get("subjects") or []
    by = {s["logical_id"]: s for s in subs}
    if len(subs) != 2 or len(by) != 2:
        return None
    old_l = new_l = None
    for a in (q.get("proposal") or {}).get("actions") or []:
        if a.get("rel") == "supersedes":
            old_l, new_l = a.get("dst_logical_id"), a.get("src_logical_id")
    if old_l not in by or new_l not in by or old_l == new_l:
        a, b = sorted(subs, key=lambda s: (s["valid_from"], s["version_id"]))
        old_l, new_l = a["logical_id"], b["logical_id"]
    return by[old_l], by[new_l]


# ------------------------------------------------------------------ triage
def classify(q: dict[str, Any], withdrawn: collections.Counter, skip: set[str]) -> dict[str, Any]:
    """One triage row; ``triage`` is the class, first match wins: ``test_project``, ``not_a_pair``,
    ``settled:<why>`` (older_closed, older_superseded_whole, pair_linked_part, span_revised,
    pair_withdrawn), else ``verify``."""
    p = q.get("proposal") or {}
    row: dict[str, Any] = {
        "question_id": q["question_id"],
        "status": q["status"],
        "kind": q.get("kind"),
        "project": q["project"],
        "created": (q.get("created_at") or "")[:10],
        "relation": p.get("relation"),
        "tier": p.get("tier"),
        "confidence": p.get("confidence"),
    }
    if q["project"] in skip:
        row["triage"] = "test_project"
        return row
    pair = sides(q)
    if pair is None:
        row["triage"] = "not_a_pair"
        return row
    old, new = pair
    row.update(
        older_lid=old["logical_id"],
        newer_lid=new["logical_id"],
        older=f"v{head_vid(old)}",
        newer=f"v{head_vid(new)}",
        older_kind=old.get("kind"),
        newer_kind=new.get("kind"),
        tokens=(old.get("token_count") or 0) + (new.get("token_count") or 0),
    )
    live = [
        ln
        for ln in old.get("sup_links") or []
        if ln.get("superseded_at") == INF and ln.get("valid_to") == INF
    ]
    q_old = (p.get("quotes") or {}).get("old") or ""
    revised = head_vid(old) != int(old["version_id"])
    quote_in_head = bool(q_old) and (q_old in head_body(old) or q_old in head_title(old))
    if head_closed(old):
        t = "settled:older_closed"
    elif any(ln.get("scope") in (None, "whole", "all") for ln in live):
        t = "settled:older_superseded_whole"
    elif any(ln.get("src") == new["logical_id"] for ln in live):
        t = "settled:pair_linked_part"
    elif revised and q_old and not quote_in_head:
        t = "settled:span_revised"
    elif withdrawn.get(frozenset((old["logical_id"], new["logical_id"]))):
        t = "settled:pair_withdrawn"
    else:
        t = "verify"
    row["triage"] = t
    return row


def withdrawn_pairs(d: Path) -> collections.Counter:
    return collections.Counter(
        frozenset(w.get("logical") or []) for w in read_jsonl(need(d, WITHDRAWN)) if w.get("logical")
    )


def cmd_triage(args: argparse.Namespace) -> int:
    d = args.dir
    qs = read_jsonl(need(d, QUESTIONS))
    wd = withdrawn_pairs(d)
    rows = [classify(q, wd, set(args.skip_project)) for q in qs]
    write_jsonl(d / TRIAGE, rows)
    count = collections.Counter
    print(f"questions {len(rows)}")
    for (st, t), c in sorted(count((r["status"], r["triage"]) for r in rows).items()):
        print(f"  {st:9} {t:32} {c}")
    todo = [r for r in rows if r["triage"] == "verify"]
    print(f"to verify {len(todo)}, by project:")
    for proj, c in sorted(count(r["project"] for r in todo).items(), key=lambda kv: -kv[1]):
        print(f"  {proj:24} {c}")
    print("to verify, by kind pair (older<-newer):")
    for k, c in sorted(count(f"{r['older_kind']}<-{r['newer_kind']}" for r in todo).items()):
        print(f"  {k:24} {c}")
    pairs = {frozenset((r["older_lid"], r["newer_lid"])) for r in todo}
    print(f"distinct pairs {len(pairs)}; tokens to read {sum(r.get('tokens', 0) for r in todo)}")
    odd = sum(r["triage"] == "not_a_pair" for r in rows)
    if odd:
        print(f"WARNING: {odd} questions do not name exactly two items; finalize lists them as not applied")
    return 0


# ------------------------------------------------------------------ inputs
def _side(s: dict[str, Any], max_text: int) -> dict[str, Any]:
    body = head_body(s)
    out: dict[str, Any] = {
        "clue": f"v{head_vid(s)}",
        "kind": s.get("kind"),
        "title": head_title(s),
        "valid_from": (s.get("valid_from") or "")[:10],
        "tags": [t for t in (s.get("tags") or []) if t not in ("imported", "markdown")][:8],
        "text": body[:max_text],
    }
    if len(body) > max_text:
        out["text_truncated"] = True
    if head_vid(s) != int(s["version_id"]):
        out["revised_since_question"] = True
    return out


def build_inputs(
    qs: dict[str, dict[str, Any]], tri: list[dict[str, Any]], max_text: int
) -> list[dict[str, Any]]:
    todo = sorted(
        (r for r in tri if r["triage"] == "verify"),
        key=lambda r: (r["project"], r["status"], r["created"], r["question_id"]),
    )
    lines = []
    for n, r in enumerate(todo, 1):
        q = qs[r["question_id"]]
        p = q.get("proposal") or {}
        by = {s["logical_id"]: s for s in q["subjects"]}
        quotes = p.get("quotes") or {}
        lines.append(
            {
                "n": n,
                "question_id": r["question_id"],
                "project": r["project"],
                "status": r["status"],
                "asked": r["created"],
                "relation": r["relation"],
                "librarian": {
                    "reason": p.get("reason"),
                    "old_quote": quotes.get("old"),
                    "new_quote": quotes.get("new"),
                    "confidence": p.get("confidence"),
                    "tier": p.get("tier"),
                },
                "older": _side(by[r["older_lid"]], max_text),
                "newer": _side(by[r["newer_lid"]], max_text),
                "_lids": (r["older_lid"], r["newer_lid"]),
            }
        )
    return lines


def chunk(lines: list[dict[str, Any]], chunk_chars: int) -> list[list[dict[str, Any]]]:
    chunks: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    size = 0
    for x in lines:
        n_chars = len(json.dumps(x, ensure_ascii=False))
        if cur and size + n_chars > chunk_chars:
            chunks.append(cur)
            cur, size = [], 0
        cur.append(x)
        size += n_chars
    if cur:
        chunks.append(cur)
    return chunks


def cmd_inputs(args: argparse.Namespace) -> int:
    d = args.dir
    qs = load_questions(d)
    tri = read_jsonl(need(d, TRIAGE))
    lines = build_inputs(qs, tri, args.max_text_chars)
    index = []
    for x in lines:
        o_lid, n_lid = x.pop("_lids")
        index.append(
            {
                **{k: x[k] for k in ("n", "question_id", "project", "status", "asked", "relation")},
                "tier": x["librarian"]["tier"],
                "confidence": x["librarian"]["confidence"],
                "older": {"clue": x["older"]["clue"], "logical_id": o_lid, "kind": x["older"]["kind"]},
                "newer": {"clue": x["newer"]["clue"], "logical_id": n_lid, "kind": x["newer"]["kind"]},
            }
        )
    for old in d.glob("input-*.jsonl"):
        old.unlink()
    for k, part in enumerate(chunk(lines, args.chunk_chars), 1):
        name = f"input-{k:02d}.jsonl"
        write_jsonl(d / name, part)
        size = sum(len(json.dumps(x, ensure_ascii=False)) for x in part)
        print(f"{name}  {len(part)} pairs  {size} chars  n {part[0]['n']}..{part[-1]['n']}")
    write_json(d / INDEX, index)
    print(f"pairs {len(lines)}; index {INDEX}")
    return 0


# ------------------------------------------------------------------ check
def in_text(span: str, side: dict[str, Any]) -> bool:
    return (not span) or span in side["text"] or span in side["title"]


def merge(
    inputs: dict[int, dict[str, Any]],
    index: dict[int, dict[str, Any]],
    verdicts: dict[int, dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, list[Any]]]:
    """Merge inputs and verdicts; ``problems``: missing, id_mismatch, unknown_verdict, span_error
    (span not verbatim), finding_without_span."""
    problems: dict[str, list[Any]] = collections.defaultdict(list)
    merged = []
    for n, x in sorted(inputs.items()):
        v = verdicts.get(n)
        if v is None:
            problems["missing"].append(n)
            continue
        if v.get("question_id") != x["question_id"]:
            problems["id_mismatch"].append(n)
            continue
        verdict = v.get("verdict")
        if verdict not in VERDICTS:
            problems["unknown_verdict"].append((n, verdict))
            continue
        so, sn = v.get("span_old") or "", v.get("span_new") or ""
        ok_o, ok_n = in_text(so, x["older"]), in_text(sn, x["newer"])
        if not (ok_o and ok_n):
            problems["span_error"].append((n, verdict, "old" if not ok_o else "new"))
        if (verdict == "STALE_CURRENT" and not so) or (
            verdict == "GENUINE_CONTRADICTION" and not (so and sn)
        ):
            problems["finding_without_span"].append(n)
        q = x["librarian"].get("old_quote") or ""
        ix = index.get(n, {})
        merged.append(
            {
                **{k: x[k] for k in ("n", "question_id", "project", "status", "asked", "relation")},
                "tier": x["librarian"].get("tier"),
                "confidence": x["librarian"].get("confidence"),
                "older": x["older"]["clue"],
                "newer": x["newer"]["clue"],
                "older_lid": (ix.get("older") or {}).get("logical_id"),
                "newer_lid": (ix.get("newer") or {}).get("logical_id"),
                "older_kind": x["older"]["kind"],
                "newer_kind": x["newer"]["kind"],
                "older_title": x["older"]["title"],
                "newer_title": x["newer"]["title"],
                "older_is_decision_row": x["older"]["title"].startswith("D-"),
                "lib_quote": q,
                "lib_quote_in_text": bool(q) and in_text(q, x["older"]),
                "verdict": verdict,
                "span_old": so,
                "span_new": sn,
                "span_ok": ok_o and ok_n,
                "librarian_quote_ok": v.get("librarian_quote_ok"),
                "why": v.get("why", ""),
            }
        )
    return merged, problems


def read_verdicts(d: Path) -> tuple[dict[int, dict[str, Any]], dict[str, list[Any]]]:
    out: dict[int, dict[str, Any]] = {}
    problems: dict[str, list[Any]] = collections.defaultdict(list)
    for f in sorted(d.glob("verdicts-*.jsonl")):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                v = json.loads(line)
                n = int(v["n"])
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                problems["bad_line"].append(f"{f.name}:{i}")
                continue
            if n in out and out[n] != v:
                problems["duplicate"].append(n)
            out[n] = v
    return out, problems


def is_reread(m: dict[str, Any]) -> bool:
    """A current fact as the older side judged not stale: the operator reads these again."""
    return (
        m["older_kind"] == "fact"
        and not m["older_is_decision_row"]
        and m["verdict"] in ("NO_CONFLICT", "HISTORY_REFUTED")
    )


def precision_table(rows: list[dict[str, Any]], key: Any) -> list[str]:
    t: dict[Any, collections.Counter] = collections.defaultdict(collections.Counter)
    for m in rows:
        t[key(m)][m["librarian_quote_ok"] is True and m["lib_quote_in_text"]] += 1
    out = []
    for k, c in sorted(t.items(), key=lambda kv: -sum(kv[1].values())):
        n = sum(c.values())
        out.append(f"  {k!s:26} n={n:3}  correct={c[True]:3}  precision={c[True] / n:.2f}")
    return out


def cmd_check(args: argparse.Namespace) -> int:
    d = args.dir
    inputs = load_inputs(d)
    if not inputs:
        raise PassError("no input-*.jsonl in the pass dir (run inputs first)")
    verdicts, problems = read_verdicts(d)
    merged, more = merge(inputs, load_index(d), verdicts)
    for k, v in more.items():
        problems[k].extend(v)
    problems["unknown_n"] = sorted(set(verdicts) - set(inputs))
    write_jsonl(d / MERGED, merged)
    print(f"pairs {len(inputs)}  verdicts {len(verdicts)}  merged {len(merged)}")
    for k in (
        "missing",
        "bad_line",
        "duplicate",
        "unknown_n",
        "id_mismatch",
        "unknown_verdict",
        "span_error",
        "finding_without_span",
    ):
        if problems.get(k):
            print(f"  {k}: {problems[k]}")
    count = collections.Counter
    print("verdicts:")
    for (st, v), c in sorted(count((m["status"], m["verdict"]) for m in merged).items()):
        print(f"  {st:9} {v:22} {c}")
    contra = [m for m in merged if m["relation"] == "contradicts"]
    print("librarian 'contradicts' proposals, quote correct (verifier), by kind pair (older<-newer):")
    print("\n".join(precision_table(contra, lambda m: f"{m['older_kind']}<-{m['newer_kind']}")))
    print("the same, by tier and confidence:")
    print("\n".join(precision_table(contra, lambda m: (m["tier"], m["confidence"]))))
    reread = [m["n"] for m in merged if is_reread(m)]
    print(f"second look (a current fact as the older side judged not stale): {len(reread)}  n: {reread}")
    findings = [m for m in merged if m["verdict"] in FINDINGS]
    print(f"findings {len(findings)}:")
    for m in findings:
        print(
            f"  n{m['n']:<4} {m['status']:8} {m['project']:20} {m['verdict'][:5]} "
            f"{m['older']}({m['older_kind']})<-{m['newer']}({m['newer_kind']}) q_ok={m['librarian_quote_ok']}"
        )
    finding_span = [p for p in problems.get("span_error", []) if p[1] in FINDINGS]
    blocking = any(
        problems.get(k)
        for k in ("missing", "bad_line", "duplicate", "unknown_n", "id_mismatch", "unknown_verdict")
    )
    if blocking or finding_span or problems.get("finding_without_span"):
        print("CHECK FAIL: fix the verdict files (or re-run those readers) before deciding")
        return 2
    print("CHECK PASS")
    return 0


# ------------------------------------------------------------------ decisions
def load_decisions(path: Path, merged: dict[int, dict[str, Any]]) -> dict[str, Any]:
    """Validate the operator's decisions.json (module doc). Raises PassError on any inconsistency."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PassError(f"{path.name} not found") from None
    except json.JSONDecodeError as exc:
        raise PassError(f"{path.name}: not JSON ({exc.msg}, line {exc.lineno})") from None
    if not isinstance(raw, dict):
        raise PassError(f"{path.name}: the top level must be an object")
    unknown = set(raw) - DECISION_KEYS
    if unknown:
        raise PassError(f"{path.name}: unknown keys {sorted(unknown)}")
    dec: dict[str, Any] = {k: {} for k in DECISION_LISTS}
    seen: dict[int, str] = {}
    errors: list[str] = []
    for lst in DECISION_LISTS:
        entries = raw.get(lst) or {}
        if not isinstance(entries, dict):
            errors.append(f"{lst}: must be an object keyed by pair number")
            continue
        for key, val in entries.items():
            try:
                n = int(key)
            except ValueError:
                errors.append(f"{lst}: {key!r} is not a pair number")
                continue
            if n not in merged:
                errors.append(f"{lst}: n{n} is not a checked pair (not in {MERGED})")
            if n in seen:
                errors.append(f"n{n} is in both {seen[n]} and {lst}")
            seen[n] = lst
            if lst == "links":
                if not isinstance(val, dict):
                    errors.append(f"links: n{n} must be an object")
                    continue
                bad = set(val) - LINK_KEYS
                if bad:
                    errors.append(f"links: n{n} has unknown keys {sorted(bad)}")
                if val.get("scope") not in ("part", "whole"):
                    errors.append(f"links: n{n} scope must be 'part' or 'whole'")
            elif lst == "covered_by":
                if not isinstance(val, int) or isinstance(val, bool):
                    errors.append(f"covered_by: n{n} must name the covering pair number")
                    continue
            elif not isinstance(val, str) or not val.strip():
                errors.append(f"{lst}: n{n} needs a reason (non-empty text)")
                continue
            dec[lst][n] = val
    for n, m in dec["covered_by"].items():
        if m not in dec["links"]:
            errors.append(f"covered_by: n{n} names n{m}, which has no link decision")
    hold = raw.get("hold_projects") or []
    if not isinstance(hold, list) or not all(isinstance(s, str) for s in hold):
        errors.append("hold_projects must be a list of project slugs")
        hold = []
    for n, lst in seen.items():
        if n in merged and merged[n]["project"] in hold:
            errors.append(f"n{n} ({lst}) is in a held project: held projects take no decisions")
    if errors:
        raise PassError(f"{path.name}:\n  " + "\n  ".join(errors))
    dec["hold_projects"] = set(hold)
    for k in ("generator", "model", "prompt_version"):
        dec[k] = raw.get(k)
    dec["sha256"] = sha256(path)
    return dec


# ------------------------------------------------------------------ links
def record_key(r: dict[str, Any]) -> str:
    """Binds a refuter verdict to the exact record it judged (pair, scope, span, quote)."""
    blob = json.dumps(
        [r["project"], r["src_vid"], r["dst_vid"], r["scope"], r["older_span"], r["newer_quote"]],
        ensure_ascii=False,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def build_record(
    n: int,
    dl: dict[str, Any],
    m: dict[str, Any],
    q: dict[str, Any] | None,
    dec: dict[str, Any],
) -> tuple[dict[str, Any] | None, list[str], dict[str, Any]]:
    """One proposal record from a link decision, under the hard rules. Returns (record or None, the
    reasons it is not emitted, the two items for the refuter input)."""
    if q is None:
        return None, [f"question {m['question_id']} not in the export"], {}
    by = {s["logical_id"]: s for s in q.get("subjects") or []}
    if m.get("older_lid") not in by or m.get("newer_lid") not in by:
        return None, ["the pair's items are not the question's subjects"], {}
    old, new = by[m["older_lid"]], by[m["newer_lid"]]
    reverse = bool(dl.get("reverse"))
    if reverse:
        old, new = new, old
    span = dl.get("older_span", m["span_new"] if reverse else m["span_old"]) or ""
    quote = dl.get("newer_quote", m["span_old"] if reverse else m["span_new"]) or ""
    scope = dl["scope"]
    old_body, new_body = head_body(old), head_body(new)
    reasons: list[str] = []
    if q["project"] in dec["hold_projects"]:
        reasons.append("the project is on hold")
    if head_closed(old) or head_closed(new):
        reasons.append("an item is closed since the export")
    if old.get("kind") == "lesson" and not dl.get("allow_lesson"):
        reasons.append("the older item is a lesson (needs allow_lesson)")
    if scope == "whole":
        if not dl.get("allow_whole"):
            reasons.append("whole scope refused (needs allow_whole)")
        span = span or head_title(old)
    elif not span or span not in old_body:
        reasons.append("older_span is not verbatim in the older item's current body")
    if not quote or quote not in new_body:
        reasons.append("newer_quote is not verbatim in the newer item's current body")
    pid = q.get("project_id")
    o_pids = (old.get("head") or {}).get("project_ids")
    n_pids = (new.get("head") or {}).get("project_ids")
    if o_pids is None or n_pids is None or pid is None:
        reasons.append("project membership unknown (the export has no head project_ids)")
    elif pid not in o_pids or pid not in n_pids:
        reasons.append(f"{CROSS_PROJECT}: a head is outside the question's project (writer correction)")
    rec = {
        "status": "proposed",
        "project": q["project"],
        "src_logical_id": new["logical_id"],
        "dst_logical_id": old["logical_id"],
        "src_vid": head_vid(new),
        "dst_vid": head_vid(old),
        "scope": scope,
        "older_span": span,
        "newer_quote": quote,
        "relation": "contradicts",
        "confidence": 1.0,
        "generator": dec.get("generator") or "operator-question-pass",
        "model": dec.get("model") or "verifier + operator hand check + refuter",
        "profile": None,
        "prompt_version": dec.get("prompt_version") or "tools/library/VERIFIER-BRIEF.md",
        "n": n,
        "question_id": m["question_id"],
        "older": f"v{head_vid(old)}",
        "newer": f"v{head_vid(new)}",
    }
    rec["key"] = record_key(rec)
    items = {
        "outdated_item": _refuter_item(old),
        "replacing_item": _refuter_item(new),
    }
    return (None if reasons else rec), reasons, {**items, "record": rec}


def _refuter_item(s: dict[str, Any]) -> dict[str, Any]:
    return {
        "clue": f"v{head_vid(s)}",
        "kind": s.get("kind"),
        "title": head_title(s),
        "valid_from": (s.get("valid_from") or "")[:10],
        "text": head_body(s),
    }


def read_refuters(paths: list[Path]) -> list[tuple[str, list[dict[str, Any]]]]:
    out = []
    for p in paths:
        rows = read_jsonl(p)
        for i, r in enumerate(rows, 1):
            if "n" not in r or r.get("verdict") not in REFUTER_VERDICTS:
                raise PassError(f"{p.name}: line {i} needs an 'n' and a verdict CONFIRM|REFUTE|UNSURE")
        out.append((p.name, rows))
    return out


def refuter_gate(
    rec: dict[str, Any], refuters: list[tuple[str, list[dict[str, Any]]]]
) -> tuple[bool, list[str]]:
    """A record passes when at least one refuter verdict CONFIRMs its exact ``key`` and no verdict refuses
    it: a REFUTE or UNSURE for the same ``n`` with the same key, or with no key, blocks. A refusal of an
    earlier version of the record (another key, e.g. a wider span) does not block its narrowed successor,
    and asking again about an unchanged record cannot overrule a refusal. A CONFIRM without a key counts
    for nothing."""
    confirms, blocks = [], []
    for name, rows in refuters:
        for v in rows:
            if int(v["n"]) != rec["n"]:
                continue
            key = v.get("key")
            if v["verdict"] == "CONFIRM" and key == rec["key"]:
                confirms.append(name)
            elif v["verdict"] != "CONFIRM" and key in (None, rec["key"]):
                why = (v.get("why") or "").strip()
                blocks.append(f"refuter {name}: {v['verdict']}" + (f" ({why})" if why else ""))
    if blocks:
        return False, blocks
    if not confirms:
        return False, ["no refuter confirmed this record"]
    return True, []


def plan_links(
    d: Path, dec: dict[str, Any], merged: dict[int, dict[str, Any]]
) -> list[tuple[int, dict[str, Any] | None, list[str], dict[str, Any]]]:
    qs = load_questions(d)
    out = []
    for n, dl in sorted(dec["links"].items()):
        m = merged[n]
        rec, reasons, items = build_record(n, dl, m, qs.get(m["question_id"]), dec)
        out.append((n, rec, reasons, {**items, "evidence": dl.get("evidence")}))
    return out


def cmd_links(args: argparse.Namespace) -> int:
    d = args.dir
    merged = load_merged(d)
    dec_path = args.decisions or d / DECISIONS
    dec = load_decisions(dec_path, merged)
    refuters = read_refuters(args.refuter) if args.refuter else []
    report: dict[str, Any] = {
        "decisions_sha256": dec["sha256"],
        "refuters": [{"file": p.name, "sha256": sha256(p)} for p in args.refuter or []],
        "records": {},
    }
    emitted: list[dict[str, Any]] = []
    for n, rec, reasons, items in plan_links(d, dec, merged):
        entry: dict[str, Any] = {"project": merged[n]["project"], "scope": dec["links"][n]["scope"]}
        if rec is not None:
            if refuters:
                ok, why = refuter_gate(rec, refuters)
                if not ok:
                    reasons = why
            if not reasons:
                rec = {**rec, "refuter_confirmed": bool(refuters)}
                emitted.append(rec)
        r = items.get("record") or {}
        entry.update(
            emitted=not reasons,
            reasons=reasons,
            key=r.get("key"),
            older=r.get("older"),
            newer=r.get("newer"),
        )
        report["records"][str(n)] = entry
    per_project = collections.Counter(r["project"] for r in emitted)
    if args.max_per_project is not None:
        over = {p: c for p, c in per_project.items() if c > args.max_per_project}
        if over:
            raise PassError(f"links per project above --max-per-project {args.max_per_project}: {over}")
    write_jsonl(d / PROPOSALS, emitted)
    ldir = d / LINKS_DIR
    ldir.mkdir(exist_ok=True)
    for old in ldir.glob("*.jsonl"):
        old.unlink()
    for proj in sorted(per_project):
        write_jsonl(ldir / f"{proj}.jsonl", [r for r in emitted if r["project"] == proj])
    write_json(d / LINKS_REPORT, report)
    print(f"link decisions {len(dec['links'])}  emitted {len(emitted)}  per project {dict(per_project)}")
    for n, e in sorted(report["records"].items(), key=lambda kv: int(kv[0])):
        if not e["emitted"]:
            print(f"  not emitted n{n} ({e['project']}): {'; '.join(e['reasons'])}")
    if not refuters:
        print("WARNING: no --refuter given: these records are NOT refuter-checked and must not be applied")
    return 0


def cmd_refute_input(args: argparse.Namespace) -> int:
    d = args.dir
    merged = load_merged(d)
    dec = load_decisions(args.decisions or d / DECISIONS, merged)
    only = set(args.only or [])
    lines, skipped = [], []
    for n, rec, reasons, items in plan_links(d, dec, merged):
        if only and n not in only:
            continue
        if rec is None:
            skipped.append((n, reasons))
            continue
        lines.append(
            {
                "n": n,
                "key": rec["key"],
                "project": rec["project"],
                "scope": rec["scope"],
                "outdated_span": rec["older_span"],
                "declaration": rec["newer_quote"],
                "operator_evidence": items.get("evidence"),
                "outdated_item": items["outdated_item"],
                "replacing_item": items["replacing_item"],
            }
        )
    out = d / (args.out or REFUTE_INPUT)
    write_jsonl(out, lines)
    print(f"{out.name}: {len(lines)} records for the refuter")
    for n, reasons in skipped:
        print(f"  not sent n{n}: {'; '.join(reasons)}")
    return 0


# ------------------------------------------------------------------ finalize
def answer_for(
    r: dict[str, Any],
    m: dict[str, Any] | None,
    dec: dict[str, Any],
    report: dict[str, Any],
) -> tuple[dict[str, Any], str | None]:
    """The class and action of one question; the second value is an error (no answer possible)."""
    a: dict[str, Any] = {k: r[k] for k in ("question_id", "status", "project", "kind")}
    t = r["triage"]
    if t == "test_project":
        return {**a, "cls": "TEST_PROJECT", "action": "none"}, None
    if t == "not_a_pair":
        return {**a, "cls": "NOT_APPLIED", "action": "none", "detail": "not a pair of two items"}, None
    if t.startswith("settled:"):
        return {**a, "cls": "SETTLED_SINCE", "action": "none", "detail": t.split(":", 1)[1]}, None
    if m is None:
        return a, f"question {r['question_id']} was to verify but has no checked verdict"
    n, v = m["n"], m["verdict"]
    a.update(n=n, verdict=v)
    recs = report.get("records", {})
    if r["project"] in dec["hold_projects"]:
        if v in FINDINGS:
            return {**a, "cls": "FINDING_HELD", "action": "held for Cemal (project on hold)"}, None
        a["held_project"] = True
    elif n in dec["held"]:
        return {**a, "cls": "FINDING_HELD", "action": "held for Cemal", "detail": dec["held"][n]}, None
    elif n in dec["refused"]:
        return {**a, "cls": "NOT_STALE", "action": "none", "detail": "operator: " + dec["refused"][n]}, None
    elif n in dec["title_only"]:
        return {
            **a,
            "cls": "TITLE_STALE",
            "action": "none (no tool revises a title); listed for Cemal",
            "detail": dec["title_only"][n],
        }, None
    elif n in dec["covered_by"]:
        c = dec["covered_by"][n]
        e = recs.get(str(c)) or {}
        if e.get("emitted"):
            return {**a, "cls": "FINDING", "action": f"covered by the link of n{c}"}, None
        why = "; ".join(e.get("reasons") or ["no links report entry"])
        return {**a, "cls": "NOT_APPLIED", "action": "none", "detail": f"covering link n{c}: {why}"}, None
    elif n in dec["writer_correction"]:
        return {**a, "cls": "FINDING", "action": "writer correction: " + dec["writer_correction"][n]}, None
    elif n in dec["fixed_elsewhere"]:
        return {**a, "cls": "FINDING", "action": dec["fixed_elsewhere"][n]}, None
    elif n in dec["links"]:
        e = recs.get(str(n))
        if e is None:
            return a, f"n{n} has a link decision but no links report entry (run links)"
        if e["emitted"]:
            act = f"{e['scope']} link {e['newer']} -> {e['older']}"
            return {**a, "cls": "FINDING", "action": act}, None
        reasons = e.get("reasons") or []
        if any(x.startswith(CROSS_PROJECT) for x in reasons):
            return {
                **a,
                "cls": "NOT_APPLIED",
                "action": "needs a writer correction in the item's own project; listed for Cemal",
                "detail": "; ".join(reasons),
            }, None
        return {**a, "cls": "NOT_APPLIED", "action": "none", "detail": "; ".join(reasons)}, None
    if v in FINDINGS and not a.get("held_project"):
        return a, f"n{n} is a finding ({v}) without a decision"
    if v in NOT_STALE:
        return {**a, "cls": "NOT_STALE", "action": "none"}, None
    return {**a, "cls": "LINK_PROPOSAL", "action": "none (no truth claim)"}, None


def finalize(d: Path, dec: dict[str, Any], report: dict[str, Any]) -> list[dict[str, Any]]:
    tri = read_jsonl(need(d, TRIAGE))
    by_q = {m["question_id"]: m for m in read_jsonl(need(d, MERGED))}
    answers, errors = [], []
    for r in tri:
        a, err = answer_for(r, by_q.get(r["question_id"]), dec, report)
        if err:
            errors.append(err)
        answers.append(a)
    if errors:
        raise PassError("unanswered questions, nothing written:\n  " + "\n  ".join(errors))
    if len(answers) != len({a["question_id"] for a in answers}):
        raise PassError("a question appears twice in the triage")
    return answers


def withdraw_ids(answers: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Open questions answered in this pass, per project; held ones stay open so Cemal sees them."""
    out: dict[str, list[str]] = collections.defaultdict(list)
    for a in answers:
        if a["status"] == "open" and a["cls"] != "FINDING_HELD" and not a.get("held_project"):
            out[a["project"]].append(a["question_id"])
    return {p: sorted(ids) for p, ids in sorted(out.items())}


def cmd_finalize(args: argparse.Namespace) -> int:
    d = args.dir
    merged = load_merged(d)
    dec = load_decisions(args.decisions or d / DECISIONS, merged)
    report: dict[str, Any] = {"records": {}}
    if dec["links"] or dec["covered_by"]:
        report = json.loads(need(d, LINKS_REPORT).read_text(encoding="utf-8"))
        if report.get("decisions_sha256") != dec["sha256"]:
            raise PassError(f"{LINKS_REPORT} was built from another {DECISIONS}: run links again")
    answers = finalize(d, dec, report)
    write_jsonl(d / ANSWERS, answers)
    wdir = d / WITHDRAW_DIR
    wdir.mkdir(exist_ok=True)
    for old in wdir.glob("*.ids"):
        old.unlink()
    ids = withdraw_ids(answers)
    for proj, qids in ids.items():
        (wdir / f"{proj}.ids").write_text("".join(q + "\n" for q in qids), encoding="utf-8")
    count = collections.Counter
    print(f"answers {len(answers)}")
    for (st, c), k in sorted(count((a["status"], a["cls"]) for a in answers).items()):
        print(f"  {st:9} {c:16} {k}")
    print("to withdraw (open, not held), per project -> withdraw/<slug>.ids, <expect>:")
    for proj, qids in ids.items():
        print(f"  {proj:24} {len(qids)}")
    held = [
        a for a in answers if a["status"] == "open" and (a["cls"] == "FINDING_HELD" or a.get("held_project"))
    ]
    if held:
        print(f"left open for Cemal: {len(held)}")
    real = {a["n"] for a in answers if a.get("cls") in ("FINDING", "FINDING_HELD", "TITLE_STALE")}
    rows = [m for m in merged.values() if m["relation"] == "contradicts"]
    t: dict[str, list[int]] = collections.defaultdict(lambda: [0, 0, 0])
    for m in rows:
        k = f"{m['older_kind']}<-{m['newer_kind']}"
        t[k][0] += 1
        t[k][1] += m["n"] in real
        t[k][2] += m["n"] in real and m["librarian_quote_ok"] is True
    print(
        "'contradicts' proposals on final labels "
        "(real = a stale statement exists; exact = the librarian quoted it):"
    )
    for k, (n, real_n, exact) in sorted(t.items(), key=lambda kv: -kv[1][0]):
        print(f"  {k:24} n={n:3} real={real_n:3} ({real_n / n:.2f})  exact={exact:3} ({exact / n:.2f})")
    return 0


# ------------------------------------------------------------------ show
def context(text: str, span: str, width: int = 130) -> str | None:
    i = text.find(span) if span else -1
    if i < 0:
        return None
    pre = ("..." if i > width else "") + text[max(0, i - width) : i]
    return pre + "[[" + span + "]]" + text[i + len(span) : i + len(span) + width] + "..."


def show_lines(x: dict[str, Any], m: dict[str, Any], full: bool) -> list[str]:
    o, nw = x["older"], x["newer"]
    out = [
        f"### n{m['n']} {m['project']} {m['status']} asked {m['asked']} | {m['verdict']} | "
        f"tier={m['tier']} conf={m['confidence']} q_ok={m['librarian_quote_ok']}",
        f"OLD {o['clue']} {o['kind']} {o['valid_from']} | {o['title'][:150]}",
        f"NEW {nw['clue']} {nw['kind']} {nw['valid_from']} | {nw['title'][:150]}",
    ]
    if full:
        out += [f"OLD TEXT: {o['text']}", f"NEW TEXT: {nw['text']}"]
    else:
        so, sn = m["span_old"], m["span_new"]
        c = context(o["text"], so) or (
            f"[TITLE] [[{so}]]" if so and so in o["title"] else f"(no span) librarian: {m['lib_quote'][:120]}"
        )
        c2 = context(nw["text"], sn) or (f"[TITLE] [[{sn}]]" if sn else "(no span)")
        out += [
            "old: " + c.replace("\n", " / ")[:520],
            "new: " + c2.replace("\n", " / ")[:520],
        ]
    out.append(f"why: {m['why'][:230]}")
    return out


def cmd_show(args: argparse.Namespace) -> int:
    d = args.dir
    inputs, merged = load_inputs(d), load_merged(d)
    if args.mode == "findings":
        ns = [n for n, m in merged.items() if m["verdict"] in FINDINGS]
    elif args.mode == "reread":
        ns = [n for n, m in merged.items() if is_reread(m)]
    elif args.mode == "undecided":
        dec = load_decisions(args.decisions or d / DECISIONS, merged)
        decided = {n for lst in DECISION_LISTS for n in dec[lst]}
        ns = [
            n
            for n, m in merged.items()
            if m["verdict"] in FINDINGS and n not in decided and m["project"] not in dec["hold_projects"]
        ]
    else:
        ns = list(args.n)
        if not ns:
            raise PassError("show n needs pair numbers")
    if args.project:
        ns = [n for n in ns if merged.get(n, {}).get("project") in args.project]
    if args.range:
        lo, hi = (int(v) for v in args.range.split("-", 1))
        ns = [n for n in ns if lo <= n <= hi]
    for n in sorted(ns):
        if n not in merged or n not in inputs:
            print(f"### n{n}: not a checked pair")
            continue
        print("\n" + "\n".join(show_lines(inputs[n], merged[n], args.full)))
    return 0


# ------------------------------------------------------------------ cli
def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="qpass", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name: str, help_: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=help_)
        p.add_argument("--dir", type=Path, required=True, help="the pass directory")
        return p

    p = add("triage", "classify every exported question by code")
    p.add_argument(
        "--skip-project", action="append", default=[], help="a disposable test project (repeatable)"
    )
    p.set_defaults(func=cmd_triage)
    p = add("inputs", "write the verifier inputs (current texts of both items) in chunks")
    p.add_argument("--chunk-chars", type=int, default=125_000, help="characters per input file")
    p.add_argument("--max-text-chars", type=int, default=9_000, help="characters per item text")
    p.set_defaults(func=cmd_inputs)
    p = add("check", "merge the verdicts, check every span verbatim, print the tables")
    p.set_defaults(func=cmd_check)
    for name, help_, func in (
        ("links", "write the proposals file for hlm links backfill from decisions.json", cmd_links),
        ("refute-input", "write the refuter's input for the proposed records", cmd_refute_input),
        (
            "finalize",
            "one class and action per question; answers.jsonl and the withdraw id files",
            cmd_finalize,
        ),
    ):
        p = add(name, help_)
        p.add_argument("--decisions", type=Path, help=f"default: <dir>/{DECISIONS}")
        p.set_defaults(func=func)
        if name == "links":
            p.add_argument("--refuter", type=Path, nargs="+", help="refuter verdict files (CONFIRM to emit)")
            p.add_argument("--max-per-project", type=int, help="stop when a project would get more links")
        if name == "refute-input":
            p.add_argument("--only", type=int, nargs="+", help="only these pair numbers (a later round)")
            p.add_argument("--out", help=f"file name in the pass dir (default {REFUTE_INPUT})")
    p = add("show", "compact views of chosen pairs with the spans in context")
    p.add_argument("mode", choices=("findings", "reread", "undecided", "n"))
    p.add_argument("n", type=int, nargs="*", help="pair numbers (mode n)")
    p.add_argument("--full", action="store_true", help="print both texts")
    p.add_argument("--range", help="only pairs in a-b")
    p.add_argument("--project", action="append", help="only this project (repeatable)")
    p.add_argument("--decisions", type=Path, help=f"default: <dir>/{DECISIONS} (mode undecided)")
    p.set_defaults(func=cmd_show)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if not args.dir.is_dir():
        print(f"error: --dir {args.dir} is not a directory", file=sys.stderr)
        return 64
    try:
        return args.func(args)
    except PassError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
