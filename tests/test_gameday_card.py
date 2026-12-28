"""The card, proved end to end with no network and no credential.

This file exists because **a green workflow run is not a delivered card**. The
EPL lab spent five days green and empty, and the gameday workflow here
referenced three scripts that did not exist without anything failing, because
nothing had dispatched it. So the tests below drive the real entry point over a
staged board with the socket layer closed and the credential deleted from the
environment, and read what actually lands on disk.

That offline path is the point of the fixture: it proves the delivery chain can
produce a card **before a single credit is spent on it**, which is the only
moment at which finding out is cheap.

Every regression test names the defect it pins. Three of them are defects this
work found and fixed on the caller's side of a module it may not edit; each says
so in its docstring.
"""

from __future__ import annotations

import json
import runpy
from pathlib import Path
import socket
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from collections.abc import Mapping

from cbb_betting_lab import forward_evidence
from cbb_betting_lab.competitions import CBB
from cbb_betting_lab.conferences import Tier
from cbb_betting_lab.gates import TipState
from cbb_betting_lab.models import slate
from cbb_betting_lab.providers import odds_api, staging
from cbb_betting_lab.reports import gameday_card as GC
from cbb_betting_lab.season import season_for_slate_date
from cbb_betting_lab.reports.card_pricing import BAR_ORDER, Bar, SelectionResult, Wager
from cbb_betting_lab.staging_provider_policy import (
    MANUAL_ONLY,
    AllowlistEntry,
    StagingProviderPolicy,
)
from cbb_betting_lab.staging_provider_policy import load as load_policy
from cbb_betting_lab import staging_provider_policy as SPP_MODULE

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "run_gameday_card.py"


# ---------------------------------------------------------------------------
# Fixtures: a provider-shaped board, built once and read by everything
# ---------------------------------------------------------------------------


def _iso(moment: datetime) -> str:
    return moment.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _book(key: str, markets: list[dict]) -> dict:
    return {"key": key, "title": key.title(), "markets": markets}


def _event(
    event_id: str,
    *,
    home: str,
    away: str,
    commence: datetime,
    books: list[dict],
) -> dict:
    return {
        "id": event_id,
        "commence_time": _iso(commence),
        "home_team": home,
        "away_team": away,
        "bookmakers": books,
    }


def board_payloads(now: datetime) -> list[dict]:
    """A board with one cardable game, one started game and one for tomorrow.

    It also carries, deliberately, the four things `providers/staging.py`
    refuses: an unwired provider key, an outcome that resolves to no known
    selection (a `Draw`, which cannot exist in this sport), a price that will
    not read as a number, and a market this lab does wire priced by two books at
    two prices — which is what the best-price collapse is for.
    """
    soon = now + timedelta(hours=6)
    started = now - timedelta(minutes=30)
    tomorrow = now + timedelta(days=1, hours=6)
    return [
        _event(
            "evt-cardable",
            home="Duke Blue Devils",
            away="Kansas Jayhawks",
            commence=soon,
            books=[
                _book(
                    "draftkings",
                    [
                        {
                            "key": "h2h",
                            "outcomes": [
                                {"name": "Duke Blue Devils", "price": -180},
                                # The worse of the two away prices, and the one
                                # that arrives first.
                                {"name": "Kansas Jayhawks", "price": 120},
                                {"name": "Draw", "price": 900},
                            ],
                        },
                        {
                            "key": "spreads",
                            "outcomes": [
                                {"name": "Duke Blue Devils", "price": -110, "point": -3.0},
                                {"name": "Kansas Jayhawks", "price": -110, "point": 3.0},
                            ],
                        },
                        {
                            "key": "totals",
                            "outcomes": [
                                {"name": "Over", "price": -110, "point": 142.5},
                                {"name": "Under", "price": "", "point": 142.5},
                            ],
                        },
                        {
                            "key": "spreads_q1",
                            "outcomes": [
                                {"name": "Duke Blue Devils", "price": -110, "point": -1.0}
                            ],
                        },
                    ],
                ),
                _book(
                    "fanduel",
                    [
                        {
                            "key": "h2h",
                            "outcomes": [
                                {"name": "Duke Blue Devils", "price": -175},
                                {"name": "Kansas Jayhawks", "price": 150},
                            ],
                        },
                        {
                            "key": "team_totals",
                            "outcomes": [
                                {
                                    "name": "Over",
                                    "description": "Duke Blue Devils",
                                    "price": -110,
                                    "point": 73.5,
                                }
                            ],
                        },
                    ],
                ),
            ],
        ),
        _event(
            "evt-started",
            home="Gonzaga Bulldogs",
            away="Baylor Bears",
            commence=started,
            books=[
                _book(
                    "draftkings",
                    [
                        {
                            "key": "h2h",
                            "outcomes": [
                                {"name": "Gonzaga Bulldogs", "price": -140},
                                {"name": "Baylor Bears", "price": 300},
                            ],
                        }
                    ],
                )
            ],
        ),
        _event(
            "evt-tomorrow",
            home="Villanova Wildcats",
            away="Notre Dame Fighting Irish",
            commence=tomorrow,
            books=[
                _book(
                    "draftkings",
                    [
                        {
                            "key": "h2h",
                            "outcomes": [
                                {"name": "Villanova Wildcats", "price": -120},
                                {"name": "Notre Dame Fighting Irish", "price": 400},
                            ],
                        }
                    ],
                )
            ],
        ),
    ]


def a_matchup(**overrides) -> SimpleNamespace:
    """A `gameday_card.Matchup`-shaped object. A pick'em on a neutral floor."""
    fields = {
        "home_points_per_possession": 1.05,
        "away_points_per_possession": 1.05,
        "possessions": 68.0,
        "prior_weight": 0.12,
        "venue_state": "home",
        "priceable": True,
        "unpriceable_reason": "",
    }
    fields.update(overrides)
    return SimpleNamespace(**fields)


def a_policy(*markets: str) -> StagingProviderPolicy:
    """An in-memory policy allowlisting some markets, for tests only.

    **This grants nothing.** `data/manual/staging_provider_policy.json` is
    untouched and stays manual-only — there is a test below that asserts it. The
    object exists so the code path *behind* the first bar can be exercised at
    all: a card whose selection path has never run is a card nobody has tested,
    and the day Cooper signs a receipt is the wrong day to find that out.
    """
    return StagingProviderPolicy(
        mode="reviewed",
        allowlist={
            m: AllowlistEntry(
                market=m,
                receipt_id="test-only",
                approved_on="1970-01-01",
                roi_floor=0.0,
                evidence_checksum="",
                note="constructed in a test; never written to disk",
            )
            for m in markets
        },
    )


@pytest.fixture()
def now() -> datetime:
    return datetime(2027, 1, 12, 15, 0, tzinfo=timezone.utc)


@pytest.fixture()
def board(now) -> GC.Board:
    return GC.board_from_payloads(board_payloads(now), competition=CBB)


@pytest.fixture()
def day(now) -> str:
    from cbb_betting_lab.season import slate_date

    return slate_date(_iso(now + timedelta(hours=6)), CBB)


#: The day the "today" tests card: a week out in the competition's calendar,
#: pinned into the script by `run_script_as_of`. Every tip on the board is
#: then in the future whatever the wall clock reads, so the fixture below
#: never has to skip.
PINNED_TODAY = (datetime.now(CBB.timezone) + timedelta(days=7)).date().isoformat()


@pytest.fixture()
def today() -> str:
    return PINNED_TODAY


@pytest.fixture()
def payloads_for_today(today) -> list[dict]:
    """The same board, tipping late **today** in the competition's own calendar.

    The script refuses to card any day but today without `--rehearsal`, in both
    directions, so a fixture pinned to a fixed date can only ever exercise the
    refusal. The cardable tip is placed at 23:45 Eastern, which is after the
    sport's real last tip and comfortably ahead of any run — the point is that
    it lands on today's slate day and in the future, not that it is realistic.
    Deriving it from the Eastern calendar rather than from `now + 6 hours` is
    what stops the test flipping to `no-slate` whenever it happens to run in
    the evening.
    """
    at = datetime.fromisoformat(f"{today}T23:45:00").replace(tzinfo=CBB.timezone)
    assert at > datetime.now(CBB.timezone) + timedelta(hours=24), "the pinned day is not in the future"
    return board_payloads(at.astimezone(timezone.utc) - timedelta(hours=6))


@pytest.fixture()
def board_for_today(payloads_for_today) -> GC.Board:
    return GC.board_from_payloads(payloads_for_today, competition=CBB)


@pytest.fixture()
def no_network(monkeypatch):
    """Every route to a socket, closed. A card built offline is built offline."""

    def refuse(*args, **kwargs):
        raise AssertionError(
            "The card run tried to open a network connection. The offline path "
            "must reach a rendered card without one."
        )

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture()
def no_credential(monkeypatch):
    for name in ("CBB_ODDS_API_KEY", "ODDS_API_KEY", "THE_ODDS_API_KEY"):
        monkeypatch.delenv(name, raising=False)


def run_script(*argv: str) -> int:
    saved = sys.argv[:]
    sys.argv = [str(SCRIPT), *argv]
    try:
        runpy.run_path(str(SCRIPT), run_name="__main__")
        return 0
    except SystemExit as exit_code:
        return int(exit_code.code or 0)
    finally:
        sys.argv = saved


def run_script_as_of(today_: str, *argv: str) -> int:
    """The script's `main`, with its notion of "today" pinned to `today_`.

    The script reads the wall clock for the one thing it refuses to take from
    an argument — which day is today — and the tests that exercise the real,
    non-rehearsal path used to build a board tipping at 23:45 Eastern today
    and SKIP inside the last 45 minutes of the Eastern day, when no such tip
    exists. A skip keyed on the time of day is a red build once a night under
    the junit gate. Loading the script as a module and replacing `_today` is
    the seam: every other clock on the path (the tip guard, the freeze stamp)
    keeps reading the real time, which is earlier than every tip on a board
    built a week out, so nothing about the card's decisions changes.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location("_run_gameday_card_as_of", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._today = lambda competition: today_
    return int(module.main(list(argv)) or 0)


def stage_to_disk(board: GC.Board, tmp_path: Path, day: str) -> Path:
    staging_dir = tmp_path / "staging"
    target = staging.staging_path(
        CBB, day=day, slot="morning", staging_dir=staging_dir
    )
    return staging.write_staged(board.rows, target, staging_dir=staging_dir)


# ---------------------------------------------------------------------------
# The offline end-to-end path
# ---------------------------------------------------------------------------


def test_the_whole_chain_runs_offline_from_a_staged_board(
    board_for_today, today, tmp_path, capsys, no_network, no_credential,
    fixture_raw_dir, fixture_processed_dir,
):
    """The entry point, over a fixture, with the socket layer closed.

    This is the test the brief calls "the thing that proves the delivery chain
    can work before a single credit is spent". It runs `scripts/run_gameday_card.py`
    itself rather than a helper, because the workflow runs the script.
    """
    staged = stage_to_disk(board_for_today, tmp_path, today)
    status = run_script_as_of(today,
        "--card-slot", "morning",
        "--staged-board", str(staged),
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(fixture_raw_dir),
        "--processed-dir", str(fixture_processed_dir),
    )
    out = capsys.readouterr().out

    assert status == 0, out
    card = tmp_path / "outputs" / "cbb_gameday_card.md"
    comment = tmp_path / "outputs" / "cbb_card_comment.md"
    assert card.is_file() and comment.is_file()
    assert out.rstrip().endswith(f"decision={GC.Decision.NO_SELECTIONS.value}")
    assert GC.ACCUMULATING_NOTE in card.read_text(encoding="utf-8")
    assert GC.ACCUMULATING_NOTE in comment.read_text(encoding="utf-8")
    assert (
        tmp_path / "archive" / forward_evidence.SNAPSHOT_DIRNAME / f"{today}.csv"
    ).is_file()


def test_the_workflow_writes_the_two_filenames_the_workflow_reads(board, day, tmp_path):
    """`data/outputs/cbb_gameday_card.md` and `data/outputs/cbb_card_comment.md`.

    Both are named in `.github/workflows/cbb-gameday-refresh.yml`, and both are
    derived from the competition registry's `output_name` rather than typed
    twice. An unprefixed output is a file two competitions would both write.
    """
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )
    card, comment = GC.write_outputs(run, tmp_path / "outputs")

    assert card.name == "cbb_gameday_card.md"
    assert comment.name == "cbb_card_comment.md"


def test_the_card_says_it_is_accumulating_evidence_and_makes_no_call(
    board, day, tmp_path
):
    """The card denies making a call, in whichever words its state calls for.

    This asserted the manual-only phrasing exactly: "not a pass, an avoid, or
    a no-value call" and "No selection, no lean, no pass and no stake." The
    card already renders a second, allowlisted form — "None of the above is a
    pass, an avoid, or a no-value call" — so the first signed receipt turned
    this test red against a card that was behaving correctly.

    The property is the denial, not the sentence. Both forms deny it; the test
    now accepts either and still refuses a card that denies nothing.
    """
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )
    text = GC.render_card(run)

    assert run.selections == []
    assert run.decision is GC.Decision.NO_SELECTIONS
    assert GC.ACCUMULATING_NOTE in text
    # One of the two denials, matching the policy the card was run under.
    denials = (
        "not a pass, an avoid, or a no-value call",          # manual-only
        "None of the above is a pass, an avoid, or a no-value call",
    )
    assert any(d in text for d in denials), (
        "the card produced no selection and did not say that this is not a "
        "pass, an avoid or a no-value call — which is the sentence that stops "
        "an empty card reading as a judgement"
    )
    if not run.policy.allowlist:
        assert "No selection, no lean, no pass and no stake." in text
        assert "manual-only" in text
    for banned in ("lean", "avoid", "no value", "no-value"):
        # Every mention of one of these words must be inside a denial. A card
        # that says "no value here" has made a call.
        for sentence in text.split("."):
            if banned in sentence.casefold():
                assert any(
                    marker in sentence.casefold()
                    for marker in ("no ", "never", "not ", "is not")
                ), sentence


def test_no_market_reaches_the_card_without_a_receipt_and_no_test_grants_one():
    """`grant()` does not exist, and no test may become one.

    This asserted `mode == MANUAL_ONLY` and `allowlist == {}` — the state the
    repository was in, written as a constant. That is the wrong shape for a
    guard against `grant()`: the moment Cooper signs a receipt the assertion
    becomes false, and the only way to make the suite green is to loosen or
    delete it. A guard whose correct response to a legitimate change is its
    own removal is a guard that will be removed.

    So it holds the property that actually matters instead, and holds it in
    every state. Whatever the policy allowlists, each entry must carry a
    receipt the loader accepted. An allowlist that appears without receipts
    still fails here, which is the thing `grant()` would have done; an
    allowlist that appears WITH them passes, which is Cooper's decision and
    not this file's to refuse.

    `receipt_failures` is the loader's own verdict, not a re-derivation: a
    second opinion computed here could disagree with the one the card obeys,
    and then the card and its test would be guarding different things.
    """
    policy = load_policy()

    assert policy.receipt_failures == {}, (
        "a market is allowlisted whose receipt the loader refused: "
        f"{policy.receipt_failures}"
    )
    if policy.allowlist:
        assert policy.mode != MANUAL_ONLY, (
            "markets are allowlisted while the mode is manual-only, so the "
            "card reads none of them — the file contradicts itself"
        )
    else:
        assert policy.mode == MANUAL_ONLY, (
            "the mode permits reading staging while nothing is allowlisted"
        )
    assert not hasattr(SPP_MODULE, "grant"), "grant() exists on the policy module"


def test_the_empty_card_names_the_bar_that_actually_stopped_the_wagers(
    board, day, tmp_path
):
    """The Selections section asserted the allowlist bar instead of reading it.

    Found by an adversarial verification pass, reproduced here. The paragraph
    that explains an empty card was written as a constant — *"the first bar
    every one of them met is that its market is not allowlisted by a reviewed
    policy"* — while the header above it and the identity table below it are
    both read off the run. With a market allowlisted and every wager stopped
    somewhere later, all three disagreed on the same page: the header read
    `allowlists 1 market(s)`, the identity table read `not allowlisted = 0`,
    and this paragraph still told the reader the missing receipt was the
    reason.

    That is the one reason a card must never invent. It says the lab has not
    been asked a question it has in fact answered, and the reader acts on the
    reason rather than on the table. `_bars_that_stopped_wagers` now reads the
    bars off `result.bar_counts`, the same way `_what_this_is_not_section`
    reads the allowlist off the policy.

    The wagers here are stopped at `NO_OPINION` — the state of this lab with no
    ratings module — behind a policy allowlisting **every** market on the
    board, which is the shortest path to a card whose first bar is not the
    allowlist. The markets are read off the board rather than typed, so a
    fixture that grows a market cannot quietly reintroduce `NOT_APPROVED` and
    make this test pass for the wrong reason.
    """
    everything = a_policy(*sorted(set(board.rows["market"].astype(str))))
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", policy=everything,
    )
    text = GC.render_card(run)
    selections = text.split("## Selections")[1].split("## Exposure")[0]

    assert run.selections == []
    assert run.result.bar_counts.get(Bar.NOT_APPROVED.value, 0) == 0, (
        "This fixture must not be stopped by the allowlist, or it cannot tell "
        "the two paragraphs apart."
    )
    assert run.result.bar_counts.get(Bar.NO_OPINION.value, 0) > 0

    # The bar that actually stopped them is named, with its count.
    assert Bar.NO_OPINION.value in selections
    assert f"{run.result.bar_counts[Bar.NO_OPINION.value]:,} wager(s)" in selections
    # And the bar that did not is not claimed.
    assert "the first bar every one of them met" not in selections.casefold()
    assert "is not allowlisted by a reviewed policy" not in selections
    assert "until Cooper signs an acceptance receipt" not in selections

    # Every invariant sentence survives the rewrite. A card that stopped saying
    # these would have traded one false statement for a missing one.
    assert "No selection, no lean, no pass and no stake." in text
    assert "pass, an avoid, or a no-value call" in text
    assert GC.ACCUMULATING_NOTE in text


def test_the_empty_card_still_names_the_allowlist_when_that_is_the_bar(
    board, day, tmp_path
):
    """The true half of the sentence stays true, and stays on the card.

    The fix above must not be a deletion. With the policy this lab actually
    ships — manual-only — the allowlist **is** the first bar every wager meets,
    and the card must go on saying so in those words, including the sentence
    about the receipt Cooper has not signed.
    """
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", policy=StagingProviderPolicy(),
    )
    text = GC.render_card(run)
    selections = text.split("## Selections")[1].split("## Exposure")[0]
    barred = run.result.bar_counts[Bar.NOT_APPROVED.value]

    assert set(run.result.bar_counts) == {Bar.NOT_APPROVED.value}
    assert "is not allowlisted by a reviewed policy" in selections
    assert f"all {barred:,} of them" in selections
    assert "until Cooper signs an acceptance receipt" in selections
    assert "No selection, no lean, no pass and no stake." in text


def test_the_reasons_on_the_card_are_the_reasons_in_the_identity(
    board, day, tmp_path
):
    """One run, one set of counts, however many places the card prints them.

    The Selections paragraph and the identity table are two renderings of
    `result.bar_counts`, and the defect above was exactly what it looks like
    when one of them is a copy typed by hand instead.
    """
    for policy in (StagingProviderPolicy(), a_policy("moneyline", "spread")):
        run = GC.run_card(
            board, competition=CBB, day=day, card_slot="morning",
            archive_dir=tmp_path / f"archive-{policy.mode}", policy=policy,
        )
        named = dict(GC._bars_that_stopped_wagers(run))

        assert {bar.value: count for bar, count in named.items()} == {
            reason: count for reason, count in run.result.bar_counts.items() if count
        }
        assert sum(named.values()) + len(run.selections) == run.result.priced_wagers


# ---------------------------------------------------------------------------
# The accounting identity
# ---------------------------------------------------------------------------


def test_every_bar_lands_in_exactly_one_bucket():
    """A bar added upstream without a bucket here would vanish from the
    identity, and the identity would still reconcile — which is the worst
    possible failure of an identity."""
    assert set(BAR_ORDER) == set(GC.BAR_BUCKETS)
    assert set(GC.BAR_BUCKETS.values()) <= {
        "no_opinion", "below_threshold", "ambiguous", "gated"
    }


def test_the_identity_reconciles_over_a_real_board(board, day, tmp_path):
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )
    identity = run.identity

    assert identity.reconciles(), identity.summary_line()
    assert identity.priced == run.result.priced_wagers + identity.unparseable
    assert identity.priced > 0


def test_the_two_identities_are_printed_separately_and_both_reconcile(
    board, day, tmp_path
):
    """The provider's outcomes and this slate day's wagers are two populations.

    The fixture carries a `Draw` (which cannot exist in this sport), an unwired
    quarter market and an unreadable price. All three are refused when the
    *response* is read, and they are counted in staging's identity — which is
    over every day the read saw. Folding them into the card's identity, which is
    over one slate day, would put two populations either side of one equals
    sign, and an identity like that reconciles over whichever population
    survived.
    """
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )
    text = GC.render_card(run)

    assert board.counts.refused == 3
    assert board.counts.reconciles(), board.counts.summary_line()
    assert run.identity.reconciles(), run.identity.summary_line()
    assert board.counts.summary_line() in text
    assert run.identity.summary_line() in text
    assert "two identities and they are deliberately not merged" in text
    for reason in ("the market key is not wired", "the price is missing or unreadable"):
        assert reason in text


def test_a_corrupt_row_in_a_staged_file_is_counted_and_never_dropped(
    board, day, tmp_path
):
    """On the offline path the staged file is the input, and `build_wagers` is
    the only guard between it and the card.

    A staged file is data on disk: it can be hand-edited, or written by an
    earlier version of the stager whose vocabulary has since moved. Four things
    stop a row becoming a wager — a market this lab does not wire, a segment
    that is not one of the three, a selection outside the vocabulary, and a
    price that will not read as a number — and every one of them is counted into
    `unparseable`. A row that reached none of them vanished, and a silent drop
    is how a card recommends from a sixth of a slate.
    """
    rows = board.rows.copy()
    corrupt = rows.iloc[[0, 0, 0, 0]].copy().reset_index(drop=True)
    corrupt["american_odds"] = corrupt["american_odds"].astype(object)
    corrupt.loc[0, "market"] = "a_market_this_lab_does_not_wire"
    corrupt.loc[1, "segment"] = "q1"
    corrupt.loc[2, "selection"] = "draw"
    corrupt.loc[3, "american_odds"] = "not a number"
    staged = tmp_path / "staging" / CBB.data_dir_segment / f"{day}_morning.csv"
    staged.parent.mkdir(parents=True, exist_ok=True)
    pd.concat([rows, corrupt], ignore_index=True).to_csv(staged, index=False)

    run = GC.run_card(
        GC.read_staged_board(staged, competition=CBB),
        competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )

    assert run.identity.unparseable == 4, run.identity.summary_line()
    assert run.identity.reconciles(), run.identity.summary_line()
    text = GC.render_card(run)
    for reason in (
        "the market is not one this lab wires",
        "the segment is not one of game, h1 or h2",
        "the selection is outside this lab's vocabulary",
        "the price is missing or unreadable",
    ):
        assert reason in text


def test_an_identity_that_does_not_reconcile_raises_rather_than_warns():
    """It is an error, not a warning. A wager that reached none of the six
    buckets vanished, and a silent drop is how a card recommends from a sixth of
    a slate and reports it as the whole one."""
    result = SelectionResult()
    result.priced_wagers = 10
    result.bar_counts = {Bar.NO_OPINION.value: 3}

    with pytest.raises(ValueError, match="does not reconcile"):
        GC.reconcile(result, unparseable=0)


def test_a_bar_with_no_bucket_is_refused_rather_than_dropped(monkeypatch):
    monkeypatch.delitem(GC.BAR_BUCKETS, Bar.SLATE_CAP)
    result = SelectionResult()

    with pytest.raises(GC.CardError, match="no bucket"):
        GC.reconcile(result, unparseable=0)


# ---------------------------------------------------------------------------
# The tip guard, which runs continuously
# ---------------------------------------------------------------------------


def test_a_started_game_carries_no_stake_and_is_counted(board, day, tmp_path, now):
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", now=lambda: now,
    )

    assert run.tip.games(TipState.STARTED) == 1
    assert run.tip.games(TipState.UPCOMING) >= 1
    frozen = forward_evidence.read_snapshot(run.snapshot_path)
    assert "evt-started" not in set(frozen["event_id"]), (
        "An opinion frozen after tip is not forward evidence."
    )


def test_a_game_that_tips_between_pricing_and_the_card_loses_its_stake(
    board, day, tmp_path, now, monkeypatch
):
    """The guard runs continuously, not once.

    This sport tips games every fifteen minutes for twelve hours and a slate
    takes minutes to fetch, so a game that was upcoming when its price was read
    can have tipped by the time the card renders. The second pass withdraws it,
    **its stake is removed**, and the identity moves it from `bets` to `gated`
    rather than losing it.
    """
    tip = now + timedelta(hours=6)
    moved = {"on": False}
    original = GC.TipGuard.recheck

    def recheck_after_the_tip(self, selections):
        # The clock moves past the tip exactly when the second pass begins,
        # which is the situation the second pass exists for: a slate takes
        # minutes to fetch and a game can tip while the run is still working.
        moved["on"] = True
        return original(self, selections)

    monkeypatch.setattr(GC.TipGuard, "recheck", recheck_after_the_tip)

    def advancing() -> datetime:
        return tip + timedelta(minutes=1) if moved["on"] else now

    run = GC.run_card(
        board,
        competition=CBB,
        day=day,
        card_slot="morning",
        archive_dir=tmp_path / "archive",
        policy=a_policy("moneyline"),
        matchups={"evt-cardable": a_matchup()},
        now=advancing,
    )

    assert run.withdrawn_after_pricing, "Nothing was withdrawn; the clock did not advance."
    assert run.selections == []
    assert run.identity.reconciles(), run.identity.summary_line()
    assert run.identity.gated >= len(run.withdrawn_after_pricing)
    assert "withdrawn after pricing" in GC.render_card(run)


def test_an_unreadable_tip_time_quarantines_exactly_like_a_started_game(now):
    guard = GC.TipGuard(lambda: now)
    wager = Wager(
        key=("k",), event_id="e", slate_date="2027-01-12", commence_time="",
        home_team="A", away_team="B", market="moneyline", segment="game",
        player="", selection="home", line=None, tier="unplaced", quotes=(),
    )

    assert guard.state_for(wager) is TipState.UNCONFIRMED
    assert guard.census.games(TipState.UNCONFIRMED) == 1


# ---------------------------------------------------------------------------
# The freeze
# ---------------------------------------------------------------------------


def test_the_first_opinion_of_the_day_is_never_retroactively_replaced(
    board, day, tmp_path, now
):
    """The morning slot freezes what it can reach; the evening slot adds what it
    could not and re-prices nothing.

    Without that rule two cards a day is two bites at the same apple: the
    evening run would re-price the games the morning run got wrong and the
    ledger would record the better of two guesses.
    """
    archive = tmp_path / "archive"
    GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=archive, now=lambda: now,
    )
    morning = forward_evidence.read_snapshot(
        forward_evidence.snapshot_path(archive, day)
    )
    morning_price = float(
        morning.loc[
            (morning["event_id"] == "evt-cardable") & (morning["market"] == "moneyline")
            & (morning["selection"] == "home"),
            "american_odds",
        ].iloc[0]
    )

    # The evening board: the same game at a very different price, plus a game
    # the morning slot never saw.
    later = board_payloads(now)
    for block in later[0]["bookmakers"][0]["markets"]:
        if block["key"] == "h2h":
            for outcome in block["outcomes"]:
                if outcome["name"] == "Duke Blue Devils":
                    outcome["price"] = -101
    later.append(
        _event(
            "evt-late",
            home="Saint Mary's Gaels",
            away="Pepperdine Waves",
            commence=now + timedelta(hours=9),
            books=[
                _book("draftkings", [{
                    "key": "h2h",
                    "outcomes": [
                        {"name": "Saint Mary's Gaels", "price": -300},
                        {"name": "Pepperdine Waves", "price": 240},
                    ],
                }])
            ],
        )
    )
    GC.run_card(
        GC.board_from_payloads(later, competition=CBB),
        competition=CBB, day=day, card_slot="evening",
        archive_dir=archive, now=lambda: now,
    )
    evening = forward_evidence.read_snapshot(
        forward_evidence.snapshot_path(archive, day)
    )

    kept = float(
        evening.loc[
            (evening["event_id"] == "evt-cardable") & (evening["market"] == "moneyline")
            & (evening["selection"] == "home"),
            "american_odds",
        ].iloc[0]
    )
    assert kept == morning_price, "The evening slot re-priced a morning opinion."
    assert (evening["event_id"] == "evt-cardable").sum() == (
        morning["event_id"] == "evt-cardable"
    ).sum()
    assert "evt-late" in set(evening["event_id"]), (
        "The evening slot must add the games the morning slot could not reach."
    )


def test_the_frozen_price_is_the_best_price_and_not_whichever_book_came_first(
    board, day, tmp_path, now
):
    """Regression, and it pins a caller-side fix for an upstream behaviour.

    `forward_evidence.write_snapshot` dedupes on the selection key, and the
    selection key does not carry the book. Hand it every quote and it keeps
    **whichever row arrived first** — bookmaker order in the provider's
    response, which is an arbitrary book rather than the price the card would
    have taken. `gameday_card._rows_to_freeze` collapses to one row per wager at
    the best price first, which is the same collapse `card_pricing.select`
    makes when it takes the best price last.

    The fixture quotes Kansas at +120 (DraftKings, first) and +150 (FanDuel).
    The frozen row must be +150.
    """
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", now=lambda: now,
    )
    frozen = forward_evidence.read_snapshot(run.snapshot_path)
    away = frozen.loc[
        (frozen["event_id"] == "evt-cardable")
        & (frozen["market"] == "moneyline")
        & (frozen["selection"] == "away")
    ]

    assert len(away) == 1, "One wager freezes one row."
    assert float(away["american_odds"].iloc[0]) == 150.0
    assert away["book"].iloc[0] == "fanduel"


def test_one_unreadable_row_cannot_take_down_the_freeze(board, day, tmp_path, now):
    """Regression. This defect was in this file and a test found it.

    The freeze was handed the board's **raw rows**, and `write_snapshot` keys
    every row it is given through the injected `key_for` — where
    `selection.selection_key` *raises* on a segment outside the three it knows.
    So a single malformed row in a staged file (an older stager's vocabulary, a
    human edit) crashed the freeze: the one step in this pipeline that cannot be
    re-made afterwards, brought down by a row `build_wagers` had already refused
    and counted.

    The fix is to build the frozen frame from the wagers rather than from the
    frame, so only rows that survived a guard can reach it.
    """
    rows = board.rows.copy()
    poison = rows.iloc[[0]].copy()
    poison["segment"] = "q1"
    poison["market"] = "a_market_this_lab_does_not_wire"
    staged = tmp_path / "staging" / CBB.data_dir_segment / f"{day}_morning.csv"
    staged.parent.mkdir(parents=True, exist_ok=True)
    pd.concat([rows, poison], ignore_index=True).to_csv(staged, index=False)

    run = GC.run_card(
        GC.read_staged_board(staged, competition=CBB),
        competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", now=lambda: now,
    )
    frozen = forward_evidence.read_snapshot(run.snapshot_path)

    assert len(frozen) > 0, "The freeze produced nothing."
    assert "q1" not in set(frozen["segment"].astype(str))
    assert run.identity.unparseable == 1
    assert run.identity.reconciles()


def test_a_row_for_another_slate_day_is_never_frozen_under_this_one(
    board, day, tmp_path, now
):
    """The bulk endpoint returns every upcoming game. A row for tomorrow frozen
    under today's date carries tomorrow's slate date in its own key, so it would
    look unfrozen tomorrow and be priced twice."""
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", now=lambda: now,
    )
    frozen = forward_evidence.read_snapshot(run.snapshot_path)

    assert "evt-tomorrow" not in set(frozen["event_id"])
    assert run.rows_off_this_slate > 0
    assert "belong to a slate day" in GC.render_card(run)


def test_a_run_that_freezes_nothing_still_leaves_a_record_that_it_ran(day, tmp_path):
    """"The pipeline had no opinion tonight" and "the pipeline did not run
    tonight" must never look the same."""
    empty = GC.board_from_payloads([], competition=CBB)
    run = GC.run_card(
        empty, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )

    assert forward_evidence.snapshot_path(tmp_path / "archive", day).is_file()
    assert run.decision is GC.Decision.NO_SLATE


# ---------------------------------------------------------------------------
# "No basketball tonight" has to be falsifiable
# ---------------------------------------------------------------------------
#
# The test above states the invariant — "had no opinion" and "did not run" must
# never look the same — and then checks the one half of it the code got right.
# There is a third state it does not name: the pipeline ran, the provider
# answered 200 with an empty list, and 59 games tipped anyway. Until the cached
# schedule was consulted that state was indistinguishable from Christmas Eve,
# the run was green, `degraded=false` was published, and the backup trigger
# stood down on the strength of it.
#
# 2027-02-13 carries 59 games in the tracked schedule fixture and 2026-12-24
# carries none, so both directions are measured against the same real corpus
# rather than against a frame written to make a point.

A_NIGHT_WITH_GAMES = "2027-02-13"
A_NIGHT_WITH_NONE = "2026-12-24"
A_NIGHT_OF_ONLY_NON_D1 = "2026-12-27"


def _empty_board_run(day, *, raw_dir, tmp_path):
    empty = GC.board_from_payloads([], competition=CBB)
    placement = GC.place_games(empty, competition=CBB, day=day, raw_dir=raw_dir)
    return GC.run_card(
        empty, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", placement=placement,
    )


def test_an_empty_board_on_a_night_the_schedule_has_games_is_degraded(
    fixture_raw_dir, tmp_path
):
    """The night this guard exists for: a provider that answers 200 with `[]`.

    Nothing raises, so none of `board.degraded`'s four append sites fires, and
    every artefact of the night says the lab had nothing to say. The schedule
    is the one number on the card that does not come from the price provider,
    and it says otherwise.
    """
    run = _empty_board_run(A_NIGHT_WITH_GAMES, raw_dir=fixture_raw_dir, tmp_path=tmp_path)

    assert run.placement.games_scheduled == 59
    assert run.is_degraded, (
        "an empty board on a 59-game night published degraded=false, which is "
        "what the backup trigger reads before standing down"
    )
    assert "59 game(s)" in run.schedule_contradiction
    # The flag is useless if the card cannot say why. `degraded_reasons` is the
    # single list the renderer reads; before it existed this section rendered
    # empty for any degradation that was not a provider exception.
    assert run.schedule_contradiction in run.degraded_reasons
    assert "59 game(s)" in GC.render_comment(run)


def test_a_night_the_schedule_says_is_empty_is_not_degraded(fixture_raw_dir, tmp_path):
    """The other direction, and the one that keeps the guard honest.

    A guard that fires on every quiet night is a guard that gets switched off in
    January. 2026-12-24 has no games in the tracked schedule, and an empty board
    on it is the truth.
    """
    run = _empty_board_run(A_NIGHT_WITH_NONE, raw_dir=fixture_raw_dir, tmp_path=tmp_path)

    assert run.placement.games_scheduled == 0
    assert not run.schedule_contradiction
    assert not run.is_degraded
    assert run.decision is GC.Decision.NO_SLATE


def test_a_night_of_only_non_division_one_visitors_is_not_degraded(
    fixture_raw_dir, tmp_path
):
    """No book prices a D-I host against NAIA, D-II or D-III opposition.

    2026-12-27 holds one such game in the tracked schedule and nothing else
    (four in the live one). Counting it made both card runs that day publish
    `degraded=true` over a board that was complete (decision 137).
    """
    run = _empty_board_run(
        A_NIGHT_OF_ONLY_NON_D1, raw_dir=fixture_raw_dir, tmp_path=tmp_path
    )

    assert run.placement.games_scheduled == 0, (
        "a game against a non-D-I school was counted as one the board "
        "should have priced"
    )
    assert not run.schedule_contradiction
    assert not run.is_degraded
    assert run.decision is GC.Decision.NO_SLATE


@pytest.mark.parametrize(
    "day, raw_dir_name",
    [
        # No schedule cached at all: `place_games` returns before it could count.
        (A_NIGHT_WITH_GAMES, "empty"),
        # Schedules cached, but NOT for the season being played. This is the
        # path through `games_the_schedule_lists` itself, and the one a first
        # mutation run showed was never exercised: the case above returns early
        # and so proves nothing about the function's own absent-season branch.
        ("2028-01-15", "fixtures"),
    ],
)
def test_an_uncached_schedule_neither_contradicts_an_empty_board_nor_vouches_for_it(
    day, raw_dir_name, fixture_raw_dir, tmp_path
):
    """`None` is a stated absence and never a zero.

    A lab that cannot check must say so rather than pass. Reporting zero games
    when the schedule was simply not on disk would silently vouch for every
    empty board — the failure this guard was written to end, re-entering
    through the one door left open.
    """
    raw_dir = tmp_path if raw_dir_name == "empty" else fixture_raw_dir
    run = _empty_board_run(day, raw_dir=raw_dir, tmp_path=tmp_path)

    assert run.placement.games_scheduled is None, (
        "an absent schedule reported a number, so a night with no cached "
        "schedule now looks exactly like a night with no games"
    )
    assert not run.schedule_contradiction
    assert not run.is_degraded


def test_a_postponed_game_is_not_a_game_the_board_failed_to_price(
    fixture_raw_dir, tmp_path
):
    """Counting a postponement would manufacture a contradiction on a fine night.

    2026-01-26 carries 15 fixtures in the tracked schedule and five of them were
    postponed or cancelled, so a board that priced the ten played games is
    complete. A count that ignored status would call that night degraded every
    time, and a guard that cries wolf in January is a guard somebody turns off.
    """
    board = GC.board_from_payloads([], competition=CBB)
    placement = GC.place_games(
        board, competition=CBB, day="2026-01-26", raw_dir=fixture_raw_dir
    )

    assert placement.games_scheduled == 10, (
        "the five postponed and cancelled fixtures on this date were counted as "
        "games the board should have priced"
    )


# ---------------------------------------------------------------------------
# The model seam, and the November prior
# ---------------------------------------------------------------------------


def test_every_market_on_a_game_is_read_off_one_distribution(board, day, tmp_path):
    """One game, one object. The football lab priced its featured spread from
    one model and its alternate ladder from a normal approximation to it, and
    shipped a ladder whose −6.5 was better value than its −7.5."""
    wagers, _, _ = _wagers_for(board, day)
    probabilities, census = GC.opinions_for(
        wagers, {"evt-cardable": a_matchup()}, day=day
    )
    by_market = {
        (w.market, w.selection): probabilities[w.key]
        for w in wagers
        if w.key in probabilities
    }

    assert by_market, "Nothing priced; the seam to distributions.py is not wired."
    home = by_market[("moneyline", "home")]
    away = by_market[("moneyline", "away")]
    # A full game cannot end level, so the two sides are complementary — which
    # is the property that stops a card taking both sides of one game.
    assert home + away == pytest.approx(1.0, abs=1e-9)
    # The spread reads the same diagonal as the moneyline.
    assert by_market[("spread", "home")] < home
    assert census.push_mass[
        next(w.key for w in wagers if w.market == "spread" and w.selection == "home")
    ] > 0.0


def test_a_novembers_price_without_a_recorded_prior_weight_is_refused(board, tmp_path):
    """Cooper's rule, enforced rather than only printed: a November number must
    never be presentable as a February one. A blank prior weight is not zero —
    zero is the substantive claim that none of the price came from the prior."""
    november = "2026-11-17"
    wagers, _, _ = _wagers_for(board, november, force_day=True)

    without, census = GC.opinions_for(
        wagers, {"evt-cardable": a_matchup(prior_weight=None)}, day=november
    )
    with_it, _ = GC.opinions_for(
        wagers, {"evt-cardable": a_matchup(prior_weight=0.4)}, day=november
    )

    assert without == {}
    assert any("records no prior weight" in r for r in census.declined)
    assert with_it, "A price that records its prior weight is priceable."


def test_the_prior_weight_reaches_the_frozen_row_and_the_card(board, day, tmp_path, now):
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
        matchups={"evt-cardable": a_matchup(prior_weight=0.37)},
        now=lambda: now,
    )
    frozen = forward_evidence.read_snapshot(run.snapshot_path)
    priced = frozen.loc[frozen["event_id"] == "evt-cardable", "prior_weight"].dropna()

    assert len(priced) > 0
    assert float(priced.iloc[0]) == pytest.approx(0.37)


def test_an_unknown_venue_quarantines_the_game_rather_than_defaulting_to_neutral(
    board, day
):
    """A game mislabelled neutral is a multi-point error applied to every market
    on it. Venue has three values in this sport and not two."""
    wagers, _, _ = _wagers_for(board, day)

    probabilities, census = GC.opinions_for(
        wagers, {"evt-cardable": a_matchup(venue_state="unknown")}, day=day
    )

    assert probabilities == {}
    assert any("venue state is unknown" in reason for reason in census.declined)


def test_a_matchup_that_says_nothing_about_being_priceable_is_not_priced(board, day):
    """Ambiguity falls on the not-a-play side, always. A matchup carrying
    `priceable=None` has not said it is priceable, and reading a missing answer
    as yes is the one direction no gate here resolves in."""
    wagers, _, _ = _wagers_for(board, day)

    probabilities, census = GC.opinions_for(
        wagers, {"evt-cardable": a_matchup(priceable=None)}, day=day
    )

    assert probabilities == {}
    assert any("refuses to price" in reason for reason in census.declined)


def test_a_distribution_that_refuses_a_segment_is_counted_not_crashed(day, tmp_path, now):
    """A market whose joint cannot be built is a counted absence, never an
    exception out of the card.

    The live example until 2026-11-16 was the **second half**:
    `distributions.build` refused its own second-half joint, because a half
    settled including overtime can still end level and the invariant read it as
    a full game that cannot. That was corrected upstream (decision 105,
    `tests/test_second_half_prices.py`). This test asserts only the property
    this module owns — whatever refuses, the card survives it and says so.
    """
    tip = now + timedelta(hours=6)
    payload = _event(
        "evt-halves",
        home="Duke Blue Devils",
        away="Kansas Jayhawks",
        commence=tip,
        books=[
            _book("draftkings", [
                {"key": "h2h_h2", "outcomes": [
                    {"name": "Duke Blue Devils", "price": -120},
                    {"name": "Kansas Jayhawks", "price": 100}]},
            ])
        ],
    )
    halves = GC.board_from_payloads([payload], competition=CBB)

    run = GC.run_card(
        halves, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
        matchups={"evt-halves": a_matchup()}, now=lambda: now,
    )

    assert run.identity.reconciles(), run.identity.summary_line()
    assert run.opinions.wagers == 2
    assert run.opinions.priced == 2 or any(
        "distribution" in reason for reason in run.opinions.declined
    ), run.opinions.declined
    # Either way the price itself is frozen: it is evidence, and reachability
    # and closing-line movement are measured from it later.
    assert len(forward_evidence.read_snapshot(run.snapshot_path)) == 2


def test_a_matchup_the_ratings_module_refuses_to_price_is_not_priced(board, day):
    """Graph connectivity is an identifiability problem, not a nuisance. An
    unpriced game is an honest output."""
    wagers, _, _ = _wagers_for(board, day)

    probabilities, census = GC.opinions_for(
        wagers,
        {"evt-cardable": a_matchup(priceable=False, unpriceable_reason="disconnected")},
        day=day,
    )

    assert probabilities == {}
    assert any("refuses to price" in reason for reason in census.declined)


def test_with_no_ratings_handed_every_wager_is_no_opinion_and_says_WHICH_absence(
    board, day, tmp_path
):
    """`no opinion` is not a probability of zero and it is not the model
    declining to find value — and the card must say which absence it is.

    This test used to assert the card said *"`models/ratings.py` is not
    written"*, and that assertion is the reason the falsehood outlived the fact
    it rested on. The pin was written on 2026-09-01, when the module really was
    absent; the module arrived on 2026-09-03 and nothing re-read the sentence
    against the tree. **A test that pins a sentence pins its truth as well**,
    and a green build over a published falsehood is worse than no test, because
    it is evidence to the next reader that somebody checked. This one now
    asserts the card names the absence it can actually SEE — no rating was
    handed to it — and that the claim about the module is gone. See
    `gameday_card.NO_RATING_ON_THIS_SLATE`.
    """
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", policy=a_policy("moneyline"),
    )
    card = GC.render_card(run)

    assert run.opinions.priced == 0
    assert run.identity.no_opinion > 0
    assert GC.NO_RATING_ON_THIS_SLATE in card
    assert "is not written" not in card, (
        "the card may not explain its own silence with a claim about a file it "
        "cannot see. `models/ratings.py` is written and this function is "
        f"handed its answer, never the module itself.\n{card}"
    )


def test_an_event_that_did_not_join_is_not_blamed_on_an_unwritten_module(board, day):
    """A board event that joins to no game, explained by a sentence that was
    false — and false on a card that was pricing the rest of the same board.

    `card_matchups.attach_game_ids` leaves `game_id` null when the provider's
    two school names resolve to no hoopR team, or resolve and name no game on
    the schedule that day; `model_prices` then drops the row before the model
    is called, so the slate comes back holding every OTHER event and not this
    one. The card said *"no rating exists for this game — `models/ratings.py`
    is not written, so the model was never asked"*, and in the row below it, on
    the same run, *"the ratings module refuses to price this matchup"*. One
    card, two rows, flatly contradicting each other, and the reader sent to the
    one place the fault was not.

    That matters most on the first board of a season, which is the board this
    lab has been built for and has never seen: a join that fails uniformly is a
    smaller sample and one that fails on the low-major half is a biased one —
    20.5% of provider names unresolved, 46.7% of the misses low-major, before
    `providers/team_names.variants()` closed it. A reader who is told the model
    does not exist does not go and look at the join.
    """
    wagers, _, _ = _wagers_for(board, day)
    unjoined = [w for w in wagers if w.event_id == "evt-started"]
    assert unjoined, "the fixture must carry a second event on this slate day"

    probabilities, census = GC.opinions_for(
        wagers, {"evt-cardable": a_matchup()}, day=day
    )

    assert census.priced > 0, (
        "the point of this test is a card that PRICED part of its board while "
        "explaining the rest of it away"
    )
    assert not any(w.key in probabilities for w in unjoined)
    said = [reason for reason in census.declined if "no rating exists" in reason]
    assert len(said) == 1, said
    assert "did not join to a game the model was asked about" in said[0]
    assert "is not written" not in said[0], said[0]
    assert "`models/ratings.py`" not in said[0], said[0]
    # The count is read off the slate the model returned, not typed here, and it
    # is on the page because it is the proof the reader needs: a model that
    # answered about a game cannot be a model that was never written.
    assert "answered about 1 other game(s) on this slate" in said[0], said[0]


def test_the_unjoined_events_are_ONE_row_on_the_card_however_many_wagers(
    board, day, tmp_path, now
):
    """Grouped, never one line per wager, and it must reach the rendered card.

    `OpinionCensus` groups by sentence for the reason its docstring gives — 35
    markets over a 200-game slate is seventeen thousand copies of one sentence,
    and noise on a card is how the line that matters gets skipped. The join
    sentence is therefore identical for every wager on every unjoined event of
    a run: the count it carries is a property of the RUN (how many games the
    model answered about), never of the wager, so a fifty-game board that joins
    none of its events still renders as one row.

    This asserts the rendered markdown and not only the census, because stdout
    is not the card: `CardMatchups.summary_line()` has carried the true
    diagnosis all along and `scripts/run_gameday_card.py` prints it to the
    terminal, while the file that reaches the card feed and Cooper's Drive
    carried no join census at all.
    """
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
        matchups={"evt-cardable": a_matchup()}, now=lambda: now,
    )
    card = GC.render_card(run)
    needle = "did not join to a game the model was asked about"

    declined = sum(
        count for reason, count in run.opinions.declined.items() if needle in reason
    )
    assert declined > 1, "the fixture must decline more than one wager for this"
    assert card.count(needle) == 1, (
        f"{declined} wagers, and the card must carry one line about them:\n{card}"
    )
    assert "is not written" not in card, card


def test_a_ratings_refusal_does_not_put_a_raw_hoopR_team_id_on_the_card(board, day):
    """One refusal, one row — not one row per team, keyed by an integer.

    `ratings.Connectivity.connects` spells its first refusal with hoopR's own
    integer key in it: *"team 12 has played no countable game this season"*. In
    November that is the refusal nearly every game gets, so the grouped census
    degenerates into one row per TEAM — a measured 50-game board put 50
    near-identical rows into a 153-line card, differing only in a number no
    reader of a card can look up. `scripts/fit_ratings.refusal_families` groups
    the same sentences for the FIT report and nothing did it for the card.

    The refusal here is the real one, produced by the real `connects` rather
    than retyped: a sentence this test invented would pin this test's spelling
    and not the model's, and the day the model's wording moved the card would
    go back to one row per team with every assertion still green.
    """
    import numpy as np

    from cbb_betting_lab.models import ratings as R

    nothing_played = R.Connectivity(
        index={}, component_of={}, component_sizes={},
        resistance=np.zeros((0, 0)), games=0,
    )
    joined, duke = nothing_played.connects(2509, 2305)
    _, gonzaga = nothing_played.connects(2250, 239)
    assert not joined and "2509" in duke and "2250" in gonzaga, (duke, gonzaga)

    wagers, _, _ = _wagers_for(board, day)
    probabilities, census = GC.opinions_for(
        wagers,
        {
            "evt-cardable": a_matchup(
                priceable=False, unpriceable_reason=duke,
                home_team_id=2509, away_team_id=2305,
            ),
            "evt-started": a_matchup(
                priceable=False, unpriceable_reason=gonzaga,
                home_team_id=2250, away_team_id=239,
            ),
        },
        day=day,
    )

    assert probabilities == {}
    refusals = [r for r in census.declined if "refuses to price" in r]
    assert len(refusals) == 1, refusals
    assert census.declined[refusals[0]] == len(wagers)
    assert "has played no countable game this season" in refusals[0]
    for raw in ("2509", "2250", "2305", "239"):
        assert raw not in refusals[0], refusals[0]


def test_a_player_prop_is_priced_frozen_and_settled_but_never_selected(day):
    """The exact analogue of the NHL lab's goalie saves. It is not a pass, an
    avoid or a no-value call."""
    from cbb_betting_lab.gates import Availability, availability_note

    note = availability_note(Availability.NO_REPORT)

    assert "cannot produce a selection" in note
    assert note in GC.render_card(
        GC.CardRun(
            competition=CBB, slate_date=day, card_slot="morning", generated_at="",
            board=GC.board_from_payloads([], competition=CBB),
            policy=StagingProviderPolicy(), placement=GC.Placement(),
            opinions=GC.OpinionCensus(), result=SelectionResult(),
            identity=GC.reconcile(SelectionResult(), unparseable=0),
            tip=GC.TipCensus(),
        )
    )


# ---------------------------------------------------------------------------
# Correlation and exposure
# ---------------------------------------------------------------------------


def test_one_game_is_one_position_and_the_edges_are_never_summed(
    board, day, tmp_path, now
):
    """Spread, moneyline, team total and game total on one game are one event
    seen four ways. The card reports exposure per game and per slate and never
    prints a sum."""
    run = GC.run_card(
        board,
        competition=CBB,
        day=day,
        card_slot="morning",
        archive_dir=tmp_path / "archive",
        policy=a_policy("moneyline", "spread", "total_points", "team_total"),
        matchups={"evt-cardable": a_matchup()},
        now=lambda: now,
    )
    text = GC.render_card(run)

    assert len(run.selections) <= 1, "One game may carry one position."
    assert run.result.exposure.per_game_cap == 1
    if run.result.bar_counts.get(Bar.CORRELATED_GAME.value):
        assert "a position is already taken on this game" in text
    edges = [float(s["edge"]) for s in run.selections]
    if len(edges) > 1:
        assert f"{sum(edges):+.2%}" not in text
    for banned in ("total edge", "combined edge", "sum of the edges"):
        assert banned not in text.casefold()


def test_the_exposure_caps_are_declared_in_advance_and_printed(board, day, tmp_path):
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )

    assert "the cap is 1 per game and 20 per slate" in GC.render_card(run)


# ---------------------------------------------------------------------------
# Zero email
# ---------------------------------------------------------------------------


def test_the_card_comment_mentions_nobody(board, day, tmp_path):
    """An `@mention` overrides an ignored repository subscription, so one
    without the other does nothing. The workflow greps for this and fails the
    run; this catches it one step earlier."""
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )

    assert GC.mentions_nobody(GC.render_comment(run))
    assert GC.mentions_nobody(GC.render_card(run))


def test_a_comment_that_would_email_cooper_is_refused_rather_than_scrubbed():
    """Refused, because removing the `@` would mean altering a name and this lab
    does not alter names. The freeze has already happened by then."""
    with pytest.raises(GC.CardWouldEmail, match="@cooperross399"):
        GC.guard_mentions_nobody("Ready for review by @cooperross399.")

    assert GC.guard_mentions_nobody("An e-mail address is not a mention: a@b.com")


def test_the_renderers_mention_regex_is_the_workflows_own():
    workflow = (
        REPO / ".github" / "workflows" / "cbb-gameday-refresh.yml"
    ).read_text(encoding="utf-8")

    assert GC._MENTION.pattern in workflow, (
        "The renderer and the workflow must refuse the same strings. A "
        "renderer that is laxer than the grep publishes a card the workflow "
        "then fails on, with the mention already written to disk."
    )


# ---------------------------------------------------------------------------
# Rehearsal
# ---------------------------------------------------------------------------


def test_a_rehearsal_labels_itself_and_cannot_reach_the_card_feed(
    board, day, tmp_path, capsys, no_network, no_credential,
    fixture_raw_dir, fixture_processed_dir,
):
    """It writes to its own archive, which the workflow neither restores nor
    publishes, and its decision word is its own so a rehearsal's outcome can
    never be read as a card's."""
    staged = stage_to_disk(board, tmp_path, day)
    archive = tmp_path / "archive"
    status = run_script(
        "--card-slot", "evening",
        "--slate-date", day,
        "--rehearsal",
        "--staged-board", str(staged),
        "--archive-dir", str(archive),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(fixture_raw_dir),
        "--processed-dir", str(fixture_processed_dir),
    )
    out = capsys.readouterr().out
    card = (tmp_path / "outputs" / "cbb_gameday_card.md").read_text(encoding="utf-8")

    assert status == 0, out
    assert card.startswith(f"# {GC.REHEARSAL_LABEL}")
    assert out.rstrip().endswith(f"decision={GC.Decision.REHEARSAL.value}")
    assert not (archive / forward_evidence.SNAPSHOT_DIRNAME).exists(), (
        "A rehearsal wrote into the archive the workflow publishes."
    )
    assert (
        archive / GC.REHEARSAL_ARCHIVE_SEGMENT / day
        / forward_evidence.SNAPSHOT_DIRNAME / f"{day}.csv"
    ).is_file()


@pytest.mark.parametrize(
    "when,extra",
    [
        # Backwards: the snapshot's name would say its opinions were frozen
        # before results that already existed.
        ("2020-01-01", ("--live",)),
        ("2020-01-01", ()),
        # Forwards, which is worse and does not need a credential: the snapshot
        # is still standing when that day arrives, so the real run appends
        # nothing for those wagers and the first opinion of the night is one
        # taken before anybody knew who was playing.
        ("2099-01-01", ()),
    ],
)
def test_any_day_but_today_is_refused_without_rehearsal(
    when, extra, tmp_path, capsys, no_network, no_credential
):
    """Refused before anything is fetched, read or frozen, in both directions."""
    status = run_script(
        *extra,
        "--card-slot", "morning",
        "--slate-date", when,
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(tmp_path / "raw"),
    )
    captured = capsys.readouterr()

    assert status == 2
    assert f"Refusing to card {when}" in captured.err
    assert captured.out.rstrip().endswith(f"decision={GC.Decision.REFUSED.value}")
    assert not (tmp_path / "archive").exists()


# ---------------------------------------------------------------------------
# The credit cap and the quota
# ---------------------------------------------------------------------------


class FakeResponse:
    def __init__(self, payload, headers):
        self.status_code = 200
        self._payload = payload
        self.headers = headers

    def json(self):
        return self._payload


class FakeProvider:
    """Enough of `OddsApiProvider` to drive the script without a socket."""

    remaining = "10"

    def __init__(self, competition, **kwargs):
        self.competition = competition
        self.regions = odds_api.DEFAULT_REGIONS
        self.calls: list[str] = []

    def quota(self):
        self.calls.append("quota")
        return {"x-requests-remaining": self.remaining}

    def list_events(self):
        self.calls.append("list_events")
        return []

    def fetch_bulk(self, markets, *, spend, credit_cap):
        self.calls.append("fetch_bulk")
        return []

    def fetch_event_odds(self, event_id, markets, *, spend, credit_cap):
        self.calls.append("fetch_event_odds")
        return {}


def test_the_live_path_runs_end_to_end_against_a_provider_that_answers(
    payloads_for_today, today, tmp_path, monkeypatch, capsys, no_network, no_credential,
    fixture_raw_dir, fixture_processed_dir,
):
    """The path the workflow actually takes, with the socket layer closed.

    The offline `--staged-board` path proves the card can be rendered; this
    proves the branch that *reaches for the provider* also reaches the freeze —
    quota check, bulk call, per-event stage, staging write, gates, snapshot,
    card. A live path that only ever runs on a game day is a path that debuts
    in production.
    """
    payloads = payloads_for_today

    class AnsweringProvider(FakeProvider):
        remaining = "5000000"

        def list_events(self):
            self.calls.append("list_events")
            return [
                {k: v for k, v in event.items() if k != "bookmakers"}
                for event in payloads
            ]

        def fetch_bulk(self, markets, *, spend, credit_cap):
            self.calls.append("fetch_bulk")
            spend.record({"x-requests-last": "6"}, fallback=6)
            return payloads

        def fetch_event_odds(self, event_id, markets, *, spend, credit_cap):
            self.calls.append("fetch_event_odds")
            spend.record({"x-requests-last": "0"}, fallback=0)
            return {}

    monkeypatch.setattr(odds_api, "OddsApiProvider", AnsweringProvider)
    status = run_script_as_of(today,
        "--live",
        "--card-slot", "morning",
        "--credit-cap", "40000",
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--staging-dir", str(tmp_path / "staging"),
        "--raw-dir", str(fixture_raw_dir),
        "--processed-dir", str(fixture_processed_dir),
    )
    out = capsys.readouterr().out

    assert status == 0, out
    assert out.rstrip().endswith(f"decision={GC.Decision.NO_SELECTIONS.value}")
    assert (tmp_path / "outputs" / "cbb_gameday_card.md").is_file()
    # Every book's quote reaches staging, which the card cannot read; the freeze
    # keeps one row per wager at the best price.
    staged = list((tmp_path / "staging").rglob("*.csv"))
    assert staged, "The board was not staged."
    assert len(pd.read_csv(staged[0])) > len(
        forward_evidence.read_snapshot(
            forward_evidence.snapshot_path(tmp_path / "archive", today)
        )
    )


def test_a_run_that_starts_with_less_quota_than_its_cap_refuses(
    tmp_path, monkeypatch, capsys, no_network, no_credential
):
    """Refusing loses a night. Starting short freezes the games the run happened
    to reach — and in this sport the fetch works in tip order, so a starved run
    keeps the early games and drops the late ones, which is the West Coast,
    low-major end of the board this lab was built to look at.

    Since 2026-11-11 a balance under the daily cap is compared with tonight's
    own bound before refusing; this balance is under both (an empty slate's
    bound is the bulk call, three markets by two regions)."""

    class ShortProvider(FakeProvider):
        remaining = "3"

    monkeypatch.setattr(odds_api, "OddsApiProvider", ShortProvider)
    status = run_script(
        "--live",
        "--card-slot", "morning",
        "--credit-cap", "40000",
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(tmp_path / "raw"),
    )
    captured = capsys.readouterr()

    assert status == 1
    assert "Refusing to start" in captured.err
    assert captured.out.rstrip().endswith(f"decision={GC.Decision.REFUSED.value}")
    assert not (tmp_path / "archive").exists()


def test_a_balance_under_the_daily_cap_but_over_tonights_bound_runs_capped_at_the_bound(
    tmp_path, monkeypatch, capsys, no_network, no_credential
):
    """Cooper, 2026-11-11: 39,164 credits against the 40,000 daily cap refused
    a slate whose own bound was a few thousand. A balance under the daily cap
    is compared with the slate's pessimistic bound, and the run is capped at
    that bound so the per-event stage fits whole or not at all."""
    seen: dict[str, int] = {}

    class TightProvider(FakeProvider):
        remaining = "39164"

        def fetch_bulk(self, markets, *, spend, credit_cap):
            seen["cap"] = credit_cap
            return super().fetch_bulk(markets, spend=spend, credit_cap=credit_cap)

    monkeypatch.setattr(odds_api, "OddsApiProvider", TightProvider)
    run_script(
        "--live",
        "--card-slot", "morning",
        "--credit-cap", "40000",
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(tmp_path / "raw"),
        "--staging-dir", str(tmp_path / "staging"),
    )
    captured = capsys.readouterr()

    assert "Refusing to start" not in captured.err
    assert "Tonight's pessimistic bound is 6 credits" in captured.out
    assert seen.get("cap") == 6, "The run was not capped at tonight's bound."


def test_the_cap_is_charged_from_the_measured_header_not_the_estimate(now):
    """The NHL lab capped a run at 200,000 and spent 289,984 by estimating from
    markets asked rather than markets returned, while its test asserted the cap
    could not be breached."""
    seen: list[dict] = []

    def requester(url, *, params, timeout):
        seen.append(dict(params))
        if url.endswith("/events"):
            return FakeResponse([], {})
        return FakeResponse(board_payloads(now), {"x-requests-last": "417"})

    provider = odds_api.OddsApiProvider(
        CBB, environment={"CBB_ODDS_API_KEY": "x" * 20}, requester=requester
    )
    board = GC.fetch_board(
        provider, competition=CBB, credit_cap=40_000, day="2027-01-12"
    )

    assert board.spend.credits_spent == 417
    assert board.spend.credits_estimated == 6, (
        "The pessimistic bound is three markets by two regions; the charge is "
        "the header. Both are kept so the gap between them is readable."
    )


def test_the_per_event_stage_is_skipped_whole_rather_than_truncated(now):
    """A stage stopped partway through leaves a tip-ordered prefix, and a
    starved fetch and an unquoted market look identical in a coverage report."""

    def requester(url, *, params, timeout):
        if url.endswith("/events"):
            return FakeResponse(
                [
                    {
                        "id": "evt-cardable",
                        "commence_time": _iso(now + timedelta(hours=6)),
                        "home_team": "Duke Blue Devils",
                        "away_team": "Kansas Jayhawks",
                    }
                ],
                {},
            )
        return FakeResponse(board_payloads(now), {"x-requests-last": "6"})

    provider = odds_api.OddsApiProvider(
        CBB, environment={"CBB_ODDS_API_KEY": "x" * 20}, requester=requester
    )
    board = GC.fetch_board(
        provider, competition=CBB, credit_cap=10, day="2027-01-12"
    )

    assert board.per_event_asked is False
    assert board.per_event_complete is True
    assert any("not asked for" in note for note in board.notes)
    assert any("says nothing about whether those markets are quoted" in n for n in board.notes)


def test_an_incomplete_per_event_stage_is_staged_but_never_frozen(
    board, day, tmp_path, now
):
    """The rows were paid for and they are evidence; they are not a stratum.
    A tip-ordered prefix written into the ledger is a biased subset wearing the
    name of a night."""
    board.per_event_complete = False
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", now=lambda: now,
    )
    frozen = forward_evidence.read_snapshot(run.snapshot_path)

    assert set(frozen["market"]) <= GC.BULK_MARKETS
    assert "team_total" in set(board.rows["market"]), (
        "The fixture must carry a per-event market for this test to mean "
        "anything."
    )
    assert "team_total" not in set(frozen["market"])


def test_the_frozen_columns_are_a_subset_of_the_staged_ones_by_name():
    """Named, never sliced off somebody else's tuple. A positional slice
    silently freezes the wrong field the day that tuple is reordered, and a
    snapshot is the one artefact here that cannot be rebuilt."""
    assert set(GC.FROZEN_COLUMNS) < set(staging.STAGED_COLUMNS)
    assert "provider_key" not in GC.FROZEN_COLUMNS
    assert set(GC.FROZEN_COLUMNS) <= set(forward_evidence.SNAPSHOT_COLUMNS) | {
        "slate_date"
    }, (
        "Every frozen column must be one the snapshot carries; `slate_date` is "
        "the exception, and only because the snapshot names its day in the "
        "filename and in `snapshot_date`."
    )


def test_the_bulk_markets_are_derived_from_the_registry():
    """Never named here. A market list written twice drifts, and the direction
    a drifted copy goes is not the conservative one."""
    assert GC.BULK_MARKETS == {"moneyline", "spread", "total_points"}
    assert "team_total" not in GC.BULK_MARKETS, (
        "`team_totals` is not a bulk-safe key; asking for it there makes the "
        "provider refuse the whole request with a 422 that names nothing."
    )


# ---------------------------------------------------------------------------
# Placement
# ---------------------------------------------------------------------------


def test_a_missing_schedule_cache_leaves_every_game_unplaced_and_says_so(
    board, day, tmp_path
):
    """Degrades rather than empties. An unstratified number is never reported as
    a Division I headline."""
    placement = GC.place_games(board, competition=CBB, day=day, raw_dir=tmp_path)

    assert placement.tiers == {}
    assert "unplaced" in placement.summary_line()
    assert "No cached schedule" in placement.note


def test_tiers_come_from_seasons_strictly_before_the_one_being_priced(fixture_raw_dir):
    """A team's tier in November 2026 is what its 2025-26 non-conference record
    said, not what its 2026-27 record will say. Over the tracked schedule
    fixtures (2024-25, 2025-26, 2026-27), so it runs in CI rather than
    skipping there."""
    placement = GC.place_games(
        GC.board_from_payloads([], competition=CBB),
        competition=CBB, day="2027-01-12", raw_dir=fixture_raw_dir,
    )

    assert placement.table is not None
    assert placement.seasons_used
    assert max(placement.seasons_used) < 2027, (
        "Tiering off the season being priced leaks its own results into the "
        "stratum every game lands in."
    )


def test_a_placed_game_carries_its_tier_into_the_frozen_row(board, day, tmp_path, now):
    placement = GC.Placement(tiers={"evt-cardable": Tier.LOW_MAJOR})
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", placement=placement, now=lambda: now,
    )
    frozen = forward_evidence.read_snapshot(run.snapshot_path)

    assert set(frozen.loc[frozen["event_id"] == "evt-cardable", "tier"]) == {
        Tier.LOW_MAJOR.value
    }


# ---------------------------------------------------------------------------
# `Selections changed`
# ---------------------------------------------------------------------------


def test_the_changed_marker_does_not_fire_when_there_is_nothing_to_compare(
    board, day, tmp_path
):
    """A notification that fires when nothing happened stops being read long
    before it stops being sent."""
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )
    text = GC.render_card(run)

    assert run.selections_changed is None
    assert GC.SELECTIONS_CHANGED not in text
    assert "nothing is claimed about whether the selections changed" in text


def test_the_changed_marker_fires_only_on_a_change(board, day, tmp_path):
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", previous_fingerprint="deadbeefdeadbeef",
    )
    same = GC.run_card(
        board, competition=CBB, day=day, card_slot="evening",
        archive_dir=tmp_path / "archive", previous_fingerprint=run.fingerprint,
    )

    assert GC.SELECTIONS_CHANGED in GC.render_card(run)
    assert GC.SELECTIONS_CHANGED not in GC.render_card(same)


def test_the_run_records_its_fingerprint_for_the_next_run(
    board_for_today, today, tmp_path, capsys, no_network, no_credential,
    fixture_raw_dir, fixture_processed_dir,
):
    day = today
    staged = stage_to_disk(board_for_today, tmp_path, day)
    run_script_as_of(today,
        "--card-slot", "morning",
        "--staged-board", str(staged),
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(fixture_raw_dir),
        "--processed-dir", str(fixture_processed_dir),
    )
    capsys.readouterr()
    state = json.loads(
        (tmp_path / "outputs" / "cbb_card_state.json").read_text(encoding="utf-8")
    )

    assert state["slate_date"] == day
    assert state["card_slot"] == "morning"
    assert len(state["fingerprint"]) == 16


def _fingerprint_reader():
    """`_read_previous_fingerprint`, imported without running the script.

    `run_name` is deliberately not `__main__`, so the module's own entry guard
    does not fire and no card is rendered by the import.
    """
    return runpy.run_path(str(SCRIPT))["_read_previous_fingerprint"]


def test_a_state_file_from_another_day_or_slot_is_not_a_card_to_compare_against(
    tmp_path,
):
    """Regression. `_write_state` recorded the day and the slot; the reader
    ignored them.

    Found by an adversarial verification pass. The card renders the comparison
    as *"since the last card for this slate day"*, and the reader took the
    fingerprint out of whatever state file was on disk. Today that is inert —
    `data/outputs/` is rebuilt from an empty checkout every CI run, so the file
    is never there — but the module docstring proposes carrying it forward on
    `card-feed` as "two lines in the workflow and nothing here". On the day
    those two lines land, the morning card would have been compared against
    last night's evening card and today's against yesterday's, and
    `Selections changed` would have fired on a day boundary rather than on a
    change. That is the one failure this marker cannot survive: the run where
    the selection genuinely moved looks exactly like the four hundred before it.

    A rehearsal's state is refused too, for the reason a rehearsal is never
    published: it is not a card, and a real run must not report a change
    against one.
    """
    read = _fingerprint_reader()
    state = tmp_path / "cbb_card_state.json"

    def write(**overrides) -> None:
        payload = {
            "slate_date": "2027-01-12",
            "card_slot": "morning",
            "fingerprint": "abcdef0123456789",
            "decision": "no-selections",
            "generated_at": "2027-01-12T09:00:00Z",
        }
        payload.update(overrides)
        state.write_text(json.dumps(payload), encoding="utf-8")

    write()
    assert read(state, day="2027-01-12", card_slot="morning") == "abcdef0123456789"

    # The three that must read as "nothing to compare against".
    assert read(state, day="2027-01-13", card_slot="morning") == ""
    assert read(state, day="2027-01-12", card_slot="evening") == ""
    write(decision="rehearsal")
    assert read(state, day="2027-01-12", card_slot="morning") == ""

    # And the pre-existing failure modes still fail closed rather than raising.
    state.write_text("not json at all", encoding="utf-8")
    assert read(state, day="2027-01-12", card_slot="morning") == ""
    assert read(tmp_path / "absent.json", day="2027-01-12", card_slot="morning") == ""


def test_a_second_run_of_the_same_slot_compares_against_the_first(
    board_for_today, today, tmp_path, capsys, no_network, no_credential,
    fixture_raw_dir, fixture_processed_dir,
):
    """The check above must not have turned the comparison off altogether.

    Same day, same slot, same board: the second run finds the first run's state
    file, compares against it, and says the selections are unchanged rather
    than saying it had nothing to compare against.
    """
    staged = stage_to_disk(board_for_today, tmp_path, today)
    argv = (
        "--card-slot", "morning",
        "--staged-board", str(staged),
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(fixture_raw_dir),
        "--processed-dir", str(fixture_processed_dir),
    )
    run_script_as_of(today, *argv)
    run_script_as_of(today, *argv)
    capsys.readouterr()
    text = (tmp_path / "outputs" / "cbb_gameday_card.md").read_text(encoding="utf-8")

    assert "nothing is claimed about whether the selections changed" not in text
    assert "unchanged since the last card for this slate day" in text
    assert GC.SELECTIONS_CHANGED not in text


# ---------------------------------------------------------------------------
# The entry point passes the model's opinion — the wire that was missing
# ---------------------------------------------------------------------------

#: A slate day inside the tracked real-data sample: 15 of its 400 games tipped
#: on it, so a board built from the schedule's own spellings joins to games the
#: model can be asked about. Fixed rather than computed so a change in the
#: sample that removed the day fails here, in words, rather than passing on an
#: empty board.
FIXTURE_DAY = "2026-02-07"


def _board_from_the_schedule(day: str, *, games: int = 4) -> GC.Board:
    """A board for `day`, naming the schedule's own teams, tipping that day."""
    from conftest import schedule_fixture

    schedule = pd.read_parquet(schedule_fixture(season_for_slate_date(day)))
    on_day = schedule[schedule["game_date"].astype(str) == day].head(games)
    assert len(on_day) == games, f"the schedule fixture has fewer than {games} games on {day}"
    tip = datetime.fromisoformat(f"{day}T19:00:00").replace(tzinfo=CBB.timezone)
    payloads = [
        _event(
            f"evt-{int(row['id'])}",
            home=str(row["home_display_name"]),
            away=str(row["away_display_name"]),
            commence=tip.astimezone(timezone.utc),
            books=[
                _book("draftkings", [
                    {"key": "h2h", "outcomes": [
                        {"name": str(row["home_display_name"]), "price": -140},
                        {"name": str(row["away_display_name"]), "price": 120},
                    ]},
                    {"key": "spreads", "outcomes": [
                        {"name": str(row["home_display_name"]), "price": -110, "point": -3.5},
                        {"name": str(row["away_display_name"]), "price": -110, "point": 3.5},
                    ]},
                ]),
            ],
        )
        for _, row in on_day.iterrows()
    ]
    return GC.board_from_payloads(payloads, competition=CBB)


def _capture_run_card(monkeypatch) -> dict:
    """Wrap the real `run_card` and record the keyword arguments it was given."""
    seen: dict = {}
    original = GC.run_card

    def recording(board, **kwargs):
        seen.update(kwargs)
        return original(board, **kwargs)

    monkeypatch.setattr(GC, "run_card", recording)
    return seen


def test_the_entry_point_passes_the_models_opinion_to_the_card(
    tmp_path, monkeypatch, capsys, no_network, no_credential,
    fixture_raw_dir, fixture_processed_dir,
):
    """`run_card(matchups=...)` is a keyword the script never passed.

    `run_card` defaults `matchups` to None, so for the whole of the build the
    production card would have priced no opinion on any game, all season, and
    read as healthy while doing it. Asserted on the call rather than on the
    prose: the kwarg reaches `run_card` carrying a non-empty mapping keyed by
    the board's event ids, built from the tracked real-data sample through the
    same seam the price backtest prices through.

    Since the player seam landed the kwarg is a `slate.SlateModel` rather than
    the bare dict, and the team half is read off it here. Every assertion below
    is the one it always made, plus one it could not: that the container also
    says what happened to the **player** half, so a card carrying no prop
    opinion says which absence that is instead of saying nothing.
    """
    board = _board_from_the_schedule(FIXTURE_DAY)
    staged = stage_to_disk(board, tmp_path, FIXTURE_DAY)
    seen = _capture_run_card(monkeypatch)
    status = run_script(
        "--card-slot", "morning",
        "--rehearsal", "--slate-date", FIXTURE_DAY,
        "--staged-board", str(staged),
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(fixture_raw_dir),
        "--processed-dir", str(fixture_processed_dir),
    )
    out = capsys.readouterr().out

    assert status == 0, out
    assert "matchups" in seen, "run_card was called without the matchups keyword"
    passed = seen["matchups"]
    assert isinstance(passed, slate.SlateModel), (
        f"the entry point passed {type(passed).__name__}; `opinions_for` reads "
        "the player half off this object and a bare dict would make every prop "
        "read `no opinion` for the wrong reason"
    )
    assert passed.day == FIXTURE_DAY, "a slate carried across days is defect 13"
    matchups = passed.matchups
    assert isinstance(matchups, Mapping) and len(matchups) > 0, (
        f"the entry point passed {passed!r}; the model was never asked"
    )
    # The player half answered too, and said which absence it is rather than
    # being silent — a silence is what a wiring fault looks like from outside.
    assert passed.players == {}
    assert passed.player_absence_reason, (
        "the container carries no projection and no sentence saying why"
    )
    assert set(matchups) <= set(board.rows["event_id"].astype(str)), (
        "a matchup was passed for an event that is not on the board"
    )
    assert set(matchups) == set(board.rows["event_id"].astype(str)), (
        f"{len(board.rows['event_id'].unique())} events on the board, "
        f"{len(matchups)} matchup(s) built — every schedule-named game must join"
    )
    # The card SAYS what the model was asked and what it answered, with the
    # sample it was fitted on, and the history stops strictly before the day.
    assert f"asked about {len(matchups)} event(s) on {FIXTURE_DAY}" in out
    assert f"strictly before {FIXTURE_DAY}" in out
    assert "through 2026-02-0" in out and f"through {FIXTURE_DAY}" not in out


def test_a_model_the_card_cannot_supply_refuses_instead_of_pricing_without_it(
    tmp_path, monkeypatch, capsys, no_network, no_credential,
    fixture_raw_dir, fixture_processed_dir,
):
    """The seam refuses rather than under-supplying, and the card refuses with it.

    `price_backtest.call_model` used to filter its arguments by the callee's
    signature, so a model declaring a parameter this caller does not build was
    called without it and never told. A player-prop model would have priced
    every prop off an absent frame and the card would have printed the result
    like any other day's. The model here is stood in for the shipped one
    through the same attribute `resolve_model` reads.
    """
    from cbb_betting_lab.models import ratings

    def matchups_for(
        *, day, history, prices, player_games, competition=None, raw_dir=None
    ):
        raise AssertionError("the card called a model it could not supply")

    monkeypatch.setattr(ratings, "matchups_for", matchups_for)
    board = _board_from_the_schedule(FIXTURE_DAY)
    staged = stage_to_disk(board, tmp_path, FIXTURE_DAY)
    seen = _capture_run_card(monkeypatch)

    status = run_script(
        "--card-slot", "morning",
        "--rehearsal", "--slate-date", FIXTURE_DAY,
        "--staged-board", str(staged),
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(fixture_raw_dir),
        "--processed-dir", str(fixture_processed_dir),
    )
    captured = capsys.readouterr()

    assert status == 2
    assert captured.out.rstrip().endswith(f"decision={GC.Decision.REFUSED.value}")
    assert "::error::" in captured.err
    assert "player_games" in captured.err, "the refusal must name the parameter"
    assert "matchups_for_card" in captured.err, "and the caller that could not build it"
    assert not seen, "the card was built from a model that was never supplied"
    assert not (tmp_path / "outputs" / "cbb_gameday_card.md").exists()


def test_the_entry_point_refuses_when_the_processed_tables_are_absent(
    tmp_path, monkeypatch, capsys, no_network, no_credential, fixture_raw_dir,
):
    """No table, no opinion — and the card says so as a refusal.

    A card with no opinion on anything is indistinguishable from a card whose
    model was never asked. Rather than publishing that ambiguity as a night of
    evidence, the run prints `::error::` and `decision=refused`, freezes nothing,
    and never reaches `run_card`.
    """
    board = _board_from_the_schedule(FIXTURE_DAY)
    staged = stage_to_disk(board, tmp_path, FIXTURE_DAY)
    empty = tmp_path / "processed"
    empty.mkdir()
    seen = _capture_run_card(monkeypatch)
    status = run_script(
        "--card-slot", "morning",
        "--rehearsal", "--slate-date", FIXTURE_DAY,
        "--staged-board", str(staged),
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(fixture_raw_dir),
        "--processed-dir", str(empty),
    )
    captured = capsys.readouterr()

    assert status == 2
    assert captured.out.rstrip().endswith(f"decision={GC.Decision.REFUSED.value}")
    assert "::error::" in captured.err
    assert "cbb_team_games.csv" in captured.err and "build_datasets" in captured.err
    assert "Nothing was priced" in captured.err
    assert not seen, "run_card was reached with no table to price from"
    assert not (tmp_path / "archive").exists(), "a refusal froze something"
    assert not (tmp_path / "outputs" / "cbb_gameday_card.md").exists()


def test_the_entry_point_refuses_when_the_schedule_is_absent(
    tmp_path, monkeypatch, capsys, no_network, no_credential, fixture_processed_dir,
):
    """The other input the model cannot do without: with no cached schedule no
    event can be joined to a game, so the model cannot be asked about any."""
    board = _board_from_the_schedule(FIXTURE_DAY)
    staged = stage_to_disk(board, tmp_path, FIXTURE_DAY)
    seen = _capture_run_card(monkeypatch)
    status = run_script(
        "--card-slot", "morning",
        "--rehearsal", "--slate-date", FIXTURE_DAY,
        "--staged-board", str(staged),
        "--archive-dir", str(tmp_path / "archive"),
        "--output-dir", str(tmp_path / "outputs"),
        "--raw-dir", str(tmp_path / "raw"),
        "--processed-dir", str(fixture_processed_dir),
    )
    captured = capsys.readouterr()

    assert status == 2
    assert captured.out.rstrip().endswith(f"decision={GC.Decision.REFUSED.value}")
    assert "::error::" in captured.err and "No cached schedule" in captured.err
    assert not seen


def test_the_cards_history_is_cut_by_the_same_rule_as_the_backtests(
    fixture_raw_dir, fixture_processed_dir,
):
    """One definition of "strictly earlier", shared, and it excludes the day."""
    from cbb_betting_lab.reports import card_matchups
    from cbb_betting_lab.reports import price_backtest as PB

    board = _board_from_the_schedule(FIXTURE_DAY)
    built = card_matchups.matchups_for_card(
        board.rows, competition=CBB, day=FIXTURE_DAY,
        processed_dir=fixture_processed_dir, raw_dir=fixture_raw_dir,
    )
    team_games = pd.read_csv(fixture_processed_dir / "cbb_team_games.csv", low_memory=False)
    expected = PB.history_before(team_games, FIXTURE_DAY)

    assert built.history_rows == len(expected) > 0
    assert built.priced_through < FIXTURE_DAY
    assert (team_games["slate_date"].astype(str) == FIXTURE_DAY).any(), (
        "the sample has no games on the fixture day, so the cut is not being tested"
    )
    assert built.model == PB.DEFAULT_MODEL
    for event_id, matchup in built.matchups.items():
        assert getattr(matchup, "as_of", FIXTURE_DAY) == FIXTURE_DAY, event_id


# ---------------------------------------------------------------------------
# The tip guard's margin is the lead every measured number rests on
# ---------------------------------------------------------------------------


def _board_tipping_in(now: datetime, minutes: int) -> GC.Board:
    tip = now + timedelta(minutes=minutes)
    payload = _event(
        "evt-lead",
        home="Duke Blue Devils",
        away="Kansas Jayhawks",
        commence=tip,
        books=[
            _book("draftkings", [
                {"key": "h2h", "outcomes": [
                    {"name": "Duke Blue Devils", "price": -140},
                    {"name": "Kansas Jayhawks", "price": 120},
                ]},
            ]),
        ],
    )
    return GC.board_from_payloads([payload], competition=CBB)


def test_a_game_tipping_inside_the_measured_lead_is_not_selectable(tmp_path, now):
    """59 minutes out is inside T-60, the lead the store was bought at.

    The guard used to read 15 minutes while `schedule_contract.CARD_LEAD_MINUTES`
    read 60 and was cited only in docstrings — so a game tipping in 16-59
    minutes could be selected at a price the measurement never covered. With an
    allowlisted market and a matchup the model prices, the wager reaches the
    tip bar and is stopped there, its stake removed, and the card says what
    `imminent` means in the lead's own number.
    """
    from cbb_betting_lab.schedule_contract import CARD_LEAD_MINUTES
    from cbb_betting_lab.season import slate_date

    board = _board_tipping_in(now, 59)
    day = slate_date(board.rows["commence_time"].iloc[0], CBB)
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", policy=a_policy("moneyline"),
        matchups={"evt-lead": a_matchup()}, now=lambda: now,
    )

    assert run.selections == []
    assert run.tip.games(TipState.IMMINENT) == 1
    assert run.tip.games(TipState.UPCOMING) == 0
    assert run.identity.reconciles(), run.identity.summary_line()
    assert run.identity.gated >= 1
    assert run.snapshot_path is None or "evt-lead" not in set(
        forward_evidence.read_snapshot(run.snapshot_path)["event_id"]
    ), "an opinion inside the lead was frozen as forward evidence"
    card = GC.render_card(run)
    assert f"inside {CARD_LEAD_MINUTES} minutes of the run" in card
    assert f"T-{CARD_LEAD_MINUTES} lead the historical store was bought at" in card
    assert "carries no stake" in card


def test_a_game_tipping_just_outside_the_measured_lead_is_upcoming(tmp_path, now):
    """61 minutes out clears the lead and the same wager reaches the later bars."""
    from cbb_betting_lab.season import slate_date

    board = _board_tipping_in(now, 61)
    day = slate_date(board.rows["commence_time"].iloc[0], CBB)
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", policy=a_policy("moneyline"),
        matchups={"evt-lead": a_matchup()}, now=lambda: now,
    )

    assert run.tip.games(TipState.UPCOMING) == 1
    assert run.tip.games(TipState.IMMINENT) == 0
    assert run.identity.reconciles(), run.identity.summary_line()
    frozen = forward_evidence.read_snapshot(run.snapshot_path)
    assert "evt-lead" in set(frozen["event_id"]), "an upcoming game was not frozen"


# ---------------------------------------------------------------------------
# Helpers used above
# ---------------------------------------------------------------------------


def _wagers_for(board: GC.Board, day: str, *, force_day: bool = False):
    """The wagers a card would price, built through the one keying function."""
    from cbb_betting_lab.reports.card_pricing import build_wagers, default_key_for

    rows = board.rows
    if force_day:
        rows = rows.assign(slate_date=day)
    else:
        rows = rows.loc[rows["slate_date"].astype(str) == str(day)]
    return build_wagers(
        rows.reset_index(drop=True),
        competition=CBB,
        key_for=default_key_for(CBB),
    )


def test_the_card_never_claims_the_RUN_was_healthy():
    """The card is one step of a workflow and cannot see the others.

    Found by dispatching the real thing: a comment reading *"This run was
    clean."* was published beside a `latest_status.json` reading
    `"degraded": "true"`, both from the same run. The feed refresh before this
    step had failed and settlement after it had failed; neither is visible from
    inside the card.

    The brief's rule is that ONE step decides, so the summary, the status file
    and the publish guard cannot disagree. A second opinion rendered here is
    not a second check — it is a disagreement the reader has to arbitrate, and
    the reader is a scheduled task that copies the text verbatim.
    """
    from cbb_betting_lab.reports import gameday_card as GC

    source = Path(GC.__file__).read_text(encoding="utf-8")
    for claim in ("This run was clean", "this run was clean"):
        assert claim not in source, (
            "The card asserts the run's health. It can only speak for the card."
        )


def test_a_market_refused_by_name_is_refused_by_name_on_the_card():
    """Not "no probability exists yet" — that describes a wiring absence.

    `_player_decline` asked only whether the model was asked, whether the name
    resolved and whether the athlete was priceable, so a `player_first_basket`
    wager on a well-evidenced athlete fell through to the *no engine* bucket
    and the card printed "no probability exists for this line yet ... not a
    pass, an avoid or a no-value call". Every word of that is true of a market
    waiting on `player_distributions.py` and false of one the design refuses
    permanently and in specific words.

    The branch is asked FIRST, before anything about the athlete, because the
    refusal is a statement about the market and holds whatever his evidence
    looks like — which is why this test can pass `None` as the model.
    """
    from cbb_betting_lab.models import player_census as PC
    from cbb_betting_lab.models import player_rates as PR

    assert PR.MARKETS_REFUSED_BY_NAME, "no market is refused by name any more"
    for market, reason in PR.MARKETS_REFUSED_BY_NAME.items():
        wager = SimpleNamespace(
            market=market, event_id="e1", player="Some Player", selection="over"
        )
        bucket, said = GC._player_decline(None, wager)
        assert bucket == PC.BUCKET_REFUSED_BY_NAME, (
            f"the card files {market} in the {bucket!r} bucket of design 10's "
            "pre-grading identity. A market refused by name has its own bucket "
            "and is never priced, never given a verdict and never called a "
            "pass, an avoid or a no-value call."
        )
        assert said == reason, (
            f"the card declines {market} with {said[:90]!r}, which is not the "
            "model's refusal. A market refused before the run must never be "
            "declined as a missing engine."
        )
        assert "no probability exists for this line yet" not in said


def test_a_staged_board_does_not_claim_its_per_event_stage_finished(tmp_path):
    """A truncated staged file and a complete one are the same file, shorter.

    `Board.per_event_complete` defaults True and `read_staged_board` never set
    it, so replaying a board written by a run the credit cap stopped partway
    froze the ladder/half/prop PREFIX that flag exists to withhold — the early
    tips kept and the late ones dropped, which in this sport is the West Coast,
    low-major end of the board. `STAGED_COLUMNS` carries no completeness
    marker, so the file cannot say; ambiguity falls on the not-frozen side.
    """
    from cbb_betting_lab.providers.staging import STAGED_COLUMNS

    rows = []
    for market, selection, line in (
        ("moneyline", "home", ""),
        ("alternate_spread", "home", -7.5),
    ):
        rows.append(
            {
                "event_id": "E1", "commence_time": "2027-01-05T23:00Z",
                "slate_date": "2027-01-05", "home_team": "Duke Blue Devils",
                "away_team": "Kansas Jayhawks", "market": market,
                "segment": "game", "player": "", "selection": selection,
                "line": line, "american_odds": -110, "book": "draftkings",
                "provider_key": "the_odds_api:cbb",
            }
        )
    frame = pd.DataFrame(rows)[list(STAGED_COLUMNS)]
    target = tmp_path / "2027-01-05_morning.csv"
    frame.to_csv(target, index=False, lineterminator="\n")

    board = GC.read_staged_board(target, competition=CBB)
    assert board.per_event_complete is False, (
        "a staged board claimed its per-event stage finished. It cannot know "
        "that, and the permissive default freezes a biased prefix as a night."
    )
    # And the bulk markets are unaffected: they arrive in one call and are
    # complete or absent, so a featured-market rehearsal still works.
    assert "moneyline" in set(board.rows["market"])


def test_the_card_says_what_the_model_was_asked_and_what_joined(day, tmp_path, board):
    """The one number that explains a quiet card, on the card.

    `card_matchups.summary_line()` carries the join census — events asked,
    events that resolved to a scheduled game, events that named no game that
    day, spellings that did not resolve — and it went to stdout only. On a
    scheduled run that is a CI log nobody opens, so a card reporting "0
    priceable" looked the same whether the model was asked about games it could
    not place or was never asked at all. Those are different faults with
    different repairs.

    It renders BEFORE the opinion census because it explains it.
    """
    census = (
        "Model `ratings` asked about 50 event(s) on 2027-01-12: 12 resolved to "
        "a scheduled game, 38 named no game on the schedule that day, 4 "
        "name(s) did not resolve."
    )
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive", matchup_census=census,
    )
    card = GC.render_card(run)

    assert census in card, "the join census reached stdout and not the card"
    assert card.index(census) < card.index(run.opinions.summary_line()), (
        "the join census renders after the opinion census it exists to explain"
    )


def test_a_card_given_no_join_census_says_nothing_rather_than_an_empty_line(
    day, tmp_path, board
):
    """Absence is silence, not a blank. A caller that cannot supply the census
    — every direct `run_card` in this suite — must not make the card grow an
    empty paragraph where a measurement belongs."""
    run = GC.run_card(
        board, competition=CBB, day=day, card_slot="morning",
        archive_dir=tmp_path / "archive",
    )
    card = GC.render_card(run)

    assert "## What the model said\n\n\n" not in card
    assert "resolved to a scheduled game" not in card, (
        "a card with no join census still grew the census's own phrasing"
    )


# ---------------------------------------------------------------------------
# The ACCOUNT's balance during a live card, which is not this run's cap
#
# The card had the free pre-flight and no in-run breaker. The cap machinery
# cannot see an emptied account at all: `fetch_event_odds` does not fail, it
# returns a payload with no bookmakers in it, `events_asked_per_event` keeps
# climbing, `per_event_complete` stays True, and the silence is frozen into the
# ledger as a night on which no book hung those markets.
# ---------------------------------------------------------------------------


def _slate_of(now, count: int) -> list[dict]:
    return [
        {
            "id": f"evt-{i}",
            "commence_time": _iso(now + timedelta(hours=6)),
            "home_team": "Duke Blue Devils",
            "away_team": "Kansas Jayhawks",
        }
        for i in range(count)
    ]


def _balance_driven_provider(now, balances, *, events=4, regions=None):
    """A provider whose per-event responses report a falling account balance.

    The slate listing is free and carries no headers, so the first billed
    response is the bulk call and every one after it is a per-event odds call.

    `regions` is settable because the floor is `keys x regions` and a fixture
    that never varies the region count cannot tell the two factors apart.
    """
    state = {"billed": 0}

    def requester(url, *, params, timeout):
        if url.endswith("/events"):
            return FakeResponse(_slate_of(now, events), {})
        index = min(state["billed"], len(balances) - 1)
        state["billed"] += 1
        headers = {"x-requests-last": "1"}
        balance = balances[index]
        if balance is not None:
            headers["x-requests-remaining"] = str(balance)
        return FakeResponse(board_payloads(now), headers)

    kwargs = {} if regions is None else {"regions": regions}
    return odds_api.OddsApiProvider(
        CBB, environment={"CBB_ODDS_API_KEY": "x" * 20}, requester=requester, **kwargs
    ), state


def test_the_card_stops_the_per_event_stage_when_the_account_empties(now):
    """The breaker the card did not have.

    The bulk response reports a healthy balance, so the stage starts; the first
    per-event response reports the account below the floor and the stage stops
    at once. Everything after it would have been answered with an empty payload
    and staged as a market nobody hung.
    """
    provider, state = _balance_driven_provider(now, [5_000_000, 2], events=4)
    board = GC.fetch_board(
        provider, competition=CBB, credit_cap=1_000_000, day="2027-01-12"
    )

    assert board.stopped_on_quota is True
    assert board.per_event_complete is False, (
        "an exhausted account left the stage marked complete, so its rows are "
        "eligible to be frozen into the ledger as a night's coverage"
    )
    assert board.events_asked_per_event == 1
    assert state["billed"] == 2, (
        "the card kept asking for prices after the account had been measured "
        "below its floor"
    )
    assert any("STOPPED ON QUOTA" in reason for reason in board.degraded)
    assert any(
        "may be read as a market not being quoted tonight" in reason
        for reason in board.degraded
    )


def test_a_healthy_balance_leaves_the_card_stage_complete(now):
    """THE CONTROL. Same slate, same payloads; only the reported balance
    differs. Without it a breaker wired to fire on every run would pass the
    test above while quietly costing the lab every night's ladders."""
    provider, state = _balance_driven_provider(now, [5_000_000], events=4)
    board = GC.fetch_board(
        provider, competition=CBB, credit_cap=1_000_000, day="2027-01-12"
    )

    assert board.stopped_on_quota is False
    assert board.per_event_complete is True
    assert board.events_asked_per_event == 4
    assert board.quota_watched_throughout is True
    assert not board.degraded


def test_the_card_floor_is_derived_from_the_widest_request_not_invented(now):
    """`max(per-event keys, bulk keys) x regions` — the largest single request
    this fetch can make, so the breaker trips while the request in flight could
    still have been answered whole.

    EACH TERM IS SEPARATELY OBSERVABLE, WHICH THE PREVIOUS VERSION OF THIS TEST
    COULD NOT CLAIM. It ran the default tiers, where `per_event_provider_keys`
    returns 48 keys against the bulk call's 3, so `max` never decided anything
    and the whole of it could be deleted: mutating the module to
    `len(per_event_keys) * regions` left all 81 tests in this file green. That
    is the card's copy of the defect already recorded for the historical floor
    — a fixture whose values make two terms of a formula indistinguishable
    tests neither.

    So the floor is read twice, once from each side of the `max`, with a
    different region count each time:

      * `--market-tiers 1` is one per-event key (`team_totals`) against three
        bulk keys, so the BULK side decides. Under the mutant the floor would
        be 3 rather than 9 — and with a tier selection that yields no per-event
        keys at all it would be **0**, which is `remaining >= 0` for every
        balance the provider can report: a breaker that can never fire.
      * the default tiers are 48 per-event keys against the same three, so the
        PER-EVENT side decides and a floor taken from the bulk keys alone would
        be 6 rather than 96.

    Both are pinned as literals, and the region count differs between them so
    `x regions` cannot be confused with either key count.
    """
    narrow, _ = _balance_driven_provider(
        now, [5_000_000], events=1, regions="us,us2,uk"
    )
    board = GC.fetch_board(
        narrow, competition=CBB, credit_cap=1_000_000, day="2027-01-12",
        market_tiers=(1,),
    )
    assert len(GC.per_event_provider_keys(tiers=(1,))) == 1, (
        "tier 1 no longer has exactly one per-event key, so this fixture no "
        "longer puts the bulk side of the max on top. Re-pick the tiers."
    )
    assert board.quota_floor == 9, (
        f"the floor is {board.quota_floor}, not max(per-event 1, bulk 3) x 3 "
        "regions. A floor read from the per-event keys alone is 3 here, and 0 "
        "for a tier selection with no per-event keys at all — a breaker that "
        "never fires."
    )
    assert board.quota_floor != 1 * 3, (
        "the floor dropped the max and took the per-event keys, so the widest "
        "request this fetch makes — the bulk call — can be billed in full "
        "below the floor"
    )
    assert board.quota_floor != max(1, 3), "the region count was not applied"

    wide, _ = _balance_driven_provider(now, [5_000_000], events=1, regions="us,us2")
    board = GC.fetch_board(
        wide, competition=CBB, credit_cap=1_000_000, day="2027-01-12",
    )
    assert len(GC.per_event_provider_keys(tiers=(1, 2, 3))) == 48, (
        "the default tiers no longer hold 48 per-event keys; re-pin the literal"
    )
    assert board.quota_floor == 96, (
        f"the floor is {board.quota_floor}, not max(per-event 48, bulk 3) x 2 "
        "regions"
    )
    assert board.quota_floor != 3 * 2, (
        "the floor was taken from the bulk keys alone, so a per-event request "
        "sixteen times wider than the floor can be billed below it"
    )
    assert board.quota_floor > 0, "a floor of zero is a breaker that never fires"


def test_a_card_whose_balance_was_never_reported_says_so(now):
    """The absence of a stop is not a measurement. A run whose responses never
    carried `x-requests-remaining` had a breaker with nothing to compare, and
    every empty market in it could be an empty account."""
    provider, _ = _balance_driven_provider(now, [None], events=2)
    board = GC.fetch_board(
        provider, competition=CBB, credit_cap=1_000_000, day="2027-01-12"
    )

    assert board.quota_ever_reported is False
    assert board.stopped_on_quota is False
    assert board.per_event_complete is True, (
        "an unreported balance is not a reason to withhold a complete stage; "
        "it is a reason to say the balance was not watched"
    )
    assert board.quota_watched_throughout is False


def test_a_balance_reported_once_does_not_arm_the_cards_breaker_for_ever(now):
    """The sticky-field defect at the third site. One header on the bulk
    response used to stay in `Spend.quota_remaining` for the whole card, so the
    breaker compared that same figure against its floor after every later
    response while the account drained."""
    provider, _ = _balance_driven_provider(now, [5_000_000, None], events=4)
    board = GC.fetch_board(
        provider, competition=CBB, credit_cap=1_000_000, day="2027-01-12"
    )

    assert board.quota_ever_reported is True
    assert board.quota_unwatched_responses > 0, (
        "the breaker reported itself as armed for responses on which the "
        "provider told it nothing"
    )
    assert board.quota_watched_throughout is False


def test_the_card_never_opens_the_per_event_stage_on_an_empty_account(now):
    """The other check, isolated. The BULK response — the first billed one — is
    the one that measures the account below the floor, so the per-event stage
    is never entered at all and a stop here can only have come from the check
    that stands between the bulk call and the loop."""
    provider, state = _balance_driven_provider(now, [2], events=4)
    board = GC.fetch_board(
        provider, competition=CBB, credit_cap=1_000_000, day="2027-01-12"
    )

    assert board.stopped_on_quota is True
    assert board.per_event_asked is False
    assert board.events_asked_per_event == 0
    assert state["billed"] == 1, (
        "the card opened the per-event stage after the bulk response had "
        "already measured the account below its floor"
    )
    assert any("before the per-event stage" in r for r in board.degraded)


def test_the_card_says_when_its_balance_was_never_watched(now, day, tmp_path):
    """THE NOTICE GOES ON THE CARD, not only into a Board field.

    The absence of a stop is not a measurement, and a reader of the card cannot
    see `board.quota_ever_reported`. A run whose responses never carried
    `x-requests-remaining` had a breaker with nothing to compare, so no empty
    market in it is established as a market nobody hung — and the card has to
    say that where coverage is reported, not in a run record.
    """
    blind, _ = _balance_driven_provider(now, [None], events=2)
    watched, _ = _balance_driven_provider(now, [5_000_000], events=2)

    blind_board = GC.fetch_board(
        blind, competition=CBB, credit_cap=1_000_000, day="2027-01-12"
    )
    watched_board = GC.fetch_board(
        watched, competition=CBB, credit_cap=1_000_000, day="2027-01-12"
    )

    def card_of(board_):
        return GC.render_card(
            GC.run_card(
                board_, competition=CBB, day=day, card_slot="morning",
                archive_dir=tmp_path / str(id(board_)),
            )
        )

    blind_text = card_of(blind_board)
    watched_text = card_of(watched_board)

    assert "had nothing to watch" in blind_text, (
        "the card reports its coverage without saying that nothing measured "
        "the account's balance, so an empty market reads as a market nobody "
        "hung rather than as possibly an empty wallet"
    )
    assert "no absence below is established" in blind_text.lower()
    # The control, on the same fixture with one thing changed: a watched run
    # must NOT carry the notice, or the sentence is decoration rather than a
    # statement about this run.
    assert "had nothing to watch" not in watched_text


def test_a_trust_table_pulls_the_edge_bar_to_the_market_and_says_so(
    board, day, tmp_path, now
):
    """`models/trust.py` on the card: at zero trust the edge bar reads the
    de-vigged market, which carries no edge, so nothing the model alone would
    have selected survives; the freeze still holds the model's own number, and
    the card prints the weights it used."""
    from cbb_betting_lab.models import trust

    kwargs = dict(
        competition=CBB, day=day, card_slot="morning",
        policy=a_policy("moneyline", "spread", "total_points", "team_total"),
        matchups={"evt-cardable": a_matchup()}, now=lambda: now,
    )
    untrusted = GC.run_card(board, archive_dir=tmp_path / "a", **kwargs)
    table = trust.TrustTable(day=day, by_tier={})
    trusted = GC.run_card(board, archive_dir=tmp_path / "b", trust=table, **kwargs)

    assert untrusted.selections, "the fixture must select something for this test to mean anything"
    assert trusted.selections == []
    assert trusted.snapshot_rows_offered == untrusted.snapshot_rows_offered
    assert "Trust in the model against the price" in GC.render_card(trusted)
    assert "Trust in the model against the price" not in GC.render_card(untrusted)


def test_every_no_opinion_the_identity_counts_is_explained_on_the_card(board, day, tmp_path, now):
    """2026-11-09's card counted 7,071 wagers under `no_opinion` and explained
    487: the rest were priced wagers the trust table, the closing gate or the
    rung cap took away before the edge bar, and the card said nothing about
    them. The declined and the withdrawn must now add up to the identity's
    line, and the withdrawn must be printed with their reason."""
    from cbb_betting_lab.models import trust
    from cbb_betting_lab.reports.card_pricing import Bar

    run = GC.run_card(
        board, archive_dir=tmp_path, competition=CBB, day=day, card_slot="morning",
        policy=a_policy("moneyline", "spread", "total_points", "team_total"),
        matchups={"evt-cardable": a_matchup()}, now=lambda: now,
        trust=trust.TrustTable(day=day, by_tier={}),
    )
    no_opinion = run.result.bar_counts.get(Bar.NO_OPINION.value, 0)
    declined = sum(run.opinions.declined.values())
    withdrawn = sum(run.withdrawn_before_bar.values())
    assert run.opinions.wagers - run.opinions.priced == declined
    assert no_opinion == declined + withdrawn
    assert withdrawn, "the fixture must withdraw something for this test to mean anything"
    if withdrawn:
        text = GC.render_card(run)
        assert "Withdrawn before the edge bar" in text
        for reason in run.withdrawn_before_bar:
            assert reason in text


def test_a_game_the_provider_files_the_other_way_round_is_priced_from_the_providers_side(board, day):
    """Decision 72. The matchup is oriented to the schedule and a wager's
    `home` names the PROVIDER's home; on opening day the two disagreed on both
    games. Unflipped, the card handed each side the opponent's probability.

    A strong home side (1.15 against 0.95 points a possession): on a flipped
    event the provider's `home` is the schedule's weak AWAY side, so the
    provider-home moneyline must come back as the schedule-away probability.
    """
    wagers, _, _ = _wagers_for(board, day)
    cardable = [w for w in wagers if w.event_id == "evt-cardable"]
    home_ml = [w for w in cardable if w.market == "moneyline" and w.selection == "home"]
    away_ml = [w for w in cardable if w.market == "moneyline" and w.selection == "away"]
    assert home_ml and away_ml, "the fixture board must quote both moneyline sides"

    strong_home = {"evt-cardable": a_matchup(home_points_per_possession=1.15, away_points_per_possession=0.95)}
    straight, _ = GC.opinions_for(wagers, slate.SlateModel(day=day, matchups=strong_home), day=day)
    flipped, _ = GC.opinions_for(
        wagers,
        slate.SlateModel(day=day, matchups=strong_home, flipped_events=frozenset({"evt-cardable"})),
        day=day,
    )

    assert straight[home_ml[0].key] > 0.5 > straight[away_ml[0].key]
    assert flipped[home_ml[0].key] == pytest.approx(straight[away_ml[0].key])
    assert flipped[away_ml[0].key] == pytest.approx(straight[home_ml[0].key])


def test_attach_game_ids_says_which_events_the_provider_files_reversed():
    """The flag is read off the fixture's own two ids: a provider home that
    resolves to the schedule's away team is flipped, and nothing else is."""
    from cbb_betting_lab.reports import card_matchups

    schedule = pd.DataFrame([{
        "game_id": 401920982, "game_date": "2026-11-01", "season": 2027,
        "home_id": 222, "home_display_name": "Villanova Wildcats", "home_location": "Villanova",
        "home_name": "Wildcats", "home_abbreviation": "VILL", "home_short_display_name": "Villanova",
        "away_id": 87, "away_display_name": "Notre Dame Fighting Irish", "away_location": "Notre Dame",
        "away_name": "Fighting Irish", "away_abbreviation": "ND", "away_short_display_name": "Notre Dame",
        "neutral_site": True, "home_conference_id": 4, "away_conference_id": 4,
    }])
    rows = pd.DataFrame([
        {"event_id": "reversed", "home_team": "Notre Dame Fighting Irish", "away_team": "Villanova Wildcats"},
        {"event_id": "straight", "home_team": "Villanova Wildcats", "away_team": "Notre Dame Fighting Irish"},
    ])
    frame, _, _ = card_matchups.attach_game_ids(rows, day="2026-11-01", schedule=schedule)
    by_event = {r["event_id"]: r for r in frame.to_dict("records")}
    assert by_event["reversed"]["game_id"] == 401920982
    assert bool(by_event["reversed"]["flipped"]) is True
    assert bool(by_event["straight"]["flipped"]) is False


def test_the_reference_book_is_read_apart_and_never_staged_as_a_price(now):
    """Decision 122: the sharp book's quotes set the fair price only. They are
    asked by `bookmakers`, never by region, and never reach `board.rows`."""
    seen: list[dict] = []

    def requester(url, *, params, timeout):
        seen.append(dict(params))
        if url.endswith("/events"):
            return FakeResponse([], {})
        return FakeResponse(board_payloads(now), {"x-requests-last": "3"})

    provider = odds_api.OddsApiProvider(
        CBB, environment={"CBB_ODDS_API_KEY": "x" * 20}, requester=requester
    )
    plain = GC.fetch_board(provider, competition=CBB, credit_cap=40_000, day="2027-01-12")
    assert plain.reference_rows.empty
    assert not any("bookmakers" in p for p in seen)
    seen.clear()
    board = GC.fetch_board(provider, competition=CBB, credit_cap=40_000, day="2027-01-12", reference=True)
    reference_calls = [p for p in seen if "bookmakers" in p]
    assert len(reference_calls) == 1
    assert reference_calls[0]["bookmakers"] == odds_api.REFERENCE_BOOKMAKERS
    assert "regions" not in reference_calls[0]
    assert not board.reference_rows.empty
    assert len(board.rows) == len(plain.rows)


def test_the_selections_carry_tip_time_in_tip_order_and_a_total_risk_line():
    """Cooper reads every card for its tip times (Eastern, in tip order) and a
    total-risk line (2026-11-02, 2026-11-09). Until 2026-11-30 only the
    delivery routines added them, so a card read straight off card-feed or
    Drive had neither. The card states both itself now."""
    def pick(away, home, tip, price, tier="mid_major"):
        return {
            "away_team": away, "home_team": home, "commence_time": tip,
            "market": "moneyline", "segment": "game", "selection": "away",
            "line": None, "american_odds": price, "bet_down_to": price,
            "book": "fanduel", "model_probability": 0.5, "edge": 0.03,
            "push_mass": None, "prior_weight": 0.5, "tier": tier,
        }
    run = SimpleNamespace(
        selections=[
            pick("Late", "Home A", "2026-12-02T02:00:00Z", 150),
            pick("Early", "Home B", "2026-12-01T17:30:00Z", 350),
            pick("Unknown", "Home C", "", -120),
        ],
        trust_weights={},
        competition=CBB,
        withdrawn_after_pricing=[],
    )
    text = "\n".join(GC._selections_section(run))
    rows = [line for line in text.splitlines() if line.startswith("| ") and " at " in line]
    assert [r.split("|")[2].strip() for r in rows] == [
        "Early at Home B", "Late at Home A", "Unknown at Home C",
    ]
    assert rows[0].split("|")[1].strip() == "12:30 PM"
    assert rows[1].split("|")[1].strip() == "9:00 PM"
    assert rows[2].split("|")[1].strip() == "not found"
    assert "| Tip (ET) | Game | Market |" in text
    # 0.6u on +350, the 1u base on +150 and on -120.
    assert "**Total risk: 2.60u across 3 game(s).**" in text
