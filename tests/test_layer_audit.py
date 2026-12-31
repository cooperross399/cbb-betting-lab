"""The layer audit: the card switches its own layers on and off by results.

`models/layer_audit.py` judges each layer in `card_factors` on whether it
moved the predicted margin and total toward the final score, and
`card_factors.load_layer_audit` reads its verdict for the next card. These
tests pin the rule, the walk-forward refusal, and that a layer switched off
still appears on the page, unmoved, with its move kept in the shadow.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cbb_betting_lab.models import card_factors as CF
from cbb_betting_lab.models import layer_audit as LA
from cbb_betting_lab.models import ratings
from cbb_betting_lab.reports import price_backtest as PB

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "real_data"
DAY = "2026-03-12"


@pytest.fixture()
def lab(tmp_path) -> Path:
    schedules = tmp_path / "data" / "raw" / "cbb" / "schedules"
    schedules.mkdir(parents=True)
    for season in (2025, 2026, 2027):
        (schedules / f"mbb_schedule_{season}.parquet").write_bytes(
            (FIXTURES / f"mbb_schedule_{season}.parquet").read_bytes()
        )
    return tmp_path


@pytest.fixture(scope="module")
def frames():
    team_games = pd.read_csv(FIXTURES / "cbb_team_games.csv", low_memory=False)
    player_games = pd.read_csv(FIXTURES / "cbb_player_games.csv", low_memory=False)
    schedule = pd.read_parquet(FIXTURES / "mbb_schedule_2026.parquet")
    return team_games, player_games, schedule


def _priced(lab: Path, frames, day: str = DAY) -> dict:
    team_games, player_games, schedule = frames
    games = schedule[schedule["game_date"].astype(str) == day]
    prices = pd.DataFrame([{"event_id": f"e{g.id}", "game_id": int(g.id)} for g in games.itertuples()])
    ratings.clear_caches()
    return ratings.matchups_for(
        day=day, history=PB.history_before(team_games, day), prices=prices,
        raw_dir=lab / "data" / "raw", player_games=PB.history_before(player_games, day),
    )


def _write_audit(lab: Path, as_of: str, switches: dict) -> None:
    path = CF.layer_audit_path(lab / "data" / "raw")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"as_of": as_of, "switches": switches}))


def _on_card(extra=()):
    """The layer keys a priced game carries: the six, then every candidate
    switched on, in the candidates' declared order (decision 130 declares
    `CF.DECLARED_ON` on)."""
    on = set(CF.DECLARED_ON) | set(extra)
    return [k for k, _ in CF.LAYERS] + [k for k, _ in CF.CANDIDATE_LAYERS if k in on]


def test_the_declared_card_is_the_six_layers_on_and_the_candidates_off():
    switches = CF.default_switches()
    assert set(switches) == set(CF.SWITCHABLE)
    assert "strength" not in switches, "team strength is the model and is never switched"
    for key, _ in CF.LAYERS[1:]:
        assert switches[key] is True
    for key, _ in CF.CANDIDATE_LAYERS:
        # Decision 130: KenPom and the market ratings are declared on.
        assert switches[key] is (key in CF.DECLARED_ON)


def test_with_no_audit_the_card_prices_as_declared_and_keeps_the_candidates_in_the_shadow(lab, frames):
    priced = [m for m in _priced(lab, frames).values() if m.priceable]
    assert priced
    for game in priced:
        assert [layer["key"] for layer in game.layers] == _on_card()
        shadow = game.context["shadow"]
        assert set(shadow) == ({key for key, _ in CF.CANDIDATE_LAYERS} - set(CF.DECLARED_ON)) | set(CF.DECLARED_OFF)
        assert game.context["switches"] == CF.default_switches()
        assert game.context["audit_as_of"] is None


def test_a_layer_switched_off_stays_on_the_page_unmoved_and_its_move_goes_to_the_shadow(lab, frames):
    before = {k: m for k, m in _priced(lab, frames).items() if m.priceable}
    _write_audit(lab, DAY, {"form": False, "pace_form": True})
    after = {k: m for k, m in _priced(lab, frames).items() if m.priceable}
    assert set(before) == set(after)
    moved = 0
    for key, game in after.items():
        keys = [layer["key"] for layer in game.layers]
        assert keys == _on_card({"pace_form"}), keys
        form_at = keys.index("form")
        assert game.layers[form_at]["home"] == game.layers[form_at - 1]["home"]
        assert game.layers[form_at]["note"] == "switched off by the layer audit"
        assert "form" in game.context["shadow"] and "pace_form" not in game.context["shadow"]
        assert game.context["audit_as_of"] == DAY
        old = before[key].layers[form_at]
        shadow = game.context["shadow"]["form"]
        assert shadow["home"] == pytest.approx(old["home"] - before[key].layers[form_at - 1]["home"])
        moved += abs(shadow["home"]) > 0
        assert game.possessions == pytest.approx(game.layers[-1]["possessions"])
    assert moved, "no game carried any form, so the switch is untested"


@pytest.mark.parametrize("as_of, read", [(DAY, True), ("2026-03-10", True), ("2026-03-13", False), ("2026-03-01", False)])
def test_an_audit_dated_after_the_day_or_too_old_is_not_read(tmp_path, as_of, read):
    _write_audit(tmp_path, as_of, {"form": False})
    switches, _, reason = CF.load_layer_audit(tmp_path / "data" / "raw", day=DAY)
    assert (switches is not None) is read, reason
    if read:
        assert switches["form"] is False and switches["rest"] is True


def test_an_audit_cannot_switch_a_layer_it_does_not_know_or_switch_strength(tmp_path):
    _write_audit(tmp_path, DAY, {"strength": False, "astrology": True, "rest": "no"})
    switches, _, _ = CF.load_layer_audit(tmp_path / "data" / "raw", day=DAY)
    assert switches == CF.default_switches()


def _synthetic(key: str, *, on: bool, helps: bool, games: int, days: int, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(games):
        actual_m, actual_t = rng.normal(0, 11), rng.normal(140, 17)
        truth = rng.normal(0, 3)  # what the layer should move by
        move = truth if helps else -truth
        base_m = actual_m - truth + rng.normal(0, 9)
        pred_m = base_m + move if on else base_m
        rows.append({
            "day": f"2026-02-{1 + i % days:02d}", "game_id": i,
            "actual_margin": actual_m, "actual_total": actual_t,
            "pred_margin": pred_m, "pred_total": actual_t + rng.normal(0, 15),
            f"{key}:margin": move, f"{key}:total": 0.0, f"{key}:on": on,
        })
    return pd.DataFrame(rows)


def _verdict(frame: pd.DataFrame, key: str) -> LA.LayerVerdict:
    return {v.key: v for v in LA.judge(frame)}[key]


def test_a_layer_that_makes_predictions_worse_is_switched_off():
    verdict = _verdict(_synthetic("rest", on=True, helps=False, games=600, days=20), "rest")
    assert verdict.on is False and verdict.z <= LA.DROP_Z, verdict


def test_a_layer_that_helps_stays_on_and_a_candidate_that_helps_is_added():
    assert _verdict(_synthetic("rest", on=True, helps=True, games=600, days=20), "rest").on is True
    verdict = _verdict(_synthetic("pace_form", on=False, helps=True, games=600, days=20), "pace_form")
    assert verdict.on is True and verdict.z >= LA.ADD_Z, verdict


def test_a_thin_window_changes_nothing_however_strong_the_signal():
    verdict = _verdict(_synthetic("rest", on=True, helps=False, games=LA.MIN_GAMES - 1, days=20), "rest")
    assert verdict.on is True and "kept as declared" in verdict.reason
    verdict = _verdict(_synthetic("rest", on=True, helps=False, games=600, days=LA.MIN_DAYS - 1), "rest")
    assert verdict.on is True


def test_the_standard_error_is_clustered_by_day():
    values = pd.Series([1.0, 1.0, -1.0, -1.0])
    _, by_day = LA.clustered_mean(values, pd.Series(["a", "a", "b", "b"]))
    _, by_game = LA.clustered_mean(values, pd.Series(["a", "b", "c", "d"]))
    assert by_day > by_game, "two games on one day are not two independent observations"


def test_the_script_writes_an_audit_the_card_reads(lab, frames, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "run_layer_audit", Path(__file__).resolve().parents[1] / "scripts" / "run_layer_audit.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    processed = lab / "data" / "processed"
    processed.mkdir(parents=True)
    for name in ("cbb_team_games.csv", "cbb_player_games.csv"):
        (processed / name).write_bytes((FIXTURES / name).read_bytes())
    ratings.clear_caches()
    code = module.main(["--as-of", "2026-03-14", "--days", "5", "--processed-dir", str(processed),
                        "--raw-dir", str(lab / "data" / "raw")])
    assert code == 0
    record = json.loads(CF.layer_audit_path(lab / "data" / "raw").read_text())
    assert set(record["switches"]) == set(CF.SWITCHABLE)
    assert record["as_of"] == "2026-03-14"
    assert all(day < "2026-03-14" for day in record["window"]["days"])
    switches, _, _ = CF.load_layer_audit(lab / "data" / "raw", day="2026-03-14")
    assert switches == record["switches"]


def test_the_strict_lineup_reading_replaces_the_single_game_one_rather_than_stacking(lab, frames):
    _write_audit(lab, DAY, {"lineup": True, "lineup_strict": True})
    for game in (m for m in _priced(lab, frames).values() if m.priceable):
        strict = game.context["lineup_strict"]
        single = game.context["lineup"]
        keys = [layer["key"] for layer in game.layers]
        assert keys == _on_card({"lineup_strict"}), keys
        before = game.layers[keys.index("second_opinion")]
        after = game.layers[-1]
        # The single-game factor is undone and the strict one applied in its place.
        assert after["home"] == pytest.approx(before["home"] * strict["home_factor"] / single["home_factor"])
        assert after["away"] == pytest.approx(before["away"] * strict["away_factor"] / single["away_factor"])


def test_the_audit_reprices_against_the_declared_card_not_its_own_earlier_verdict(lab, frames):
    _write_audit(lab, DAY, {"form": False})
    CF.READ_LAYER_AUDIT = False
    try:
        for game in (m for m in _priced(lab, frames).values() if m.priceable):
            assert game.context["switches"] == CF.default_switches()
    finally:
        CF.READ_LAYER_AUDIT = True


def test_travel_costs_the_side_away_from_its_own_time_zone(lab, frames):
    assert CF.zones_from_home("CA", "NY") == 3
    assert CF.zones_from_home("NY", "NY") == 0
    assert CF.zones_from_home("NY", "Mexico") is None, "an unknown zone moves nothing"
    assert CF.travel_cost(3) == pytest.approx(min(3 * CF.TRAVEL_PER_ZONE, CF.TRAVEL_CLAMP))
    assert CF.travel_cost(None) == 0.0
    priced = [m for m in _priced(lab, frames).values() if m.priceable]
    read = [game.context["travel"] for game in priced]
    assert any(t["venue_state"] for t in read), "the venue's state reaches the layer"
    for t in read:
        for side in ("home", "away"):
            assert t[side] <= 0.0, "travel only ever costs"


def test_shooting_luck_takes_back_half_of_a_hot_attack():
    rows = []
    for game in range(6):
        # Team 1 makes every three and free throw; team 2 makes none.
        rows.append({"team_id": 1, "game_possessions": 70, "three_point_field_goals_made": 10,
                     "three_point_field_goals_attempted": 10, "free_throws_made": 10,
                     "free_throws_attempted": 10})
        rows.append({"team_id": 2, "game_possessions": 70, "three_point_field_goals_made": 0,
                     "three_point_field_goals_attempted": 10, "free_throws_made": 0,
                     "free_throws_attempted": 10})
    luck = CF.shooting_luck(pd.DataFrame(rows))
    assert luck[1] == pytest.approx(CF.SHOOTING_LUCK_CLAMP)
    assert luck[2] == pytest.approx(-CF.SHOOTING_LUCK_CLAMP)
    assert CF.shooting_luck(pd.DataFrame(rows[:4])) == {}, "too few games carry no reading"


def test_shot_quality_takes_back_two_point_over_performance_and_reads_only_games_handed_over():
    rows, zones = [], []
    for game in range(6):
        rows.append({"game_id": game, "team_id": 1, "opponent_id": 2, "game_possessions": 70})
        rows.append({"game_id": game, "team_id": 2, "opponent_id": 1, "game_possessions": 70})
        # Team 1 makes every two it takes; team 2 makes none.
        zones.append({"game_id": game, "team_id": 1, "attempts_rim": 10, "makes_rim": 10,
                      "attempts_mid": 10, "makes_mid": 10})
        zones.append({"game_id": game, "team_id": 2, "attempts_rim": 10, "makes_rim": 0,
                      "attempts_mid": 10, "makes_mid": 0})
    # A later game the rows do not carry must not count.
    zones.append({"game_id": 99, "team_id": 1, "attempts_rim": 10, "makes_rim": 0,
                  "attempts_mid": 10, "makes_mid": 0})
    sq = CF.shot_quality(pd.DataFrame(rows), pd.DataFrame(zones))
    assert sq[1][0] == pytest.approx(CF.SHOT_QUALITY_CLAMP), "a hot attack is taken back"
    assert sq[1][1] == pytest.approx(-CF.SHOT_QUALITY_CLAMP), "a defence that allowed nothing gives some back"
    assert sq[2] == (pytest.approx(-CF.SHOT_QUALITY_CLAMP), pytest.approx(CF.SHOT_QUALITY_CLAMP))
    assert CF.shot_quality(pd.DataFrame(rows[:8]), pd.DataFrame(zones)) == {}, "too few games"
    assert CF.shot_quality(pd.DataFrame(rows), None) == {}


def test_best_scale_recovers_the_multiple_of_the_move_the_finals_wanted():
    # The finals sit at twice the layer's move from the prediction without it,
    # so the least-squares multiple is 2 and it beats the layer as built.
    rows = []
    for i in range(300):
        move = 1.0 + (i % 5)
        without = 0.0
        rows.append({
            "day": f"2026-11-{1 + i % 10:02d}", "game_id": i,
            "actual_margin": without + 2.0 * move, "actual_total": 140.0,
            "pred_margin": without + move, "pred_total": 140.0,
            "kenpom:margin": move, "kenpom:total": 0.0, "kenpom:on": True,
        })
    verdict = _verdict(pd.DataFrame(rows), "kenpom")
    assert abs(verdict.best_scale - 2.0) < 1e-9, verdict
    assert verdict.gain_at_best_scale > verdict.gain_per_game
    record = LA.payload([verdict], as_of="2026-11-16", frame=pd.DataFrame(rows), days_priced=["2026-11-01"])
    assert "x2.00" in LA.render(record)


# --- decision 138: the audit sets each layer's weight per tier ---------------


def _synthetic_frame(true_scale: float, *, days: int = 20, per_day: int = 40, seed: int = 7,
                     tier: str = "mid_major") -> pd.DataFrame:
    """Games whose finals follow `true_scale` x the rest layer's move, as built."""
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(days):
        day = f"2026-12-{d + 1:02d}"
        for g in range(per_day):
            move_m, move_t = rng.normal(0, 3), rng.normal(0, 3)
            base_m, base_t = rng.normal(0, 8), 140 + rng.normal(0, 8)
            rows.append({
                "day": day, "game_id": d * 1000 + g, "tier": tier,
                "pred_margin": base_m + move_m, "pred_total": base_t + move_t,
                "actual_margin": base_m + true_scale * move_m + rng.normal(0, 2),
                "actual_total": base_t + true_scale * move_t + rng.normal(0, 2),
                "rest:margin": move_m, "rest:total": move_t, "rest:on": True, "rest:scale": 1.0,
            })
    return pd.DataFrame(rows)


def _verdicts(keys):
    return [LA.LayerVerdict(k, CF.LABELS[k], True, True, 0, 0, None, None, None, "") for k in keys]


def test_the_audit_fits_a_layer_that_pushes_too_softly_and_applies_it_when_walk_forward_holds():
    tuning = LA.tune(_synthetic_frame(1.8), _verdicts(["rest"]))
    entry = tuning["mid_major"]
    assert entry["applied"] is True, entry["reason"]
    # Shrunk toward x1.00, so between the build and the truth.
    assert 1.2 < entry["scales"]["rest"] < 1.8
    assert entry["gain_per_game"] > 0
    assert tuning["high_major"]["applied"] is False, "a tier with no games is never tuned"


def test_a_layer_as_built_is_left_near_one_and_the_clamp_holds():
    near = LA.tune(_synthetic_frame(1.0), _verdicts(["rest"]))["mid_major"]["scales"]["rest"]
    assert abs(near - 1.0) < 0.1
    wild = LA.tune(_synthetic_frame(9.0), _verdicts(["rest"]))["mid_major"]["scales"]["rest"]
    assert wild == LA.SCALE_MAX


def test_the_audit_does_not_tune_games_against_non_division_one_sides():
    frame = _synthetic_frame(1.8, tier="unplaced")
    tuning = LA.tune(frame, _verdicts(["rest"]))
    assert not any(e["applied"] for e in tuning.values())
    record = LA.payload(_verdicts(["rest"]), as_of=DAY, frame=frame, days_priced=[DAY])
    assert record["scales"] == {}


def test_weights_that_fail_the_walk_forward_check_are_not_written():
    frame = _synthetic_frame(1.8)
    tuning = LA.tune(frame, _verdicts(["rest"]))
    tuning["mid_major"].update(applied=False)
    record = LA.payload(_verdicts(["rest"]), as_of=DAY, frame=frame, days_priced=[DAY], tuning=tuning)
    assert record["scales"] == {}
    assert "decision 138" in LA.render(record)


def _write_scales(lab: Path, as_of: str, scales: dict) -> None:
    path = CF.layer_audit_path(lab / "data" / "raw")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"as_of": as_of, "switches": {}, "scales": scales}))


@pytest.mark.parametrize("as_of, read", [(DAY, True), ("2026-03-13", False), ("2026-03-01", False)])
def test_weights_are_read_under_the_switches_date_rules(tmp_path, as_of, read):
    _write_scales(tmp_path, as_of, {"mid_major": {"rest": 1.5}})
    scales = CF.load_layer_scales(tmp_path / "data" / "raw", day=DAY)
    assert (scales == {"mid_major": {"rest": 1.5}}) is read


def test_a_weight_outside_the_clamp_or_for_an_unknown_layer_or_tier_is_refused(tmp_path):
    _write_scales(tmp_path, DAY, {"mid_major": {"rest": 5.0, "astrology": 1.2, "form": 0.5},
                                  "unplaced": {"rest": 1.2}})
    assert CF.load_layer_scales(tmp_path / "data" / "raw", day=DAY) == {"mid_major": {"form": 0.5}}


def test_the_card_multiplies_a_layers_move_by_its_tier_weight(lab, frames):
    before = {k: m for k, m in _priced(lab, frames).items() if m.priceable}
    tiers = set(LA.SCALE_TIERS)
    layers = ("home_court", "form", "rest")
    _write_scales(lab, DAY, {t: {k: 1.5 for k in layers} for t in tiers})
    after = {k: m for k, m in _priced(lab, frames).items() if m.priceable}
    scaled = 0
    for key, game in after.items():
        both = game.home_tier in tiers and game.away_tier in tiers
        keys = [layer["key"] for layer in game.layers]
        for layer in layers:
            at = keys.index(layer)
            for side in ("home", "away"):
                old = before[key].layers[at][side] - before[key].layers[at - 1][side]
                new = game.layers[at][side] - game.layers[at - 1][side]
                if both and abs(old) > 1e-9:
                    assert new == pytest.approx(1.5 * old, rel=1e-6, abs=1e-6)
                    assert game.context["scales"][layer] == 1.5
                    scaled += 1
                elif not both:
                    assert new == pytest.approx(old, rel=1e-6, abs=1e-6)
    assert scaled, "no D-I game moved on these layers, so the weight is untested"
