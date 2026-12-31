"""The layer audit: which of tonight's layers have earned their place on the card.

Cooper, 2026-10-30: *"I want the model to regularly check/update itself by
adding/removing certain analytical categories or processes. Whatever you deem
best."* This is that, and the fence around it.

Every gameday run re-prices the last `WINDOW_DAYS` slate days walk-forward,
through the same seam the card prices through (`ratings.matchups_for`), and
asks one question of each layer in `card_factors`: **did it move the predicted
margin and total closer to what happened, or further away?** A layer that is on
is judged by taking its move back out; a layer that is off, and each candidate
in `card_factors.CANDIDATE_LAYERS`, by putting the move it left in the shadow
in. The answer switches the layer for the next card:

* a layer on the card is **switched off** when, over at least `MIN_GAMES` games
  it moved across `MIN_DAYS` days, it made the predictions worse with
  day-clustered z at or below `DROP_Z`;
* a candidate is **added** when it made them better with z at or above `ADD_Z`;
* anything else keeps its declared default (`card_factors.default_switches`).

The rule is stateless, so the audit is reproducible from the tables alone and a
layer switched off comes back the day its measured harm stops clearing the
bar — it is measured in the shadow every day it is off.

**What it judges is results, never prices.** The score is the squared error of
the predicted margin plus that of the predicted total, both in points, against
the final score. That is forecast accuracy on free data, the way the ratings
themselves are refitted every run; it spends no credit and reads no price, so
it cannot hunt for a return. Whether any of this beats the market is still the
price backtest's and the forward ledger's question, judged at the experiment
ledger's count (`layer_audit_2026_10_30`). The bars are this lab's choice,
declared here before any audit ran.

**Walk-forward.** Each past day is priced from games strictly before it, and
`card_factors.load_layer_audit` refuses an audit dated after the day being
priced, so the audit never prices a past day with its own verdict and the price
backtest prices history on the declared defaults.

**The audit also sets each layer's weight, per tier (decision 138).** Cooper,
2026-12-31: *"so it should be fixing things and changing the model to
improve"*. Switching a layer on or off is the coarse half of learning; the fine
half is how hard each layer pushes. `tune` fits, per tier and on D-I against D-I
games only, the multiple of every layer on the next card's move that best fits
the window's finals (a ridge regression of margin and total on the layers'
moves, shrunk toward x1.00, the layer as built, and clamped to
`SCALE_MIN`-`SCALE_MAX`). The fitted multiples reach the card only when a
walk-forward check passes: each day of the window from the point a tier has
`MIN_GAMES` earlier games is predicted with multiples fitted on the days before
it alone, and the tier's multiples are written only if that cut the squared
error. A tier that fails the check, or has too few games, prices every layer at
x1.00. `card_factors.load_layer_scales` reads them under the same date rules as
the switches, so the price backtest still prices history on the declared card.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Mapping

import numpy as np
import pandas as pd

from cbb_betting_lab.models import card_factors as CF

#: Slate days re-priced per audit, newest first.
WINDOW_DAYS = 28
#: A layer is judged only on games it moved by more than this, in points of
#: margin plus total; the rest say nothing about it.
MOVE_FLOOR = 0.01
MIN_GAMES = 200
MIN_DAYS = 5
DROP_Z = -2.0
ADD_Z = 2.0
#: The tuned multiple of a layer's move is held to this range; x1.00 is the
#: layer as built.
SCALE_MIN = 0.25
SCALE_MAX = 2.0
#: Ridge strength toward x1.00, as a share of each layer's own sum of squared
#: moves: 1.0 takes half of what the window alone would fit on an isolated
#: layer, the "round toward the old weight" of decisions 112 and 116.
SCALE_RIDGE = 1.0
#: The tiers that get their own multiples; a game is tuned on, and scaled,
#: only when both sides are placed in one of them.
SCALE_TIERS = ("high_major", "mid_major", "low_major")


@dataclass(frozen=True)
class LayerVerdict:
    key: str
    label: str
    default: bool
    on: bool
    games: int
    days: int
    #: Mean reduction in squared error per game moved (margin² + total²,
    #: points²); positive means the layer helped.
    gain_per_game: float | None
    standard_error: float | None
    z: float | None
    reason: str
    #: Diagnostic only, never a switch: the multiple of the layer's move that
    #: would have minimised the same squared error over the same games (1 is
    #: the layer as built, 0 is the layer off), and the gain per game at it.
    #: It is how a layer's declared weight gets checked against results; a
    #: weight changed on its strength is a model change, registered first.
    best_scale: float | None = None
    gain_at_best_scale: float | None = None


def _margin_total(home: float, away: float, possessions: float) -> tuple[float, float]:
    return (home - away) / 100.0 * possessions, (home + away) / 100.0 * possessions


def game_moves(matchup, *, day: str, game_id, actual_margin: float, actual_total: float) -> dict | None:
    """One game's prediction, result, and every switchable layer's move on it.

    For a layer on the card the move is the difference between the price after
    it and the price before it; for a layer off the card it is what the layer
    left in `context["shadow"]`, applied to the final price.
    """
    layers = list(getattr(matchup, "layers", None) or ())
    if not getattr(matchup, "priceable", False) or not layers:
        return None
    final = layers[-1]
    pred_margin, pred_total = _margin_total(final["home"], final["away"], final["possessions"])
    home_tier = str(getattr(matchup, "home_tier", "") or "")
    away_tier = str(getattr(matchup, "away_tier", "") or "")
    both_placed = home_tier in SCALE_TIERS and away_tier in SCALE_TIERS
    record = {
        "day": str(day), "game_id": game_id,
        "actual_margin": float(actual_margin), "actual_total": float(actual_total),
        "pred_margin": pred_margin, "pred_total": pred_total,
        "tier": min((home_tier, away_tier), key=SCALE_TIERS.index) if both_placed else "unplaced",
    }
    context = getattr(matchup, "context", None) or {}
    applied = context.get("scales") or {}
    shadow = context.get("shadow") or {}
    previous = None
    for layer in layers:
        here = _margin_total(layer["home"], layer["away"], layer["possessions"])
        key = layer["key"]
        if previous is not None and key in CF.SWITCHABLE and key not in shadow:
            record[f"{key}:margin"] = here[0] - previous[0]
            record[f"{key}:total"] = here[1] - previous[1]
            record[f"{key}:on"] = True
            record[f"{key}:scale"] = float(applied.get(key, 1.0) or 1.0)
        previous = here
    for key, move in shadow.items():
        if key not in CF.SWITCHABLE:
            continue
        moved = _margin_total(
            final["home"] + move["home"], final["away"] + move["away"],
            final["possessions"] + move["possessions"],
        )
        record[f"{key}:margin"] = moved[0] - pred_margin
        record[f"{key}:total"] = moved[1] - pred_total
        record[f"{key}:on"] = False
        record[f"{key}:scale"] = 1.0
    return record


def _gains(frame: pd.DataFrame, key: str) -> pd.DataFrame:
    """Per game the layer moved: how much it cut the squared error."""
    columns = [f"{key}:margin", f"{key}:total", f"{key}:on"]
    if not set(columns) <= set(frame.columns):
        return frame.iloc[0:0].assign(gain=[])
    rows = frame.dropna(subset=columns[:2])
    move_m = rows[f"{key}:margin"].astype(float)
    move_t = rows[f"{key}:total"].astype(float)
    rows = rows[(move_m.abs() + move_t.abs()) > MOVE_FLOOR]
    if rows.empty:
        return rows.assign(gain=[])
    on = rows[f"{key}:on"].astype(bool).to_numpy()
    move_m = rows[f"{key}:margin"].astype(float).to_numpy()
    move_t = rows[f"{key}:total"].astype(float).to_numpy()
    pred_m = rows["pred_margin"].to_numpy(dtype=float)
    pred_t = rows["pred_total"].to_numpy(dtype=float)
    # With and without the layer, whichever of the two the card priced.
    with_m = np.where(on, pred_m, pred_m + move_m)
    with_t = np.where(on, pred_t, pred_t + move_t)
    without_m = with_m - move_m
    without_t = with_t - move_t
    actual_m = rows["actual_margin"].to_numpy(dtype=float)
    actual_t = rows["actual_total"].to_numpy(dtype=float)
    gain = (
        (actual_m - without_m) ** 2 - (actual_m - with_m) ** 2
        + (actual_t - without_t) ** 2 - (actual_t - with_t) ** 2
    )
    return rows.assign(
        gain=gain,
        move_m=move_m, move_t=move_t,
        resid_m=actual_m - without_m, resid_t=actual_t - without_t,
    )


def best_scale(rows: pd.DataFrame) -> tuple[float | None, float | None]:
    """The least-squares multiple of the layer's move, and the gain per game at it.

    The layer's predictions are `without + k * move`; the squared error of
    margin plus total is a parabola in `k` with its minimum at
    sum(move * residual) / sum(move ** 2), the residual being the final score
    less the prediction without the layer.
    """
    if rows.empty or not {"move_m", "resid_m"} <= set(rows.columns):
        return None, None
    mm, mt = rows["move_m"].to_numpy(float), rows["move_t"].to_numpy(float)
    rm, rt = rows["resid_m"].to_numpy(float), rows["resid_t"].to_numpy(float)
    denominator = float((mm**2).sum() + (mt**2).sum())
    if denominator <= 0:
        return None, None
    k = float(((mm * rm).sum() + (mt * rt).sum()) / denominator)
    gain = (rm**2 - (rm - k * mm) ** 2 + rt**2 - (rt - k * mt) ** 2).mean()
    return k, float(gain)


def clustered_mean(values: pd.Series, clusters: pd.Series) -> tuple[float, float | None]:
    """The mean of `values` and its standard error clustered on `clusters`."""
    n = len(values)
    if n == 0:
        return float("nan"), None
    mean = float(values.mean())
    sums = (values - mean).groupby(clusters.to_numpy()).sum()
    g = len(sums)
    if g < 2:
        return mean, None
    variance = float((sums**2).sum()) * g / (g - 1) / (n**2)
    return mean, math.sqrt(variance) if variance > 0 else None


def judge(frame: pd.DataFrame) -> list[LayerVerdict]:
    """One verdict per switchable layer, by the rule in the module docstring."""
    defaults = CF.default_switches()
    out: list[LayerVerdict] = []
    for key in CF.SWITCHABLE:
        default = defaults[key]
        rows = _gains(frame, key) if not frame.empty else frame
        games = int(len(rows))
        days = int(rows["day"].nunique()) if games else 0
        if games == 0:
            out.append(LayerVerdict(key, CF.LABELS[key], default, default, 0, 0, None, None, None,
                                    "it moved no game in the window; kept as declared"))
            continue
        mean, se = clustered_mean(rows["gain"], rows["day"])
        z = None if se is None else mean / se
        k, k_gain = best_scale(rows)
        on = default
        if games < MIN_GAMES or days < MIN_DAYS or z is None:
            reason = (
                f"{games:,} game(s) over {days} day(s) is under the {MIN_GAMES} games and "
                f"{MIN_DAYS} days the audit needs; kept as declared"
            )
        elif default and z <= DROP_Z:
            on = False
            reason = f"it made the predictions worse (z {z:+.2f}, bar {DROP_Z:+.1f}); switched off"
        elif not default and z >= ADD_Z:
            on = True
            reason = f"it made the predictions better (z {z:+.2f}, bar {ADD_Z:+.1f}); added to the card"
        else:
            bar = DROP_Z if default else ADD_Z
            reason = f"z {z:+.2f} does not cross the {bar:+.1f} bar; kept as declared"
        out.append(LayerVerdict(key, CF.LABELS[key], default, on, games, days, mean, se, z, reason,
                                best_scale=k, gain_at_best_scale=k_gain))
    return out


def _design(rows: pd.DataFrame, keys: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Margin and total stacked: the target with every tuned layer taken out,
    and each tuned layer's move as built (x1.00), one column per layer."""
    n = len(rows)
    pred = np.concatenate([rows["pred_margin"].to_numpy(float), rows["pred_total"].to_numpy(float)])
    actual = np.concatenate([rows["actual_margin"].to_numpy(float), rows["actual_total"].to_numpy(float)])
    base = pred.copy()
    for key in CF.SWITCHABLE:
        on_col = f"{key}:on"
        if on_col not in rows.columns:
            continue
        on = rows[on_col].fillna(False).astype(bool).to_numpy()
        move = np.concatenate([
            rows[f"{key}:margin"].fillna(0.0).to_numpy(float),
            rows[f"{key}:total"].fillna(0.0).to_numpy(float),
        ])
        base -= np.where(np.concatenate([on, on]), move, 0.0)
    columns = []
    for key in keys:
        scale = rows.get(f"{key}:scale", pd.Series(1.0, index=rows.index)).fillna(1.0).to_numpy(float)
        scale = np.where(scale > 0, scale, 1.0)
        move = np.concatenate([
            (rows[f"{key}:margin"].fillna(0.0).to_numpy(float) / scale),
            (rows[f"{key}:total"].fillna(0.0).to_numpy(float) / scale),
        ])
        columns.append(move)
    X = np.column_stack(columns) if columns else np.zeros((2 * n, 0))
    return X, actual - base


def fit_scales(rows: pd.DataFrame, keys: list[str]) -> dict:
    """The ridge multiple of each layer's move, shrunk toward x1.00 and clamped."""
    if rows.empty or not keys:
        return {}
    X, y = _design(rows, keys)
    gram = X.T @ X
    penalty = SCALE_RIDGE * np.diag(np.maximum(np.diag(gram), 1e-9))
    try:
        s = np.linalg.solve(gram + penalty, X.T @ y + penalty @ np.ones(len(keys)))
    except np.linalg.LinAlgError:
        return {}
    return {k: float(np.clip(v, SCALE_MIN, SCALE_MAX)) for k, v in zip(keys, s)}


def _sse(rows: pd.DataFrame, keys: list[str], scales: Mapping) -> np.ndarray:
    """Per game, margin² + total² of the error at `scales` (x1.00 where absent)."""
    X, y = _design(rows, keys)
    s = np.array([float(scales.get(k, 1.0)) for k in keys])
    err = y - (X @ s if len(keys) else 0.0)
    n = len(rows)
    return err[:n] ** 2 + err[n:] ** 2


def tune(frame: pd.DataFrame, verdicts: Iterable[LayerVerdict]) -> dict:
    """Per tier: the layer multiples for the next card and the walk-forward check.

    Only the layers the next card carries (`verdict.on`) are tuned, each over
    the tier's D-I against D-I games. A layer that moved fewer than
    `MIN_GAMES` of them stays at x1.00. `scales` is written only for a tier
    whose walk-forward check cut the squared error.
    """
    on_keys = [v.key for v in verdicts if v.on]
    out: dict = {}
    if frame.empty or "tier" not in frame.columns:
        return out
    for tier in SCALE_TIERS:
        rows = frame[frame["tier"] == tier]
        keys = []
        for key in on_keys:
            cols = [f"{key}:margin", f"{key}:total"]
            if not set(cols) <= set(rows.columns):
                continue
            moved = (rows[cols[0]].fillna(0.0).abs() + rows[cols[1]].fillna(0.0).abs()) > MOVE_FLOOR
            if int(moved.sum()) >= MIN_GAMES:
                keys.append(key)
        entry = {"games": int(len(rows)), "layers": keys, "scales": {}, "applied": False,
                 "check_games": 0, "check_days": 0, "gain_per_game": None,
                 "standard_error": None, "z": None}
        if len(rows) < MIN_GAMES or not keys:
            entry["reason"] = (f"{len(rows):,} D-I game(s) and {len(keys)} layer(s) with "
                               f"{MIN_GAMES} moves; every layer at x1.00")
            out[tier] = entry
            continue
        gains, clusters = [], []
        for day in sorted(rows["day"].unique()):
            before = rows[rows["day"] < day]
            if len(before) < MIN_GAMES:
                continue
            today = rows[rows["day"] == day]
            fitted = fit_scales(before, keys)
            if not fitted:
                continue
            gain = _sse(today, keys, {}) - _sse(today, keys, fitted)
            gains.extend(gain.tolist())
            clusters.extend([day] * len(gain))
        fitted = fit_scales(rows, keys)
        entry["scales"] = {k: round(v, 4) for k, v in fitted.items()}
        if gains:
            mean, se = clustered_mean(pd.Series(gains), pd.Series(clusters))
            entry.update(check_games=len(gains), check_days=len(set(clusters)),
                         gain_per_game=mean, standard_error=se,
                         z=None if not se else mean / se)
        days = entry["check_days"]
        if entry["check_games"] < MIN_GAMES // 2 or days < MIN_DAYS:
            entry["reason"] = (f"the walk-forward check had {entry['check_games']:,} game(s) over "
                               f"{days} day(s), under the {MIN_GAMES // 2} and {MIN_DAYS} it needs; "
                               "every layer at x1.00")
        elif entry["gain_per_game"] <= 0:
            entry["reason"] = (f"walk-forward the fitted weights did worse ({entry['gain_per_game']:+.2f} "
                               "per game); every layer at x1.00")
        else:
            entry["applied"] = True
            entry["reason"] = (f"walk-forward the fitted weights cut the squared error by "
                               f"{entry['gain_per_game']:+.2f} per game over {entry['check_games']:,} "
                               f"game(s); applied to the next card")
        out[tier] = entry
    return out


def payload(verdicts: Iterable[LayerVerdict], *, as_of: str, frame: pd.DataFrame,
            days_priced: list[str], notes: list[str] | None = None,
            tuning: Mapping | None = None) -> dict:
    verdicts = list(verdicts)
    tuning = dict(tuning if tuning is not None else tune(frame, verdicts))
    return {
        "as_of": str(as_of)[:10],
        "window": {
            "days": sorted(days_priced),
            "games": int(len(frame)),
        },
        "rule": {
            "window_days": WINDOW_DAYS, "min_games": MIN_GAMES, "min_days": MIN_DAYS,
            "drop_z": DROP_Z, "add_z": ADD_Z, "move_floor": MOVE_FLOOR,
            "score": "squared error of margin plus total, points, against the final score",
        },
        "switches": {v.key: v.on for v in verdicts},
        "layers": [asdict(v) for v in verdicts],
        "tuning": tuning,
        "scales": {t: dict(e["scales"]) for t, e in tuning.items() if e.get("applied")},
        "notes": list(notes or []),
    }


def render(record: Mapping) -> str:
    lines = [
        f"# Layer audit, {record['as_of']}",
        "",
        f"Re-priced {len(record['window']['days'])} slate day(s), {record['window']['games']:,} "
        "games, walk-forward. Each layer is judged on the games it moved: the "
        "drop in squared error of margin plus total per game when it is in "
        "(positive helps), clustered by day.",
        "",
        "| Layer | On the card | Declared | Games | Days | Gain per game | z | Best scale | Why |",
        "|:--|:--|:--|--:|--:|--:|--:|--:|:--|",
    ]
    for v in record["layers"]:
        gain = "—" if v["gain_per_game"] is None else f"{v['gain_per_game']:+.2f}"
        z = "—" if v["z"] is None else f"{v['z']:+.2f}"
        k = v.get("best_scale")
        k = "—" if k is None else f"x{k:.2f}"
        lines.append(
            f"| {v['label']} | {'on' if v['on'] else 'off'} | {'on' if v['default'] else 'off'} "
            f"| {v['games']:,} | {v['days']} | {gain} | {z} | {k} | {v['reason']} |"
        )
    tuning = record.get("tuning") or {}
    if tuning:
        keys = sorted({k for e in tuning.values() for k in e.get("scales", {})})
        labels = [CF.LABELS.get(k, k) for k in keys]
        lines += [
            "",
            "## The weights the next card carries, per tier (decision 138)",
            "",
            "Each layer's move as built is x1.00. The multiples are fitted on the "
            "tier's D-I against D-I games, shrunk toward x1.00, and reach the card "
            "only when a walk-forward check over the window cut the squared error.",
            "",
            "| Tier | Applied | " + " | ".join(labels) + " | Check |",
            "|:--|:--|" + "--:|" * len(keys) + ":--|",
        ]
        for tier, e in tuning.items():
            cells = [f"x{e['scales'][k]:.2f}" if k in e.get("scales", {}) else "—" for k in keys]
            lines.append(f"| {tier.replace('_', '-')} | {'yes' if e.get('applied') else 'no'} | "
                         + " | ".join(cells) + f" | {e.get('reason', '')} |")
    for note in record.get("notes") or []:
        lines += ["", f"- {note}"]
    lines += [
        "",
        "**Best scale** is the multiple of each layer's move that would have "
        "fitted this window's finals best (x1.00 is the layer as built, x0.00 "
        "is the layer off), one layer at a time over every tier. It is a "
        "diagnostic; the weights the card carries are the per-tier table above.",
        "",
        "Judged on results, not prices. Nothing here is a claim that a layer "
        "beats the market; that is the price backtest's question.",
        "",
    ]
    return "\n".join(lines)


def save(record: Mapping, raw_dir: Path | str | None) -> Path:
    path = CF.layer_audit_path(raw_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
