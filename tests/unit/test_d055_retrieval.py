"""D-055 pre-Phase-2 retrieval fixes: DF term filtering, query-centred previews + top-3 extension
reserve, the title RRF list, and the per-config-dir install id in the device fingerprint."""

from __future__ import annotations

import stat
from datetime import UTC, datetime
from pathlib import Path

import pytest

from hlmemo.cli import client_config
from hlmemo.core.budget import Meter
from hlmemo.core.retrieval import (
    ELLIPSIS,
    EXT_RESERVE,
    PREVIEW_EXT,
    PREVIEW_TOK,
    TERM_MAX,
    CardInput,
    Fused,
    dedupe_and_order,
    pack_query,
    preview_text,
    query_preview,
    render_hit,
    rrf_fuse,
    select_terms,
    split_terms,
    term_matches,
)
from hlmemo.core.term_stats import ProjectStats, Vocabulary
from hlmemo.db.read_queries import Candidate, HitRow


@pytest.fixture(scope="module")
def meter() -> Meter:
    return Meter()


# --------------------------------------------------------------------------- (a) DF filter
def _vocab(n: int, **ndoc: int) -> Vocabulary:
    return Vocabulary.build(n, list(ndoc.items()))


def test_prefix_df_sums_prefix_lexemes_and_caps_at_n() -> None:
    v = _vocab(100, the=90, then=20, service=30, services=10, zeta=1)
    assert v.prefix_df("the") == 100  # 90 + 20 capped at n
    assert v.prefix_df("serv") == 40
    assert v.prefix_df("service") == 40
    assert v.prefix_df("services") == 10
    assert v.prefix_df("zeta") == 1
    assert v.prefix_df("absent") == 0
    assert Vocabulary(0).prefix_df("x") == 0


def test_common_terms_dropped_rare_and_identifiers_survive() -> None:
    v = _vocab(1000, the=900, how=400, deploy=30, svc=950, v2=990)
    terms = ["how", "the", "deploy", "svc-a1", "read_service.py", "v2"]
    kept = select_terms(terms, v.prefix_df, v.n)
    # 'svc-a1', 'read_service.py' and 'v2' are identifiers (digit / '_' / '.'): kept even when common.
    assert kept == ["deploy", "svc-a1", "read_service.py", "v2"]


def test_all_common_terms_fall_back_to_the_rarest_never_empty() -> None:
    v = _vocab(1000, the=900, how=400, was=700, does=500)
    assert select_terms(["the", "how", "was", "does"], v.prefix_df, v.n) == ["how", "does"]
    assert select_terms(["the"], v.prefix_df, v.n) == ["the"]
    # the title list uses fallback=0: an all-common title query is simply not run
    assert select_terms(["the", "how"], v.prefix_df, v.n, fallback=0) == []


def test_small_corpus_is_not_filtered() -> None:
    v = _vocab(50, the=50)
    assert select_terms(["the", "x1"], v.prefix_df, v.n) == ["the", "x1"]


def test_split_terms_filters_before_the_term_cap() -> None:
    commons = [f"common{c}" for c in "abcdefghijklmnopqrstuvwxyz"]  # 26 words, not identifiers
    stats = ProjectStats(_vocab(1000, **dict.fromkeys(commons, 900)), Vocabulary(0))
    query = " ".join(commons) + " rareword svc_x"
    qt = split_terms(query, stats)
    assert qt.lexical == ["rareword", "svc_x"]
    assert qt.identifiers == ["svc_x"]
    assert len(qt.terms) == TERM_MAX  # §4.3 terms are still the first TERM_MAX
    assert qt.preview_terms == ["rareword", "svc_x"]
    # no statistics → Phase-0 behaviour
    plain = split_terms(query)
    assert plain.lexical == plain.terms and len(plain.terms) == TERM_MAX


# --------------------------------------------------------------------------- (b) previews
FILLER = " ".join(f"filler{i} words about nothing in particular." for i in range(120))
TEXT = FILLER + " The retention window is 45 days for the Kafka topic orders_v2. " + FILLER


def test_term_matches_prefix_boundary_and_normalisation() -> None:
    text = "Çözüm: read_service.py kurulumu; the reader thereof; user_service ok"
    found = term_matches(text, ["cozum", "service", "read_service.py", "the"])
    names = sorted({t for _, t in found})
    assert names == [0, 1, 2, 3]
    assert (0, 0) in found  # 'Çözüm' at offset 0 matches the normalised term
    assert (text.index("service ok"), 1) in found  # word part after '_' (lexeme boundary)
    # 'the' matches 'the' and 'thereof' (prefix) but not inside 'reader'
    assert [c for c, t in found if t == 3] == [text.index("the "), text.index("thereof")]


def test_short_text_and_no_match_keep_phase0_preview(meter: Meter) -> None:
    assert query_preview(meter, "tiny chunk", ["zzz"], PREVIEW_TOK) == "tiny chunk"
    head, cut = meter.truncate(TEXT, PREVIEW_TOK)
    assert cut
    assert query_preview(meter, TEXT, ["nomatchanywhere"], PREVIEW_TOK) == head
    assert query_preview(meter, TEXT, [], PREVIEW_TOK) == head


def test_preview_is_centred_on_the_query_terms_and_deterministic(meter: Meter) -> None:
    terms = ["retention", "kafka", "orders_v2"]
    a = query_preview(meter, TEXT, terms, PREVIEW_TOK)
    b = query_preview(meter, TEXT, terms, PREVIEW_TOK)
    assert a == b
    assert a.startswith(ELLIPSIS)
    assert "retention window is 45 days" in a and "orders_v2" in a
    assert meter.count_text(a) <= PREVIEW_TOK + 1
    assert a[len(ELLIPSIS) :] in TEXT
    ext = query_preview(meter, TEXT, terms, PREVIEW_EXT)
    assert "orders_v2" in ext and meter.count_text(ext) <= PREVIEW_EXT + 1


def test_preview_prefers_the_window_with_most_distinct_terms(meter: Meter) -> None:
    text = "kafka " + FILLER + " kafka retention orders_v2 together here. " + FILLER
    p = query_preview(meter, text, ["kafka", "retention", "orders_v2"], PREVIEW_TOK)
    assert "kafka retention orders_v2" in p


def _row(chunk_id: int, version_id: int, text: str, ordinal: int = 0) -> HitRow:
    return HitRow(
        chunk_id,
        version_id,
        ordinal,
        text,
        version_id,
        "fact",
        f"docs/item{version_id}.md",
        ["t"],
        "all",
        datetime(2026, 1, 1, tzinfo=UTC),
    )


def _hits(n: int, text: str) -> list[Fused]:
    out = []
    for i in range(n):
        f = Fused(i + 1, i + 1, i + 1, 1.0 / (61 + i))
        f.row = _row(i + 1, i + 1, text)
        out.append(f)
    return out


def _envelope() -> dict:
    return {
        "project": "p",
        "as_of": {"valid_at": "x", "known_at": "x"},
        "device_class": "personal",
        "evidence": "matched",
        "indexing_pending": False,
    }


@pytest.mark.parametrize("budget", [256, 700, 1500, 3000, 8000])
def test_pack_budget_equality_and_top3_extension_fires(meter: Meter, budget: int) -> None:
    terms = ["retention", "kafka", "orders_v2"]
    card = CardInput(version_id=99, body="card " * 400)
    env = pack_query(meter, _envelope(), budget, card, _hits(200, TEXT), total=200, terms=terms)
    used = env["budget"]["used"]
    assert used == meter.count(env) and used <= budget  # metered text == wire text (G2)
    hits = env["hits"]
    assert env["omitted"] == 200 - len(hits)
    if budget >= 1500:
        # the reserve lets step (d) fire: the top-3 previews are the long, centred ones
        for h in hits[:3]:
            assert meter.count_text(h["preview"]) > PREVIEW_TOK + 8
            assert "orders_v2" in h["preview"]
        assert all(meter.count_text(h["preview"]) <= PREVIEW_TOK + 1 for h in hits[3:])
        # (e) the refill leaves less than one more hit of room
        assert budget - used < meter.count(hits[-1]) + 5
    # deterministic
    again = pack_query(meter, _envelope(), budget, card, _hits(200, TEXT), total=200, terms=terms)
    assert again == env


def test_reserve_constant() -> None:
    assert EXT_RESERVE == 3 * (PREVIEW_EXT - PREVIEW_TOK)


# --------------------------------------------------------------------------- (c) title list
def _cand(chunk_id: int, version_id: int) -> Candidate:
    return Candidate(chunk_id, version_id, version_id, "all", 0.0)


def test_title_rank_credits_every_retrieved_chunk_of_the_version() -> None:
    lexical = [_cand(11, 1), _cand(21, 2), _cand(12, 1)]
    vector = [_cand(21, 2), _cand(12, 1)]
    fused = {f.chunk_id: f for f in rrf_fuse(lexical, [], vector, [_cand(10, 1)])}
    assert fused[11].title_rank == 1 and fused[12].title_rank == 1
    assert 10 not in fused  # the version already had retrieved chunks
    assert fused[21].title_rank is None
    ordered = dedupe_and_order(list(fused.values()))
    # without the title list version 2 (chunk 21) leads; the title match lifts version 1 above it,
    # represented by its best non-title chunk (12: lexical 3 + vector 2)
    assert [f.chunk_id for f in ordered] == [12, 21]
    base = dedupe_and_order(rrf_fuse(lexical, [], vector))
    assert [f.chunk_id for f in base] == [21, 12]


def test_title_only_match_enters_with_the_first_chunk() -> None:
    fused = rrf_fuse([_cand(21, 2)], [], [], [_cand(30, 3)])
    by_id = {f.chunk_id: f for f in fused}
    assert set(by_id) == {21, 30}
    assert by_id[30].title_rank == 1 and by_id[30].lexical_rank is None
    assert by_id[30].score == pytest.approx(1 / 61)


# --------------------------------------------------------------------------- (e) fingerprint
def test_fingerprint_differs_per_config_dir_and_is_stable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(client_config, "_machine_id", lambda: "machine-1")
    monkeypatch.setattr(client_config.getpass, "getuser", lambda: "same-user")
    monkeypatch.setenv("HLM_CONFIG_DIR", str(tmp_path / "a"))
    fp_a = client_config.device_fingerprint()
    assert client_config.device_fingerprint() == fp_a  # stable for the same config dir
    id_file = tmp_path / "a" / client_config.INSTALL_ID_FILE
    assert stat.S_IMODE(id_file.stat().st_mode) == 0o600
    assert len(id_file.read_text().strip()) == 32
    monkeypatch.setenv("HLM_CONFIG_DIR", str(tmp_path / "b"))
    fp_b = client_config.device_fingerprint()
    assert fp_b != fp_a and len(fp_b) == 64  # a second install of the same OS user: new device
    monkeypatch.setenv("HLM_CONFIG_DIR", str(tmp_path / "a"))
    assert client_config.device_fingerprint() == fp_a


def test_malformed_install_id_is_replaced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HLM_CONFIG_DIR", str(tmp_path))
    (tmp_path / client_config.INSTALL_ID_FILE).write_text("not-an-id\n")
    value = client_config.install_id()
    assert value != "not-an-id" and client_config.install_id() == value


def test_unwritable_config_dir_still_yields_a_fingerprint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x")
    monkeypatch.setenv("HLM_CONFIG_DIR", str(blocker / "sub"))  # parent is a file: mkdir fails
    assert len(client_config.device_fingerprint()) == 64


# --------------------------------------------------------------------------- review 33 fixes
def test_title_terms_are_raw_query_tokens() -> None:
    from hlmemo.core.retrieval import raw_terms

    # the SQL hlm_title_norm() folds these on both sides; Python only selects which tokens
    assert raw_terms("Straße ΟΔΟΣ ıspanak read_service.py.", ["strasse", "οδοσ", "read_service.py"]) == [
        "Straße",
        "ΟΔΟΣ",
        "read_service.py",
    ]
    qt = split_terms("Wo ist die Straße?")
    assert qt.title == ["Wo", "ist", "die", "Straße"]


class _FakeQ:
    """Stands in for ``hlmemo.db.read_queries`` in StatsCache tests (no database)."""

    def __init__(self) -> None:
        self.revision = 1
        self.calls = 0
        self.fail = False
        self.delay = 0.05
        self.write_age: float | None = 0.0  # seconds since the oldest unseen write (DB clock)

    async def term_stats_key(self, conn, pid):  # noqa: ANN001, ANN201
        return "db", "created", self.revision

    async def unseen_write_age(self, conn, pid, since_revision):  # noqa: ANN001, ANN201
        return self.write_age if self.revision > since_revision else None

    async def term_stats(self, conn, pid, *, sample_max, timeout_ms):  # noqa: ANN001, ANN201
        import asyncio

        import psycopg

        self.calls += 1
        await asyncio.sleep(self.delay)  # a slow refresh: concurrent callers must wait for this one
        if self.fail:
            raise psycopg.errors.QueryCanceled("statement timeout")
        return 200, [(f"w{pid}_{i}", 1) for i in range(10)], 20, [("t", 1)]


@pytest.fixture
def fake_q(monkeypatch: pytest.MonkeyPatch) -> _FakeQ:
    from hlmemo.core import term_stats

    fake = _FakeQ()
    monkeypatch.setattr(term_stats, "q", fake)
    return fake


async def test_stats_cache_single_flight_for_concurrent_cold_queries(fake_q: _FakeQ) -> None:
    import asyncio

    from hlmemo.core.term_stats import StatsCache

    cache = StatsCache()
    results = await asyncio.gather(*(cache.get(None, 1) for _ in range(16)))
    assert fake_q.calls == 1 and cache.refreshes == 1
    assert all(r is results[0] for r in results) and results[0].chunks.n == 200


class _BgConn:
    async def close(self) -> None:
        return None


async def _bg_connect() -> _BgConn:
    return _BgConn()


async def _settle(cache) -> None:  # noqa: ANN001
    import asyncio

    await asyncio.gather(*[t for t in cache._tasks.values() if not t.done()], return_exceptions=True)


async def test_swr_no_query_blocks_on_rebuild_when_df_cached(fake_q: _FakeQ) -> None:
    """D-063 (1): with a cached DF, an invalidated query returns at once; the rebuild runs behind."""
    import time

    from hlmemo.core.term_stats import StatsCache

    cache = StatsCache(connect=_bg_connect)
    first = await cache.get(None, 1)  # cold start: the one blocking load
    fake_q.delay = 1.0  # a slow ts_stat from now on
    fake_q.revision = 2  # a write invalidates
    t0 = time.perf_counter()
    stale = await cache.get(None, 1)
    again = await cache.get(None, 1)
    elapsed = time.perf_counter() - t0
    assert stale is first and again is first and elapsed < 0.1
    await _settle(cache)
    assert fake_q.calls == 2


async def test_swr_query_after_refresh_sees_new_df(fake_q: _FakeQ) -> None:
    """D-063/D-064 (2): once the background refresh completes (well within 5 s) the new DF is served."""
    import asyncio

    from hlmemo.core.term_stats import MAX_STALENESS_S, StatsCache

    cache = StatsCache(connect=_bg_connect)
    first = await cache.get(None, 1)
    fake_q.revision = 2
    assert await cache.get(None, 1) is first
    await asyncio.wait_for(_settle(cache), timeout=MAX_STALENESS_S)
    second = await cache.get(None, 1)
    assert second is not first and fake_q.calls == 2
    assert await cache.get(None, 1) is second and fake_q.calls == 2  # fresh again: no refresh


async def test_swr_single_flight_under_concurrent_invalidations(fake_q: _FakeQ) -> None:
    """D-063 (3): many invalidated queries (and further writes meanwhile) start ONE refresh."""
    import asyncio

    from hlmemo.core.term_stats import StatsCache

    cache = StatsCache(connect=_bg_connect)
    await cache.get(None, 1)
    fake_q.delay = 0.3
    fake_q.revision = 2
    await asyncio.gather(*(cache.get(None, 1) for _ in range(32)))
    fake_q.revision = 3  # another write while the refresh runs
    await asyncio.gather(*(cache.get(None, 1) for _ in range(32)))
    assert fake_q.calls == 2  # cold load + one background refresh
    await _settle(cache)
    await cache.get(None, 1)  # revision 3 > refreshed 2: exactly one more refresh
    await _settle(cache)
    assert fake_q.calls == 3


async def test_swr_refresh_failure_runs_unfiltered_until_success(fake_q: _FakeQ) -> None:
    """D-064 (3): a failed refresh never leaves a stale DF in service: queries run unfiltered
    (``None``) until a refresh succeeds; the retry is throttled (STALE_RETRY_S)."""
    import asyncio

    from hlmemo.core.term_stats import STALE_RETRY_S, StatsCache

    cache = StatsCache(connect=_bg_connect)
    first = await cache.get(None, 1)
    fake_q.fail = True
    fake_q.revision = 2
    assert await cache.get(None, 1) is first  # refresh in flight, within 5 s: old DF allowed
    await _settle(cache)
    assert await cache.get(None, 1) is None and fake_q.calls == 2  # failed: unfiltered, no hammering
    fake_q.fail = False
    await asyncio.sleep(STALE_RETRY_S + 0.05)
    assert await cache.get(None, 1) is None  # retry started; still unfiltered until it succeeds
    await _settle(cache)
    fresh = await cache.get(None, 1)
    assert fresh is not None and fresh is not first and fake_q.calls == 3


async def test_swr_past_5s_old_df_only_while_refresh_in_flight(fake_q: _FakeQ, monkeypatch) -> None:  # noqa: ANN001
    """D-064 (2): past MAX_STALENESS_S the old DF is served only while its refresh runs."""
    import asyncio

    from hlmemo.core import term_stats
    from hlmemo.core.term_stats import StatsCache

    monkeypatch.setattr(term_stats, "MAX_STALENESS_S", 0.1)
    cache = StatsCache(connect=_bg_connect)
    first = await cache.get(None, 1)
    fake_q.delay = 0.6
    fake_q.revision = 2
    assert await cache.get(None, 1) is first
    await asyncio.sleep(0.3)  # > MAX_STALENESS_S, refresh still in flight
    assert await cache.get(None, 1) is first
    key = next(iter(cache._entries))
    task = cache._tasks.pop(key)  # simulate "no refresh in flight" (e.g. throttled after a loss)
    await asyncio.sleep(0)
    entry = cache._entries[key]
    cache._failed_at[key] = __import__("time").monotonic()  # the retry is throttled right now
    assert entry.refresh_failed is False
    assert await cache.get(None, 1) is None  # past 5 s, nothing in flight: unfiltered
    await task


async def test_swr_unrefreshed_past_30s_runs_unfiltered(fake_q: _FakeQ, monkeypatch) -> None:  # noqa: ANN001
    """D-064 (3): an invalidation older than MAX_UNREFRESHED_S → unfiltered even with a (hung)
    refresh in flight."""
    import asyncio

    from hlmemo.core import term_stats
    from hlmemo.core.term_stats import StatsCache

    monkeypatch.setattr(term_stats, "MAX_UNREFRESHED_S", 0.2)
    cache = StatsCache(connect=_bg_connect)
    first = await cache.get(None, 1)
    fake_q.delay = 2.0  # hangs past the bound
    fake_q.revision = 2
    assert await cache.get(None, 1) is first
    await asyncio.sleep(0.3)
    assert await cache.get(None, 1) is None
    await _settle(cache)
    assert (await cache.get(None, 1)) is not None  # the refresh eventually succeeded


async def test_swr_staleness_is_measured_from_the_write_not_the_first_query(fake_q: _FakeQ) -> None:
    """D-064 / Sol 38 #3: the FIRST query that notices a write made 31 s ago runs unfiltered, even
    with a refresh in flight; a write made 1 s ago still serves the old DF while it refreshes."""
    from hlmemo.core.term_stats import StatsCache

    cache = StatsCache(connect=_bg_connect)
    first = await cache.get(None, 1)
    fake_q.delay = 0.5
    fake_q.revision = 2
    fake_q.write_age = 31.0
    assert await cache.get(None, 1) is None  # first observation, but the write is 31 s old
    await _settle(cache)
    fresh = await cache.get(None, 1)
    assert fresh is not None and fresh is not first
    fake_q.revision = 3
    fake_q.write_age = 1.0
    assert await cache.get(None, 1) is fresh  # recent write: the old DF while the refresh runs
    await _settle(cache)


class _SlowConn:
    """Each statement takes 0.6 s unless its statement_timeout is shorter (then it is cancelled)."""

    def __init__(self) -> None:
        self.timeouts: list[int] = []
        self._timeout = 10_000

    def transaction(self):  # noqa: ANN201
        import contextlib

        @contextlib.asynccontextmanager
        async def tx():  # noqa: ANN202
            yield

        return tx()

    async def execute(self, sql: str, params: tuple = ()):  # noqa: ANN201
        import asyncio

        import psycopg

        class _Cur:
            def __init__(self, rows):  # noqa: ANN001
                self.rows = rows

            async def fetchone(self):  # noqa: ANN202
                return self.rows[0]

            async def fetchall(self):  # noqa: ANN202
                return self.rows

        if sql.startswith("SELECT current_setting"):
            return _Cur([("0",)])
        if sql.startswith("SET LOCAL statement_timeout"):
            self._timeout = int(sql.rsplit(" ", 1)[1])
            self.timeouts.append(self._timeout)
            return _Cur([])
        if sql.startswith("SELECT set_config"):
            return _Cur([])
        if self._timeout < 600:
            await asyncio.sleep(self._timeout / 1000)
            raise psycopg.errors.QueryCanceled("statement timeout")
        await asyncio.sleep(0.6)
        return _Cur([(1,)] if "count(*)" in sql else [("w", 1)])


async def test_cold_load_has_one_total_budget() -> None:
    """D-064 (4): the four term-statistics statements share ONE 2 s budget (not 2 s each)."""
    import time

    import psycopg

    from hlmemo.db.read_queries import term_stats

    conn = _SlowConn()
    t0 = time.perf_counter()
    with pytest.raises(psycopg.errors.QueryCanceled):
        await term_stats(conn, 1, sample_max=10, timeout_ms=2000)  # type: ignore[arg-type]
    elapsed = time.perf_counter() - t0
    assert elapsed < 2.2, elapsed  # 4 × 0.6 s would be 2.4 s; per-statement caps would allow 8 s
    assert conn.timeouts == sorted(conn.timeouts, reverse=True) and conn.timeouts[0] <= 2000


async def test_stats_cache_timeout_means_unfiltered_and_backs_off(fake_q: _FakeQ) -> None:
    from hlmemo.core.term_stats import StatsCache

    fake_q.fail = True
    cache = StatsCache()
    assert await cache.get(None, 1) is None
    assert await cache.get(None, 1) is None and fake_q.calls == 1  # not retried immediately
    assert split_terms("the and of", None).lexical == ["the", "and", "of"]


async def test_stats_cache_is_lru_bounded(fake_q: _FakeQ) -> None:
    from hlmemo.core.term_stats import StatsCache

    cache = StatsCache(max_projects=3, max_terms=25)  # each entry holds 10 + 1 lexemes
    for pid in range(1, 6):
        await cache.get(None, pid)
    assert len(cache._entries) == 2 and cache._terms == 22  # term bound is the tighter one
    assert [k[1] for k in cache._entries] == [4, 5]
    cache = StatsCache(max_projects=3)
    for pid in (1, 2, 3, 1, 4):  # 1 is refreshed-by-use, 2 is the least recently used
        await cache.get(None, pid)
    assert [k[1] for k in cache._entries] == [3, 1, 4]


def _race_worker(cfg: str, out) -> None:  # noqa: ANN001
    import os

    os.environ["HLM_CONFIG_DIR"] = cfg
    from hlmemo.cli import client_config as cc

    out.put(cc.install_id())


def test_install_id_race_has_one_winner(tmp_path: Path) -> None:
    import multiprocessing as mp

    ctx = mp.get_context("spawn")
    out = ctx.Queue()
    procs = [ctx.Process(target=_race_worker, args=(str(tmp_path / "cfg"), out)) for _ in range(8)]
    for p in procs:
        p.start()
    ids = [out.get(timeout=60) for _ in procs]
    for p in procs:
        p.join(timeout=60)
    persisted = (tmp_path / "cfg" / client_config.INSTALL_ID_FILE).read_text().strip()
    assert set(ids) == {persisted}
    assert not [p for p in (tmp_path / "cfg").iterdir() if p.name.endswith(".tmp")]


def test_install_id_loser_rereads_the_winner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HLM_CONFIG_DIR", str(tmp_path))
    winner = "a" * 32
    real = client_config._publish_install_id

    def lose(path: Path, value: str) -> bool:  # another process publishes first
        assert real(path, winner)
        return real(path, value)

    monkeypatch.setattr(client_config, "_publish_install_id", lose)
    assert client_config.install_id() == winner


# --------------------------------------------------------------------------- frontmatter (2026-10-08)
# a synthetic lesson file (invented for this test; it describes no real project)
_FM = (
    '---\ntitle: "DOCS · Write the changelog entry in the same change"\ndate: 2026-08-09T13:00:00\n'
    "tags: [docs, example@1, active]\nsource_path: docs/example/changelog-rule.md\n---\n"
)
_BODY = "## Mistake\nThe changelog entry came a week after the change, so nobody could say what it described."


@pytest.mark.parametrize(
    ("text", "ordinal", "expected"),
    [
        (_FM + _BODY, 0, _BODY),
        ("---\ntitle: t\ntags:\n  - a\n  - b\n\n---\nbody text", 0, "body text"),
        (_FM + _BODY, 1, _FM + _BODY),  # only chunk 0 opens the item
        ("---\nA horizontal rule, then prose\n---\nmore", 0, "---\nA horizontal rule, then prose\n---\nmore"),
        ("---\ntitle: t\n---\n", 0, "---\ntitle: t\n---\n"),  # nothing but the block: kept
        ("---\ntitle: t\nno closing line", 0, "---\ntitle: t\nno closing line"),
        (_BODY, 0, _BODY),
        # review 118 (Astra): code or a list between two horizontal rules is body, not frontmatter
        ("---\n    print(123)\n---\nAfter", 0, "---\n    print(123)\n---\nAfter"),
        ("---\n- one\n- two\n---\nAfter", 0, "---\n- one\n- two\n---\nAfter"),
        ("---\nNote: a prose line\n---\nAfter", 0, "---\nNote: a prose line\n---\nAfter"),
        ('---\n\tprint("keep")\n---\nTail', 0, '---\n\tprint("keep")\n---\nTail'),  # review 120 (Sol 6.1)
        # review 118 (Sol): a task list between two rules is body; a comment inside real frontmatter is fine
        (
            "---\n- [ ] rotate database\n- [x] verify backup\n---\nBody continues",
            0,
            "---\n- [ ] rotate database\n- [x] verify backup\n---\nBody continues",
        ),
        ("---\n# generated\ntitle: t\ndate: 2026-05-01\n---\nBody", 0, "Body"),
        ("---\ntitle: t\n# generated\ntags: [a]\n---\nBody", 0, "Body"),
        ("---\n# Heading only\n---\nAfter", 0, "---\n# Heading only\n---\nAfter"),
        # review 119 (Astra, round 2): a known key does not make Markdown between two rules frontmatter
        (
            "---\n# Deployment checklist\ntitle: release\n- [ ] rotate database\n---\nAfter",
            0,
            "---\n# Deployment checklist\ntitle: release\n- [ ] rotate database\n---\nAfter",
        ),
        # values are not parsed: the importer reads these lines as frontmatter as well (residual, consult 119)
        ("---\ntitle: [WIP] unclosed\ndate_evidence: '[UPDATED]' in a heading\n---\nBody", 0, "Body"),
        # real shapes: a nested block under an empty key, a block list, CRLF, a closing rule at the end
        ("---\nname: n\nmetadata:\n  type: project\ntags:\n- a\n- b\n---\nBody", 0, "Body"),
        ("---\r\ntitle: t\r\n---\r\nBody", 0, "---\r\ntitle: t\r\n---\r\nBody"),  # the importer keeps CRLF
        # review 119 (Sol, round 2): the importers' exact delimiters; a block of any length
        ("--- \ntitle: prose\n---\nBody", 0, "--- \ntitle: prose\n---\nBody"),
        ("---\ntitle: prose\n--- \nBody", 0, "---\ntitle: prose\n--- \nBody"),
        ("---\ntitle: t\n" + "# c\n" * 40 + "---\nBody", 0, "Body"),
        ("---\ntitle: t\n---", 0, "---\ntitle: t\n---"),
    ],
)
def test_preview_text_skips_a_leading_yaml_block_of_chunk_zero(
    text: str, ordinal: int, expected: str
) -> None:
    assert preview_text(text, ordinal) == expected


def test_a_hit_preview_starts_after_the_frontmatter(meter: Meter) -> None:
    text = _FM + _BODY + " " + FILLER
    f = Fused(1, 1, 1, 0.5)
    f.row = _row(1, 1, text)
    terms = ["changelog", "entry"]
    assert "source_path" in query_preview(meter, text, terms, PREVIEW_TOK)  # the shape the test drive saw
    hit = render_hit(meter, f, PREVIEW_TOK, terms)
    assert "changelog entry" in hit["preview"], hit["preview"]
    assert "title:" not in hit["preview"] and "source_path" not in hit["preview"], hit["preview"]


def test_preview_text_is_linear_on_long_unclosed_input() -> None:
    import time

    for n in (2_000, 64_000):
        text = "---\ntitle: t\n" + "  x\n" * n
        t0 = time.perf_counter()
        assert preview_text(text, 0) == text
        assert time.perf_counter() - t0 < 0.5, n


def test_preview_frontmatter_delimiters_equal_the_importers() -> None:
    from hlmemo.core import retrieval
    from hlmemo.importers.common import FRONTMATTER_RE, parse_frontmatter

    assert retrieval._FRONTMATTER_RE.pattern == FRONTMATTER_RE.pattern
    assert retrieval._FRONTMATTER_RE.flags == FRONTMATTER_RE.flags
    text = "---\ntitle: t\ntags: [a]\n---\nBody"
    assert preview_text(text, 0) == parse_frontmatter(text)[1] == "Body"
