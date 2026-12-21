"""Decision 134: a quote far more generous than every other book is an error.

On 2026-12-19 the morning card took Gonzaga at Michigan St at +455 at one book
while the rest of the market sat near -110, and printed an edge of +173%.
"""

from __future__ import annotations

import pandas as pd

from cbb_betting_lab.reports import card_pricing as CP
from cbb_betting_lab.reports import price_shop as PS
from cbb_betting_lab.reports.card_pricing import Quote, Wager, on_market_quotes, select


def _quotes(*odds):
    return tuple(Quote(book=f"b{i}", american_odds=float(o)) for i, o in enumerate(odds))


def _wager(odds):
    return Wager(
        key=("Michigan St", "Gonzaga", "moneyline", "game", "away", None), event_id="e1",
        slate_date="2026-12-19", commence_time="2026-12-19T22:00:00Z",
        home_team="Michigan St Spartans", away_team="Gonzaga Bulldogs", market="moneyline",
        segment="game", player="", selection="away", line=None, tier="high_major",
        quotes=_quotes(*odds),
    )


def _pick(wager, probability):
    return select(
        [wager], {wager.key: probability}, approved=lambda m: True,
        tip_state_for=lambda w: CP.TipState.UPCOMING,
    )


def test_the_gonzaga_quote_is_off_the_market():
    kept = on_market_quotes(_quotes(-110, -108, -105, -107, 455))
    assert [q.american_odds for q in kept] == [-110, -108, -105, -107]


def test_a_quote_a_few_points_better_than_the_rest_is_kept():
    # +150 against +120: 5.5 points of implied probability, an ordinary slow book.
    assert len(on_market_quotes(_quotes(120, 120, 120, 150))) == 4


def test_with_fewer_than_three_other_books_nothing_is_refused():
    assert len(on_market_quotes(_quotes(-110, -110, 455))) == 3


def test_a_stingy_quote_is_never_refused():
    assert len(on_market_quotes(_quotes(120, 120, 120, -400))) == 4


def test_the_card_does_not_take_an_off_market_price():
    wager = _wager((-110, -108, -105, -107, 455))
    result = _pick(wager, 0.49)
    assert not result.selections
    # The same opinion still selects at an on-market price that clears the bar.
    result = _pick(_wager((-110, -108, -105, -107, 455, 110)), 0.49)
    assert [s["american_odds"] for s in result.selections] == [110.0]


def test_the_price_shop_does_not_list_an_off_market_quote():
    cap, tip = "2026-12-19T12:13:00+00:00", "2026-12-19T22:00:00Z"
    rows = []
    for book, home, away in (("a", -110, -110), ("b", -112, -108), ("c", -115, -105),
                             ("d", -110, -110), ("e", -600, 455)):
        for sel, odds in (("home", home), ("away", away)):
            rows.append({"captured_at": cap, "slate_date": "2026-12-19", "event_id": "e1",
                         "commence_time": tip, "home_team": "Michigan St Spartans",
                         "away_team": "Gonzaga Bulldogs", "market": "moneyline",
                         "segment": "game", "player": "", "selection": sel, "line": None,
                         "book": book, "american_odds": odds})
    board = PS.fair_board(pd.DataFrame(rows))
    away = board[board["selection"] == "away"].iloc[0]
    assert away["best_book"] == "c"
    assert PS.shops(board).empty
