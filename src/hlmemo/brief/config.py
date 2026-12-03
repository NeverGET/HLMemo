"""Brief configuration: kill switch, ``[brief]`` table, cwd -> project (the capture mapping file)."""

from __future__ import annotations

import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from hlmemo.capture import config as CC

KILL_ENV = "HLM_BRIEF"  # "off" / "0" / "false" / "no" disables the whole hook (digest and brief)
DIGEST_ENV = "HLM_BRIEF_DIGEST"  # the same values suppress only the "HLMemo mode" protocol digest
DRYRUN_ENV = "HLM_BRIEF_DRYRUN"  # a directory: write the would-be brief there and inject nothing
WALL_ENV = "HLM_BRIEF_WALL_S"  # test/ops override of the hard wall clock
FETCH_ENV = "HLM_BRIEF_FETCH_S"  # override of the fetch deadline (clients with a longer hook timeout)

# 2026-10-06 (D-252): 3.2 s was at the edge of measured fetch times (2.3-3.2 s; slower under librarian load)
WALL_S = 8.0  # hard budget for the whole hook process (the registered hook timeout is 10)
WALL_MAX_S = 60.0
FETCH_S = 6.5  # ONE deadline for the whole fetch (session open, every read, close); then assembly + output
FETCH_MIN_S = 1.0  # lower bound for HLM_BRIEF_FETCH_S (above hook.MIN_FETCH_S = 0.5)
FETCH_MAX_S = 55.0  # upper bound for HLM_BRIEF_FETCH_S (with headroom, wall stays within WALL_MAX_S)
WALL_HEADROOM_S = WALL_S - FETCH_S  # 1.5 s kept after the fetch for startup, assembly and output
RETRY_MIN_S = 3.0  # a fast retryable failure is retried once, only while this much of FETCH_S is left
BRIEF_TOKENS = 1500
SOURCES = ("startup", "clear", "compact")


def _off(env: Mapping[str, str] | None, name: str) -> bool:
    v = (env if env is not None else os.environ).get(name, "")
    return v.strip().lower() in {"off", "0", "false", "no", "disabled"}


def killed(env: Mapping[str, str] | None = None) -> bool:
    return _off(env, KILL_ENV)


def digest_off(env: Mapping[str, str] | None = None) -> bool:
    return _off(env, DIGEST_ENV)


def fetch_seconds(env: Mapping[str, str] | None = None) -> float:
    raw = (env if env is not None else os.environ).get(FETCH_ENV, "")
    try:
        v = float(raw)
    except (ValueError, TypeError):
        return FETCH_S
    return v if FETCH_MIN_S <= v <= FETCH_MAX_S else FETCH_S


def explicit_wall_seconds(env: Mapping[str, str] | None = None) -> float | None:
    raw = (env if env is not None else os.environ).get(WALL_ENV, "")
    try:
        v = float(raw)
    except (ValueError, TypeError):
        return None
    return v if 0 < v <= WALL_MAX_S else None


def wall_seconds(env: Mapping[str, str] | None = None) -> float:
    explicit = explicit_wall_seconds(env)
    if explicit is not None:
        return explicit
    return max(WALL_S, fetch_seconds(env) + WALL_HEADROOM_S)


@dataclass(frozen=True)
class BriefConfig:
    capture: CC.CaptureConfig  # mapping, exclusions and [writer] overrides, from the capture file
    enabled: bool = True  # [brief] enabled
    sources: tuple[str, ...] = SOURCES
    budget_tokens: int = BRIEF_TOKENS
    decisions_max_age_days: int = 7
    decisions_max_lines: int = 0  # 0 = no decision/open history (the card is the current state)
    lesson_body_chars: int = 0  # 0 = lesson titles only
    include_auto: bool = False  # auto-captured (unreviewed) notes/lessons are NOT shown unless true


def _nat(v: Any, default: int, hi: int) -> int:
    return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= hi else default


def load_config(path: Path | None = None) -> BriefConfig:
    """Missing/invalid file -> an empty mapping (the brief is a no-op). Never raises."""
    p = path or CC.config_path()
    try:
        # The mapping, exclusions and [writer] are the capture ones, but `[capture] enabled = false`
        # (capture's own switch) must not silence the brief: only `[brief]` and HLM_BRIEF do.
        cap = replace(CC.load_config(p), enabled=True)
        with p.open("rb") as fh:
            doc: dict[str, Any] = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return BriefConfig(capture=CC.CaptureConfig(enabled=False), enabled=False)
    b = doc.get("brief") or {}
    if not isinstance(b, dict):
        b = {}
    srcs = tuple(s for s in (b.get("sources") or SOURCES) if isinstance(s, str))
    bt = b.get("budget_tokens")
    ok = isinstance(bt, int) and not isinstance(bt, bool) and 200 <= bt <= BRIEF_TOKENS
    ad = b.get("decisions_max_age_days")
    age = ad if isinstance(ad, int) and not isinstance(ad, bool) and 1 <= ad <= 365 else 7
    return BriefConfig(
        capture=cap,
        decisions_max_age_days=age,
        decisions_max_lines=_nat(b.get("decisions_max_lines"), 0, 50),
        lesson_body_chars=_nat(b.get("lesson_body_chars"), 0, 400),
        include_auto=b.get("include_auto", False) is True,
        enabled=b.get("enabled", True) is not False,
        sources=srcs or SOURCES,
        budget_tokens=bt if ok else BRIEF_TOKENS,
    )


def map_cwd(cfg: BriefConfig, cwd: str) -> str | None:
    """Exactly capture's mapping (longest path-component prefix, same exclusions such as worktrees)."""
    if not cfg.enabled:
        return None
    return CC.map_cwd(cfg.capture, cwd)
