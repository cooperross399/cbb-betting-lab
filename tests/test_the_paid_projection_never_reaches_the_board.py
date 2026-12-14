"""KenPom's projection never reaches the public board (decision 132).

The `kenpom` layer moves the card's price `card_factors.KENPOM_BLEND_WEIGHT`
of the way to KenPom's projected score, and this repository is public, so a
game page that showed that layer as its own step, between two published
steps, published KenPom's projection of the game to anyone who could divide
by the weight; the step's label named KenPom as well. Its move is folded into
the step before, so the page still ends at the card's price and no shown
difference is KenPom's alone.
"""

from __future__ import annotations

import dataclasses
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from cbb_betting_lab.models import card_factors as CF
from cbb_betting_lab.models import ratings
from cbb_betting_lab.reports import price_backtest as PB

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "real_data"
DAY = "2026-03-12"


def _builder():
    spec = importlib.util.spec_from_file_location("paid_projection_builder", ROOT / "web" / "build_board_json.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def game(tmp_path_factory):
    root = tmp_path_factory.mktemp("lab")
    schedules = root / "data" / "raw" / "cbb" / "schedules"
    schedules.mkdir(parents=True)
    for season in (2025, 2026, 2027):
        (schedules / f"mbb_schedule_{season}.parquet").write_bytes(
            (FIXTURES / f"mbb_schedule_{season}.parquet").read_bytes()
        )
    team_games = pd.read_csv(FIXTURES / "cbb_team_games.csv", low_memory=False)
    schedule = pd.read_parquet(FIXTURES / "mbb_schedule_2026.parquet")
    games = schedule[schedule["game_date"].astype(str) == DAY]
    out = ratings.matchups_for(
        day=DAY,
        history=PB.history_before(team_games, DAY),
        prices=pd.DataFrame([{"event_id": f"e{g.id}", "game_id": int(g.id)} for g in games.itertuples()]),
        raw_dir=root / "data" / "raw",
    )
    priced = [m for m in out.values() if m.priceable and len(m.layers) >= 2]
    assert priced, "the fixture prices nothing on this day"
    return priced[0]


def _with_kenpom(game):
    """The game's layers with a KenPom step after the last one, three points
    toward the home side, as the card records it when the layer is on."""
    layers = list(game.layers)
    last = dict(layers[-1])
    kenpom = dict(last, key="kenpom", label=CF.LABELS["kenpom"], home=last["home"] + 3.0, note="")
    return dataclasses.replace(game, layers=tuple(layers + [kenpom]),
                               home_points_per_possession=kenpom["home"] / 100.0)


def test_no_step_on_the_board_is_kenpoms_own(game):
    builder = _builder()
    plain = builder.factor_steps(game)
    steps = builder.factor_steps(_with_kenpom(game))
    assert len(steps) == len(plain)
    assert all("kenpom" not in (s["key"] + s["label"] + s["note"]).lower() for s in steps)
    # The fold: every step before the last is as it was; the last carries the
    # card's final price and a delta covering both moves.
    assert steps[:-1] == plain[:-1]
    assert steps[-1]["key"] == plain[-1]["key"]
    assert builder.PRIVATE_FOLD_LABEL in steps[-1]["label"]
    assert steps[-1]["homeWin"] > plain[-1]["homeWin"]
    before = plain[-2]["homeWin"] if len(plain) > 1 else 0.5
    assert steps[-1]["delta"] == pytest.approx(steps[-1]["homeWin"] - before, abs=2e-4)
    # The steps still sum to the price the page shows.
    assert 0.5 + sum(s["delta"] for s in steps) == pytest.approx(steps[-1]["homeWin"], abs=1e-3)


def test_every_layer_kept_off_the_board_is_a_layer_the_card_has():
    builder = _builder()
    keys, labels = builder.private_layers()
    assert "kenpom" in keys and keys <= set(CF.LABELS)
    assert labels == {CF.LABELS[k] for k in keys}


def test_a_frozen_board_published_before_the_fold_is_scrubbed(tmp_path):
    """The history carries every board since the layer went on; each is
    folded in place when the next board is built."""
    import json

    builder = _builder()
    history = tmp_path / "history"
    history.mkdir()
    steps = [
        {"key": "strength", "label": "Team strength", "homeWin": 0.6, "delta": 0.1, "homePts": 70.0, "awayPts": 66.0, "possessions": 68.0, "note": ""},
        {"key": "market_ratings", "label": "Ratings from the betting lines", "homeWin": 0.62, "delta": 0.02, "homePts": 70.5, "awayPts": 66.0, "possessions": 68.0, "note": ""},
        {"key": "kenpom", "label": "KenPom's projection", "homeWin": 0.66, "delta": 0.04, "homePts": 71.6, "awayPts": 65.5, "possessions": 68.0, "note": ""},
    ]
    (history / "2026-12-10_morning.json").write_text(json.dumps({"games": [{"factors": steps}]}), encoding="utf-8")
    (history / "index.json").write_text(json.dumps([{"date": "2026-12-10"}]), encoding="utf-8")
    assert builder.scrub_history(tmp_path) == 1
    text = (history / "2026-12-10_morning.json").read_text(encoding="utf-8")
    assert "kenpom" not in text.lower()
    folded = json.loads(text)["games"][0]["factors"]
    assert [s["key"] for s in folded] == ["strength", "market_ratings"]
    assert folded[-1]["homeWin"] == 0.66 and folded[-1]["delta"] == pytest.approx(0.06)
    assert builder.scrub_history(tmp_path) == 0
