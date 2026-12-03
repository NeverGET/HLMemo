"""Environment overrides for the brief hook's fetch deadline and hard wall clock.

* ``HLM_BRIEF_FETCH_S`` overrides ``BC.FETCH_S`` (6.5 s) in ``[BC.FETCH_MIN_S, BC.FETCH_MAX_S]`` (1..55 s);
  unset, empty, non-numeric or out-of-range values fall back to 6.5 s.
* Without an explicit ``HLM_BRIEF_WALL_S``, a longer fetch deadline raises ``BC.wall_seconds()`` to keep
  the same 1.5 s headroom (``BC.WALL_HEADROOM_S``); shorter fetch overrides keep ``BC.WALL_S`` (8.0 s).
* When ``HLM_BRIEF_WALL_S`` is set explicitly (``0 < v <= 60``), it stays the hard limit and caps the fetch
  so it fits inside ``deadline - ASSEMBLY_RESERVE_S`` (skipping the fetch if less than ``MIN_FETCH_S``).
* Every place that uses the fetch deadline honours the override: ``handle`` takes it from its ``env`` and
  passes it down; ``build_brief``, ``fetch_snapshot``, ``default_fetcher`` -> ``open_call_factory`` and
  ``unavailable`` fall back to the process environment when called on their own.
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import subprocess
import sys
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from hlmemo.brief import config as BC
from hlmemo.brief import fetch as F
from hlmemo.brief import hook as H
from hlmemo.brief.fetch import Item, Snapshot

SRC = Path(__file__).resolve().parents[2] / "src"
CARD = {"clue": "v1", "text": "# Proj\n\nReal card.", "stale": False}


def good_snapshot() -> Snapshot:
    it = Item(5, "lesson", "A lesson", None, [], body="The rule.", logical_id=5, verified=True, current=True)
    return Snapshot(
        project="proj",
        card=CARD,
        lessons=[it],
        as_of=datetime(2026, 12, 1, tzinfo=UTC),
    )


@pytest.fixture
def cfg_file(tmp_path: Path) -> Path:
    p = tmp_path / "capture.toml"
    p.write_text(f'[projects]\n"{tmp_path}/proj" = "proj"\n')
    return p


def payload(tmp_path: Path) -> str:
    return json.dumps(
        {
            "hook_event_name": "SessionStart",
            "cwd": str(tmp_path / "proj"),
            "session_id": "s1",
            "source": "startup",
        }
    )


def ctx(o: H.Outcome) -> str:
    assert o.output is not None
    return json.loads(o.output)["hookSpecificOutput"]["additionalContext"]


# --------------------------------------------------------------------------- fetch_seconds
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1", 1.0),
        ("1.0", 1.0),
        ("3.5", 3.5),
        ("6.5", 6.5),
        ("20", 20.0),
        (" 15.25 ", 15.25),
        ("55", 55.0),
        ("55.0", 55.0),
    ],
)
def test_fetch_seconds_accepts_values_in_range(raw: str, expected: float) -> None:
    assert BC.fetch_seconds({BC.FETCH_ENV: raw}) == expected


@pytest.mark.parametrize("raw", ["", "   ", "abc", "20s", "nan", "NaN", "inf", "-inf", "infinity"])
def test_fetch_seconds_ignores_invalid_values(raw: str) -> None:
    assert BC.fetch_seconds({BC.FETCH_ENV: raw}) == BC.FETCH_S == 6.5


@pytest.mark.parametrize("raw", ["-1", "-6.5", "0", "0.5", "0.99", "55.01", "60", "100", "1e9"])
def test_fetch_seconds_ignores_out_of_range_values(raw: str) -> None:
    assert BC.fetch_seconds({BC.FETCH_ENV: raw}) == BC.FETCH_S == 6.5


def test_fetch_seconds_defaults_when_unset_and_reads_os_environ(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(BC.FETCH_ENV, raising=False)
    assert BC.fetch_seconds() == 6.5
    assert BC.fetch_seconds({}) == 6.5
    monkeypatch.setenv(BC.FETCH_ENV, "18.5")
    assert BC.fetch_seconds() == 18.5


# --------------------------------------------------------------------------- wall_seconds
def test_wall_seconds_defaults_when_neither_var_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(BC.FETCH_ENV, raising=False)
    monkeypatch.delenv(BC.WALL_ENV, raising=False)
    assert BC.wall_seconds() == 8.0
    assert BC.wall_seconds({}) == 8.0
    assert BC.WALL_HEADROOM_S == pytest.approx(1.5)


@pytest.mark.parametrize(("fetch", "expected_wall"), [("10", 11.5), ("20", 21.5), ("55", 56.5)])
def test_wall_seconds_follows_a_longer_fetch_with_the_same_headroom(fetch: str, expected_wall: float) -> None:
    wall = BC.wall_seconds({BC.FETCH_ENV: fetch})
    assert wall == pytest.approx(expected_wall)
    assert wall - BC.fetch_seconds({BC.FETCH_ENV: fetch}) == pytest.approx(BC.WALL_HEADROOM_S)
    assert wall <= BC.WALL_MAX_S


@pytest.mark.parametrize("bad_wall", ["", "bogus", "0", "-5", "61", "nan", "inf"])
def test_wall_seconds_follows_fetch_when_wall_override_is_invalid(bad_wall: str) -> None:
    assert BC.wall_seconds({BC.FETCH_ENV: "20", BC.WALL_ENV: bad_wall}) == pytest.approx(21.5)


@pytest.mark.parametrize("short_fetch", ["1.0", "3.0", "6.5"])
def test_wall_seconds_does_not_shrink_below_default_for_shorter_fetch(short_fetch: str) -> None:
    assert BC.wall_seconds({BC.FETCH_ENV: short_fetch}) == BC.WALL_S == 8.0


@pytest.mark.parametrize(
    ("fetch", "wall", "expected"),
    [
        ("20", "5", 5.0),
        ("20", "10", 10.0),
        ("20", "30", 30.0),
        ("bogus", "12", 12.0),
    ],
)
def test_explicit_wall_override_wins(fetch: str, wall: str, expected: float) -> None:
    assert BC.wall_seconds({BC.FETCH_ENV: fetch, BC.WALL_ENV: wall}) == expected


def test_wall_seconds_reads_os_environ(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(BC.FETCH_ENV, "22")
    monkeypatch.delenv(BC.WALL_ENV, raising=False)
    assert BC.wall_seconds() == pytest.approx(23.5)
    monkeypatch.setenv(BC.WALL_ENV, "15")
    assert BC.wall_seconds() == 15.0


# --------------------------------------------------------------------------- end-to-end honouring
def _patch_open(monkeypatch: pytest.MonkeyPatch, seen: list[float], call: Any) -> None:
    @asynccontextmanager
    async def session() -> Any:
        yield call

    def fake_open(project_cfg: Any, timeout_s: float) -> Any:
        seen.append(timeout_s)
        return session()

    monkeypatch.setattr(F, "open_call_factory", fake_open)


async def _fast_call(tool: str, args: dict[str, Any]) -> dict[str, Any]:
    if tool == "memory.query":
        return {"card": CARD, "hits": []}
    return {
        "version_id": args["version_id"],
        "logical_id": 1001,
        "kind": "lesson",
        "valid_to": None,
        "superseded_at": None,
        "recorded_at": "2026-12-01T11:00:00Z",
        "superseded_by": [],
        "payload_item": {"body": "body"},
        "links": [],
        "next_cursor": None,
    }


def test_open_call_factory_receives_overridden_fetch_timeout(
    tmp_path: Path, cfg_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The transport timeout of the default fetcher comes from the process environment."""
    seen: list[float] = []
    _patch_open(monkeypatch, seen, _fast_call)

    monkeypatch.setenv(BC.FETCH_ENV, "20")
    o = H.handle(payload(tmp_path), env={BC.FETCH_ENV: "20"}, config_path=cfg_file)
    assert o.status == "injected" and seen == [20.0]

    seen.clear()
    monkeypatch.delenv(BC.FETCH_ENV)
    o = H.handle(payload(tmp_path), env={}, config_path=cfg_file)
    assert o.status == "injected" and seen == [BC.FETCH_S]


def test_handle_honours_fetch_override_for_timeout_and_partial_note(
    tmp_path: Path, cfg_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def hang_details(tool: str, args: dict[str, Any]) -> dict[str, Any]:
        if tool == "memory.query":
            hit = {
                "clue": "v20.0",
                "kind": "lesson",
                "title": "Slow lesson",
                "tags": [],
                "valid_from": "2026-12-01T10:00:00Z",
            }
            return {"card": CARD, "hits": [hit] if args["kinds"] == ["lesson"] else []}
        await asyncio.sleep(30)
        return {}

    seen: list[float] = []
    _patch_open(monkeypatch, seen, hang_details)
    t = time.monotonic()
    o = H.handle(payload(tmp_path), env={BC.FETCH_ENV: "1.0"}, config_path=cfg_file)
    elapsed = time.monotonic() - t
    assert (o.status, o.cause) == ("timeout", "details")
    assert len(seen) == 1  # one session; the deadline that cut it is handle()'s, from its env
    assert 0.8 <= elapsed < 3.0
    assert ctx(o).endswith("\n" + H.PARTIAL_NOTE.format(s=1.0))


def test_handle_honours_fetch_override_in_unavailable_timeout_message(tmp_path: Path, cfg_file: Path) -> None:
    async def slow(slug: str, cfg: Any) -> Snapshot:
        await asyncio.sleep(30)
        return good_snapshot()

    t = time.monotonic()
    o = H.handle(payload(tmp_path), fetcher=slow, env={BC.FETCH_ENV: "1.1"}, config_path=cfg_file)
    assert o.status == "timeout" and 0.9 <= time.monotonic() - t < 3.0
    assert "(timed out after 1.1 s; memory.query still works)" in ctx(o)


def test_direct_helpers_honour_env_fetch_override(
    tmp_path: Path, cfg_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(BC.FETCH_ENV, "18")
    assert "(timed out after 18 s; memory.query still works)" in H.unavailable("proj", "timeout")

    seen: list[float] = []
    _patch_open(monkeypatch, seen, _fast_call)
    cfg = BC.load_config(cfg_file)
    asyncio.run(H.default_fetcher("proj", cfg))
    assert seen == [18.0]

    seen.clear()
    status, _cause, snap = asyncio.run(H.fetch_snapshot("proj", cfg, None))
    assert status == "ok" and snap is not None and seen == [18.0]

    seen.clear()
    status, _cause, brief = H.build_brief("proj", cfg, None, H.CONTEXT_CHARS)
    assert status == "injected" and brief is not None and seen == [18.0]


# --------------------------------------------------------------------------- explicit wall wins over fetch
def test_explicit_wall_caps_longer_fetch_in_handle(
    tmp_path: Path, cfg_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When HLM_BRIEF_WALL_S is set explicitly below HLM_BRIEF_FETCH_S, it stays the hard limit
    and the fetch deadline is cut to fit inside the wall."""
    seen: list[float] = []

    async def hang(tool: str, args: dict[str, Any]) -> dict[str, Any]:
        await asyncio.sleep(30)
        return {}

    _patch_open(monkeypatch, seen, hang)
    t = time.monotonic()
    o = H.handle(
        payload(tmp_path),
        env={BC.FETCH_ENV: "20", BC.WALL_ENV: "2.0"},
        config_path=cfg_file,
    )
    elapsed = time.monotonic() - t
    assert (o.status, o.cause) == ("timeout", "queries")
    assert len(seen) == 1 and 0.5 <= elapsed < 2.0  # cut at wall - ASSEMBLY_RESERVE_S, not at 20 s


def test_explicit_wall_too_small_for_fetch_skips_session_even_with_long_fetch_override(
    tmp_path: Path, cfg_file: Path
) -> None:
    called: list[str] = []

    async def never(slug: str, cfg: Any) -> Snapshot:
        called.append(slug)
        return good_snapshot()

    o = H.handle(
        payload(tmp_path),
        fetcher=never,
        env={BC.FETCH_ENV: "20", BC.WALL_ENV: "1.2"},
        config_path=cfg_file,
    )
    assert (o.status, o.cause) == ("timeout", "start") and not called


def test_explicit_wall_larger_than_fetch_keeps_fetch_deadline(
    tmp_path: Path, cfg_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: list[float | None] = []
    real_build = H.build_brief

    def spy(slug: str, cfg: Any, fetcher: Any, room: int, fetch_s: float | None = None) -> Any:
        captured.append(fetch_s)
        return real_build(slug, cfg, fetcher, room, fetch_s)

    seen: list[float] = []
    _patch_open(monkeypatch, seen, _fast_call)
    monkeypatch.setattr(H, "build_brief", spy)
    o = H.handle(
        payload(tmp_path),
        env={BC.FETCH_ENV: "12", BC.WALL_ENV: "25"},
        config_path=cfg_file,
    )
    assert o.status == "injected" and captured == [12.0]


def test_main_wires_following_wall_clock_and_fetch_override(
    tmp_path: Path, cfg_file: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("HLM_CAPTURE_CONFIG", str(cfg_file))
    monkeypatch.setenv("HLM_CAPTURE_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv(BC.FETCH_ENV, "20")
    monkeypatch.delenv(BC.WALL_ENV, raising=False)
    for k in (BC.KILL_ENV, BC.DRYRUN_ENV, BC.DIGEST_ENV):
        monkeypatch.delenv(k, raising=False)

    watchdog_secs: list[float] = []
    real_watchdog = H.start_watchdog

    def spy_watchdog(seconds: float, before_exit: Any = None) -> Any:
        watchdog_secs.append(seconds)
        return real_watchdog(seconds, before_exit)

    seen_timeouts: list[float] = []
    _patch_open(monkeypatch, seen_timeouts, _fast_call)
    monkeypatch.setattr(H, "start_watchdog", spy_watchdog)
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload(tmp_path)))

    assert H.main() == 0
    assert watchdog_secs == [21.5]
    assert seen_timeouts == [20.0]
    assert "Real card." in json.loads(capsys.readouterr().out)["hookSpecificOutput"]["additionalContext"]


def test_main_watchdog_honours_explicit_wall_over_longer_fetch(tmp_path: Path, cfg_file: Path) -> None:
    """In a real process, HLM_BRIEF_WALL_S=2.0 still kills a hung fetch at 2 s even with FETCH_S=20."""
    code = (
        "import sys, time\n"
        "from hlmemo.brief import hook as H\n"
        "async def hung(slug, cfg, partial=None):\n"
        "    time.sleep(30)\n"
        "H.default_fetcher = hung\n"
        "sys.exit(H.main())\n"
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("HLM_BRIEF")}
    env.update(
        PYTHONPATH=str(SRC),
        HLM_CAPTURE_CONFIG=str(cfg_file),
        HLM_CAPTURE_STATE_DIR=str(tmp_path / "state"),
        HLM_BRIEF_FETCH_S="20",
        HLM_BRIEF_WALL_S="2.0",
    )
    t = time.monotonic()
    p = subprocess.run(
        [sys.executable, "-P", "-c", code],
        input=payload(tmp_path),
        capture_output=True,
        text=True,
        timeout=20,
        env=env,
    )
    assert p.returncode == 0 and time.monotonic() - t < 10
    text = json.loads(p.stdout.splitlines()[0])["hookSpecificOutput"]["additionalContext"]
    assert text.endswith(H.unavailable("proj", "timeout", "", 2.0))
