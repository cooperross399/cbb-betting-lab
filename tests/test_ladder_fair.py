"""Decision 130: an alternate rung's fair price is also read off its main market."""

from __future__ import annotations

from statistics import NormalDist

import pytest

from cbb_betting_lab.models import trust as T
from cbb_betting_lab.reports.card_pricing import Quote, Wager


def _wager(market, selection, line, key, quotes=()):
    return Wager(
        key=key, event_id="e1", slate_date="2026-12-09", commence_time="", home_team="H",
        away_team="A", market=market, segment="game", player="", selection=selection,
        line=line, tier="mid_major", quotes=tuple(quotes),
    )


def test_a_rung_is_read_off_the_main_line_on_a_normal():
    wagers = [
        _wager("spread", "home", -5.5, "a"), _wager("spread", "away", 5.5, "b"),
        _wager("alternate_spread", "home", -10.5, "c"), _wager("alternate_spread", "away", 2.5, "d"),
        _wager("total_points", "over", 140.5, "f"), _wager("alternate_total_points", "under", 150.5, "g"),
        _wager("team_total", "home_over", 72.5, "h"), _wager("alternate_team_total", "home_under", 68.5, "i"),
    ]
    market = {"a": 0.5, "b": 0.5, "f": 0.5, "h": 0.5}
    out = T.ladder_probabilities(wagers, market)
    cdf = NormalDist().cdf
    assert out["c"] == pytest.approx(cdf(-5.0 / 12.0))
    assert out["d"] == pytest.approx(cdf(-3.0 / 12.0))
    assert out["g"] == pytest.approx(cdf(10.0 / 17.0))
    assert out["i"] == pytest.approx(cdf(-4.0 / 10.5))
    # The main markets themselves are never re-priced.
    assert not {"a", "b", "f", "h"} & set(out)


def test_a_rung_without_a_priced_main_market_has_no_ladder_price():
    wagers = [_wager("alternate_spread", "home", -10.5, "c")]
    assert T.ladder_probabilities(wagers, {}) == {}


def test_the_card_takes_the_less_favourable_fair_price_and_never_adds_a_wager(monkeypatch):
    class Table:
        active = True

        def weight(self, tier):
            return 0.0

    def two(market, selection, line, key, other, other_line, a, b):
        books = ("b1", "b2", "b3")
        return [
            _wager(market, selection, line, key, [Quote(x, a) for x in books]),
            _wager(market, other, other_line, key + "x", [Quote(x, b) for x in books]),
        ]

    wagers = (
        two("spread", "home", -5.5, "a", "away", 5.5, -110, -110)
        # A rung the books de-vig generously: its own fair price is 45%.
        + two("alternate_spread", "home", -10.5, "c", "away", 10.5, 120, -146)
    )
    wagers.append(_wager("alternate_spread", "home", -14.5, "z"))  # no quotes, no fair price
    raw = {w.key: 0.6 for w in wagers}
    out = T.apply(raw, wagers, Table())
    assert out["c"] == pytest.approx(NormalDist().cdf(-5.0 / 12.0))
    assert "z" not in out
    monkeypatch.setattr(T, "LADDER_ON", False)
    assert T.apply(raw, wagers, Table())["c"] > out["c"]
