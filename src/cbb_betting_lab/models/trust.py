"""How far the card trusts the model against the price, per tier.

Cooper, 2026-10-30: build the plan's upgrades "how you see fit". This is the
first of them, borrowed from the NHL lab's `self_learning.py`, and it answers
the failure this lab has measured rather than guessed at: the model loses to
the de-vigged market on Brier in every tier, it is about ten points
overconfident on the bets it selects, and a higher edge bar makes that worse.

**The rule.** Before the card asks whether a wager clears the edge bar, the
model's probability is pulled toward the market's::

    trusted = market + w_tier * (model - market)

where `market` is the de-vigged two-sided price (each book's own pair,
normalised, the median across books) and `w_tier` is how much of the model's
disagreement with that price has actually been realised in that tier. `w = 1`
is the model as it stands; `w = 0` is the market, which can never clear the
bar because the market's own fair price carries no edge.

**Where `w` comes from, conditioned on what, known when.**

* **The seed** is the disagreement coefficient `cbb_forecast_skill.json`
  fitted per tier over the six bought seasons (`outcome ~ market +
  (model - market)`, clustered; the same regression, so the same `w`). Every
  one of those seasons ended before this season opened, so the seed is known
  on every day it is applied, and it is applied only from `TRUST_FROM`. A
  price backtest over those same seasons must never price with it: that would
  fit `w` on the games it then grades.
* **The live update** is the same regression on this season's settled forward
  ledger, through the same de-vig (scope `wager`, because a frozen row is the
  best price and not one book's quote), with the seed as a ridge prior worth
  `PRIOR_ROWS` rows. Only rows settled before the card's day are read.
* **The closing-line update** (decision 94, Cooper 2026-11-09: *"Do all 5"*)
  is the same regression with the close in place of the result: (closing
  chance - market) on (model - market), over every frozen full-game team row
  in the closing-line alarm's markets whose game tipped before the card's day
  and whose close the line-movement captures hold (`closing_alarm.
  close_probability`). A result is one coin flip; where the market closed is
  what the whole market learned before tip, so it reads in days what results
  read in months. Each such row counts `CLV_WEIGHT` times a settled one in the
  same ridge. Registered as `trust_clv_2026_11_09`, one per tier.
* `w` is clamped to `[0, 1]`: below zero would bet against the model's own
  opinion, above one would amplify an opinion this lab has never shown is
  realised.

**What it is not.** It reads no price the card does not already hold, spends no
credit, and touches neither the allowlist nor the forward ledger: the ledger
keeps freezing the model's own probability, so the forward test still measures
the model and a later reading can re-derive any `w` from it. It is a hypothesis
registered in the experiment ledger (`trust_learning_2026_10_30`) and is judged
where every other one is.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from statistics import NormalDist, median
from typing import Iterable, Mapping

import pandas as pd

#: The first slate day the trust table is applied. The seed is fitted on
#: seasons that all end before it.
TRUST_FROM = "2026-11-01"

#: The seed's weight as a ridge prior, in ledger rows at a typical
#: disagreement. A season's forward ledger overtakes it in a few weeks.
PRIOR_ROWS = 2000
#: The typical squared disagreement (ten points) that turns `PRIOR_ROWS` into
#: a penalty on the sum of squares.
TYPICAL_DISAGREEMENT_SQ = 0.01

#: The seed's source, under `data/outputs/`.
SEED_RECORD = "cbb_forecast_skill.json"

#: How many settled results one closing-line row is worth in the ridge. A
#: closing price moves far less than a result, so its residual is far less
#: noisy; four is this lab's choice, made before any weight was read, and
#: deliberately well short of the variance ratio, because rows on one game's
#: ladder are not independent.
CLV_WEIGHT = 4.0

#: Tiers with no seed and no ledger rows get this: the market.
UNSEEDED = 0.0


def clamp(w: float) -> float:
    return max(0.0, min(1.0, float(w)))


@dataclass(frozen=True)
class TierTrust:
    tier: str
    seed: float
    seed_rows: int
    ledger_rows: int
    weight: float
    clv_rows: int = 0


@dataclass
class TrustTable:
    """`w` per tier, and how each was arrived at."""

    day: str
    by_tier: dict[str, TierTrust] = field(default_factory=dict)
    active: bool = True
    reason: str = ""

    def weight(self, tier: str) -> float:
        found = self.by_tier.get(str(tier or ""))
        return found.weight if found is not None else UNSEEDED

    def line(self) -> str:
        if not self.active:
            return f"Trust in the model against the price: not applied ({self.reason})."
        parts = [
            f"{t.tier.replace('_', '-')} {t.weight:.3f} (seed {t.seed:.3f}, "
            f"{t.ledger_rows:,} settled forward row(s), {t.clv_rows:,} closing-line row(s))"
            for t in sorted(self.by_tier.values(), key=lambda t: t.tier)
        ]
        return (
            "Trust in the model against the price, per tier (0 is the market, 1 "
            "is the model as it stands): " + "; ".join(parts) + ". Every wager's "
            "probability is pulled to market + trust x (model - market) before "
            "the edge bar; a wager with no two-sided price carries no trusted "
            "opinion."
        )


def seed_from_record(path: Path | str) -> dict[str, tuple[float, int]]:
    """tier -> (clamped disagreement coefficient, rows it was fitted on)."""
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: dict[str, tuple[float, int]] = {}
    for tier in record.get("by_tier") or []:
        fit = tier.get("fit") or {}
        if not fit.get("fitted"):
            continue
        for coefficient in fit.get("coefficients") or []:
            if coefficient.get("name") != "disagreement" or not coefficient.get("enough_evidence"):
                continue
            estimate = coefficient.get("estimate")
            if isinstance(estimate, (int, float)) and math.isfinite(estimate):
                out[str(tier.get("label"))] = (clamp(estimate), int(tier.get("rows") or 0))
    return out


def _settled_pairs(ledger: pd.DataFrame, *, before: str) -> pd.DataFrame:
    """Settled won/lost ledger rows before `before`, with a de-vigged price."""
    from cbb_betting_lab.reports import forecast_skill as FS

    if ledger is None or ledger.empty:
        return pd.DataFrame()
    frame = ledger.copy()
    frame = frame[frame["snapshot_date"].astype(str) < str(before)]
    frame = frame[frame["outcome"].astype(str).isin(["won", "lost"])]
    # Team markets only: the seed was fitted on them, and a player row here
    # would be graded by a module the player census does not guard.
    frame = frame[frame["player"].fillna("").astype(str).str.strip() == ""]
    if frame.empty:
        return frame
    frame, _census = FS.devig(frame, scope="wager")
    frame["model_probability"] = pd.to_numeric(frame["model_probability"], errors="coerce")
    frame = frame.dropna(subset=["market_implied", "model_probability"])
    return frame.assign(won=(frame["outcome"].astype(str) == "won").astype(float))


def _clv_pairs(ledger: pd.DataFrame, captures: pd.DataFrame | None, *, before: str) -> pd.DataFrame:
    """Frozen full-game team rows whose game tipped before `before`, with a
    de-vigged price and the closing chance of their side (`close`)."""
    from cbb_betting_lab.reports import closing_alarm as CA
    from cbb_betting_lab.reports import forecast_skill as FS

    if ledger is None or ledger.empty or captures is None or captures.empty:
        return pd.DataFrame()
    store = captures[pd.to_datetime(captures["captured_at"], utc=True, errors="coerce")
                     < pd.Timestamp(str(before), tz="UTC")]
    close = CA.closing_consensus(store)
    if not close:
        return pd.DataFrame()
    frame = ledger.copy()
    frame = frame[frame["snapshot_date"].astype(str) < str(before)]
    tipped = pd.to_datetime(frame["commence_time"], utc=True, errors="coerce") < pd.Timestamp(str(before), tz="UTC")
    frame = frame[tipped]
    frame = frame[frame["market"].astype(str).isin(CA.MARKETS)]
    frame = frame[frame["segment"].astype(str).isin(CA.FULL_GAME)]
    frame = frame[frame["player"].fillna("").astype(str).str.strip() == ""]
    if frame.empty:
        return frame
    frame, _census = FS.devig(frame, scope="wager")
    frame["model_probability"] = pd.to_numeric(frame["model_probability"], errors="coerce")
    frame = frame.dropna(subset=["market_implied", "model_probability"])
    if frame.empty:
        return frame
    frame = frame.assign(close=[CA.close_probability(r, close) for r in frame.to_dict("records")])
    return frame.dropna(subset=["close"])


def posterior(seed: float, pairs: pd.DataFrame, clv: pd.DataFrame | None = None) -> float:
    """Ridge regression of (won - market) on (model - market), shrunk to the
    seed, with each closing-line row's (close - market) counted `CLV_WEIGHT`
    times beside the results."""
    penalty = PRIOR_ROWS * TYPICAL_DISAGREEMENT_SQ
    num, den = penalty * seed, penalty
    if pairs is not None and not pairs.empty:
        d = (pairs["model_probability"] - pairs["market_implied"]).to_numpy(dtype=float)
        r = (pairs["won"] - pairs["market_implied"]).to_numpy(dtype=float)
        num += float((d * r).sum())
        den += float((d * d).sum())
    if clv is not None and not clv.empty:
        d = (clv["model_probability"] - clv["market_implied"]).to_numpy(dtype=float)
        r = (clv["close"] - clv["market_implied"]).to_numpy(dtype=float)
        num += CLV_WEIGHT * float((d * r).sum())
        den += CLV_WEIGHT * float((d * d).sum())
    return clamp(num / den)


def build(day: str, *, outputs_dir: Path | str, ledger: pd.DataFrame | None,
          captures: pd.DataFrame | None = None) -> TrustTable:
    """The table the card prices `day` with. `captures`, the line-movement
    store, adds the closing-line update; absent, results alone update it."""
    if str(day) < TRUST_FROM:
        return TrustTable(day=str(day), active=False,
                          reason=f"{day} is before {TRUST_FROM}, the first day the seed is known")
    seeds = seed_from_record(Path(outputs_dir) / SEED_RECORD)
    if not seeds:
        return TrustTable(day=str(day), active=False,
                          reason=f"no fitted disagreement coefficient in {SEED_RECORD}")
    pairs = _settled_pairs(ledger, before=str(day)) if ledger is not None else pd.DataFrame()
    try:
        clv = _clv_pairs(ledger, captures, before=str(day)) if ledger is not None else pd.DataFrame()
    except Exception:  # noqa: BLE001 - an unreadable store is results only, never no table
        clv = pd.DataFrame()
    table = TrustTable(day=str(day))
    for tier, (seed, rows) in seeds.items():
        mine = pairs[pairs["tier"].astype(str) == tier] if not pairs.empty else pairs
        closing = clv[clv["tier"].astype(str) == tier] if not clv.empty else clv
        table.by_tier[tier] = TierTrust(tier, seed, rows, int(len(mine)), posterior(seed, mine, closing),
                                        int(len(closing)))
    return table


def _record(wager) -> dict:
    return {
        "event_id": wager.event_id, "market": wager.market, "segment": wager.segment,
        "player": wager.player, "selection": wager.selection, "line": wager.line,
    }


#: The fewest books that must quote both sides before a wager has a fair price
#: (decision 81, Cooper 2026-11-08). One or two books on a long alternate rung
#: are a thin, stale or mispriced quote, and the first week's card bought
#: mostly those: +200 to +430 alternate spreads whose "fair" price was one
#: book's own two-sided quote. A wager below the floor has no fair price, so
#: under an active trust table it has no trusted opinion and cannot be picked.
MIN_FAIR_BOOKS = 3

#: How one book's two-sided quote becomes a fair probability (decision 108,
#: 2026-11-18). Until then it was proportional (each side's implied
#: probability over their sum), which leaves the whole favourite-longshot bias
#: in the longshot's "fair" price: over 605 games' closing moneylines this
#: season, sides proportional put at 4.1% won 1.5% and power put at 1.7%;
#: sides proportional put at 11.7% won 8.9% and power put at 8.7%. The card,
#: with trust at zero, was a price shop against that inflated fair price, so
#: its "edge" lived in long underdogs: 209 of the 230 sides a 2% bar picked
#: against proportional were +300 or longer, and 7% of them beat the
#: power-devigged close. Power is `a**k + b**k = 1`, solved per book.
FAIR_DEVIG = "power"


def power_fair(first: float, second: float) -> float | None:
    """The power de-vig of `first` against `second`: `first**k` with
    `first**k + second**k == 1`. None for a pair that is not a real two-sided
    quote (a side outside (0, 1), or no overround), never the proportional
    answer in disguise."""
    try:
        a, b = float(first), float(second)
    except (TypeError, ValueError):
        return None
    if not (0.0 < a < 1.0 and 0.0 < b < 1.0) or not a + b > 1.0:
        return None
    low, high = 1.0, 2.0
    while a**high + b**high > 1.0:
        high *= 2.0
        if high > 1e6:
            return None
    for _ in range(80):
        mid = 0.5 * (low + high)
        if a**mid + b**mid > 1.0:
            low = mid
        else:
            high = mid
    return float(a ** (0.5 * (low + high)))


def fair_from_pair(first: float, second: float) -> float | None:
    """One book's fair probability of `first`, by :data:`FAIR_DEVIG`."""
    if FAIR_DEVIG == "power":
        return power_fair(first, second)
    total = first + second
    return first / total if total > 1.0 else None


#: Decision 122 (Cooper, 2026-11-26): where the reference book
#: (`odds_api.REFERENCE_BOOKMAKERS`, the sharpest market there is) quotes both
#: sides of a wager at its own number, its power-de-vigged price IS the fair
#: price, in place of the US books' median. Its quotes never become a price
#: the card can take. `REFERENCE_ON = False` restores the median everywhere.
REFERENCE_ON = True


def reference_probabilities(wagers: Iterable) -> dict[tuple, float]:
    """Wager key -> the reference book's own de-vigged probability (one book)."""
    return market_probabilities(wagers, min_books=1)


def market_probabilities(
    wagers: Iterable, min_books: int | None = None, reference: Mapping | None = None
) -> dict[tuple, float]:
    """Wager key -> de-vigged market probability, the median over books that
    quote both sides, when at least `MIN_FAIR_BOOKS` do. A wager with fewer is
    absent: a missing price stays missing, and a thin one is not a price."""
    floor = MIN_FAIR_BOOKS if min_books is None else int(min_books)
    from cbb_betting_lab.reports import forecast_skill as FS

    wagers = list(wagers)
    by_pair: dict[tuple, list] = {}
    for wager in wagers:
        key = FS.pair_key(_record(wager))
        if key is not None:
            by_pair.setdefault(key, []).append(wager)
    out: dict[tuple, float] = {}
    for sides in by_pair.values():
        if len(sides) != 2 or sides[0].selection == sides[1].selection:
            continue
        first, second = sides
        a = {q.book: FS.implied_probability(q.american_odds) for q in first.quotes}
        b = {q.book: FS.implied_probability(q.american_odds) for q in second.quotes}
        fair = []
        for book in a.keys() & b.keys():
            total = a[book] + b[book]
            if total == total and total > FS.MINIMUM_OVERROUND:
                value = fair_from_pair(a[book], b[book])
                if value is not None:
                    fair.append(value)
        if fair and len(fair) >= floor:
            out[first.key] = float(median(fair))
            out[second.key] = 1.0 - out[first.key]
    if reference and REFERENCE_ON:
        for wager in wagers:
            value = reference.get(wager.key)
            if value is not None and value == value:
                out[wager.key] = float(value)
    return out


#: Decision 130 (Cooper, 2026-12-09, *"do all 4"*): an alternate rung's own
#: two-sided quotes carry the ladder's hold, and the card's alternate ladders
#: lost 1.6% to 3.3% of closing-line value in every tier. A rung's fair price
#: is now ALSO read off its main market: the main line's fair probability
#: places the market's mean, a normal of `LADDER_SIGMA` points spreads it, and
#: the rung's number is read off that curve. The card takes whichever fair
#: price is LESS favourable to the wager, so this can only raise a rung's bar
#: and never lower one; a rung with no fair price of its own still has none.
#: `LADDER_ON = False` restores the rung's own de-vig everywhere.
LADDER_ON = True
#: Alternate market -> the main market its ladder hangs from.
LADDER_ANCHOR: dict[str, str] = {
    "alternate_spread": "spread",
    "alternate_total_points": "total_points",
    "alternate_team_total": "team_total",
}
#: The standard deviation of the final about the main market's line, in
#: points, measured over this season's forward ledger to 2026-12-07: home
#: margin about the spread 11.9 (1,455 games), total about the total 16.8
#: (1,157), a team's points about its team total 10.6 (1,447).
LADDER_SIGMA: dict[str, float] = {"spread": 12.0, "total_points": 17.0, "team_total": 10.5}
_LADDER_CLIP = 0.01


def _side_and_sign(selection: str) -> tuple[str, float] | None:
    """(team, sign) for a selection: the sign is +1 where the wager wins
    above the mean (home handicap, an over) and -1 where it wins below it."""
    sel = str(selection or "")
    if sel == "home":
        return "", 1.0
    if sel == "away":
        return "", -1.0
    if sel in ("over", "under"):
        return "", 1.0 if sel == "over" else -1.0
    if "_" in sel:
        team, side = sel.split("_", 1)
        if side in ("over", "under"):
            return team, 1.0 if side == "over" else -1.0
    return None


def _ladder_mean(anchor: str, selection: str, line: float, p: float) -> tuple[str, float] | None:
    """The market's mean (home margin, total, or one team's points) implied by
    the fair probability `p` of one main-market wager."""
    side = _side_and_sign(selection)
    if side is None:
        return None
    team, sign = side
    sigma = LADDER_SIGMA[anchor]
    z = NormalDist().inv_cdf(min(max(p, _LADDER_CLIP), 1 - _LADDER_CLIP))
    if anchor == "spread":
        # home covers when M + line > 0; away covers when line - M > 0.
        mean = sigma * z - line if sign > 0 else line - sigma * z
    else:
        # over wins when T > line; under wins when T < line.
        mean = line + sign * sigma * z
    return team, mean


def _ladder_probability(anchor: str, selection: str, line: float, mean: float) -> float | None:
    side = _side_and_sign(selection)
    if side is None:
        return None
    _team, sign = side
    sigma = LADDER_SIGMA[anchor]
    if anchor == "spread":
        z = (mean + line) / sigma if sign > 0 else (line - mean) / sigma
    else:
        z = sign * (mean - line) / sigma
    return NormalDist().cdf(z)


def ladder_probabilities(wagers: Iterable, market: Mapping) -> dict[tuple, float]:
    """Alternate-rung key -> its fair probability read off the main market
    (decision 130). A rung whose main market has no fair price is absent."""
    if not LADDER_ON:
        return {}
    wagers = list(wagers)
    anchors = set(LADDER_ANCHOR.values())
    means: dict[tuple, list] = {}
    for wager in wagers:
        if wager.market not in anchors or wager.key not in market or wager.line is None:
            continue
        try:
            line = float(wager.line)
            p = float(market[wager.key])
        except (TypeError, ValueError):
            continue
        if line != line or p != p:
            continue
        found = _ladder_mean(wager.market, wager.selection, line, p)
        if found is None:
            continue
        team, mean = found
        means.setdefault((wager.event_id, wager.segment, wager.market, team), []).append(mean)
    out: dict[tuple, float] = {}
    for wager in wagers:
        anchor = LADDER_ANCHOR.get(wager.market)
        if anchor is None or wager.line is None:
            continue
        side = _side_and_sign(wager.selection)
        if side is None:
            continue
        found = means.get((wager.event_id, wager.segment, anchor, side[0]))
        if not found:
            continue
        try:
            line = float(wager.line)
        except (TypeError, ValueError):
            continue
        if line != line:
            continue
        value = _ladder_probability(anchor, wager.selection, line, float(median(found)))
        if value is not None:
            out[wager.key] = value
    return out


def apply(
    probabilities: Mapping, wagers: Iterable, table: TrustTable | None, reference: Mapping | None = None
) -> dict:
    """The probability map the edge bar reads. Unchanged when `table` is absent
    or inactive; otherwise every wager is pulled toward its market price, and a
    wager with no two-sided price is dropped (no trusted opinion)."""
    if table is None or not table.active:
        return dict(probabilities or {})
    wagers = list(wagers)
    market = market_probabilities(wagers, reference=reference)
    # Decision 130: a rung is held to the less favourable of its own fair
    # price and the one its main market implies. Only ever raises a bar.
    for key, value in ladder_probabilities(wagers, market).items():
        if key in market:
            market[key] = min(market[key], value)
    out: dict = {}
    for wager in wagers:
        raw = (probabilities or {}).get(wager.key)
        try:
            raw = float(raw)
        except (TypeError, ValueError):
            continue
        if raw != raw or wager.key not in market:
            continue
        m = market[wager.key]
        out[wager.key] = m + table.weight(wager.tier) * (raw - m)
    return out
