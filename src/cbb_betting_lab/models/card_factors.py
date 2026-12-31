"""Tonight's context, layered onto the ratings on the one seam the card reads.

`ratings.matchup` prices a game from three numbers: each side's adjusted
efficiency, the tempo, and the venue. Those are the *season* view of a team.
This module adds what tonight knows that the season does not, in the order the
card applies it, and records each layer so a reader can see what moved the
price and by how much:

1. **Team strength** — the fitted ratings on a neutral floor.
2. **Home court** — the tier's measured home effect, plus the building's own
   shrunk departure from it (`HOME_COURT_DEPARTURE`).
3. **Last five games** — each side's net efficiency over its last
   `FORM_GAMES`, against what the ratings expected of those games, shrunk at
   `FORM_SHRINKAGE_GAMES` (five games keep a quarter of the move) and clamped
   to `FORM_CLAMP` per 100 possessions.
4. **Rest** — days since each side's last game, in four buckets, with each
   bucket's effect fitted from the history the ratings were fitted on, per
   tier where the tier has enough games and league-wide where it does not.
5. **Who is missing** — a rotation player (`ROTATION_MINUTES` a game over the
   club's last `ROTATION_WINDOW`) who did not play in the club's most recent
   game is treated as out tonight, and `AVAILABILITY_SHARE` of his share of
   the club's points comes off its attack, floored at `AVAILABILITY_FLOOR`.
   Read off the box scores, because no free lineup feed exists for this sport.
6. **Second opinion** — a published ratings table fetched the same morning
   (`scripts/fetch_second_opinion.py`), blended at `BLEND_WEIGHT` on offence,
   defence and tempo. Only a table dated on or before the day and no older
   than `SECOND_OPINION_MAX_AGE_DAYS` is read, so a walk-forward over past days
   prices without it rather than with tomorrow's.

**The layer audit switches layers on and off (Cooper, 2026-10-30).** Every
layer above but team strength, and the `CANDIDATE_LAYERS` after it, is
computed on every game whether it is on the card or not; a layer that is off
moves nothing and leaves what it *would* have moved in `context["shadow"]`.
Which are on is read from the audit `scripts/run_layer_audit.py` writes each
gameday run (`models/layer_audit.py`), under the second opinion's rule: only
an audit dated on or before the day and no older than
`LAYER_AUDIT_MAX_AGE_DAYS` is read, so a walk-forward over past days prices
with the declared defaults (`default_switches`) and never with a verdict
reached later. The audit judges results, never prices: a layer is kept when
it makes the predicted margin and total closer to what happened.

Every constant here is this lab's choice, made before any price was read.
None of it was measured against prices before it went on the card; the price
backtest prices through the same seam and is where that measurement lives.

**Walk-forward.** Every frame handed to :func:`build_context` must already be
cut strictly before the day, as `fit` demands of its own history; a row dated
on or after the day raises rather than being filtered, because a filter that
quietly removes a leak looks exactly like no leak.

**What a layer carries.** Each entry in `Matchup.layers` is the price *after*
that layer: both sides in points per 100 possessions and the possessions. No
win chance is computed here, because the joint distribution costs about a
third of a second a game and this seam is called for every event of every day
of a walk-forward; a reader that wants a win chance per layer builds one from
the final distribution it already has (`web/build_board_json.py` does).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

import numpy as np
import pandas as pd

from cbb_betting_lab.competitions import CBB
from cbb_betting_lab.conferences import Tier
from cbb_betting_lab.population import VenueState
from cbb_betting_lab.season import clean_text

# --- the constants, all this lab's choice -----------------------------------

#: Games in the form window, and the shrinkage that decides how much of the
#: window's residual is believed: n / (n + FORM_SHRINKAGE_GAMES).
FORM_GAMES = 5
FORM_SHRINKAGE_GAMES = 15
#: The most a side's net efficiency may move on form, per 100 possessions.
FORM_CLAMP = 3.0

#: Days since the last game -> bucket. The third is the reference: every
#: effect is relative to ordinary rest.
REST_BUCKETS: tuple[tuple[str, int, int], ...] = (
    ("second game in two days", 1, 1),
    ("one day off", 2, 2),
    ("ordinary rest", 3, 5),
    ("six or more days off", 6, 10**6),
)
REST_REFERENCE = "ordinary rest"
#: A bucket's fitted effect is shrunk by n / (n + REST_SHRINKAGE_GAMES) and
#: clamped to REST_CLAMP per 100 possessions. A tier needs REST_MIN_TIER_GAMES
#: in a bucket to carry its own effect; otherwise the league-wide one applies.
REST_SHRINKAGE_GAMES = 300
REST_CLAMP = 2.0
REST_MIN_TIER_GAMES = 150

#: A rotation player averages this many minutes over the club's last
#: ROTATION_WINDOW games, with at least ROTATION_MIN_APPEARANCES of them played.
ROTATION_MINUTES = 18.0
ROTATION_WINDOW = 8
ROTATION_MIN_APPEARANCES = 3
#: How much of a missing player's share of the club's points comes off its
#: attack, and the floor the attack cannot drop below.
AVAILABILITY_SHARE = 0.5
AVAILABILITY_FLOOR = 0.92

#: The second opinion's weight on offence, defence and tempo. 0.5 until
#: 2026-11-19; **0.9 from decision 112**: the first audit that could see the
#: second opinion (dated KenPom copies, decision 110) measured 0.5 best scaled
#: by 1.96 over 773 games (z +5.82), which is 0.98, and 0.9 rounds it down.
#: **1.0 from decision 116**: the 2026-11-20 audit measured 0.9 best scaled by
#: 1.10 over 802 games (z +4.96), which is 0.99.
BLEND_WEIGHT = 1.0
SECOND_OPINION_MAX_AGE_DAYS = 2
#: A source read for longer than `SECOND_OPINION_MAX_AGE_DAYS` (decision 127,
#: Cooper 2026-12-04: *"use the ratings all week?"*). T-Rank reaches the lab
#: only as a table Cooper copies by hand (`data/manual/ratings_drop/trank_*`),
#: about once a week, so it counts for seven days. Every other source keeps
#: the two-day rule.
SECOND_OPINION_MAX_AGE_BY_SOURCE: dict[str, int] = {"trank": 7}


def second_opinion_max_age(source: str) -> int:
    """How many days a table from `source` is read after its date."""
    return SECOND_OPINION_MAX_AGE_BY_SOURCE.get(str(source), SECOND_OPINION_MAX_AGE_DAYS)
SECOND_OPINION_MIN_TEAMS = 300
SECOND_OPINION_DIR = "second_opinion"
SECOND_OPINION_COLUMNS = (
    "as_of", "season", "source", "team", "team_id", "adj_off", "adj_def", "adj_tempo",
)

#: Whether each venue's own shrunk departure is applied on top of its tier's
#: effect. `fit` applies it only when the recorded `venue_home_effect` verdict
#: ships; the card applies it here regardless, by Cooper's call (CLAUDE.md,
#: 2026-10-26), and the layer records which of the two put it there.
HOME_COURT_DEPARTURE = True

#: The early-season home bonus (decision 83, Cooper 2026-11-08). In November a
#: true home side wins by more than the model says: the November schedule is
#: full of buy games, in which a stronger host pays a weaker visitor to come to
#: its building, and a prior built from last season does not see the gap the
#: buy game was arranged to exploit. Measured walk-forward before it was built:
#: the model's true-home margins ran short by 2.66 points over the first
#: `EARLY_HOME_BONUS_DAYS` of 2024-25 and 2025-26 (1,059 games) and by about
#: 0.7 the other way mid-season, so the bonus fades linearly to zero.
#: Fitted on one November and tested on the other it cut the margin miss in
#: both directions (10.82 -> 10.62 and 10.75 -> 10.66), and on the first week
#: of 2026-27, which it was not fitted on, 10.46 -> 10.22. Applied only at a
#: true home venue (`VenueState.HOME`), never on a neutral or quasi-neutral
#: floor, on top of the tier's effect, inside the home-court layer.
#:
#: **It fades over three weeks, not six (decision 109, Cooper 2026-11-19).**
#: On 2026-11-13 and 11-14 the card's home-side margin bias read -4.2 over 112
#: games, with the bonus still worth about 1.9 points. Fitted with hindsight
#: ratings, the true-home residual in 2024-25's and 2025-26's first weeks is
#: within six tenths of a point of zero: the 2.66 was the walk-forward PRIOR missing
#: the buy-game gap, which decision 80's re-scaled prior now carries, so the
#: bonus is spent by the second week and was double-counting after it.
EARLY_HOME_BONUS_POINTS = 2.66
EARLY_HOME_BONUS_DAYS = 21


def early_home_bonus(season_day) -> float:
    """Points of margin added to a true home side, `season_day` days after the
    season's first game: the full bonus on opening day, none from
    `EARLY_HOME_BONUS_DAYS` on. An unknown day moves nothing."""
    try:
        day = float(season_day)
    except (TypeError, ValueError):
        return 0.0
    if day != day or day < 0 or day >= EARLY_HOME_BONUS_DAYS:
        return 0.0
    return EARLY_HOME_BONUS_POINTS * (1.0 - day / EARLY_HOME_BONUS_DAYS)

#: The layers, in the order they are applied, with the label a page shows.
LAYERS: tuple[tuple[str, str], ...] = (
    ("strength", "Team strength"),
    ("home_court", "Home court"),
    ("form", "Last five games"),
    ("rest", "Rest"),
    ("lineup", "Who is missing"),
    ("second_opinion", "Second opinion"),
)
#: Layers the audit may ADD: computed on every game, kept in the shadow, and
#: put on the card only when the audit has measured that they predict results
#: better (`layer_audit.ADD_Z`). Off by default. Applied after the six above,
#: in this order, when on.
CANDIDATE_LAYERS: tuple[tuple[str, str], ...] = (
    ("pace_form", "Pace, last five games"),
    ("three_point_luck", "Three-point defence luck"),
    ("lineup_strict", "Who is missing, two games running"),
    ("travel", "Travel and time zones"),
    ("shooting_luck", "Shooting luck"),
    ("shot_quality", "Shot quality inside the arc"),
    ("market_ratings", "Ratings from the betting lines"),
    ("lineup_minutes", "Who is missing, by minutes"),
    ("november_form", "Early-season form, learned faster"),
    ("four_factors", "Four-factor style matchup"),
    ("close_game_luck", "Close-game luck"),
    ("kenpom", "KenPom's projection"),
    ("margin_stretch", "Margin stretch"),
)
#: Layers built on a paid subscription's data (decision 132). The public board
#: never shows one as a step of its own: KenPom's projection moves the price a
#: stated share of the way to KenPom's score, so its own step between two
#: published ones would publish that score. `web/build_board_json.py` folds it
#: into the step before.
PAID_LAYERS: frozenset = frozenset({"kenpom"})
#: `lineup_strict`: a rotation player counts as out only after missing this
#: many of the club's games in a row. When on, it replaces the single-game
#: rule's factor rather than stacking on it.
LINEUP_STRICT_GAMES = 2
#: `lineup_minutes` (decision 89): the same absences, costed by the share of
#: the club's MINUTES the missing players carried rather than its points. When
#: on, it replaces the single-game rule's factor rather than stacking on it.
#: Decision 88 measured it no better than the points share over 18,272
#: team-games; it is built so the layer audit, and not a one-off measurement,
#: decides whether it reaches the card.
LINEUP_WEIGHT_POINTS = "points"
LINEUP_WEIGHT_MINUTES = "minutes"
#: `november_form` (decision 89): every game of the season so far, not the last
#: five, shrunk at `NOVEMBER_FORM_SHRINKAGE_GAMES` rather than
#: `FORM_SHRINKAGE_GAMES`, for the first `NOVEMBER_FORM_DAYS` days of the
#: season. It is the faster November learning of *"DO all 7"* expressed as a
#: layer the audit can switch, rather than as a weaker prior every reader would
#: get: halving the prior's strength helped the first week of 2026-27 and hurt
#: November of 2024 and 2025 (decision 88). When on, it replaces the form
#: layer's move inside that window; outside it it moves nothing.
NOVEMBER_FORM_SHRINKAGE_GAMES = 5
NOVEMBER_FORM_DAYS = 30
NOVEMBER_FORM_CLAMP = 5.0
#: Corrections applied after every layer and candidate, on by default and
#: switchable by the audit like a declared layer, shown on a game's page only
#: when they move its price (decision 117: `models/spread_bias.py`).
CORRECTIONS: tuple[tuple[str, str], ...] = (
    ("spread_bias", "Spread bias against the market"),
)
LABELS = dict(LAYERS + CANDIDATE_LAYERS + CORRECTIONS)
#: The layers the audit may switch. Team strength is the model, not a layer
#: on it, and is never switched off.
SWITCHABLE: tuple[str, ...] = tuple(
    key for key, _ in LAYERS + CANDIDATE_LAYERS + CORRECTIONS if key != "strength"
)

#: Pace form: each side's possessions over its last `FORM_GAMES` against the
#: tempo the ratings expected, shrunk like net form and clamped per side.
#: Shrunk at 5 games, not 15, from 2026-11-19 (decision 110): the layer audit
#: of 2026-11-18 measured the move at 15 best scaled by 2.2 over 581 games
#: (z +1.06), and five games against five of shrinkage is 2.0 times the old
#: weight on a full last five. Still a candidate: off until the audit adds it.
PACE_FORM_SHRINKAGE_GAMES = 5
PACE_FORM_CLAMP = 6.0
#: Three-point defence luck: the points per 100 possessions a side's opponents
#: scored from three above what their attempts at the season's league-wide
#: rate would have made. Opponents' three-point accuracy is the least repeatable
#: part of a defence's record, so `THREE_LUCK_SHARE` of it is taken back off,
#: once a side has `THREE_LUCK_MIN_GAMES`, clamped to `THREE_LUCK_CLAMP`.
THREE_LUCK_SHARE = 0.5
THREE_LUCK_MIN_GAMES = 5
THREE_LUCK_CLAMP = 3.0

#: Travel: a side playing away from its own time zone gives up
#: `TRAVEL_PER_ZONE` per 100 possessions, net, for each hour between the
#: venue's zone and its home arena's, clamped to `TRAVEL_CLAMP`. Zones are
#: standard time by venue state (`STATE_UTC_OFFSET`); a state or territory not
#: in the table moves nothing rather than being guessed. A side at home, or
#: whose home state is not known, moves nothing.
TRAVEL_PER_ZONE = 0.75
TRAVEL_CLAMP = 2.25
STATE_UTC_OFFSET: dict[str, int] = {
    **{s: -5 for s in (
        "CT", "DE", "DC", "FL", "GA", "IN", "KY", "ME", "MD", "MA", "MI", "NH",
        "NJ", "NY", "NC", "OH", "PA", "RI", "SC", "VT", "VA", "WV", "PQ",
        "Bahamas", "Cayman Islands",
    )},
    **{s: -6 for s in (
        "AL", "AR", "IL", "IA", "KS", "LA", "MN", "MS", "MO", "NE", "ND", "OK",
        "SD", "TN", "TX", "WI",
    )},
    **{s: -7 for s in ("AZ", "CO", "ID", "MT", "NM", "UT", "WY")},
    **{s: -8 for s in ("CA", "NV", "OR", "WA")},
    "AK": -9,
    "HI": -10,
    "Virgin Islands": -4,
}
#: Shooting luck: a side's own three-point and free-throw accuracy is the least
#: repeatable part of its attack, so `SHOOTING_LUCK_SHARE` of the points per 100
#: it has scored above what its attempts were worth at the season's league-wide
#: rates is taken back off, once it has `SHOOTING_LUCK_MIN_GAMES`, clamped to
#: `SHOOTING_LUCK_CLAMP`. The attack-side twin of `three_point_luck`. This is a
#: box-score proxy for shot quality: the zone split in `models/shot_zones.py`
#: needs the play-by-play, which this seam is not handed.
SHOOTING_LUCK_SHARE = 0.5
SHOOTING_LUCK_MIN_GAMES = 5
SHOOTING_LUCK_CLAMP = 3.0
#: Shot quality inside the arc: from the play-by-play zone split
#: (`models/shot_zones.py`), the two-point points a side scored above what its
#: rim and mid-range attempts were worth at the season's league-wide rate per
#: zone, and the same for what its defence allowed. `SHOT_QUALITY_SHARE` of
#: each is taken back, per 100 possessions, once a side has
#: `SHOT_QUALITY_MIN_GAMES` charted games, clamped to `SHOT_QUALITY_CLAMP`.
#: Threes and free throws are left to the two luck layers, so the three never
#: count the same shot twice. Measured before it was built, walk-forward over
#: 2025 and 2026: blending the zone-expected and the actual points per shot
#: halfway cut the next game's squared error by 3.6% against the actual alone
#: (decision 68).
SHOT_QUALITY_SHARE = 0.5
SHOT_QUALITY_MIN_GAMES = 5
SHOT_QUALITY_CLAMP = 3.0
SHOT_QUALITY_ZONES = ("rim", "mid")
#: Ratings from the betting lines (`models/market_ratings.py`, decision 84):
#: the margin and the total moved `MARKET_BLEND_WEIGHT` of the way toward what
#: the two teams' market ratings, fitted from closing lines of games already
#: played, say of tonight. Margin and total both, so the totals side of the
#: card reads the market's view of each team's pace and scoring too.
#: **0.4 from 2026-12-09 (decision 130)**: the audit of 2026-12-07 measured
#: 0.5 best scaled by 0.70 over 797 games, which is 0.35; 0.4 rounds toward
#: the old weight, as decision 112 did.
MARKET_BLEND_WEIGHT = 0.4
#: `kenpom` (decision 96): the share of the way from the card's margin and
#: total to KenPom's own projected score (FanMatch) for the game. The same
#: mechanic as `market_ratings`. Declared at 0.5 before any price was read;
#: **0.85 from 2026-11-19 (decision 109)**: the layer audit of 2026-11-18
#: measured the move at 0.5 best scaled by 1.77 over 713 games (z +6.96),
#: which is 0.89 of the way, and 0.85 rounds that down rather than up.
#: **0.65 from 2026-11-19 (decision 112)**: the next morning's audit measured
#: 0.85 best scaled by 0.77 over 774 games (z +1.92), which is 0.65.
#: **0.7 from 2026-12-09 (decision 130)**: the audit of 2026-12-07 measured
#: 0.65 best scaled by 1.08 over 1,273 games (z +3.09), which is 0.70.
KENPOM_BLEND_WEIGHT = 0.7
#: `margin_stretch` (decision 109): the card's margin, after every other
#: layer, multiplied by this, the total untouched. Over the first fortnight of
#: 2026-27 the card's margins ran about 0.7 times the closing spread's, and a
#: margin that is compressed toward zero leans every side toward the underdog
#: and every total toward its own mean. A candidate like the rest: off until
#: the layer audit measures it moving margins toward the finals, and the
#: audit's `best_scale` then says how far the stretch should go
#: (1 + 0.15 x best_scale).
MARGIN_STRETCH = 1.15

#: Where the audit's switches are read from, and how stale they may be.
LAYER_AUDIT_DIR = "layer_audit"
LAYER_AUDIT_FILE = "latest.json"
LAYER_AUDIT_MAX_AGE_DAYS = 3
#: False while the audit itself re-prices past days, so its measurement is
#: always taken against the declared card and never against its own earlier
#: verdicts (`scripts/run_layer_audit.py` sets it).
READ_LAYER_AUDIT = True


#: Decision 130 (Cooper, 2026-12-09, *"do all 4"*): two candidates are
#: declared ON and one correction declared OFF, so the audit now has to
#: measure them out (or back in) rather than in. KenPom's projection and the
#: ratings from the betting lines were the candidates the audit rated best
#: (z +3.09 and +1.68 over 28 days to 2026-12-07); the spread-bias correction
#: was measured slightly hurting the projections (z -1.48, best scale x0.16).
DECLARED_ON: frozenset = frozenset({"kenpom", "market_ratings"})
DECLARED_OFF: frozenset = frozenset({"spread_bias"})


def default_switches() -> dict:
    """The declared card: the six layers on, the candidates off, then
    :data:`DECLARED_ON` on and :data:`DECLARED_OFF` off (decision 130)."""
    core = ({key for key, _ in LAYERS + CORRECTIONS} | DECLARED_ON) - DECLARED_OFF
    return {key: key in core for key in SWITCHABLE}


class WalkForwardViolation(ValueError):
    """A frame handed to the context carries a row from the day being priced."""


# --- the day's context --------------------------------------------------------


@dataclass
class SecondOpinion:
    """A published ratings table, as deviations from its own mean."""

    as_of: str
    source: str
    #: team_id -> (offence deviation, defence deviation, tempo deviation), each
    #: per 100 possessions (tempo in possessions) from the table's own mean,
    #: so the sign convention matches `Ratings.offence/defence/tempo`.
    teams: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.teams)


@dataclass
class DayContext:
    """Everything tonight's layers read, built once per day."""

    day: str
    #: team_id -> shrunk net form per 100, and the games it was read from.
    form: dict = field(default_factory=dict)
    form_games: dict = field(default_factory=dict)
    #: Days since the season's first game (0 on opening day), None unknown.
    season_day: int | None = None
    #: team_id -> days since its last game this season, None for an opener.
    rest_days: dict = field(default_factory=dict)
    #: (tier, bucket) -> effect per 100, net, relative to ordinary rest.
    rest_effects: dict = field(default_factory=dict)
    #: team_id -> the rotation players treated as out, and the attack factor.
    missing: dict = field(default_factory=dict)
    attack_factor: dict = field(default_factory=dict)
    #: The same under `LINEUP_STRICT_GAMES` games missed in a row (candidate).
    missing_strict: dict = field(default_factory=dict)
    attack_factor_strict: dict = field(default_factory=dict)
    #: The single-game absences costed by minutes share (candidate).
    attack_factor_minutes: dict = field(default_factory=dict)
    #: team_id -> season-to-date net residual, shrunk fast (candidate).
    november_form: dict = field(default_factory=dict)
    second_opinion: SecondOpinion | None = None
    #: team_id -> shrunk possessions residual over the last games (candidate).
    pace_form: dict = field(default_factory=dict)
    #: team_id -> points per 100 the defence's opponents made from three above
    #: expectation, times the share taken back (candidate).
    three_luck: dict = field(default_factory=dict)
    #: team_id -> its home arena's state (candidate: travel).
    home_state: dict = field(default_factory=dict)
    #: team_id -> the share of its own shooting over-performance taken back,
    #: per 100 of its possessions (candidate).
    shooting_luck: dict = field(default_factory=dict)
    #: team_id -> (attack, defence) two-point over-performance taken back, per
    #: 100 possessions (candidate).
    shot_quality: dict = field(default_factory=dict)
    #: Market ratings fitted from closing lines before the day (candidate).
    market_ratings: object = None
    #: The season's four factors, attack and defence (candidate, decision 92).
    four_factors: object = None
    #: team_id -> Wins Above Bubble so far (shown, never priced on its own).
    wab: dict = field(default_factory=dict)
    #: team_id -> close-game luck taken back, per 100 (candidate, decision 92).
    close_game_luck: dict = field(default_factory=dict)
    #: (home_id, away_id) -> (home points, away points, home win probability),
    #: KenPom's projection for the day's games (candidate, decision 96).
    kenpom: dict = field(default_factory=dict)
    #: tier -> points of home margin the card runs above the market's spread,
    #: taken out by the `spread_bias` layer (decision 117).
    spread_bias: dict = field(default_factory=dict)
    #: layer key -> on the card or not; `default_switches` unless an audit
    #: dated within `LAYER_AUDIT_MAX_AGE_DAYS` of the day said otherwise.
    switches: dict = field(default_factory=default_switches)
    #: tier -> layer key -> the multiple of the layer's move the audit fitted
    #: and checked walk-forward (decision 138); x1.00 wherever absent.
    scales: dict = field(default_factory=dict)
    audit_as_of: str | None = None
    #: Why a layer is absent, in sentences a log can print.
    notes: list = field(default_factory=list)

    def is_on(self, key: str) -> bool:
        return bool(self.switches.get(key, default_switches().get(key, False)))

    def scale_of(self, key: str, tier: str | None) -> float:
        """The audit's multiple of `key`'s move in `tier`; 1.0 when it set none."""
        value = (self.scales.get(str(tier)) or {}).get(key) if tier else None
        try:
            value = float(value)
        except (TypeError, ValueError):
            return 1.0
        return value if np.isfinite(value) and value > 0 else 1.0

    def rest_bucket(self, team_id) -> str | None:
        days = self.rest_days.get(team_id)
        return rest_bucket(days)

    def rest_effect(self, team_id, tier: str) -> float:
        bucket = self.rest_bucket(team_id)
        if bucket is None or bucket == REST_REFERENCE:
            return 0.0
        if (tier, bucket) in self.rest_effects:
            return float(self.rest_effects[(tier, bucket)])
        return float(self.rest_effects.get(("league", bucket), 0.0))


def rest_bucket(days) -> str | None:
    """The rest bucket for `days` since the last game, None for no last game."""
    if days is None:
        return None
    try:
        value = int(days)
    except (TypeError, ValueError):
        return None
    if value < 1:
        return None
    for label, low, high in REST_BUCKETS:
        if low <= value <= high:
            return label
    return None


def _refuse_leak(frame: pd.DataFrame | None, day: str, what: str) -> pd.DataFrame:
    if frame is None or len(frame) == 0 or "slate_date" not in frame.columns:
        return pd.DataFrame() if frame is None else frame
    dates = frame["slate_date"].astype(str)
    leaked = int((dates >= str(day)).sum())
    if leaked:
        raise WalkForwardViolation(
            f"{leaked:,} of {len(frame):,} {what} rows are dated on or after "
            f"{day}, the day being priced. Tonight's context may read only what "
            "was known before tonight."
        )
    return frame


def _tier_of(ratings, team_id) -> str:
    try:
        return str(ratings.tier_of(team_id))
    except Exception:  # pragma: no cover - a prior without tiers
        return Tier.UNPLACED.value


def _venue_margin(ratings, row) -> float:
    """What the ratings expected the venue to add to this side's net, per 100."""
    state = clean_text(row.get("venue_state"))
    local = row.get("local_team_id")
    if local is None or (isinstance(local, float) and math.isnan(local)):
        local = None
    if state == VenueState.NEUTRAL.value or local is None:
        return 0.0
    venue = ratings.venue
    team = row.get("team_id")
    opponent = row.get("opponent_id")
    if state == VenueState.QUASI_NEUTRAL.value:
        margin = venue.quasi_offence - venue.quasi_defence
    else:
        tier = _tier_of(ratings, local)
        margin = venue.home_offence(tier) - venue.home_defence(tier)
        if ratings.venue_level_home_effect:
            margin += venue.departure_for(row.get("venue_id"))
    if local == team:
        return float(margin)
    if local == opponent:
        return -float(margin)
    return 0.0


def _net_columns(rows: pd.DataFrame) -> pd.DataFrame:
    """Each row's realised net efficiency, per 100 possessions."""
    frame = rows.copy()
    possessions = pd.to_numeric(frame.get("game_possessions"), errors="coerce")
    own = pd.to_numeric(frame.get("efficiency"), errors="coerce")
    allowed = pd.to_numeric(frame.get("opponent_score"), errors="coerce") / possessions * 100.0
    frame["net"] = own - allowed
    frame = frame[np.isfinite(frame["net"])]
    return frame


def team_form(
    rows: pd.DataFrame,
    ratings,
    *,
    teams=None,
    games: int | None = FORM_GAMES,
    shrinkage: float = FORM_SHRINKAGE_GAMES,
    clamp: float = FORM_CLAMP,
) -> tuple[dict, dict]:
    """Each team's shrunk net residual over its last `FORM_GAMES` games.

    The residual is realised net minus what the ratings would have expected of
    that game: the two sides' fitted offence and defence and the venue. It is
    computed against the ratings fitted *through* those games, so it is the
    part of recent play the season fit has not yet absorbed — in November,
    where the prior still carries most of the weight, that is most of it.
    """
    if rows is None or len(rows) == 0:
        return {}, {}
    frame = _net_columns(rows)
    if frame.empty:
        return {}, {}
    wanted = None if teams is None else {t for t in teams}
    if wanted is not None:
        frame = frame[frame["team_id"].isin(wanted)]
    frame = frame.sort_values(["team_id", "slate_date", "game_id"])
    form: dict = {}
    counts: dict = {}
    offence = ratings.offence
    defence = ratings.defence
    for team, group in frame.groupby("team_id", sort=False):
        recent = group if games is None else group.tail(int(games))
        residuals = []
        for row in recent.to_dict("records"):
            opponent = row.get("opponent_id")
            expected = (
                float(offence.get(team, 0.0))
                + float(defence.get(opponent, 0.0))
                - float(offence.get(opponent, 0.0))
                - float(defence.get(team, 0.0))
                + _venue_margin(ratings, row)
            )
            residuals.append(float(row["net"]) - expected)
        n = len(residuals)
        if n == 0:
            continue
        mean = float(np.mean(residuals))
        shrunk = mean * n / (n + float(shrinkage))
        form[team] = float(np.clip(shrunk, -float(clamp), float(clamp)))
        counts[team] = n
    return form, counts


def days_since_last_game(rows: pd.DataFrame, day: str, *, teams=None) -> dict:
    """team_id -> whole days between its last game this season and `day`."""
    if rows is None or len(rows) == 0 or "slate_date" not in rows.columns:
        return {}
    frame = rows[["team_id", "slate_date"]].copy()
    if teams is not None:
        frame = frame[frame["team_id"].isin({t for t in teams})]
    last = frame.groupby("team_id")["slate_date"].max()
    target = pd.Timestamp(str(day)[:10])
    out: dict = {}
    for team, when in last.items():
        stamp = pd.to_datetime(str(when)[:10], errors="coerce")
        if pd.isna(stamp):
            continue
        out[team] = int((target - stamp).days)
    return out


def season_day(rows: pd.DataFrame, day: str) -> int:
    """Whole days between the season's first game in `rows` and `day`; 0 when
    `rows` holds no game yet, which is opening day."""
    if rows is None or len(rows) == 0 or "slate_date" not in rows.columns:
        return 0
    first = pd.to_datetime(rows["slate_date"].astype(str).str[:10], errors="coerce").min()
    if pd.isna(first):
        return 0
    return max(0, int((pd.Timestamp(str(day)[:10]) - first).days))


def rest_effects(history: pd.DataFrame, ratings) -> dict:
    """(tier | "league", bucket) -> net effect per 100, relative to ordinary rest.

    Fitted on every countable row the ratings were allowed to see, across
    seasons: each row's net minus its team-season mean net and minus the mean
    for its venue state, bucketed by the team's days since its previous game
    in that season. Shrunk at `REST_SHRINKAGE_GAMES`, clamped at `REST_CLAMP`,
    and never pooled across the tiers where a tier can stand on its own
    (`REST_MIN_TIER_GAMES`); the league-wide value is the fallback, not the
    headline.
    """
    if history is None or len(history) == 0:
        return {}
    frame = _net_columns(history)
    needed = {"team_id", "season", "slate_date", "venue_state"}
    if frame.empty or not needed.issubset(frame.columns):
        return {}
    frame = frame.sort_values(["season", "team_id", "slate_date", "game_id"])
    stamps = pd.to_datetime(frame["slate_date"].astype(str).str[:10], errors="coerce")
    frame = frame.assign(_stamp=stamps)
    previous = frame.groupby(["season", "team_id"])["_stamp"].shift(1)
    frame["_days"] = (frame["_stamp"] - previous).dt.days
    frame = frame[frame["_days"].notna()]
    if frame.empty:
        return {}
    frame["_bucket"] = frame["_days"].map(rest_bucket)
    frame = frame[frame["_bucket"].notna()]
    team_mean = frame.groupby(["season", "team_id"])["net"].transform("mean")
    frame["_residual"] = frame["net"] - team_mean
    side = frame["venue_state"].astype(str) + "/" + frame.get("home_away", "").astype(str)
    frame["_residual"] = frame["_residual"] - frame["_residual"].groupby(side).transform("mean")
    frame["_tier"] = frame["team_id"].map(lambda t: _tier_of(ratings, t))

    out: dict = {}

    def settle(group: pd.DataFrame, key) -> None:
        reference = group[group["_bucket"] == REST_REFERENCE]["_residual"]
        base = float(reference.mean()) if len(reference) else 0.0
        for label, _, _ in REST_BUCKETS:
            if label == REST_REFERENCE:
                continue
            cell = group[group["_bucket"] == label]["_residual"]
            n = int(len(cell))
            if n == 0:
                continue
            raw = float(cell.mean()) - base
            shrunk = raw * n / (n + REST_SHRINKAGE_GAMES)
            out[(key, label)] = float(np.clip(shrunk, -REST_CLAMP, REST_CLAMP))

    settle(frame, "league")
    for tier, group in frame.groupby("_tier"):
        if tier == Tier.UNPLACED.value:
            continue
        counts = group["_bucket"].value_counts()
        if int(counts.get(REST_REFERENCE, 0)) < REST_MIN_TIER_GAMES:
            continue
        kept = group[group["_bucket"].map(lambda b: int(counts.get(b, 0)) >= REST_MIN_TIER_GAMES or b == REST_REFERENCE)]
        settle(kept, str(tier))
    return out


def missing_rotation(
    player_rows: pd.DataFrame,
    team_rows: pd.DataFrame,
    *,
    teams,
    games_missed: int = 1,
    weight: str = LINEUP_WEIGHT_POINTS,
) -> tuple[dict, dict]:
    """Who is treated as out tonight, per team, and the attack factor it costs.

    A club's rotation is read off its last `ROTATION_WINDOW` games: a player
    who played at least `ROTATION_MIN_APPEARANCES` of them at `ROTATION_MINUTES`
    or more a game. One who did not play in the club's most recent game — a
    did-not-play row, or no row at all — is treated as out tonight. A player
    rested in one blowout looks the same, and this is read as a cost of having
    no lineup feed rather than a reason to guess.

    `games_missed` asks for that many of the club's most recent games missed in
    a row; the candidate layer `lineup_strict` reads two, so a single rest day
    no longer reads as an absence.
    """
    missing: dict = {}
    factor: dict = {}
    if (
        player_rows is None or len(player_rows) == 0
        or team_rows is None or len(team_rows) == 0
    ):
        return missing, factor
    needed = {"game_id", "team_id", "athlete_display_name", "minutes", "points"}
    if not needed.issubset(player_rows.columns):
        return missing, factor
    wanted = {t for t in teams}
    games = team_rows[team_rows["team_id"].isin(wanted)][["team_id", "game_id", "slate_date"]]
    if games.empty:
        return missing, factor
    games = games.sort_values(["team_id", "slate_date", "game_id"])
    recent = games.groupby("team_id").tail(ROTATION_WINDOW)
    keys = set(zip(recent["team_id"].astype(int), recent["game_id"].astype(int)))
    rows = player_rows[player_rows["team_id"].isin(wanted)]
    rows = rows[[(int(t), int(g)) in keys for t, g in zip(rows["team_id"], rows["game_id"])]]
    if rows.empty:
        return missing, factor
    dnp = rows["did_not_play"].astype(str).str.lower().isin({"true", "1"}) if "did_not_play" in rows.columns else pd.Series(False, index=rows.index)
    minutes = pd.to_numeric(rows["minutes"], errors="coerce")
    played = (~dnp) & (minutes > 0)
    rows = rows.assign(_played=played, _minutes=minutes.where(played, 0.0),
                       _points=pd.to_numeric(rows["points"], errors="coerce").where(played, 0.0))
    last_games = {
        team: list(group["game_id"])[-max(1, int(games_missed)):]
        for team, group in recent.groupby("team_id")
    }
    for team, group in rows.groupby("team_id"):
        team_key = int(team)
        lasts = last_games.get(team)
        if not lasts or len(lasts) < max(1, int(games_missed)):
            continue
        window_games = int(group["game_id"].nunique())
        if window_games == 0:
            continue
        team_points = float(group["_points"].sum())
        if team_points <= 0:
            continue
        team_minutes = float(group["_minutes"].sum())
        by_minutes = weight == LINEUP_WEIGHT_MINUTES
        if by_minutes and team_minutes <= 0:
            continue
        by_player = group.groupby("athlete_display_name").agg(
            appearances=("_played", "sum"),
            minutes=("_minutes", "sum"),
            points=("_points", "sum"),
        )
        by_player = by_player[by_player["appearances"] >= ROTATION_MIN_APPEARANCES]
        by_player["minutes_per_game"] = by_player["minutes"] / by_player["appearances"]
        rotation = by_player[by_player["minutes_per_game"] >= ROTATION_MINUTES]
        if rotation.empty:
            continue
        latest = group[group["game_id"].isin(lasts)]
        played_last = set(latest[latest["_played"]]["athlete_display_name"])
        out = []
        share = 0.0
        for name, row in rotation.iterrows():
            if name in played_last:
                continue
            points_share = float(row["points"]) / team_points
            share += (
                float(row["minutes"]) / team_minutes if by_minutes else points_share
            )
            out.append({
                "name": str(name),
                "points_per_game": round(float(row["points"]) / float(row["appearances"]), 1),
                "minutes_per_game": round(float(row["minutes_per_game"]), 1),
                "share": round(points_share, 3),
            })
        if not out:
            continue
        out.sort(key=lambda r: -r["share"])
        missing[team_key] = out
        factor[team_key] = float(max(AVAILABILITY_FLOOR, 1.0 - AVAILABILITY_SHARE * share))
    return missing, factor


def second_opinion_path(raw_dir: Path | str | None, season: int, source: str | None = None) -> Path:
    """`<season>.csv` for the primary table, `<season>.<source>.csv` for each
    further published table the consensus reads (decision 92)."""
    base = Path(raw_dir) if raw_dir else Path("data/raw")
    name = f"{int(season)}.csv" if not source else f"{int(season)}.{source}.csv"
    return base / CBB.data_dir_segment / SECOND_OPINION_DIR / name


#: Dated copies of a published table, one per source per day, so the layer
#: audit's walk-forward over past days can read the table as it stood then
#: (decision 110). Until 2026-11-19 every table on disk was dated the day it
#: was fetched, so a past day refused all of them and the audit measured the
#: second opinion as moving no game at all.
SECOND_OPINION_HISTORY_DIR = "history"


def second_opinion_history_path(raw_dir: Path | str | None, day: str, source: str) -> Path:
    base = Path(raw_dir) if raw_dir else Path("data/raw")
    return base / CBB.data_dir_segment / SECOND_OPINION_DIR / SECOND_OPINION_HISTORY_DIR / f"{str(day)[:10]}.{source}.csv"


def history_paths(raw_dir: Path | str | None, *, day: str) -> list[Path]:
    """For each source, the newest dated copy STRICTLY BEFORE `day` and within
    `SECOND_OPINION_MAX_AGE_DAYS` of it: a table filed the day before the games
    it prices, never one dated the day itself, because a dated copy may have
    seen that day's results. A source that has a current table dated on or
    before the day is still read from that table as before; both pass the same
    date rules in `_load_one_opinion`."""
    folder = second_opinion_history_path(raw_dir, "x", "x").parent
    if not folder.is_dir():
        return []
    try:
        target = pd.Timestamp(str(day)[:10])
    except (TypeError, ValueError):
        return []
    newest: dict[str, tuple[str, Path]] = {}
    for path in folder.glob("*.csv"):
        stamp, _, source = path.stem.partition(".")
        try:
            when = pd.Timestamp(stamp)
        except (TypeError, ValueError):
            continue
        if not source or when >= target or (target - when).days > second_opinion_max_age(source):
            continue
        if source not in newest or stamp > newest[source][0]:
            newest[source] = (stamp, path)
    return [path for _, path in sorted(newest.values())]


def load_second_opinion(
    raw_dir: Path | str | None, *, season: int, day: str
) -> tuple[SecondOpinion | None, str]:
    """The second opinion for `day`: the CONSENSUS of every published table on
    disk that passes the rules below, or None and the reasons.

    Each table is read on its own and refused when it is dated after the day
    (a walk-forward over a past day must not read today's table), older than
    `SECOND_OPINION_MAX_AGE_DAYS`, or resolving fewer than
    `SECOND_OPINION_MIN_TEAMS` teams. The survivors are averaged team by
    team, each as deviations from its own mean, so a table on another scale
    or level moves nothing by being on it (decision 92). One table alone is
    read exactly as before.
    """
    primary = second_opinion_path(raw_dir, season)
    paths = [primary] + sorted(
        p for p in primary.parent.glob(f"{int(season)}.*.csv") if p != primary
    ) if primary.parent.is_dir() else [primary]
    read: list[SecondOpinion] = []
    reasons: list[str] = []
    for path in paths:
        table, reason = _load_one_opinion(path, day=day)
        if table is not None:
            read.append(table)
        elif reason:
            reasons.append(reason)
    # A dated copy stands in only for a source no current table supplied, so a
    # source is never counted twice in the consensus.
    for path in history_paths(raw_dir, day=day):
        table, _ = _load_one_opinion(path, day=day)
        if table is not None and table.source not in {t.source for t in read}:
            read.append(table)
    if not read:
        return None, "; ".join(reasons[:1] or [f"no second opinion on disk at {primary}"])
    if len(read) == 1:
        return read[0], ""
    teams: dict = {}
    for team in set().union(*(t.teams for t in read)):
        views = [t.teams[team] for t in read if team in t.teams]
        tempos = [v[2] for v in views if v[2] == v[2]]
        teams[team] = (
            float(np.mean([v[0] for v in views])),
            float(np.mean([v[1] for v in views])),
            float(np.mean(tempos)) if tempos else float("nan"),
        )
    return SecondOpinion(
        as_of=min(t.as_of for t in read),
        source="+".join(t.source for t in read),
        teams=teams,
    ), ""


def _load_one_opinion(path: Path, *, day: str) -> tuple[SecondOpinion | None, str]:
    """One published table, under the rules `load_second_opinion` states."""
    if not path.is_file():
        return None, f"no second opinion on disk at {path}"
    try:
        frame = pd.read_csv(path)
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        return None, f"the second opinion at {path} could not be read ({exc})"
    missing = [c for c in SECOND_OPINION_COLUMNS if c not in frame.columns]
    if missing:
        return None, f"the second opinion at {path} lacks {missing}"
    if frame.empty:
        return None, f"the second opinion at {path} holds no team"
    as_of = clean_text(frame["as_of"].astype(str).iloc[0])[:10]
    source = clean_text(frame["source"].astype(str).iloc[0])
    try:
        stamp = pd.Timestamp(as_of)
        target = pd.Timestamp(str(day)[:10])
    except (TypeError, ValueError):
        return None, f"the second opinion's date {as_of!r} could not be read"
    if stamp > target:
        return None, (
            f"the second opinion on disk is dated {as_of}, after {day}; a day "
            "is priced only with what was published by then"
        )
    if (target - stamp).days > second_opinion_max_age(source):
        return None, (
            f"the second opinion on disk is dated {as_of}, more than "
            f"{second_opinion_max_age(source)} days before {day}"
        )
    resolved = frame.dropna(subset=["team_id"]).copy()
    for column in ("adj_off", "adj_def", "adj_tempo"):
        resolved[column] = pd.to_numeric(resolved[column], errors="coerce")
    # Tempo may be absent: ESPN's power index publishes none
    # (`second_opinion.parse_bpi`). A table without it blends offence and
    # defence and leaves tempo to the lab's own rating.
    resolved = resolved.dropna(subset=["adj_off", "adj_def"])
    resolved = resolved.drop_duplicates(subset=["team_id"])
    if len(resolved) < SECOND_OPINION_MIN_TEAMS:
        return None, (
            f"the second opinion resolves {len(resolved)} teams, under the "
            f"{SECOND_OPINION_MIN_TEAMS} it needs to be read"
        )
    off = resolved["adj_off"] - resolved["adj_off"].mean()
    de = resolved["adj_def"] - resolved["adj_def"].mean()
    tempo = (
        resolved["adj_tempo"] - resolved["adj_tempo"].mean()
        if resolved["adj_tempo"].notna().any()
        else resolved["adj_tempo"]
    )
    teams = {
        int(t): (float(o), float(d), float(p))
        for t, o, d, p in zip(resolved["team_id"], off, de, tempo)
    }
    return SecondOpinion(as_of=as_of, source=source, teams=teams), ""


def pace_form(rows: pd.DataFrame, ratings, *, teams=None) -> dict:
    """Each team's shrunk possessions residual over its last `FORM_GAMES`.

    The residual is the game's possessions minus the tempo the ratings expect
    of that pairing, so a side whose recent games have run faster than its
    season says carries some of that into tonight's total.
    """
    if rows is None or len(rows) == 0 or "game_possessions" not in rows.columns:
        return {}
    frame = rows
    if teams is not None:
        frame = frame[frame["team_id"].isin({t for t in teams})]
    frame = frame.sort_values(["team_id", "slate_date", "game_id"])
    out: dict = {}
    for team, group in frame.groupby("team_id", sort=False):
        residuals = []
        for row in group.tail(FORM_GAMES).to_dict("records"):
            actual = pd.to_numeric(row.get("game_possessions"), errors="coerce")
            if not np.isfinite(actual):
                continue
            residuals.append(float(actual) - ratings.expected_tempo(team, row.get("opponent_id")))
        n = len(residuals)
        if n == 0:
            continue
        shrunk = float(np.mean(residuals)) * n / (n + PACE_FORM_SHRINKAGE_GAMES)
        out[team] = float(np.clip(shrunk, -PACE_FORM_CLAMP, PACE_FORM_CLAMP))
    return out


def three_point_luck(rows: pd.DataFrame, *, teams=None) -> dict:
    """team_id -> the share of its opponents' three-point over-performance
    taken back, per 100 of its defensive possessions.

    Positive when opponents have made more threes than their attempts were
    worth at the league's rate this season: the defence's record looks worse
    than it is, so tonight's opponent is expected to score that much less.
    """
    made_col, tried_col = "three_point_field_goals_made", "three_point_field_goals_attempted"
    needed = {"game_id", "team_id", "opponent_id", "game_possessions", made_col, tried_col}
    if rows is None or len(rows) == 0 or not needed <= set(rows.columns):
        return {}
    frame = rows[list(needed)].copy()
    for column in (made_col, tried_col, "game_possessions"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna()
    tried = float(frame[tried_col].sum())
    if tried <= 0:
        return {}
    league = float(frame[made_col].sum()) / tried
    shooting = frame[["game_id", "team_id", made_col, tried_col]].rename(
        columns={"team_id": "opponent_id", made_col: "opp_made", tried_col: "opp_tried"}
    )
    joined = frame[["game_id", "team_id", "opponent_id", "game_possessions"]].merge(
        shooting, on=["game_id", "opponent_id"], how="inner"
    )
    if teams is not None:
        joined = joined[joined["team_id"].isin({t for t in teams})]
    joined = joined.assign(excess=3.0 * (joined["opp_made"] - league * joined["opp_tried"]))
    out: dict = {}
    for team, group in joined.groupby("team_id"):
        if len(group) < THREE_LUCK_MIN_GAMES:
            continue
        possessions = float(group["game_possessions"].sum())
        if possessions <= 0:
            continue
        per_100 = 100.0 * float(group["excess"].sum()) / possessions
        out[team] = float(np.clip(THREE_LUCK_SHARE * per_100, -THREE_LUCK_CLAMP, THREE_LUCK_CLAMP))
    return out


def shooting_luck(rows: pd.DataFrame, *, teams=None) -> dict:
    """team_id -> the share of its own three-point and free-throw
    over-performance taken back, per 100 of its possessions.

    Positive when the side has made more than its attempts were worth at the
    league's rates this season: its attack looks better than it is, so tonight
    it is expected to score that much less.
    """
    three_made, three_tried = "three_point_field_goals_made", "three_point_field_goals_attempted"
    free_made, free_tried = "free_throws_made", "free_throws_attempted"
    needed = {"team_id", "game_possessions", three_made, three_tried, free_made, free_tried}
    if rows is None or len(rows) == 0 or not needed <= set(rows.columns):
        return {}
    frame = rows[list(needed)].copy()
    for column in needed - {"team_id"}:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna()
    if float(frame[three_tried].sum()) <= 0 or float(frame[free_tried].sum()) <= 0:
        return {}
    three_rate = float(frame[three_made].sum()) / float(frame[three_tried].sum())
    free_rate = float(frame[free_made].sum()) / float(frame[free_tried].sum())
    if teams is not None:
        frame = frame[frame["team_id"].isin({t for t in teams})]
    frame = frame.assign(
        excess=3.0 * (frame[three_made] - three_rate * frame[three_tried])
        + (frame[free_made] - free_rate * frame[free_tried])
    )
    out: dict = {}
    for team, group in frame.groupby("team_id"):
        if len(group) < SHOOTING_LUCK_MIN_GAMES:
            continue
        possessions = float(group["game_possessions"].sum())
        if possessions <= 0:
            continue
        per_100 = 100.0 * float(group["excess"].sum()) / possessions
        out[team] = float(np.clip(SHOOTING_LUCK_SHARE * per_100, -SHOOTING_LUCK_CLAMP, SHOOTING_LUCK_CLAMP))
    return out


#: (season, path) -> (file mtime, the zone table), so a walk-forward over a
#: season reads its play-by-play once.
_ZONE_CACHE: dict = {}


def season_zones(raw_dir: Path | str | None, season) -> pd.DataFrame | None:
    """Per team-game rim and mid-range attempts and makes for one season, from
    the cached play-by-play, or None when the file is absent or unreadable."""
    if season is None:
        return None
    base = Path(raw_dir) if raw_dir else Path("data/raw")
    path = base / CBB.data_dir_segment / "pbp" / f"play_by_play_{int(season)}.parquet"
    try:
        stamp = path.stat().st_mtime
    except OSError:
        return None
    hit = _ZONE_CACHE.get((int(season), str(path)))
    if hit is not None and hit[0] == stamp:
        return hit[1]
    from cbb_betting_lab.models import shot_zones

    try:
        pbp = pd.read_parquet(
            path,
            columns=["game_id", "team_id", "shooting_play", "score_value", "type_text", "scoring_play"],
        )
        zones = shot_zones.team_game_zones(pbp)
    except (OSError, ValueError, KeyError):  # a candidate never costs a card
        _ZONE_CACHE[(int(season), str(path))] = (stamp, None)
        return None
    keep = ["game_id", "team_id"] + [
        f"{stem}_{zone}" for zone in SHOT_QUALITY_ZONES for stem in ("attempts", "makes")
    ]
    table = zones[keep].copy()
    table["game_id"] = pd.to_numeric(table["game_id"], errors="coerce")
    table["team_id"] = pd.to_numeric(table["team_id"], errors="coerce")
    table = table.dropna(subset=["game_id", "team_id"]).astype({"game_id": "int64", "team_id": "int64"})
    _ZONE_CACHE[(int(season), str(path))] = (stamp, table)
    return table


def shot_quality(rows: pd.DataFrame, zones: pd.DataFrame | None, *, teams=None) -> dict:
    """team_id -> (attack, defence): the share of two-point over-performance
    taken back, per 100 possessions.

    `rows` are the season's team-games already cut before the day, so joining
    the zone table to them is what keeps this walk-forward: a game not in
    `rows` contributes nothing whatever the play-by-play holds.
    """
    needed = {"game_id", "team_id", "opponent_id", "game_possessions"}
    if zones is None or zones.empty or rows is None or len(rows) == 0 or not needed <= set(rows.columns):
        return {}
    frame = rows[list(needed)].copy()
    for column in needed:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna().astype({"game_id": "int64", "team_id": "int64", "opponent_id": "int64"})
    joined = frame.merge(zones, on=["game_id", "team_id"], how="inner")
    if joined.empty:
        return {}
    excess = pd.Series(0.0, index=joined.index)
    for zone in SHOT_QUALITY_ZONES:
        tried = float(joined[f"attempts_{zone}"].sum())
        if tried <= 0:
            return {}
        rate = 2.0 * float(joined[f"makes_{zone}"].sum()) / tried
        excess += 2.0 * joined[f"makes_{zone}"] - rate * joined[f"attempts_{zone}"]
    joined = joined.assign(excess=excess)
    allowed = joined[["game_id", "team_id", "excess"]].rename(
        columns={"team_id": "opponent_id", "excess": "allowed"}
    )
    joined = joined.merge(allowed, on=["game_id", "opponent_id"], how="left")
    if teams is not None:
        joined = joined[joined["team_id"].isin({t for t in teams})]
    out: dict = {}
    for team, group in joined.groupby("team_id"):
        if len(group) < SHOT_QUALITY_MIN_GAMES:
            continue
        possessions = float(group["game_possessions"].sum())
        if possessions <= 0:
            continue
        attack = 100.0 * float(group["excess"].sum()) / possessions
        defence = 100.0 * float(group["allowed"].fillna(0.0).sum()) / possessions
        out[team] = (
            float(np.clip(SHOT_QUALITY_SHARE * attack, -SHOT_QUALITY_CLAMP, SHOT_QUALITY_CLAMP)),
            float(np.clip(SHOT_QUALITY_SHARE * defence, -SHOT_QUALITY_CLAMP, SHOT_QUALITY_CLAMP)),
        )
    return out


def zones_from_home(home_state, venue_state) -> int | None:
    """Hours between a side's home arena and tonight's venue, or None."""
    home = STATE_UTC_OFFSET.get(clean_text(home_state) or "")
    venue = STATE_UTC_OFFSET.get(clean_text(venue_state) or "")
    if home is None or venue is None:
        return None
    return abs(int(home) - int(venue))


def travel_cost(zones) -> float:
    """Points per 100, net, a side gives up for `zones` hours of travel."""
    if not zones:
        return 0.0
    return float(min(TRAVEL_PER_ZONE * float(zones), TRAVEL_CLAMP))


def layer_audit_path(raw_dir: Path | str | None) -> Path:
    base = Path(raw_dir) if raw_dir else Path("data/raw")
    return base / CBB.data_dir_segment / LAYER_AUDIT_DIR / LAYER_AUDIT_FILE


def _read_layer_audit(raw_dir: Path | str | None, *, day: str) -> tuple[dict | None, str, str]:
    """The audit payload for `day`, its date, and why it was not read."""
    if not READ_LAYER_AUDIT:
        return None, "", "the layer audit is re-pricing, so it reads no earlier verdict"
    path = layer_audit_path(raw_dir)
    if not path.is_file():
        return None, "", f"no layer audit on disk at {path}"
    try:
        import json

        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, "", f"the layer audit at {path} could not be read ({exc})"
    as_of = str((payload or {}).get("as_of") or "")[:10]
    try:
        stamp = pd.Timestamp(as_of)
        target = pd.Timestamp(str(day)[:10])
    except (TypeError, ValueError):
        return None, "", f"the layer audit's date {as_of!r} could not be read"
    if stamp > target:
        return None, as_of, f"the layer audit on disk is dated {as_of}, after {day}"
    if (target - stamp).days > LAYER_AUDIT_MAX_AGE_DAYS:
        return None, as_of, (
            f"the layer audit on disk is dated {as_of}, more than "
            f"{LAYER_AUDIT_MAX_AGE_DAYS} days before {day}"
        )
    return payload or {}, as_of, ""


def load_layer_audit(raw_dir: Path | str | None, *, day: str) -> tuple[dict | None, str, str]:
    """The audit's switches for `day`, its date, and why it was not read.

    Refused when absent, unreadable, dated after the day, or older than
    `LAYER_AUDIT_MAX_AGE_DAYS`; the card then prices on `default_switches`.
    A key the audit does not name keeps its default, and a key it names that
    this module does not know is ignored.
    """
    payload, as_of, reason = _read_layer_audit(raw_dir, day=day)
    if payload is None:
        return None, as_of, reason
    switches = default_switches()
    for key, value in (payload.get("switches") or {}).items():
        if key in switches and isinstance(value, bool):
            switches[key] = value
    return switches, as_of, ""


def load_layer_scales(raw_dir: Path | str | None, *, day: str) -> dict:
    """The audit's per-tier layer multiples for `day` (decision 138).

    Read under exactly the date rules of `load_layer_audit`, so a walk-forward
    price of a past day never carries a later audit's weights. Only known
    layers, and only multiples inside the audit's own clamp, are kept; anything
    else prices at x1.00.
    """
    from cbb_betting_lab.models import layer_audit as LA

    payload, _, _ = _read_layer_audit(raw_dir, day=day)
    out: dict = {}
    for tier, scales in ((payload or {}).get("scales") or {}).items():
        if tier not in LA.SCALE_TIERS or not isinstance(scales, Mapping):
            continue
        kept = {}
        for key, value in scales.items():
            try:
                value = float(value)
            except (TypeError, ValueError):
                continue
            if key in SWITCHABLE and np.isfinite(value) and LA.SCALE_MIN <= value <= LA.SCALE_MAX:
                kept[key] = value
        if kept:
            out[tier] = kept
    return out


def load_market_ratings(raw_dir, schedule, *, day: str):
    """Market ratings fitted from the line-movement store's closing lines of
    games before `day`, or None when the store or the schedule is absent."""
    from cbb_betting_lab import line_movement
    from cbb_betting_lab.models import market_ratings as MR

    if raw_dir is None or schedule is None or len(schedule) == 0:
        return None
    path = line_movement.store_path(CBB, Path(raw_dir).parent / "processed")
    try:
        store = MR.read_store(path)
        if store is None:
            return None
        return MR.fit(MR.lined_games(store, schedule, day=day), as_of=day)
    except (OSError, ValueError, KeyError):  # a bad store is no layer, never no card
        return None


def kenpom_path(raw_dir: Path | str | None, day: str) -> Path:
    base = Path(raw_dir) if raw_dir else Path("data/raw")
    return base / CBB.data_dir_segment / "kenpom" / "fanmatch" / f"{str(day)[:10]}.csv"


def load_kenpom(raw_dir: Path | str | None, *, day: str) -> tuple[dict, str]:
    """KenPom's projected scores for `day`'s games, keyed by (home id, away id)
    as KenPom filed them, from the file of THAT day only: a day is never priced
    with a projection published for a later one. Empty, with the reason, when
    there is no file or nothing in it resolves."""
    path = kenpom_path(raw_dir, day)
    if not path.is_file():
        return {}, f"no KenPom projection on disk for {str(day)[:10]}"
    try:
        frame = pd.read_csv(path)
    except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        return {}, f"KenPom's projection at {path} could not be read ({exc})"
    out: dict = {}
    for row in frame.itertuples(index=False):
        if str(getattr(row, "day", ""))[:10] != str(day)[:10]:
            continue
        try:
            home_id, away_id = int(row.home_id), int(row.away_id)
            hp, ap = float(row.home_pred), float(row.away_pred)
        except (TypeError, ValueError, AttributeError):
            continue
        if not (np.isfinite(hp) and np.isfinite(ap)):
            continue
        wp = getattr(row, "home_wp", float("nan"))
        try:
            wp = float(wp)
        except (TypeError, ValueError):
            wp = float("nan")
        out[(home_id, away_id)] = (hp, ap, wp)
    if not out:
        return {}, f"KenPom's projection for {str(day)[:10]} resolves no game"
    return out, ""


def outside_projection_margin(matchup) -> float | None:
    """The paid projection's home margin this matchup read, or None.

    For the site's strong-spread flag (decision 119), which publishes only
    whether the call agrees with it: the projection itself stays off every
    public page, as its subscription requires.
    """
    detail = (getattr(matchup, "context", None) or {}).get("kenpom") or {}
    margin = detail.get("margin")
    try:
        return None if margin is None else float(margin)
    except (TypeError, ValueError):
        return None


def kenpom_for(context: "DayContext", home_id, away_id) -> tuple[float, float, float] | None:
    """KenPom's (home points, away points, home win probability) oriented to
    THIS matchup's home side, or None. A neutral-floor game KenPom filed the
    other way round is turned over rather than missed."""
    try:
        h, a = int(home_id), int(away_id)
    except (TypeError, ValueError):
        return None
    if (h, a) in context.kenpom:
        return context.kenpom[(h, a)]
    if (a, h) in context.kenpom:
        hp, ap, wp = context.kenpom[(a, h)]
        return ap, hp, (1.0 - wp) if wp == wp else wp
    return None


def build_context(
    *,
    day: str,
    ratings,
    season_rows: pd.DataFrame,
    history_rows: pd.DataFrame,
    player_history: pd.DataFrame | None,
    raw_dir: Path | str | None,
    teams=None,
    home_states: Mapping | None = None,
    schedule: pd.DataFrame | None = None,
) -> DayContext:
    """Everything tonight's layers read, from frames cut before `day`."""
    day = str(day)[:10]
    season_rows = _refuse_leak(season_rows, day, "season")
    history_rows = _refuse_leak(history_rows, day, "history")
    player_history = _refuse_leak(player_history, day, "player")
    context = DayContext(day=day)
    if teams is not None:
        teams = {t for t in teams}

    context.form, context.form_games = team_form(season_rows, ratings, teams=teams)
    context.rest_days = days_since_last_game(season_rows, day, teams=teams)
    context.season_day = season_day(season_rows, day)
    if context.season_day is not None and 0 <= context.season_day < NOVEMBER_FORM_DAYS:
        context.november_form, _ = team_form(
            season_rows, ratings, teams=teams, games=None,
            shrinkage=NOVEMBER_FORM_SHRINKAGE_GAMES, clamp=NOVEMBER_FORM_CLAMP,
        )
    context.rest_effects = rest_effects(history_rows, ratings)
    if player_history is None or len(player_history) == 0:
        context.notes.append("no player table was handed over, so nobody is treated as missing")
    elif teams is None or not teams:
        context.notes.append("no team was named, so nobody is treated as missing")
    else:
        season = getattr(ratings, "season", None)
        rows = player_history
        if season is not None and "season" in rows.columns:
            rows = rows[pd.to_numeric(rows["season"], errors="coerce") == int(season)]
        context.missing, context.attack_factor = missing_rotation(
            rows, season_rows, teams=teams
        )
        context.missing_strict, context.attack_factor_strict = missing_rotation(
            rows, season_rows, teams=teams, games_missed=LINEUP_STRICT_GAMES
        )
        _, context.attack_factor_minutes = missing_rotation(
            rows, season_rows, teams=teams, weight=LINEUP_WEIGHT_MINUTES
        )
    season = getattr(ratings, "season", None)
    if season is None:
        context.notes.append("the ratings name no season, so no second opinion was read")
    else:
        context.second_opinion, reason = load_second_opinion(raw_dir, season=int(season), day=day)
        if context.second_opinion is None:
            context.notes.append(reason)
    context.pace_form = pace_form(season_rows, ratings, teams=teams)
    context.three_luck = three_point_luck(season_rows, teams=teams)
    context.shooting_luck = shooting_luck(season_rows, teams=teams)
    zones = season_zones(raw_dir, getattr(ratings, "season", None))
    if zones is None:
        context.notes.append("no play-by-play zone table was read, so shot quality moves nothing")
    else:
        context.shot_quality = shot_quality(season_rows, zones, teams=teams)
    if home_states:
        context.home_state = {
            team: state for team, state in home_states.items()
            if teams is None or team in teams
        }
    from cbb_betting_lab.models import four_factors as FF

    factors = FF.FactorTable(FF.game_factors(season_rows))
    context.four_factors = factors if len(factors) else None
    context.wab, context.close_game_luck = FF.resume(season_rows, ratings, teams=teams)
    context.market_ratings = load_market_ratings(raw_dir, schedule, day=day)
    if context.market_ratings is None or not len(context.market_ratings):
        context.notes.append("no betting-line ratings yet, so that layer moves nothing")
    context.kenpom, reason = load_kenpom(raw_dir, day=day)
    if reason:
        context.notes.append(reason)
    from cbb_betting_lab.models import spread_bias as SB

    context.spread_bias, reason = SB.shifts_for(raw_dir, day=day)
    if reason:
        context.notes.append(reason)
    switches, as_of, reason = load_layer_audit(raw_dir, day=day)
    if switches is not None:
        context.switches = switches
        context.audit_as_of = as_of
        context.scales = load_layer_scales(raw_dir, day=day)
    return context


# --- applying the layers ------------------------------------------------------


def _layer(key: str, home: float, away: float, possessions: float, note: str = "") -> dict:
    return {
        "key": key,
        "label": LABELS[key],
        "home": float(home),
        "away": float(away),
        "possessions": float(possessions),
        "note": note,
    }


def apply(
    base,
    *,
    ratings,
    context: DayContext,
    venue_id=None,
    local_team_id=None,
    venue_address_state=None,
):
    """`base` with tonight's layers applied, and each layer recorded on it.

    `base.venue_home_add` and `base.venue_away_add` are what
    `ratings._match_venue_effect` added to the two sides, so the strength layer
    can start from the neutral floor. A base that is not priceable is returned
    untouched.
    """
    if not getattr(base, "priceable", False):
        return base
    scale = 100.0
    home = float(base.home_points_per_possession) * scale
    away = float(base.away_points_per_possession) * scale
    possessions = float(base.possessions)
    home_id = base.home_team_id
    away_id = base.away_team_id
    detail: dict = {"day_summary": summary(context)}
    layers: list[dict] = []

    # 1. Strength: the neutral floor.
    home_add = float(getattr(base, "venue_home_add", 0.0))
    away_add = float(getattr(base, "venue_away_add", 0.0))
    layers.append(_layer("strength", home - home_add, away - away_add, possessions))

    # Each layer below is computed as a move — (home, away, possessions) per
    # 100 — from the price as it stands. A layer that is on takes the move; one
    # the audit has switched off still appears in `layers`, unmoved, so the
    # page's order never changes, and its move goes to the shadow, which is
    # what the next audit judges it on.
    shadow: dict = {}
    # The audit's per-tier weights (decision 138) apply only to a game whose two
    # sides are both placed in a D-I tier, the games they were fitted on.
    from cbb_betting_lab.models import layer_audit as LA

    home_tier = str(getattr(base, "home_tier", "") or "")
    away_tier = str(getattr(base, "away_tier", "") or "")
    scale_tier = (
        min((home_tier, away_tier), key=LA.SCALE_TIERS.index)
        if home_tier in LA.SCALE_TIERS and away_tier in LA.SCALE_TIERS
        else None
    )
    applied_scales: dict = {}

    def take(key: str, move: tuple[float, float, float]) -> None:
        nonlocal home, away, possessions
        if context.is_on(key):
            factor = context.scale_of(key, scale_tier)
            if factor != 1.0:
                move = (move[0] * factor, move[1] * factor, move[2] * factor)
                applied_scales[key] = factor
            home += move[0]
            away += move[1]
            possessions += move[2]
            layers.append(_layer(key, home, away, possessions))
        else:
            shadow[key] = {"home": move[0], "away": move[1], "possessions": move[2]}
            if key in LABELS and key in dict(LAYERS):
                layers.append(_layer(key, home, away, possessions, "switched off by the layer audit"))

    # 2. Home court: the tier effect the base already carries, plus the
    #    building's own departure where the fit did not apply it.
    departure = 0.0
    state = str(base.venue_state or "")
    if (
        HOME_COURT_DEPARTURE
        and not ratings.venue_level_home_effect
        and state == VenueState.HOME.value
        and local_team_id is not None
        and venue_id is not None
    ):
        own = float(ratings.venue.departure_for(venue_id))
        if local_team_id == home_id:
            departure = own
        elif local_team_id == away_id:
            departure = -own
    # The early-season bonus, in points of margin, turned into a net move per
    # 100 at tonight's possessions, to whichever side the building belongs to.
    early = 0.0
    points = early_home_bonus(context.season_day) if state == VenueState.HOME.value else 0.0
    if points and possessions > 0:
        early = points * 100.0 / possessions
        if local_team_id is not None and local_team_id == away_id:
            early = -early
    detail["home_court"] = {
        "tier_margin": float(home_add - away_add),
        "departure": float(departure) if context.is_on("home_court") else 0.0,
        "early_season": float(early) if context.is_on("home_court") else 0.0,
        "season_day": context.season_day,
        "applied_by": "the fit" if ratings.venue_level_home_effect else "the card",
    }
    move = departure + early
    take("home_court", (move / 2.0, -move / 2.0, 0.0))

    # 3. Form.
    form_home = float(context.form.get(home_id, 0.0))
    form_away = float(context.form.get(away_id, 0.0))
    detail["form"] = {
        "home": form_home, "away": form_away,
        "home_games": int(context.form_games.get(home_id, 0)),
        "away_games": int(context.form_games.get(away_id, 0)),
    }
    take("form", (form_home / 2.0 - form_away / 2.0, form_away / 2.0 - form_home / 2.0, 0.0))

    # 4. Rest.
    rest_home = context.rest_effect(home_id, _tier_of(ratings, home_id))
    rest_away = context.rest_effect(away_id, _tier_of(ratings, away_id))
    detail["rest"] = {
        "home_days": context.rest_days.get(home_id),
        "away_days": context.rest_days.get(away_id),
        "home_bucket": context.rest_bucket(home_id),
        "away_bucket": context.rest_bucket(away_id),
        "home": rest_home, "away": rest_away,
    }
    take("rest", (rest_home / 2.0 - rest_away / 2.0, rest_away / 2.0 - rest_home / 2.0, 0.0))

    # 5. Who is missing.
    factor_home = float(context.attack_factor.get(home_id, 1.0))
    factor_away = float(context.attack_factor.get(away_id, 1.0))
    detail["lineup"] = {
        "home_missing": list(context.missing.get(home_id, [])),
        "away_missing": list(context.missing.get(away_id, [])),
        "home_factor": factor_home, "away_factor": factor_away,
    }
    take("lineup", (home * (factor_home - 1.0), away * (factor_away - 1.0), 0.0))

    # 6. Second opinion.
    opinion = context.second_opinion
    blended = False
    move = [0.0, 0.0, 0.0]
    if opinion is not None:
        home_view = opinion.teams.get(_int_or_none(home_id))
        away_view = opinion.teams.get(_int_or_none(away_id))
        own_off_h = float(ratings.offence.get(home_id, 0.0))
        own_def_h = float(ratings.defence.get(home_id, 0.0))
        own_off_a = float(ratings.offence.get(away_id, 0.0))
        own_def_a = float(ratings.defence.get(away_id, 0.0))
        own_t_h = float(ratings.tempo.get(home_id, 0.0))
        own_t_a = float(ratings.tempo.get(away_id, 0.0))
        if home_view is not None:
            move[0] += BLEND_WEIGHT * (home_view[0] - own_off_h)
            move[1] += BLEND_WEIGHT * (home_view[1] - own_def_h)
            if np.isfinite(home_view[2]):
                move[2] += BLEND_WEIGHT * (home_view[2] - own_t_h)
            blended = True
        if away_view is not None:
            move[1] += BLEND_WEIGHT * (away_view[0] - own_off_a)
            move[0] += BLEND_WEIGHT * (away_view[1] - own_def_a)
            if np.isfinite(away_view[2]):
                move[2] += BLEND_WEIGHT * (away_view[2] - own_t_a)
            blended = True
        detail["second_opinion"] = {
            "as_of": opinion.as_of,
            "weight": BLEND_WEIGHT,
            "home": None if home_view is None else [round(v, 2) if np.isfinite(v) else None for v in home_view],
            "away": None if away_view is None else [round(v, 2) if np.isfinite(v) else None for v in away_view],
            "own": {
                "home_offence": own_off_h, "home_defence": own_def_h, "home_tempo": own_t_h,
                "away_offence": own_off_a, "away_defence": own_def_a, "away_tempo": own_t_a,
            },
        }
    else:
        detail["second_opinion"] = {"absent": "; ".join(context.notes) or "not read"}
    detail["second_opinion"]["blended"] = blended and context.is_on("second_opinion")
    take("second_opinion", (move[0], move[1], move[2]))

    # Candidates: on the card only when the audit has added them.
    pace_home = float(context.pace_form.get(home_id, 0.0))
    pace_away = float(context.pace_form.get(away_id, 0.0))
    detail["pace_form"] = {"home": pace_home, "away": pace_away}
    take("pace_form", (0.0, 0.0, (pace_home + pace_away) / 2.0))

    luck_home = float(context.three_luck.get(home_id, 0.0))
    luck_away = float(context.three_luck.get(away_id, 0.0))
    detail["three_point_luck"] = {"home": luck_home, "away": luck_away}
    take("three_point_luck", (-luck_away, -luck_home, 0.0))

    # The strict reading REPLACES the single-game one: with "Who is missing" on,
    # its move swaps that layer's factor for the strict factor; with it off, it
    # applies the strict factor alone. Either way one absence is counted once.
    lineup_on = context.is_on("lineup")
    strict_home = float(context.attack_factor_strict.get(home_id, 1.0))
    strict_away = float(context.attack_factor_strict.get(away_id, 1.0))
    ratio_home = strict_home / (factor_home if lineup_on else 1.0)
    ratio_away = strict_away / (factor_away if lineup_on else 1.0)
    detail["lineup_strict"] = {
        "home_missing": list(context.missing_strict.get(home_id, [])),
        "away_missing": list(context.missing_strict.get(away_id, [])),
        "home_factor": strict_home, "away_factor": strict_away,
    }
    take("lineup_strict", (home * (ratio_home - 1.0), away * (ratio_away - 1.0), 0.0))

    # Travel: only the side away from its own arena can be tired by the trip.
    at_home = {local_team_id} if local_team_id is not None else set()
    zones_home = None if home_id in at_home else zones_from_home(
        context.home_state.get(home_id), venue_address_state)
    zones_away = None if away_id in at_home else zones_from_home(
        context.home_state.get(away_id), venue_address_state)
    travel_home, travel_away = travel_cost(zones_home), travel_cost(zones_away)
    detail["travel"] = {
        "venue_state": clean_text(venue_address_state) or None,
        "home_zones": zones_home, "away_zones": zones_away,
        "home": -travel_home, "away": -travel_away,
    }
    take("travel", (travel_away / 2.0 - travel_home / 2.0, travel_home / 2.0 - travel_away / 2.0, 0.0))

    luck_off_home = float(context.shooting_luck.get(home_id, 0.0))
    luck_off_away = float(context.shooting_luck.get(away_id, 0.0))
    detail["shooting_luck"] = {"home": luck_off_home, "away": luck_off_away}
    take("shooting_luck", (-luck_off_home, -luck_off_away, 0.0))

    sq_home = context.shot_quality.get(home_id, (0.0, 0.0))
    sq_away = context.shot_quality.get(away_id, (0.0, 0.0))
    detail["shot_quality"] = {
        "home_attack": sq_home[0], "home_defence": sq_home[1],
        "away_attack": sq_away[0], "away_defence": sq_away[1],
    }
    take("shot_quality", (-sq_home[0] - sq_away[1], -sq_away[0] - sq_home[1], 0.0))

    # Ratings from the betting lines: margin and total toward the market's
    # view of these two teams, from games already played.
    market = context.market_ratings
    neutral = state != VenueState.HOME.value
    m_margin = market.margin(home_id, away_id, neutral=neutral) if market is not None else None
    m_total = market.total(home_id, away_id) if market is not None else None
    move = (0.0, 0.0, 0.0)
    if (m_margin is not None or m_total is not None) and possessions > 0:
        margin_now = (home - away) * possessions / 100.0
        total_now = (home + away) * possessions / 100.0
        margin_new = margin_now + MARKET_BLEND_WEIGHT * ((m_margin if m_margin is not None else margin_now) - margin_now)
        total_new = total_now + MARKET_BLEND_WEIGHT * ((m_total if m_total is not None else total_now) - total_now)
        home_new = (total_new + margin_new) / 2.0 * 100.0 / possessions
        away_new = (total_new - margin_new) / 2.0 * 100.0 / possessions
        move = (home_new - home, away_new - away, 0.0)
    detail["market_ratings"] = {
        "as_of": None if market is None else market.as_of,
        "events": 0 if market is None else market.events,
        "margin": m_margin, "total": m_total, "weight": MARKET_BLEND_WEIGHT,
    }
    take("market_ratings", move)

    # Who is missing, by minutes: the single-game absences costed by the share
    # of the club's minutes they carried. Like `lineup_strict` it REPLACES the
    # single-game factor, and where the strict reading is on it yields to it,
    # so one absence is never counted twice.
    minutes_home = float(context.attack_factor_minutes.get(home_id, 1.0))
    minutes_away = float(context.attack_factor_minutes.get(away_id, 1.0))
    if context.is_on("lineup_strict"):
        minutes_move = (0.0, 0.0, 0.0)
    else:
        m_ratio_home = minutes_home / (factor_home if lineup_on else 1.0)
        m_ratio_away = minutes_away / (factor_away if lineup_on else 1.0)
        minutes_move = (home * (m_ratio_home - 1.0), away * (m_ratio_away - 1.0), 0.0)
    detail["lineup_minutes"] = {"home_factor": minutes_home, "away_factor": minutes_away}
    take("lineup_minutes", minutes_move)

    # Early-season form, learned faster: inside the season's first
    # `NOVEMBER_FORM_DAYS` days, the season-to-date residual shrunk at
    # `NOVEMBER_FORM_SHRINKAGE_GAMES` REPLACES the last-five form. A side it
    # holds nothing for keeps its ordinary form, so outside the window it
    # moves nothing at all.
    form_on = context.is_on("form")
    nov_home = float(context.november_form.get(home_id, form_home))
    nov_away = float(context.november_form.get(away_id, form_away))
    used_home = form_home if form_on else 0.0
    used_away = form_away if form_on else 0.0
    if home_id not in context.november_form and not form_on:
        nov_home = 0.0
    if away_id not in context.november_form and not form_on:
        nov_away = 0.0
    d_home = nov_home - used_home
    d_away = nov_away - used_away
    detail["november_form"] = {
        "home": nov_home, "away": nov_away, "season_day": context.season_day,
        "window_days": NOVEMBER_FORM_DAYS,
    }
    take("november_form", (d_home / 2.0 - d_away / 2.0, d_away / 2.0 - d_home / 2.0, 0.0))

    # Four-factor style matchup (decision 92): what each attack gains from the
    # pairing of styles beyond the straight sum the ratings already hold.
    table = context.four_factors
    ff_home = (table.mismatch(home_id, away_id) if table is not None else None) or 0.0
    ff_away = (table.mismatch(away_id, home_id) if table is not None else None) or 0.0
    detail["four_factors"] = {"home": ff_home, "away": ff_away}
    take("four_factors", (ff_home, ff_away, 0.0))

    # Close-game luck (decision 92): wins run ahead of the team's own ratings
    # do not repeat, so a share of the excess is taken back from its net.
    luck_home = float(context.close_game_luck.get(home_id, 0.0))
    luck_away = float(context.close_game_luck.get(away_id, 0.0))
    detail["close_game_luck"] = {"home": luck_home, "away": luck_away}
    detail["resume"] = {"wab_home": context.wab.get(home_id), "wab_away": context.wab.get(away_id)}
    take("close_game_luck", (-(luck_home - luck_away) / 2.0, (luck_home - luck_away) / 2.0, 0.0))

    # KenPom's projection (decision 96): margin and total toward KenPom's own
    # projected score for this game, the same blend as the betting-line
    # ratings above. A game KenPom did not project moves nothing.
    projected = kenpom_for(context, home_id, away_id)
    move = (0.0, 0.0, 0.0)
    if projected is not None and possessions > 0:
        k_margin = projected[0] - projected[1]
        k_total = projected[0] + projected[1]
        margin_now = (home - away) * possessions / 100.0
        total_now = (home + away) * possessions / 100.0
        margin_new = margin_now + KENPOM_BLEND_WEIGHT * (k_margin - margin_now)
        total_new = total_now + KENPOM_BLEND_WEIGHT * (k_total - total_now)
        move = (
            (total_new + margin_new) / 2.0 * 100.0 / possessions - home,
            (total_new - margin_new) / 2.0 * 100.0 / possessions - away,
            0.0,
        )
    detail["kenpom"] = {
        "margin": None if projected is None else projected[0] - projected[1],
        "total": None if projected is None else projected[0] + projected[1],
        "home_win_probability": None if projected is None else projected[2],
        "weight": KENPOM_BLEND_WEIGHT,
    }
    take("kenpom", move)

    # Margin stretch (decision 109): the margin as it stands after every layer
    # above, pushed away from zero by `MARGIN_STRETCH`; the total is held.
    move = (0.0, 0.0, 0.0)
    if possessions > 0:
        stretch = (MARGIN_STRETCH - 1.0) * (home - away) / 2.0
        move = (stretch, -stretch, 0.0)
    detail["margin_stretch"] = {"factor": MARGIN_STRETCH}
    take("margin_stretch", move)

    # Spread bias (decision 117): the card's margin, after every layer above,
    # moved by minus its tier's measured mean disagreement with the market's
    # spread over the fortnight before (`models/spread_bias.py`). The total is
    # held. Last, so it corrects the margin the card would otherwise print.
    from cbb_betting_lab.models import spread_bias as SB

    tier = SB.higher_tier(getattr(base, "home_tier", None), getattr(base, "away_tier", None))
    if tier == "unplaced":
        tier = SB.higher_tier(_tier_of(ratings, home_id), _tier_of(ratings, away_id))
    bias = float(context.spread_bias.get(tier, 0.0) or 0.0)
    move = (0.0, 0.0, 0.0)
    if bias and possessions > 0:
        per_side = bias * 100.0 / possessions / 2.0
        move = (-per_side, per_side, 0.0)
    detail["spread_bias"] = {"tier": tier, "points": bias}
    if bias or not context.is_on("spread_bias"):
        take("spread_bias", move)

    detail["switches"] = {key: context.is_on(key) for key in SWITCHABLE}
    detail["scales"] = applied_scales
    detail["audit_as_of"] = context.audit_as_of
    detail["shadow"] = shadow

    if not (np.isfinite(home) and np.isfinite(away) and np.isfinite(possessions)) or possessions <= 0:
        return base
    return _with(
        base,
        home_points_per_possession=home / scale,
        away_points_per_possession=away / scale,
        possessions=float(possessions),
        layers=tuple(layers),
        context=detail,
    )


def _int_or_none(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _with(base, **changes):
    from dataclasses import replace

    return replace(base, **changes)


def summary(context: DayContext, *, teams: Mapping | None = None) -> str:
    """One line for the log: what tonight's context carried."""
    formed = len(context.form)
    rested = sum(1 for v in context.rest_days.values() if v is not None)
    missing = sum(len(v) for v in context.missing.values())
    opinion = (
        f"second opinion from {context.second_opinion.as_of} on {len(context.second_opinion)} teams"
        if context.second_opinion is not None
        else "no second opinion"
    )
    line = (
        f"Tonight's context for {context.day}: form on {formed} team(s), rest on "
        f"{rested}, {missing} rotation player(s) treated as missing, {opinion}."
    )
    if context.notes:
        line += " " + " ".join(n.rstrip(".") + "." for n in context.notes)
    return line
