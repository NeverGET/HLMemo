"""tools/library/qpass.py: the question pass (D-290, D-291). Synthetic projects "alpha" and "beta" only."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

LIBRARY_DIR = Path(__file__).resolve().parents[2] / "tools" / "library"
if str(LIBRARY_DIR) not in sys.path:
    sys.path.insert(0, str(LIBRARY_DIR))

import qpass  # noqa: E402

INF = "infinity"


@pytest.fixture(autouse=True)
def _clean_tables():
    """Override of tests/conftest.py::_clean_tables: the question pass tests need no database."""
    yield


PIDS = {"alpha": 1, "beta": 2, "alpha-e2e": 3}


# ------------------------------------------------------------------ fixtures
def item(
    vid: int,
    lid: int,
    *,
    kind: str = "fact",
    title: str = "Title",
    body: str = "",
    day: int = 1,
    head: dict[str, Any] | None = None,
    sup_links: list[dict[str, Any]] | None = None,
    pids: tuple[int, ...] = (1,),
) -> dict[str, Any]:
    h = {"version_id": vid, "valid_to": INF, "status": "active", "body": None, "title": title}
    h["project_ids"] = list(pids)
    h.update(head or {})
    vf = f"2026-10-{day:02d}T00:00:00+00:00"
    return {
        "version_id": vid,
        "logical_id": lid,
        "kind": kind,
        "status": "active",
        "title": title,
        "body": body,
        "tags": ["imported", "topic"],
        "pinned": False,
        "valid_from": vf,
        "valid_to": INF,
        "recorded_at": vf,
        "superseded_at": INF,
        "token_count": 10,
        "project_ids": list(pids),
        "head": h,
        "sup_links": sup_links or [],
    }


def question(
    qid: str,
    project: str,
    subjects: list[dict[str, Any]],
    *,
    day: int,
    status: str = "open",
    relation: str = "contradicts",
    old_quote: str = "",
    supersedes: tuple[int, int] | None = None,
) -> dict[str, Any]:
    actions = []
    if supersedes:
        actions.append({"op": "link_insert", "rel": "supersedes", "src_logical_id": supersedes[0]})
        actions[0]["dst_logical_id"] = supersedes[1]
    return {
        "question_id": qid,
        "status": status,
        "kind": "contradiction",
        "project": project,
        "project_id": PIDS[project],
        "created_at": f"2026-11-{day:02d}T00:00:00+00:00",
        "subject_version_ids": [s["version_id"] for s in subjects],
        "proposal": {
            "relation": relation,
            "tier": "question",
            "confidence": 0.7,
            "reason": "synthetic",
            "quotes": {"old": old_quote, "new": ""},
            "actions": actions,
        },
        "subjects": subjects,
    }


def live_link(src: int, scope: str | None) -> dict[str, Any]:
    return {"link_id": 1, "src": src, "scope": scope, "quote": "q", "by": "backfill"}


def link_fields(**kw: Any) -> dict[str, Any]:
    return {"recorded_at": "2026-10-01", "superseded_at": INF, "valid_to": INF, **kw}


STALE_OLD = "The service runs on port 8080."
STALE_NEW = "The service moved to port 9090 today."


def verify_questions() -> list[dict[str, Any]]:
    """Seven questions to verify; n follows (project, status, created): alpha n1..n6, beta n7."""
    return [
        question(
            "q1",
            "alpha",
            [
                item(101, 1, body=f"{STALE_OLD} Backups run nightly.", title="Service port", day=1),
                item(102, 2, kind="episode", body=f"Ops: {STALE_NEW}", day=5),
            ],
            day=1,
            old_quote=STALE_OLD,
        ),
        question(
            "q2",
            "alpha",
            [
                item(103, 3, kind="lesson", body="Always deploy on Fridays."),
                item(104, 4, body="Deploys on Fridays are forbidden now.", day=6),
            ],
            day=2,
        ),
        question(
            "q3",
            "alpha",
            [
                item(105, 5, body="The bot trades hourly.", pids=(2,)),
                item(106, 6, body="The bot trades daily since today.", day=6),
            ],
            day=3,
        ),
        question(
            "q4",
            "alpha",
            [item(107, 7, body="A is true."), item(108, 8, kind="episode", body="B happened.", day=6)],
            day=4,
        ),
        question(
            "q5",
            "alpha",
            [item(109, 9, body="Cache: on."), item(110, 10, body="Cache: on, 60 s.", day=6)],
            day=5,
            relation="refines",
        ),
        question(
            "q6",
            "alpha",
            [
                item(111, 11, title="Port 8080 is open", body="Notes without the claim."),
                item(112, 12, kind="episode", body="Port 8080 was closed.", day=6),
            ],
            day=6,
        ),
        question(
            "q7",
            "beta",
            [
                item(113, 13, body="Old price is 10.", pids=(2,)),
                item(114, 14, body="New price is 12.", day=6, pids=(2,)),
            ],
            day=1,
        ),
    ]


VERDICTS = {
    1: ("STALE_CURRENT", STALE_OLD, STALE_NEW),
    2: ("STALE_CURRENT", "Always deploy on Fridays.", "Deploys on Fridays are forbidden now."),
    3: ("STALE_CURRENT", "The bot trades hourly.", "The bot trades daily since today."),
    4: ("NO_CONFLICT", "", ""),
    5: ("REFINES_OK", "", ""),
    6: ("STALE_CURRENT", "Port 8080 is open", "Port 8080 was closed."),
    7: ("STALE_CURRENT", "Old price is 10.", "New price is 12."),
}


def settled_questions() -> list[dict[str, Any]]:
    closed = item(201, 21, body="x", head={"valid_to": "2026-11-20T00:00:00+00:00"})
    whole = item(203, 23, body="x", sup_links=[link_fields(**live_link(99, "whole"))])
    part = item(205, 25, body="x", sup_links=[link_fields(**live_link(26, "part"))])
    revised = item(207, 27, body="old claim here", head={"version_id": 299, "body": "new text"})
    return [
        question("s1", "alpha", [closed, item(202, 22, day=5)], day=7, status="expired"),
        question("s2", "alpha", [whole, item(204, 24, day=5)], day=7, status="expired"),
        question("s3", "alpha", [part, item(206, 26, day=5)], day=7, status="expired"),
        question("s4", "alpha", [revised, item(208, 28, day=5)], day=7, old_quote="old claim"),
        question("s5", "alpha", [item(209, 29), item(210, 30, day=5)], day=7, status="expired"),
        question("t1", "alpha-e2e", [item(211, 31), item(212, 32, day=5)], day=7, status="expired"),
        question("t2", "alpha", [item(213, 33)], day=7, status="expired"),
    ]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def run(*argv: str) -> int:
    return qpass.main(list(argv))


@pytest.fixture
def pass_dir(tmp_path: Path) -> Path:
    write_jsonl(tmp_path / qpass.QUESTIONS, verify_questions() + settled_questions())
    write_jsonl(tmp_path / qpass.WITHDRAWN, [{"question_id": "w", "logical": [30, 29]}])
    return tmp_path


@pytest.fixture
def checked(pass_dir: Path) -> Path:
    """The pass up to a clean check."""
    assert run("triage", "--dir", str(pass_dir), "--skip-project", "alpha-e2e") == 0
    assert run("inputs", "--dir", str(pass_dir)) == 0
    index = {x["n"]: x for x in json.loads((pass_dir / qpass.INDEX).read_text())}
    write_jsonl(
        pass_dir / "verdicts-01.jsonl",
        [
            {
                "n": n,
                "question_id": index[n]["question_id"],
                "verdict": v,
                "span_old": so,
                "span_new": sn,
                "librarian_quote_ok": True if n == 1 else None,
                "why": "synthetic",
            }
            for n, (v, so, sn) in VERDICTS.items()
        ],
    )
    assert run("check", "--dir", str(pass_dir)) == 0
    return pass_dir


def decide(d: Path, decisions: dict[str, Any]) -> None:
    (d / qpass.DECISIONS).write_text(json.dumps(decisions), encoding="utf-8")


def report(d: Path) -> dict[str, Any]:
    return json.loads((d / qpass.LINKS_REPORT).read_text())["records"]


def proposals(d: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in (d / qpass.PROPOSALS).read_text().splitlines() if x.strip()]


def confirm(d: Path, name: str, rows: list[dict[str, Any]]) -> Path:
    path = d / name
    write_jsonl(path, rows)
    return path


# ------------------------------------------------------------------ triage
def test_triage_classes(pass_dir: Path) -> None:
    assert run("triage", "--dir", str(pass_dir), "--skip-project", "alpha-e2e") == 0
    rows = {r["question_id"]: r for r in qpass.read_jsonl(pass_dir / qpass.TRIAGE)}
    assert rows["s1"]["triage"] == "settled:older_closed"
    assert rows["s2"]["triage"] == "settled:older_superseded_whole"
    assert rows["s3"]["triage"] == "settled:pair_linked_part"
    assert rows["s4"]["triage"] == "settled:span_revised"
    assert rows["s5"]["triage"] == "settled:pair_withdrawn"
    assert rows["t1"]["triage"] == "test_project"
    assert rows["t2"]["triage"] == "not_a_pair"
    assert all(rows[f"q{i}"]["triage"] == "verify" for i in range(1, 8))


def test_triage_without_skip_classifies_the_test_project() -> None:
    q = settled_questions()[5]
    assert qpass.classify(q, qpass.collections.Counter(), set())["triage"] == "verify"
    assert qpass.classify(q, qpass.collections.Counter(), {"alpha-e2e"})["triage"] == "test_project"


def test_older_side_is_the_supersedes_dst_else_the_earlier_item() -> None:
    early, late = item(1, 1, day=1), item(2, 2, day=9)
    q = question("x", "alpha", [early, late], day=1)
    assert [s["logical_id"] for s in qpass.sides(q)] == [1, 2]
    q = question("x", "alpha", [early, late], day=1, supersedes=(1, 2))  # src 1 supersedes dst 2
    assert [s["logical_id"] for s in qpass.sides(q)] == [2, 1]


def test_a_revised_span_still_in_the_head_is_not_settled() -> None:
    revised = item(207, 27, body="old claim here", head={"version_id": 299, "body": "old claim stays"})
    q = question("x", "alpha", [revised, item(208, 28, day=5)], day=7, old_quote="old claim")
    assert qpass.classify(q, qpass.collections.Counter(), set())["triage"] == "verify"


def test_the_withdrawn_file_is_required(pass_dir: Path) -> None:
    (pass_dir / qpass.WITHDRAWN).unlink()
    assert run("triage", "--dir", str(pass_dir)) == 1


# ------------------------------------------------------------------ inputs
def test_inputs_carry_the_current_text_and_chunk(pass_dir: Path) -> None:
    revised = item(301, 41, body="first text", head={"version_id": 302, "body": "current text"})
    write_jsonl(
        pass_dir / qpass.QUESTIONS,
        verify_questions() + [question("r", "beta", [revised, item(303, 42, day=5)], day=9)],
    )
    assert run("triage", "--dir", str(pass_dir)) == 0
    assert run("inputs", "--dir", str(pass_dir), "--chunk-chars", "1500") == 0
    files = sorted(pass_dir.glob("input-*.jsonl"))
    assert len(files) > 1
    lines = [x for f in files for x in qpass.read_jsonl(f)]
    assert [x["n"] for x in lines] == list(range(1, 9))
    r = next(x for x in lines if x["question_id"] == "r")
    assert r["older"]["text"] == "current text" and r["older"]["clue"] == "v302"
    assert r["older"]["revised_since_question"] is True
    assert r["older"]["tags"] == ["topic"]
    index = json.loads((pass_dir / qpass.INDEX).read_text())
    assert index[-1]["older"]["logical_id"] == 41


# ------------------------------------------------------------------ check
def test_check_passes_and_lists_the_second_look(checked: Path, capsys: pytest.CaptureFixture[str]) -> None:
    merged = qpass.load_merged(checked)
    assert len(merged) == 7 and all(m["span_ok"] for m in merged.values())
    assert merged[1]["lib_quote_in_text"] is True
    assert qpass.is_reread(merged[4]) and not qpass.is_reread(merged[1])
    run("check", "--dir", str(checked))
    out = capsys.readouterr().out
    assert "n: [4]" in out and "CHECK PASS" in out


def test_check_fails_on_a_span_not_verbatim_and_on_a_missing_verdict(checked: Path) -> None:
    rows = qpass.read_jsonl(checked / "verdicts-01.jsonl")
    rows[0]["span_old"] = "The service runs on port 8081."
    write_jsonl(checked / "verdicts-01.jsonl", rows)
    assert run("check", "--dir", str(checked)) == 2
    assert qpass.load_merged(checked)[1]["span_ok"] is False
    write_jsonl(checked / "verdicts-01.jsonl", rows[1:])
    assert run("check", "--dir", str(checked)) == 2


def test_span_check_unit() -> None:
    side = {"text": "alpha beta gamma", "title": "A title"}
    assert qpass.in_text("beta", side) and qpass.in_text("A title", side) and qpass.in_text("", side)
    assert not qpass.in_text("beta  gamma", side)


# ------------------------------------------------------------------ links: the hard rules
def test_a_part_link_is_emitted_with_the_backfill_fields(checked: Path) -> None:
    decide(checked, {"links": {"1": {"scope": "part"}}})
    assert run("links", "--dir", str(checked)) == 0
    [rec] = proposals(checked)
    assert rec["status"] == "proposed" and rec["project"] == "alpha"
    assert (rec["src_logical_id"], rec["dst_logical_id"], rec["src_vid"], rec["dst_vid"]) == (2, 1, 102, 101)
    assert (rec["scope"], rec["older_span"], rec["newer_quote"]) == ("part", STALE_OLD, STALE_NEW)
    assert rec["refuter_confirmed"] is False
    assert (checked / qpass.LINKS_DIR / "alpha.jsonl").is_file()


def test_a_part_span_only_in_the_title_is_refused(checked: Path) -> None:
    decide(checked, {"links": {"6": {"scope": "part"}}})
    run("links", "--dir", str(checked))
    assert proposals(checked) == []
    assert "older_span is not verbatim" in report(checked)["6"]["reasons"][0]


def test_a_newer_quote_not_verbatim_is_refused(checked: Path) -> None:
    decide(checked, {"links": {"1": {"scope": "part", "newer_quote": "port 9090 since today"}}})
    run("links", "--dir", str(checked))
    assert proposals(checked) == []
    assert any("newer_quote" in r for r in report(checked)["1"]["reasons"])


def test_an_override_span_must_be_in_the_body_too(checked: Path) -> None:
    decide(checked, {"links": {"1": {"scope": "part", "older_span": "Backups run nightly."}}})
    run("links", "--dir", str(checked))
    assert proposals(checked)[0]["older_span"] == "Backups run nightly."
    decide(checked, {"links": {"1": {"scope": "part", "older_span": "Backups run weekly."}}})
    run("links", "--dir", str(checked))
    assert proposals(checked) == []


def test_whole_scope_needs_allow_whole(checked: Path) -> None:
    decide(checked, {"links": {"1": {"scope": "whole"}}})
    run("links", "--dir", str(checked))
    assert proposals(checked) == []
    assert "whole scope refused" in report(checked)["1"]["reasons"][0]
    decide(checked, {"links": {"1": {"scope": "whole", "allow_whole": True}}})
    run("links", "--dir", str(checked))
    assert proposals(checked)[0]["scope"] == "whole"


def test_an_older_lesson_needs_allow_lesson(checked: Path) -> None:
    decide(checked, {"links": {"2": {"scope": "part"}}})
    run("links", "--dir", str(checked))
    assert proposals(checked) == []
    assert "lesson" in report(checked)["2"]["reasons"][0]
    decide(checked, {"links": {"2": {"scope": "part", "allow_lesson": True}}})
    run("links", "--dir", str(checked))
    assert len(proposals(checked)) == 1


def test_a_cross_project_pair_is_not_emitted_and_needs_a_writer_correction(checked: Path) -> None:
    decide(checked, {"links": {"3": {"scope": "part"}}})
    run("links", "--dir", str(checked))
    assert proposals(checked) == []
    assert report(checked)["3"]["reasons"][0].startswith(qpass.CROSS_PROJECT)


def test_unknown_project_membership_is_refused(checked: Path) -> None:
    qs = qpass.read_jsonl(checked / qpass.QUESTIONS)
    for s in qs[0]["subjects"]:
        del s["head"]["project_ids"]
    write_jsonl(checked / qpass.QUESTIONS, qs)
    decide(checked, {"links": {"1": {"scope": "part"}}})
    run("links", "--dir", str(checked))
    assert proposals(checked) == []
    assert "project membership unknown" in report(checked)["1"]["reasons"][0]


def test_reverse_swaps_the_sides(checked: Path) -> None:
    decide(checked, {"links": {"1": {"scope": "part", "reverse": True, "older_span": "Ops:"}}})
    run("links", "--dir", str(checked))
    [rec] = proposals(checked)
    assert (rec["src_logical_id"], rec["dst_logical_id"], rec["older_span"]) == (1, 2, "Ops:")


def test_max_per_project_stops(checked: Path) -> None:
    decide(checked, {"links": {"1": {"scope": "part"}, "2": {"scope": "part", "allow_lesson": True}}})
    assert run("links", "--dir", str(checked), "--max-per-project", "1") == 1


# ------------------------------------------------------------------ links: the refuter filter
def _key(d: Path, n: int, decisions: dict[str, Any]) -> str:
    decide(d, decisions)
    run("links", "--dir", str(d))
    return report(d)[str(n)]["key"]


def test_only_records_a_refuter_confirms_are_emitted(checked: Path) -> None:
    dec = {"links": {"1": {"scope": "part"}, "2": {"scope": "part", "allow_lesson": True}}}
    key1 = _key(checked, 1, dec)
    f = confirm(checked, "refute-verdicts.jsonl", [{"n": 1, "key": key1, "verdict": "CONFIRM"}])
    assert run("links", "--dir", str(checked), "--refuter", str(f)) == 0
    [rec] = proposals(checked)
    assert rec["n"] == 1 and rec["refuter_confirmed"] is True
    assert report(checked)["2"]["reasons"] == ["no refuter confirmed this record"]


def test_a_refusal_of_the_same_record_blocks_a_later_confirm(checked: Path) -> None:
    dec = {"links": {"1": {"scope": "part"}}}
    key1 = _key(checked, 1, dec)
    a = confirm(checked, "r1.jsonl", [{"n": 1, "key": key1, "verdict": "REFUTE", "why": "still true"}])
    b = confirm(checked, "r2.jsonl", [{"n": 1, "key": key1, "verdict": "CONFIRM"}])
    run("links", "--dir", str(checked), "--refuter", str(a), str(b))
    assert proposals(checked) == []
    assert "REFUTE (still true)" in report(checked)["1"]["reasons"][0]


def test_a_refusal_without_a_key_blocks_and_a_confirm_without_a_key_counts_for_nothing(checked: Path) -> None:
    dec = {"links": {"1": {"scope": "part"}}}
    key1 = _key(checked, 1, dec)
    unsure = confirm(checked, "r1.jsonl", [{"n": 1, "verdict": "UNSURE"}])
    yes = confirm(checked, "r2.jsonl", [{"n": 1, "key": key1, "verdict": "CONFIRM"}])
    run("links", "--dir", str(checked), "--refuter", str(unsure), str(yes))
    assert proposals(checked) == []
    keyless = confirm(checked, "r3.jsonl", [{"n": 1, "verdict": "CONFIRM"}])
    run("links", "--dir", str(checked), "--refuter", str(keyless))
    assert proposals(checked) == []


def test_a_narrowed_span_passes_after_the_wide_one_was_refused(checked: Path) -> None:
    wide = {"links": {"1": {"scope": "part", "older_span": f"{STALE_OLD} Backups run nightly."}}}
    wide_key = _key(checked, 1, wide)
    round1 = confirm(checked, "r1.jsonl", [{"n": 1, "key": wide_key, "verdict": "REFUTE", "why": "too wide"}])
    narrow_key = _key(checked, 1, {"links": {"1": {"scope": "part"}}})
    round2 = confirm(checked, "r2.jsonl", [{"n": 1, "key": narrow_key, "verdict": "CONFIRM"}])
    run("links", "--dir", str(checked), "--refuter", str(round1), str(round2))
    assert [r["older_span"] for r in proposals(checked)] == [STALE_OLD]


def test_refute_input_carries_both_texts_and_the_key(checked: Path) -> None:
    dec = {"links": {"1": {"scope": "part", "evidence": "checked the config"}, "6": {"scope": "part"}}}
    key1 = _key(checked, 1, dec)
    assert run("refute-input", "--dir", str(checked)) == 0
    [line] = qpass.read_jsonl(checked / qpass.REFUTE_INPUT)
    assert line["n"] == 1 and line["key"] == key1 and line["operator_evidence"] == "checked the config"
    assert line["outdated_span"] == STALE_OLD and line["declaration"] == STALE_NEW
    assert STALE_OLD in line["outdated_item"]["text"] and STALE_NEW in line["replacing_item"]["text"]


# ------------------------------------------------------------------ decisions
def test_decisions_reject_a_pair_in_two_lists_and_unknown_keys(checked: Path) -> None:
    decide(checked, {"links": {"1": {"scope": "part"}}, "refused": {"1": "no"}})
    assert run("links", "--dir", str(checked)) == 1
    decide(checked, {"link": {"1": {"scope": "part"}}})
    assert run("links", "--dir", str(checked)) == 1
    decide(checked, {"refused": {"99": "no such pair"}})
    assert run("finalize", "--dir", str(checked)) == 1
    decide(checked, {"covered_by": {"4": 1}})
    assert run("finalize", "--dir", str(checked)) == 1


# ------------------------------------------------------------------ finalize
FULL = {
    "hold_projects": ["beta"],
    "links": {"1": {"scope": "part"}},
    "writer_correction": {"3": "revised in its own project"},
    "held": {"2": "a lesson: Cemal decides"},
    "title_only": {"6": "only the title says open"},
}


def _full_pass(d: Path) -> None:
    key1 = _key(d, 1, FULL)
    f = confirm(d, "refute-verdicts.jsonl", [{"n": 1, "key": key1, "verdict": "CONFIRM"}])
    assert run("links", "--dir", str(d), "--refuter", str(f)) == 0


def test_finalize_gives_every_question_exactly_one_class(checked: Path) -> None:
    _full_pass(checked)
    assert run("finalize", "--dir", str(checked)) == 0
    answers = qpass.read_jsonl(checked / qpass.ANSWERS)
    tri = qpass.read_jsonl(checked / qpass.TRIAGE)
    assert sorted(a["question_id"] for a in answers) == sorted(r["question_id"] for r in tri)
    assert all(a.get("cls") and a.get("action") for a in answers)
    cls = {a["question_id"]: a["cls"] for a in answers}
    assert cls == {
        "q1": "FINDING",
        "q2": "FINDING_HELD",
        "q3": "FINDING",
        "q4": "NOT_STALE",
        "q5": "LINK_PROPOSAL",
        "q6": "TITLE_STALE",
        "q7": "FINDING_HELD",
        "s1": "SETTLED_SINCE",
        "s2": "SETTLED_SINCE",
        "s3": "SETTLED_SINCE",
        "s4": "SETTLED_SINCE",
        "s5": "SETTLED_SINCE",
        "t1": "TEST_PROJECT",
        "t2": "NOT_APPLIED",
    }
    q1 = next(a for a in answers if a["question_id"] == "q1")
    assert q1["action"] == "part link v102 -> v101"
    # open questions answered in this pass are withdrawn; held ones stay open for Cemal
    ids = (checked / qpass.WITHDRAW_DIR / "alpha.ids").read_text().split()
    assert ids == ["q1", "q3", "q4", "q5", "q6", "s4"]
    assert not (checked / qpass.WITHDRAW_DIR / "beta.ids").exists()


def test_finalize_fails_on_an_unhandled_finding_and_writes_nothing(checked: Path) -> None:
    dec = {k: v for k, v in FULL.items() if k != "title_only"}
    _full_pass(checked)
    decide(checked, dec)
    assert run("links", "--dir", str(checked)) == 0
    assert run("finalize", "--dir", str(checked)) == 1
    assert not (checked / qpass.ANSWERS).exists()


def test_finalize_refuses_a_links_report_of_other_decisions(checked: Path) -> None:
    _full_pass(checked)
    decide(checked, {**FULL, "refused": {"4": "operator"}})
    assert run("finalize", "--dir", str(checked)) == 1


def test_finalize_reports_a_refused_link_as_not_applied(checked: Path) -> None:
    decide(checked, {**FULL, "links": {"1": {"scope": "part"}}})
    f = confirm(checked, "refute-verdicts.jsonl", [{"n": 1, "verdict": "REFUTE", "why": "still true"}])
    run("links", "--dir", str(checked), "--refuter", str(f))
    assert run("finalize", "--dir", str(checked)) == 0
    q1 = next(a for a in qpass.read_jsonl(checked / qpass.ANSWERS) if a["question_id"] == "q1")
    assert q1["cls"] == "NOT_APPLIED" and "still true" in q1["detail"]


def test_a_cross_project_link_without_a_correction_is_listed(checked: Path) -> None:
    dec = {**{k: v for k, v in FULL.items() if k != "writer_correction"}}
    dec["links"] = {"1": {"scope": "part"}, "3": {"scope": "part"}}
    decide(checked, dec)
    run("links", "--dir", str(checked))
    assert run("finalize", "--dir", str(checked)) == 0
    q3 = next(a for a in qpass.read_jsonl(checked / qpass.ANSWERS) if a["question_id"] == "q3")
    assert q3["cls"] == "NOT_APPLIED" and "writer correction" in q3["action"]


# ------------------------------------------------------------------ show
def test_show_prints_the_spans_in_context(checked: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run("show", "findings", "--dir", str(checked)) == 0
    out = capsys.readouterr().out
    assert f"[[{STALE_OLD}]]" in out and "### n7" in out
    decide(checked, {"hold_projects": ["beta"], "links": {"1": {"scope": "part"}}})
    assert run("show", "undecided", "--dir", str(checked)) == 0
    out = capsys.readouterr().out
    assert "### n2" in out and "### n1 " not in out and "### n7" not in out
    assert run("show", "n", "4", "--dir", str(checked), "--full") == 0
    assert "OLD TEXT: A is true." in capsys.readouterr().out


# ------------------------------------------------------------------ export: isolation (D-275)
def _sql_section(name: str) -> str:
    out, cur = [], None
    for line in (LIBRARY_DIR / "export.sql").read_text().splitlines():
        if line.startswith("-- @section "):
            cur = line.split()[2]
            continue
        if cur == name:
            out.append(line)
    return "\n".join(out)


def test_export_sql_applies_the_isolation_rule_in_every_text_section():
    """Direct SQL bypasses the product's isolation rule, so the export must carry it: one isolation group
    per pass, excluded projects never, and no question that names an item of another group."""
    questions, withdrawn = _sql_section("questions"), _sql_section("withdrawn")
    for sql in (questions, withdrawn):
        assert "COALESCE(p.policy->>'librarian_cross_project', '') <> 'exclude'" in sql
        assert "COALESCE(p.policy->>'account', '') = :'account'" in sql
    assert "NOT EXISTS" in questions and "p2.policy->>'account'" in questions
    left_out = _sql_section("left_out")
    assert "count(*)" in left_out
    for column in ("body", "title", "slug", "proposal"):  # counts only: no text, no project name
        assert column not in left_out


def _run_export(tmp_path: Path, *args: str) -> tuple[int, str]:
    import subprocess

    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(tmp_path),
    }  # no HLM_OPS_STATE: stops before ssh
    done = subprocess.run(
        ["bash", str(LIBRARY_DIR / "export.sh"), str(tmp_path / "pass"), *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    return done.returncode, done.stderr


def test_export_sh_reads_an_account_only_with_a_named_decision(tmp_path: Path):
    code, err = _run_export(tmp_path, "--account", "second")
    assert code == 64 and "--decision" in err
    code, err = _run_export(tmp_path, "--account", "Second;drop", "--decision", "D-1")
    assert code == 64 and "--account" in err
    code, err = _run_export(tmp_path, "--decision", "D-1")
    assert code == 64 and "only for --account" in err
    code, err = _run_export(tmp_path, "--account", "second", "--decision", "D-1")
    assert code != 64 and "HLM_OPS_STATE" in err  # arguments accepted; it stops for the missing state dir
    assert not (tmp_path / "pass" / "questions-full.jsonl").exists()
