#!/usr/bin/env python3
"""Append this build's hypotheses to the append-only experiment ledger.

    PYTHONPATH=src python scripts/record_experiments.py

**Every hypothesis this lab has ever put to the data**, so that the correction
applied to any new claim is computed over the cumulative count rather than over
today's. `experiment_ledger.py`'s docstring is the argument; the short form is
that a search running every week is not twelve tests, it is twelve tests a week
forever, and at a nominal 5% threshold roughly one look in twenty clears by
chance.

## What belongs here, and what does not

A hypothesis is something that **could have produced a finding** — a claim
about edge, about a subgroup, about an adjustment. Every one of them spends a
degree of freedom whether it succeeded or not, and the ones that failed are
precisely what make a survivor unlikely to be chance.

Three kinds of work in this build are deliberately **not** recorded, because
recording them would inflate the correction without buying any protection:

- **Retention probing.** "Does the archive hold `player_blocks`?" is a question
  about the provider's storage, not about this lab's returns. It cannot produce
  a false positive about an edge.
- **Settlement validation.** "Does `h1 + h2` equal the final score?" has a right
  answer that is knowable independently, and it was checked against 45,383
  games rather than estimated.
- **Defect reproduction.** Reproducing a bug before fixing it is not a test of
  a hypothesis about the world.

The line is whether the answer could have been *flattering*. A retention probe
cannot flatter anybody.

The player-prop family added on 2026-09-05 was checked against all three before
a line of it was written. None of the thirty-three falls foul: every one of
them compares a model's mean log loss against a benchmark, and every one of
them could have come out flattering. Two pieces of that build are excluded
outright and are deliberately absent below — the **wager reconciliation gate**
(261,870 measured against the brief's 257,474; a denominator has a right answer
and the run stops until it agrees) and the **fit reproduction gate** (every
dispersion constant refit to within ±0.05). Both are settlement validation in
the sense above: knowable independently, and unable to flatter anybody.

## Descriptive-only, and why it is a ledger entry rather than a promise

A third category sits between the two: quantities a run *prints* that are not
tests. The over/under split inside a cell is a mandatory disclosure. A refusal
census describes what the model declined to price. An unapplied diagnostic
column exists so a later session inherits the evidence rather than the
temptation. None is a claim about edge, so charging the family correction for
them would widen every real interval and buy nothing.

The danger is the other direction, and it is not hypothetical: a diagnostic
that came out well is exactly the number somebody later wants to report as a
finding, and it paid no correction, so reporting it reads an uncounted look as
a result. `DESCRIPTIVE_ONLY` below is therefore recorded **in the ledger**, and
`ExperimentLedger.record()` raises `PromotionRefused` on any hypothesis
carrying one of those names. The design document said these "may not be
promoted after the fact"; this is that sentence with a gate under it.

## Predicted direction is required, and that is a change from the sibling

The football lab recorded its own defect here: *"three of the twelve hypotheses
were written with no predicted direction, so they could not be falsified by
direction and three slots were spent on cuts that could only ever be
exploratory."* Four of its mechanisms then reversed outright — and knowing they
reversed was worth more than the null result, which is only sayable because a
direction had been written down first. So `Hypothesis` raises without one.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from cbb_betting_lab import experiment_ledger as E
from cbb_betting_lab.config import OUTPUTS_DIR

#: The seasons the priced population covers. Featured markets reach back to
#: 2020-11-16, so six; the full catalogue only to 2023-05-03, so three.
FEATURED = (2021, 2022, 2023, 2024, 2025, 2026)
FULL = (2024, 2025, 2026)

#: Every player-prop quote in the store is season 2024, and 90% of the subjects
#: are the same 1,357 names. There is no second season to hold out, so every
#: player hypothesis below is `discovery` and none of them may ever be called a
#: replication.
PLAYER = (2024,)

#: The ten markets the player-prop design prices, in the order its census
#: prints them (by wager count, descending). `player_first_basket` and
#: `player_double_double` are refused BY NAME in the design and are absent here
#: on purpose: a refused market costs no hypothesis, and the second refusal
#: says so in as many words — pricing it "would add a pre-registered
#: hypothesis, widening every other interval in the lab, in exchange for a
#: sample of one". Adding either later is an eleventh market and a new
#: registration, not a reading of this one.
PLAYER_MARKETS = (
    "points", "rebounds", "assists", "threes", "pra",
    "steals", "turnovers", "points_rebounds", "points_assists",
    "rebounds_assists",
)

#: Tier of the **player's own team**, from `conferences.tier_table`. The store's
#: per-game `tier` column is constant for neither side, so cutting on it would
#: file a high-major starter under whichever tier his opponent decided.
PLAYER_TIERS = ("high_major", "mid_major", "low_major")

#: The forward window, declared as THREE seasons and not one. Scaling the
#: historical standard errors to a single season's bet count, one season can
#: demonstrate a return of 9.5% (mid-major) to 11.9% (high-major) once the
#: correction is applied, against a realistic edge of one to three percent. A
#: one-season registration would spend the last clean holdout this lab has on a
#: question the sample cannot answer, and a null from it would say nothing
#: about the model. Registering the window wide is the only way the entry is
#: worth its own correction.
FORWARD = (2027, 2028, 2029)

#: The rebound-differential window: four seasons.
#:
#: **The arithmetic that chose four was done on the wrong sample, and the three
#: hypotheses below are underpowered.** It was computed POOLED -- 25,826 games
#: across 2021-2026, slope +7.14, standard error 1.31, scaled to a season's
#: ~4,304 games and corrected at 101 hypotheses. Those pooled figures do
#: reproduce: minimum detectable slope 11.18 at one season, 7.90 at two, 6.45 at
#: three, and at 80% POWER 8.01 at three against an observed 7.14, 6.94 at four.
#: (Each of those five stood here    at a value ~0.3% higher -- what a
#: standard error of about 1.3143 gives, rather than the 1.31 recorded below --
#: while the per-tier figure in the same comment was computed from 1.31. Two
#: halves of one comment, from two different standard errors, with a sentence
#: between them claiming they reproduced. The superseded five are not reprinted:
#: a number written twice drifts, and a stale one written down beside its
#: replacement is the most likely of all to be quoted. They are recomputed from
#: the constants now, and a test asserts it instead of the prose claiming it.)
#: But what is registered below is three PER-TIER tests, and a tier's slope is
#: estimated from that tier's games alone. Splitting the same sample into exact
#: thirds -- the most charitable division available -- the 80%-power minimum
#: detectable slope over these four seasons is 12.02, against the per-tier
#: observed slopes of +8.5 (high-major), +8.6 (mid-major) and +4.5 (low-major).
#: All three are underpowered, and the four-season pooled figure describes a
#: test that was never registered and which this lab's no-pooled-headline rule
#: would not accept.
#:
#: So this window repeats, rather than avoids, the error it was written to
#: avoid: a hypothesis the sample cannot settle. It is left standing because the
#: ledger is APPEND-ONLY -- a registered hypothesis is not withdrawn to make the
#: arithmetic look better, which is the whole point of registering it -- and
#: because a wider window bought now would be a second power calculation made by
#: the same method that produced this one. What these three entries can settle
#: in 2030 is therefore weaker than the sentence they were registered under:
#: they can refute a slope near 12, and they cannot settle one near 7.
#:
#: `tests/test_the_rebound_differential_is_pre_registered.py` pins this, so the
#: claim and the arithmetic cannot drift apart again.
REBOUND_WINDOW = (2027, 2028, 2029, 2030)

#: The seasons the residual regression of 2026-09-15 was run over. These are
#: seasons this lab already holds prices for, which is why every entry from it
#: is `stage="discovery"`: it is a search over data already seen.
RESIDUAL_WINDOW = (2021, 2022, 2023, 2024, 2025, 2026)

#: The measurement the window was chosen from, as constants rather than prose.
#:
#: They lived only in the comment above, where nothing could check them and the
#: commit message stated them as fact. The feature table they came from is not
#: committed -- `data/raw/cbb/pbp/` is gitignored and the walk-forward features
#: are rebuilt, not stored -- so these numbers are **not re-derivable from this
#: repository**, and that is worth saying plainly rather than leaving a reader
#: to assume they are. What IS checkable is that the window, the per-tier slopes
#: and the powered/underpowered claim agree with each other, and
#: `tests/test_the_rebound_differential_is_pre_registered.py` checks exactly
#: that, so the claim and the arithmetic cannot drift apart again.
REBOUND_SLOPE = 7.14
REBOUND_SLOPE_STANDARD_ERROR = 1.31
REBOUND_GAMES_MEASURED = 25_826
REBOUND_GAMES_PER_SEASON = 4_304
REBOUND_SLOPE_BY_TIER = {
    "high_major": 8.5,
    "mid_major": 8.6,
    "low_major": 4.5,
}


#: Everything this build has put, or is about to put, to the priced data.
#:
#: Recorded BEFORE the backtest runs, not after, which is the only ordering
#: under which a pre-registered direction means anything. `outcome` is
#: `pending` until the measurement writes back.
HYPOTHESES: tuple[E.Hypothesis, ...] = (
    # --- The core question, per market. One per market is the real family
    # size, and it is large on purpose: the alternative is to test thirty
    # things and correct as though we had tested one.
    #
    # "higher" throughout means: ROI at the shipped bar is higher than zero.
    *(
        E.Hypothesis(
            search="core_team_markets",
            name=f"{market}: ROI at the card-time price is above zero",
            tested_on="2026-09-01",
            seasons=FEATURED,
            outcome="pending",
            predicted_direction="higher",
            stage="discovery",
        )
        for market in ("moneyline", "spread", "total_points", "team_total")
    ),
    # --- The thesis, and the one place this build predicts a LOWER number on
    # purpose. Cooper's case for a fourth lab is that efficiency is not
    # uniform across the board: "360 teams on a Tuesday night in January is
    # the opposite [of a tightly-priced league]". So low-major is predicted
    # above zero and high-major BELOW it, and writing the second one down is
    # what makes the pair falsifiable rather than a slice to be read after.
    E.Hypothesis(
        search="conference_tier",
        name="low_major: team-market ROI is above zero",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="higher", stage="discovery",
    ),
    E.Hypothesis(
        search="conference_tier",
        name="mid_major: team-market ROI is above zero",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="higher", stage="discovery",
    ),
    E.Hypothesis(
        search="conference_tier",
        name="high_major: team-market ROI is above zero",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="lower", stage="discovery",
    ),
    E.Hypothesis(
        search="conference_tier",
        name="low_major ROI exceeds high_major ROI",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="higher", stage="discovery",
    ),
    # --- Ladders and halves.
    *(
        E.Hypothesis(
            search="ladders_and_halves",
            name=f"{market}: ROI at the card-time price is above zero",
            tested_on="2026-09-01",
            seasons=FULL,
            outcome="pending",
            predicted_direction="higher",
            stage="discovery",
        )
        for market in (
            "alternate_spread", "alternate_total_points", "alternate_team_total",
            "spread_h1", "spread_h2", "total_points_h1", "total_points_h2",
            "moneyline_h1", "moneyline_h2", "team_total_h1", "team_total_h2",
        )
    ),
    # --- The modelling choices the brief names. Each ships only by winning the
    # price backtest, so each is phrased as a comparison of ROI against the
    # variant it would replace.
    E.Hypothesis(
        search="model_structure",
        name="explicit end-game segment: ROI exceeds extrapolated full-game efficiency",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="higher", stage="discovery",
    ),
    E.Hypothesis(
        search="model_structure",
        name="overtime as its own segment: ROI exceeds a scaled regulation distribution",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="higher", stage="discovery",
    ),
    E.Hypothesis(
        search="model_structure",
        name="fitted venue-level home effect: ROI exceeds one league-wide constant",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="higher", stage="discovery",
    ),
    E.Hypothesis(
        search="model_structure",
        name="quasi_neutral as a third venue state: ROI exceeds treating it as neutral",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="higher", stage="discovery",
    ),
    # --- The November regime. The brief warns of BOTH the most plausible edge
    # and the most likely catastrophic overconfidence, and a hypothesis cannot
    # predict both — so it is split into two, each falsifiable on its own, and
    # the pair is what the report reads.
    E.Hypothesis(
        search="november_prior",
        name="returning-production prior: ROI before December exceeds a flat prior",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="higher", stage="discovery",
    ),
    E.Hypothesis(
        search="november_prior",
        name="November ROI is below the rest of the season's",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        # The overconfidence half. Predicted LOWER because a rating built on a
        # nearly-disconnected win/loss graph is identified almost entirely by
        # the prior, and a confident price on no connecting evidence is the
        # failure mode the connectivity diagnostic exists to refuse.
        predicted_direction="lower", stage="discovery",
    ),
    # --- Schedule states, tested the way the NHL lab tested back-to-backs: a
    # measured adjustment ships BECAUSE it wins the price backtest, and a
    # better-calibrated one that loses it is refused.
    *(
        E.Hypothesis(
            search="schedule_states",
            name=f"{state}: ROI with the adjustment exceeds ROI without it",
            tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
            predicted_direction="higher", stage="discovery",
        )
        for state in (
            "short rest", "travel distance", "altitude",
            "conference tournament fatigue (four games in four days)",
        )
    ),
    # --- Reachability. Not an edge hypothesis, but it CAN flatter: a result
    # that lives only among prices that vanish is a finding until somebody
    # splits it. Predicted LOWER because that is the brief's own warning —
    # "the low-major games with the loosest lines have the smallest limits and
    # move fastest" — and a prediction that agrees with the flattering outcome
    # would be worth nothing.
    E.Hypothesis(
        search="reachability",
        name="ROI among prices that SURVIVED to the next capture exceeds ROI among those that did not",
        tested_on="2026-09-01", seasons=FEATURED, outcome="pending",
        predicted_direction="lower", stage="discovery",
    ),
    # --- The player-prop model, pre-registered on 2026-09-05 BEFORE the model
    # exists and before a single player number has been measured. That ordering
    # is the whole point: a direction declared after the numbers are seen is
    # not a prediction, and this family is registered against a design
    # document, not against a result.
    #
    # H1-H30. One per market and tier, thirty of them, and the size is
    # deliberate: the alternative is to look at thirty cells and correct as
    # though one had been looked at. The comparison is against the DE-VIGGED
    # two-sided fair price, joined on the same event, market, athlete, line and
    # book — never against the vigged implied probability, which turns a model
    # that loses into one that appears to win five markets, concentrated
    # exactly where two-sided coverage is thinnest (~1% beyond three rungs).
    #
    # `lower` throughout, because the metric is mean LOG LOSS: lower is the
    # model winning. The design's expected result is stated in the same breath
    # and is the opposite — "no demonstrated edge in any cell, and a deficit
    # against the de-vigged market in most of them" — which is what makes these
    # thirty falsifiable rather than decorative.
    #
    # The ten low-major cells are registered knowing they are underpowered by
    # construction: 6,198 quotes, 123 subjects, 19 games. They are here so they
    # cannot be dropped after they are seen, and they will be reported as "no
    # demonstrated edge, n = ..." whatever they return. There is no pooled
    # Division-I cell, ever.
    *(
        E.Hypothesis(
            search="player_props_vs_devig",
            name=(
                f"player_{market} / {tier}: the model's mean log loss is below "
                "the de-vigged two-sided fair price's"
            ),
            tested_on="2026-09-05",
            seasons=PLAYER,
            outcome="pending",
            predicted_direction="lower",
            stage="discovery",
        )
        for market in PLAYER_MARKETS
        for tier in PLAYER_TIERS
    ),
    # H31-H33. One per tier, pooled across the ten markets, against the
    # identity-blind role-prior control — the same store priced a second time
    # with every player replaced by the role prior at his projected minutes.
    # This is the negative control (L6) and it is the question the de-vig
    # comparison cannot answer: whether the player-specific half of the model
    # buys anything at all. Its number is printed BEFORE the headline.
    *(
        E.Hypothesis(
            search="player_props_vs_role_prior",
            name=(
                f"{tier}: the full model's mean log loss is below the "
                "identity-blind role-prior control's, pooled across the ten "
                "priceable markets"
            ),
            tested_on="2026-09-05",
            seasons=PLAYER,
            outcome="pending",
            predicted_direction="lower",
            stage="discovery",
        )
        for tier in PLAYER_TIERS
    ),
    # --- The forward window. Registered 2026-09-10, EIGHT WEEKS before the
    # 2026-11-02 opener and before a single row of forward evidence exists:
    # `data/outputs/cbb_forward_evidence.json` records 0 frozen opinions on
    # this date, and `test_the_forward_window_was_registered_before_it_opened`
    # asserts it against the tree rather than trusting this comment.
    #
    # Every historical season is spent. 2021-2023 was discovery, 2024 the
    # declared holdout, and the replication run reached 2025-26 and said so in
    # its own record. Forward collection is the only clean evidence left, and
    # it cannot be back-dated: a night not frozen is gone permanently.
    #
    # THREE entries, one per tier, which is the floor the no-pooled-Division-I
    # rule allows. The historical build registered 33 market-by-tier cells and
    # paid for it; a forward window with a tenth of the sample cannot support
    # that resolution, and every entry widens every interval this lab has
    # already published.
    #
    # `stage="holdout"` because nothing is being searched: the model exists,
    # and its direction is fixed before a game is played. "higher" is the
    # honest prediction to write down even though six seasons of evidence say
    # it will fail -- a direction declared after the fact is not a prediction,
    # and the failure is only worth something because the claim was made first.
    *(
        E.Hypothesis(
            search="forward_2027",
            name=(
                f"{tier}: the model's frozen forward opinions return above 0% "
                "ROI, measured on evidence frozen before tip and settled after"
            ),
            tested_on="2026-09-10",
            seasons=FORWARD,
            outcome="pending",
            predicted_direction="higher",
            stage="holdout",
        )
        for tier in PLAYER_TIERS
    ),
    # --- The rebound differential. Registered 2026-09-10 from a SEARCH, and
    # that is the whole reason it is here rather than in a report.
    #
    # Ten walk-forward features were regressed on (margin - card-time spread)
    # over 2021-2026. One moved: the home-minus-away difference in prior
    # offensive-rebound rate, slope +7.14, t = 5.4 clustered by team-season and
    # 5.5 by slate date, positive in all six seasons, consistent inside every
    # tier, and -- the reason it is worth a hypothesis at all --
    # `corr(d_orb, home_spread) = -0.011`. The market's own number carries
    # essentially no information about it.
    #
    # **The holdout was spent finding it.** The feature was chosen after a scan
    # across every season, so the 2025-26 "out-of-sample" test that followed was
    # run on data already seen. A direction fixed after the numbers is not a
    # prediction, and no amount of clustering repairs that. This registration
    # is what converts a search result into a claim: the direction is written
    # down now, before a single 2027 possession.
    #
    # The four seasons are NOT "the ones the effect size actually needs" -- that
    # sentence stood here nd a   was wrong. See REBOUND_WINDOW: the
    # power calculation was pooled, these three tests are per-tier, and all
    # three are underpowered at four seasons.
    #
    # Three entries, one per tier, because the no-pooled-Division-I rule makes
    # that the floor -- and because the effect is not equal across them:
    # measured at +8.5 high-major, +8.6 mid-major and +4.5 low-major.
    *(
        E.Hypothesis(
            search="rebound_differential_vs_spread",
            name=(
                f"{tier}: a team's prior offensive-rebound-rate advantage "
                "predicts margin against the card-time spread, positively"
            ),
            tested_on="2026-09-10",
            seasons=REBOUND_WINDOW,
            outcome="pending",
            predicted_direction="higher",
            stage="holdout",
        )
        for tier in PLAYER_TIERS
    ),

    # --- The residual regression of 2026-09-15. TWENTY-SEVEN entries, not one.
    #
    # A walk-forward feature library was built from an audit of 84 published
    # college-basketball statistics, and every team-level feature in it was
    # regressed on (margin - card-time spread) over 2021-2026: 30,382 games,
    # 842 slate-date clusters, cluster-robust standard errors.
    #
    # **One survived and twenty-six did not, and all twenty-seven are here.**
    # Registering only the winner is what the family correction exists to stop:
    # the denominator of a search is the number of things tried, not the number
    # that worked. Reporting `def_reb_pct` at t = +4.14 while the ledger recorded
    # one look would have made every interval this lab publishes narrower than
    # the search that produced it -- the defect decision 46 closed, arriving
    # from the registration side instead of the render side.
    #
    # The joint fit is the one that counts. Univariate, `off_reb_pct` reads
    # t = +5.62; jointly it falls to +2.01, because offensive and defensive
    # rebound rate are the same phenomenon seen from the two ends of the floor.
    # A univariate screen would have reported two findings where there is one.
    #
    # **R-squared 0.00472.** All twenty-seven together explain under half a
    # percent of what the closing-market's card-time spread misses. That is the
    # headline, not the survivor.
    #
    # The survivor is a REPLICATION, not a discovery. Defensive rebound
    # percentage is the mirror of the offensive-rebound advantage already
    # registered as `rebound_differential_vs_spread` on 2026-09-10. It is
    # `stage="discovery"` and not `"holdout"` because it ran on 2021-2026 --
    # the same seasons the original was found on. A second construction of one
    # effect on data already seen is a second look, not independent evidence,
    # and calling it a holdout would be the more flattering of two available
    # descriptions rather than the true one.
    #
    # **Every entry carries a direction, and the ledger is why.** They were
    # written `predicted_direction="either"` first and `record()` refused them:
    # an undirected look is admitted at the holdout stage only, because a cut
    # written without a direction "could therefore only ever be exploratory".
    # That rule is right and it forced the useful question -- what would I have
    # predicted? -- rather than letting the search stay agnostic after the fact.
    #
    # So each direction below is the one basketball implies for a BETTER team:
    # more offensive boards, fewer turnovers, less allowed at the rim. They were
    # assigned from reasoning about the sport, NOT from the fitted signs, and
    # several of the fitted signs disagree with them -- `net_efficiency`,
    # `true_shooting_pct` and `elo` all came out negative against a predicted
    # positive, which is what collinearity with the spread does to a coefficient
    # and is itself worth having on the record. A registration that agreed with
    # every result would mean the directions had been read off the answer.
    #
    # This append costs nine published readings. `docs/retracted_readings.md`
    # names every one.
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior defensive-rebound-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior offensive-rebound-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior points-per-shot advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior forced-turnover-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior assist-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior free-throw-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior effective-field-goal-percentage-allowed advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="lower",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior block-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior net-efficiency advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior free-throw-percentage advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior tempo advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior true-shooting-percentage advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior Elo rating advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior defensive-efficiency advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="lower",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior free-throw-rate-allowed advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="lower",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior three-point-attempt-rate-allowed advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="lower",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior turnover-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="lower",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior three-point-percentage advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior non-steal-turnover-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="lower",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior three-point-attempt-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior share-of-points-from-three advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior share-of-points-from-free-throws advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior steal-rate advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior effective-field-goal-percentage advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior two-point-percentage advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior offensive-efficiency advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="residual_regression_2026_09_15",
        name=(
            "a team's prior share-of-points-from-twos advantage over its opponent "
            "predicts margin against the card-time spread"
        ),
        tested_on="2026-09-15",
        seasons=RESIDUAL_WINDOW,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),

    # ---------------------------------------------------------------------
    # Tonight's context on the card, 2026-10-26 (`models/card_factors.py`).
    # Four layers went onto the live card on Cooper's instruction, before any
    # of them was measured against prices; each is registered here so the
    # price backtest that measures them (it prices through the same seam)
    # pays for the look. Direction: each layer is predicted to RAISE the
    # return of the card's selections against the card-time price over the
    # season view alone. The second opinion cannot be measured on bought
    # history at all — the table has no archive — so its entry is the forward
    # ledger's and is recorded as such.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="card_context_2026_10_26",
        name=(
            "last-five-games form (shrunk residual net efficiency, "
            "card_factors.FORM_*) raises the return of the card's team selections "
            "against the card-time price over the season ratings alone"
        ),
        tested_on="2026-10-26",
        seasons=FULL,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="card_context_2026_10_26",
        name=(
            "days-since-last-game rest buckets (card_factors.REST_*) raise the "
            "return of the card's team selections against the card-time price "
            "over the season ratings alone"
        ),
        tested_on="2026-10-26",
        seasons=FULL,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="card_context_2026_10_26",
        name=(
            "a rotation player who sat the club's last game treated as out "
            "(card_factors.ROTATION_*, AVAILABILITY_*) raises the return of the "
            "card's team selections against the card-time price"
        ),
        tested_on="2026-10-26",
        seasons=FULL,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="card_context_2026_10_26",
        name=(
            "blending a published adjusted-efficiency table at "
            "card_factors.BLEND_WEIGHT raises the return of the card's team "
            "selections against the card-time price (forward ledger only; the "
            "table has no archive)"
        ),
        tested_on="2026-10-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),

    # ---------------------------------------------------------------------
    # The layer audit, 2026-10-30 (`models/layer_audit.py`, decision 65).
    # Cooper asked for the model to add and remove its own layers. The audit
    # judges layers on RESULTS, not prices, and switches them for the next
    # card; two candidate layers can reach the card only through it. Each is
    # registered here before it can price a card, so the measurement against
    # prices pays for the look. Forward only: the audit is refused on any day
    # it is dated after, so the price backtest prices history without them.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="layer_audit_2026_10_30",
        name=(
            "last-five-games pace form (shrunk possessions residual, "
            "card_factors.PACE_FORM_*), when the layer audit adds it, raises the "
            "return of the card's team selections against the card-time price "
            "(forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="layer_audit_2026_10_30",
        name=(
            "taking back half of opponents' three-point over-performance "
            "(card_factors.THREE_LUCK_*), when the layer audit adds it, raises "
            "the return of the card's team selections against the card-time "
            "price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="layer_audit_2026_10_30",
        name=(
            "counting a rotation player out only after two straight missed games "
            "(card_factors.LINEUP_STRICT_GAMES), when the layer audit puts it in "
            "place of the single-game rule, raises the return of the card's team "
            "selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # 2026-10-30: the edge bar trusts the model only as far as it has earned
    # (models/trust.py), seeded per tier from the forecast-skill disagreement
    # coefficient and updated from the settled forward ledger. Per tier and
    # never pooled. Forward only: applied from trust.TRUST_FROM, after every
    # season the seed was fitted on.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="trust_learning_2026_10_30",
        name=(
            "high-major: pulling the model's probability toward the de-vigged price "
            "by the tier's learned trust (models/trust.py) before the edge bar "
            "raises the return of the card's team selections against the "
            "card-time price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="trust_learning_2026_10_30",
        name=(
            "mid-major: pulling the model's probability toward the de-vigged price "
            "by the tier's learned trust (models/trust.py) before the edge bar "
            "raises the return of the card's team selections against the "
            "card-time price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="trust_learning_2026_10_30",
        name=(
            "low-major: pulling the model's probability toward the de-vigged price "
            "by the tier's learned trust (models/trust.py) before the edge bar "
            "raises the return of the card's team selections against the "
            "card-time price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # 2026-10-30, two more candidates for the layer audit (decision 67): travel
    # across time zones and the attack-side twin of three-point luck. Computed
    # on every game and on the card only when the audit adds them.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="layer_audit_2026_10_30",
        name=(
            "taking card_factors.TRAVEL_PER_ZONE per 100 possessions off a side for "
            "each time zone between its home arena and the venue "
            "(card_factors.STATE_UTC_OFFSET), when the layer audit adds it, raises "
            "the return of the card's team selections against the card-time price "
            "(forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="layer_audit_2026_10_30",
        name=(
            "taking back half of a side's own three-point and free-throw over-"
            "performance (card_factors.SHOOTING_LUCK_*), when the layer audit adds "
            "it, raises the return of the card's team selections against the card-"
            "time price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # 2026-10-30: the edge bar halves a lean the market has moved against
    # since the day's first line-movement capture (models/line_move.py). Per
    # tier and never pooled. Forward only: the capture store has no history
    # before 2026-10-24.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="line_movement_2026_10_30",
        name=(
            "high-major: halving the model's lean when the market has moved against "
            "it since the day's first line-movement capture (models/line_move.py) "
            "raises the return of the card's team selections against the card-time "
            "price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="line_movement_2026_10_30",
        name=(
            "mid-major: halving the model's lean when the market has moved against "
            "it since the day's first line-movement capture (models/line_move.py) "
            "raises the return of the card's team selections against the card-time "
            "price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="line_movement_2026_10_30",
        name=(
            "low-major: halving the model's lean when the market has moved against "
            "it since the day's first line-movement capture (models/line_move.py) "
            "raises the return of the card's team selections against the card-time "
            "price (forward ledger only)"
        ),
        tested_on="2026-10-30",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # 2026-10-31: shot quality inside the arc, from the play-by-play zone
    # split, as a candidate for the layer audit (decision 68).
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="layer_audit_2026_10_31",
        name=(
            "taking back half of a side's two-point over-performance against its "
            "rim and mid-range attempts at the league's zone rates, attack and "
            "defence (card_factors.SHOT_QUALITY_*), when the layer audit adds it, "
            "raises the return of the card's team selections against the card-time "
            "price (forward ledger only)"
        ),
        tested_on="2026-10-31",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # 2026-10-31: the closing-line alarm (reports/closing_alarm.py). Per tier
    # and never pooled. Forward only: it reads the settled forward ledger
    # against the line-movement captures.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="closing_line_alarm_2026_10_31",
        name=(
            "high-major: the model's settled full-game team leans (edge at least "
            "forward_evidence.BET_EDGE_THRESHOLD) finish on the right side of the "
            "closing line, measured as mean closing-line value per lean against the "
            "last capture before tip (reports/closing_alarm.py, forward ledger "
            "only)"
        ),
        tested_on="2026-10-31",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="closing_line_alarm_2026_10_31",
        name=(
            "mid-major: the model's settled full-game team leans (edge at least "
            "forward_evidence.BET_EDGE_THRESHOLD) finish on the right side of the "
            "closing line, measured as mean closing-line value per lean against the "
            "last capture before tip (reports/closing_alarm.py, forward ledger "
            "only)"
        ),
        tested_on="2026-10-31",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="closing_line_alarm_2026_10_31",
        name=(
            "low-major: the model's settled full-game team leans (edge at least "
            "forward_evidence.BET_EDGE_THRESHOLD) finish on the right side of the "
            "closing line, measured as mean closing-line value per lean against the "
            "last capture before tip (reports/closing_alarm.py, forward ledger "
            "only)"
        ),
        tested_on="2026-10-31",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # 2026-11-08: the preseason prior is built from completed-season fits that
    # were ridged at the full in-season prior strength, so the prior spread
    # teams at under half their measured scale and the card under-priced every
    # favourite in November (decision 80). Registered before the change is
    # built: ratings.SEASON_FIT_STRENGTH. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="prior_scale_2026_11_08",
        name=(
            "high-major: fitting each completed season for the next season's prior "
            "at ratings.SEASON_FIT_STRENGTH (a ridge of one game) rather than the "
            "in-season prior strength raises the return of the card's team "
            "selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="prior_scale_2026_11_08",
        name=(
            "mid-major: fitting each completed season for the next season's prior "
            "at ratings.SEASON_FIT_STRENGTH (a ridge of one game) rather than the "
            "in-season prior strength raises the return of the card's team "
            "selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="prior_scale_2026_11_08",
        name=(
            "low-major: fitting each completed season for the next season's prior "
            "at ratings.SEASON_FIT_STRENGTH (a ridge of one game) rather than the "
            "in-season prior strength raises the return of the card's team "
            "selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decisions 81-84 (Cooper, 2026-11-08): four card changes registered before they are built. First: a wager has a fair price only when at least trust.MIN_FAIR_BOOKS (3) books quote both sides. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="min_books_2026_11_08",
        name=(
            "high-major: requiring at least trust.MIN_FAIR_BOOKS (three) books quoting both sides before a wager carries a fair price, and so a trusted opinion, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="min_books_2026_11_08",
        name=(
            "mid-major: requiring at least trust.MIN_FAIR_BOOKS (three) books quoting both sides before a wager carries a fair price, and so a trusted opinion, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="min_books_2026_11_08",
        name=(
            "low-major: requiring at least trust.MIN_FAIR_BOOKS (three) books quoting both sides before a wager carries a fair price, and so a trusted opinion, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # Second: the card selects nothing in a tier and main market the closing-line alarm has tripped (models/closing_gate.py). Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="closing_gate_2026_11_08",
        name=(
            "high-major: closing the tier's main markets (and their alternate ladders) that the closing-line alarm has tripped raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="closing_gate_2026_11_08",
        name=(
            "mid-major: closing the tier's main markets (and their alternate ladders) that the closing-line alarm has tripped raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="closing_gate_2026_11_08",
        name=(
            "low-major: closing the tier's main markets (and their alternate ladders) that the closing-line alarm has tripped raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # Third: a true home side gets card_factors.EARLY_HOME_BONUS_POINTS, fading to zero over EARLY_HOME_BONUS_DAYS from the season's first game. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="november_home_2026_11_08",
        name=(
            "high-major: adding card_factors.EARLY_HOME_BONUS_POINTS (2.66) of margin to a true home side, fading linearly to zero over EARLY_HOME_BONUS_DAYS (45) from the season's first game, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="november_home_2026_11_08",
        name=(
            "mid-major: adding card_factors.EARLY_HOME_BONUS_POINTS (2.66) of margin to a true home side, fading linearly to zero over EARLY_HOME_BONUS_DAYS (45) from the season's first game, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="november_home_2026_11_08",
        name=(
            "low-major: adding card_factors.EARLY_HOME_BONUS_POINTS (2.66) of margin to a true home side, fading linearly to zero over EARLY_HOME_BONUS_DAYS (45) from the season's first game, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # Fourth: the candidate layer market_ratings, team ratings fitted from closing lines of games already played, blended at MARKET_BLEND_WEIGHT when the layer audit adds it. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="market_ratings_2026_11_08",
        name=(
            "high-major: the candidate layer market_ratings (ratings fitted from closing spreads and totals of games already played, blended at card_factors.MARKET_BLEND_WEIGHT on margin and total), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="market_ratings_2026_11_08",
        name=(
            "mid-major: the candidate layer market_ratings (ratings fitted from closing spreads and totals of games already played, blended at card_factors.MARKET_BLEND_WEIGHT on margin and total), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="market_ratings_2026_11_08",
        name=(
            "low-major: the candidate layer market_ratings (ratings fitted from closing spreads and totals of games already played, blended at card_factors.MARKET_BLEND_WEIGHT on margin and total), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decisions 86-87 (Cooper, 2026-11-08, 'DO all 7'): two card changes registered before they are built. First: no alternate spread or total more than rung_cap.MAX_RUNG_DISTANCE (8) points from its game's main line. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="rung_cap_2026_11_08",
        name=(
            "high-major: withdrawing alternate spreads and totals more than rung_cap.MAX_RUNG_DISTANCE (eight) points from their game's main line raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="rung_cap_2026_11_08",
        name=(
            "mid-major: withdrawing alternate spreads and totals more than rung_cap.MAX_RUNG_DISTANCE (eight) points from their game's main line raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="rung_cap_2026_11_08",
        name=(
            "low-major: withdrawing alternate spreads and totals more than rung_cap.MAX_RUNG_DISTANCE (eight) points from their game's main line raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # Second: the card's size column scales 0.25u by (1 + the tier's trust weight), at most 0.5u. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="trust_sizing_2026_11_08",
        name=(
            "high-major: sizing the card's selections at sizing.BASE_UNITS times (1 + the tier's trust weight), at most sizing.MAX_UNITS, raises the return per unit risked of the card's team selections against the card-time price over flat 0.25u sizing (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="trust_sizing_2026_11_08",
        name=(
            "mid-major: sizing the card's selections at sizing.BASE_UNITS times (1 + the tier's trust weight), at most sizing.MAX_UNITS, raises the return per unit risked of the card's team selections against the card-time price over flat 0.25u sizing (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="trust_sizing_2026_11_08",
        name=(
            "low-major: sizing the card's selections at sizing.BASE_UNITS times (1 + the tier's trust weight), at most sizing.MAX_UNITS, raises the return per unit risked of the card's team selections against the card-time price over flat 0.25u sizing (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="lineup_minutes_2026_11_08",
        name=(
            "high-major: the candidate layer lineup_minutes (the single-game absences costed by the share of the club's minutes the missing players carried, replacing the points share), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="lineup_minutes_2026_11_08",
        name=(
            "mid-major: the candidate layer lineup_minutes (the single-game absences costed by the share of the club's minutes the missing players carried, replacing the points share), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="lineup_minutes_2026_11_08",
        name=(
            "low-major: the candidate layer lineup_minutes (the single-game absences costed by the share of the club's minutes the missing players carried, replacing the points share), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="november_form_2026_11_08",
        name=(
            "high-major: the candidate layer november_form (season-to-date form shrunk at card_factors.NOVEMBER_FORM_SHRINKAGE_GAMES in the season's first card_factors.NOVEMBER_FORM_DAYS days, replacing the last-five form), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="november_form_2026_11_08",
        name=(
            "mid-major: the candidate layer november_form (season-to-date form shrunk at card_factors.NOVEMBER_FORM_SHRINKAGE_GAMES in the season's first card_factors.NOVEMBER_FORM_DAYS days, replacing the last-five form), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="november_form_2026_11_08",
        name=(
            "low-major: the candidate layer november_form (season-to-date form shrunk at card_factors.NOVEMBER_FORM_SHRINKAGE_GAMES in the season's first card_factors.NOVEMBER_FORM_DAYS days, replacing the last-five form), when the layer audit puts it on the card, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="bet_timing_2026_11_08",
        name=(
            "high-major: the card's When column (models/timing.py): selections marked Now, where the market had already moved toward the selection since its first capture, beat their closing price by more than selections marked Near tip (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="bet_timing_2026_11_08",
        name=(
            "mid-major: the card's When column (models/timing.py): selections marked Now, where the market had already moved toward the selection since its first capture, beat their closing price by more than selections marked Near tip (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="bet_timing_2026_11_08",
        name=(
            "low-major: the card's When column (models/timing.py): selections marked Now, where the market had already moved toward the selection since its first capture, beat their closing price by more than selections marked Near tip (forward ledger only)"
        ),
        tested_on="2026-11-08",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="price_shop_2026_11_09",
        name=(
            "high-major: price shopping (reports/price_shop.py): an allowlisted main-market side whose best book beats the all-book median no-vig fair price by at least 2% in an hourly line-movement capture closes with positive closing-line value against the fair price of the same side at the same line at the last capture before tip (forward captures only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="price_shop_2026_11_09",
        name=(
            "mid-major: price shopping (reports/price_shop.py): an allowlisted main-market side whose best book beats the all-book median no-vig fair price by at least 2% in an hourly line-movement capture closes with positive closing-line value against the fair price of the same side at the same line at the last capture before tip (forward captures only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="price_shop_2026_11_09",
        name=(
            "low-major: price shopping (reports/price_shop.py): an allowlisted main-market side whose best book beats the all-book median no-vig fair price by at least 2% in an hourly line-movement capture closes with positive closing-line value against the fair price of the same side at the same line at the last capture before tip (forward captures only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "high-major: the four-factor style-matchup candidate layer (models/four_factors.py: each factor combined on the log-odds scale, priced by its season weight, beyond the straight sum the ratings hold), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "mid-major: the four-factor style-matchup candidate layer (models/four_factors.py: each factor combined on the log-odds scale, priced by its season weight, beyond the straight sum the ratings hold), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "low-major: the four-factor style-matchup candidate layer (models/four_factors.py: each factor combined on the log-odds scale, priced by its season weight, beyond the straight sum the ratings hold), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "high-major: the close-game luck candidate layer (models/four_factors.py: a share of wins run ahead of the team's own ratings taken back), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "mid-major: the close-game luck candidate layer (models/four_factors.py: a share of wins run ahead of the team's own ratings taken back), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "low-major: the close-game luck candidate layer (models/four_factors.py: a share of wins run ahead of the team's own ratings taken back), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "high-major: the second opinion read as the consensus of every published table on disk (ESPN's power index, KenPom with Cooper's key, the NCAA NET where robots.txt allows, tables Cooper drops by hand) rather than one table improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "mid-major: the second opinion read as the consensus of every published table on disk (ESPN's power index, KenPom with Cooper's key, the NCAA NET where robots.txt allows, tables Cooper drops by hand) rather than one table improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="model_inputs_2026_11_09",
        name=(
            "low-major: the second opinion read as the consensus of every published table on disk (ESPN's power index, KenPom with Cooper's key, the NCAA NET where robots.txt allows, tables Cooper drops by hand) rather than one table improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="trust_clv_2026_11_09",
        name=(
            "high-major: the trust table updated from closing-line value as well as results (models/trust.py: each frozen full-game team row whose game has tipped regresses its closing chance minus the de-vigged price on the model's disagreement with that price, counted four times a settled result in the same ridge) improves the card's closing-price return over the results-only update (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="trust_clv_2026_11_09",
        name=(
            "mid-major: the trust table updated from closing-line value as well as results (models/trust.py: each frozen full-game team row whose game has tipped regresses its closing chance minus the de-vigged price on the model's disagreement with that price, counted four times a settled result in the same ridge) improves the card's closing-price return over the results-only update (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="trust_clv_2026_11_09",
        name=(
            "low-major: the trust table updated from closing-line value as well as results (models/trust.py: each frozen full-game team row whose game has tipped regresses its closing chance minus the de-vigged price on the model's disagreement with that price, counted four times a settled result in the same ridge) improves the card's closing-price return over the results-only update (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="high_hold_gate_2026_11_09",
        name=(
            "high-major: the closing-line gate taking a tier's team totals and alternate ladders off the card when the closing-line alarm grades them, at their own prices against the main market's close translated through a normal at their own number, as losing to the close (models/closing_gate.py, reports/closing_alarm.py) improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="high_hold_gate_2026_11_09",
        name=(
            "mid-major: the closing-line gate taking a tier's team totals and alternate ladders off the card when the closing-line alarm grades them, at their own prices against the main market's close translated through a normal at their own number, as losing to the close (models/closing_gate.py, reports/closing_alarm.py) improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="high_hold_gate_2026_11_09",
        name=(
            "low-major: the closing-line gate taking a tier's team totals and alternate ladders off the card when the closing-line alarm grades them, at their own prices against the main market's close translated through a normal at their own number, as losing to the close (models/closing_gate.py, reports/closing_alarm.py) improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 96 (Cooper, 2026-11-11, 'work the kenpom rankings and stats into the model'): the candidate layer kenpom, the card's margin and total moved card_factors.KENPOM_BLEND_WEIGHT of the way to KenPom's own projected score (FanMatch). Registered before it was built. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="kenpom_projection_2026_11_11",
        name=(
            "high-major: the candidate layer kenpom (the card's margin and total moved card_factors.KENPOM_BLEND_WEIGHT of the way to KenPom's own projected score for the game, read from its FanMatch endpoint with Cooper's key), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-11",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="kenpom_projection_2026_11_11",
        name=(
            "mid-major: the candidate layer kenpom (the card's margin and total moved card_factors.KENPOM_BLEND_WEIGHT of the way to KenPom's own projected score for the game, read from its FanMatch endpoint with Cooper's key), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-11",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="kenpom_projection_2026_11_11",
        name=(
            "low-major: the candidate layer kenpom (the card's margin and total moved card_factors.KENPOM_BLEND_WEIGHT of the way to KenPom's own projected score for the game, read from its FanMatch endpoint with Cooper's key), once the layer audit puts it on the card, improves the card's closing-price return (forward only)"
        ),
        tested_on="2026-11-11",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 108 (Cooper, 2026-11-18: "find winners"): the fair price is the power de-vig. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="power_devig_2026_11_18",
        name=(
            "high-major: de-vigging each book's two-sided quote by the power method (trust.FAIR_DEVIG) rather than proportionally, for the fair price the card's edge bar, the board's leans and the price shop read, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-18",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="power_devig_2026_11_18",
        name=(
            "mid-major: de-vigging each book's two-sided quote by the power method (trust.FAIR_DEVIG) rather than proportionally, for the fair price the card's edge bar, the board's leans and the price shop read, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-18",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="power_devig_2026_11_18",
        name=(
            "low-major: de-vigging each book's two-sided quote by the power method (trust.FAIR_DEVIG) rather than proportionally, for the fair price the card's edge bar, the board's leans and the price shop read, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-18",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 109 (Cooper, 2026-11-19, "do all 4"): KenPom's blend weight raised to the audit's measured scale, a candidate margin-stretch layer, and the November home bonus fading over 21 days instead of 45. One hypothesis per tier for the three together, because they ship together and the forward ledger cannot tell them apart. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="projection_scale_2026_11_19",
        name=(
            "high-major: the decision-109 projection changes together (card_factors.KENPOM_BLEND_WEIGHT 0.5 -> 0.85, the candidate layer margin_stretch at card_factors.MARGIN_STRETCH when the layer audit adds it, and card_factors.EARLY_HOME_BONUS_DAYS 45 -> 21) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="projection_scale_2026_11_19",
        name=(
            "mid-major: the decision-109 projection changes together (card_factors.KENPOM_BLEND_WEIGHT 0.5 -> 0.85, the candidate layer margin_stretch at card_factors.MARGIN_STRETCH when the layer audit adds it, and card_factors.EARLY_HOME_BONUS_DAYS 45 -> 21) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="projection_scale_2026_11_19",
        name=(
            "low-major: the decision-109 projection changes together (card_factors.KENPOM_BLEND_WEIGHT 0.5 -> 0.85, the candidate layer margin_stretch at card_factors.MARGIN_STRETCH when the layer audit adds it, and card_factors.EARLY_HOME_BONUS_DAYS 45 -> 21) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 110 (Cooper, 2026-11-19, "do all 4"): the candidate layer pace_form resized to the audit's measured scale (shrinkage 15 -> 5 games, clamp 3 -> 6), and the second opinion given dated copies so the layer audit can measure it on past days. One per tier for the two together. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="audit_inputs_2026_11_19",
        name=(
            "high-major: the decision-110 changes together (card_factors.PACE_FORM_SHRINKAGE_GAMES 15 -> 5 and PACE_FORM_CLAMP 3 -> 6 on the candidate layer pace_form, and the second opinion read from dated copies of KenPom's ratings archive on the days the layer audit re-prices) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="audit_inputs_2026_11_19",
        name=(
            "mid-major: the decision-110 changes together (card_factors.PACE_FORM_SHRINKAGE_GAMES 15 -> 5 and PACE_FORM_CLAMP 3 -> 6 on the candidate layer pace_form, and the second opinion read from dated copies of KenPom's ratings archive on the days the layer audit re-prices) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="audit_inputs_2026_11_19",
        name=(
            "low-major: the decision-110 changes together (card_factors.PACE_FORM_SHRINKAGE_GAMES 15 -> 5 and PACE_FORM_CLAMP 3 -> 6 on the candidate layer pace_form, and the second opinion read from dated copies of KenPom's ratings archive on the days the layer audit re-prices) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 112 (Cooper, 2026-11-18, "do anything and everything necessary to improve the model"): both projection weights set from the 2026-11-19 layer audit's best scale -- card_factors.KENPOM_BLEND_WEIGHT 0.85 -> 0.65 (best scale 0.77 at 0.85) and card_factors.BLEND_WEIGHT 0.5 -> 0.9 on the second opinion (best scale 1.96 at 0.5, z +5.82 over 773 games). One per tier for the two together. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="projection_weights_2026_11_19",
        name=(
            "high-major: the decision-112 weights together (card_factors.KENPOM_BLEND_WEIGHT 0.85 -> 0.65 on the candidate layer kenpom, and card_factors.BLEND_WEIGHT 0.5 -> 0.9 on the second opinion) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="projection_weights_2026_11_19",
        name=(
            "mid-major: the decision-112 weights together (card_factors.KENPOM_BLEND_WEIGHT 0.85 -> 0.65 on the candidate layer kenpom, and card_factors.BLEND_WEIGHT 0.5 -> 0.9 on the second opinion) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="projection_weights_2026_11_19",
        name=(
            "low-major: the decision-112 weights together (card_factors.KENPOM_BLEND_WEIGHT 0.85 -> 0.65 on the candidate layer kenpom, and card_factors.BLEND_WEIGHT 0.5 -> 0.9 on the second opinion) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-19",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 116 (Cooper, 2026-11-20, "All 4"): three stricter edge bars set from the card's own record and the closing-line alarm (models/card_bars.py), and the second opinion's weight 0.9 -> 1.0 from the 2026-11-20 layer audit (best scale 1.10 at 0.9, z +4.96 over 802 games). One per tier for the four together. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="card_bars_2026_11_20",
        name=(
            "high-major: the decision-116 card changes together (models/card_bars.py: a 5% edge bar on full-game alternate spreads, alternate totals, team totals and alternate team totals; a 4% bar on prices of -150 or shorter; on the evening card a 4% bar on games the morning card did not pick and no re-listed morning side below its morning bet-down-to price; and card_factors.BLEND_WEIGHT 0.9 -> 1.0 on the second opinion) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-20",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="card_bars_2026_11_20",
        name=(
            "mid-major: the decision-116 card changes together (models/card_bars.py: a 5% edge bar on full-game alternate spreads, alternate totals, team totals and alternate team totals; a 4% bar on prices of -150 or shorter; on the evening card a 4% bar on games the morning card did not pick and no re-listed morning side below its morning bet-down-to price; and card_factors.BLEND_WEIGHT 0.9 -> 1.0 on the second opinion) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-20",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="card_bars_2026_11_20",
        name=(
            "low-major: the decision-116 card changes together (models/card_bars.py: a 5% edge bar on full-game alternate spreads, alternate totals, team totals and alternate team totals; a 4% bar on prices of -150 or shorter; on the evening card a 4% bar on games the morning card did not pick and no re-listed morning side below its morning bet-down-to price; and card_factors.BLEND_WEIGHT 0.9 -> 1.0 on the second opinion) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-20",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 117 (Cooper, 2026-11-21, "Stay with every game and just fix our model so that it is predicting the correct spread more often"): the spread_bias card layer (models/spread_bias.py) takes out each tier's rolling 14-day mean disagreement between the card's own margin and the main-market spread, read from the forward ledger walk-forward. One per tier. Per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="spread_bias_2026_11_21",
        name=(
            "high-major: the spread_bias card layer (models/spread_bias.py: the card's home margin moved by minus the tier's mean disagreement with the main-market spread over the 14 slate days before, from the forward ledger, at least 20 games, clamped to 4 points) raises the share of games on which the card's own margin falls on the covering side of the main-market spread (forward ledger only)"
        ),
        tested_on="2026-11-21",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="spread_bias_2026_11_21",
        name=(
            "mid-major: the spread_bias card layer (models/spread_bias.py: the card's home margin moved by minus the tier's mean disagreement with the main-market spread over the 14 slate days before, from the forward ledger, at least 20 games, clamped to 4 points) raises the share of games on which the card's own margin falls on the covering side of the main-market spread (forward ledger only)"
        ),
        tested_on="2026-11-21",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="spread_bias_2026_11_21",
        name=(
            "low-major: the spread_bias card layer (models/spread_bias.py: the card's home margin moved by minus the tier's mean disagreement with the main-market spread over the 14 slate days before, from the forward ledger, at least 20 games, clamped to 4 points) raises the share of games on which the card's own margin falls on the covering side of the main-market spread (forward ledger only)"
        ),
        tested_on="2026-11-21",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 120 (Cooper, 2026-11-26, "all 4"): four card changes read off the card's own record. One per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="card_bars_2026_11_26",
        name=(
            "high-major: the decision-120 card changes together (models/card_bars.py: the -150 heavy-favourite bar switched off; a 7% edge bar on full-game alternate spreads priced +200 or longer; a game's one slot ranked by an edge that keeps a quarter of any claim above 8% and gives a moneyline two points; and the evening card's picks on games the morning card did not pick sized at half) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="card_bars_2026_11_26",
        name=(
            "mid-major: the decision-120 card changes together (models/card_bars.py: the -150 heavy-favourite bar switched off; a 7% edge bar on full-game alternate spreads priced +200 or longer; a game's one slot ranked by an edge that keeps a quarter of any claim above 8% and gives a moneyline two points; and the evening card's picks on games the morning card did not pick sized at half) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="card_bars_2026_11_26",
        name=(
            "low-major: the decision-120 card changes together (models/card_bars.py: the -150 heavy-favourite bar switched off; a 7% edge bar on full-game alternate spreads priced +200 or longer; a game's one slot ranked by an edge that keeps a quarter of any claim above 8% and gives a moneyline two points; and the evening card's picks on games the morning card did not pick sized at half) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 122 (Cooper, 2026-11-26): the fair price the trust table, the line-move restraint and the card's edge bar read is the reference book's (pinnacle, read by bookmakers and never a price the card can take) power-de-vigged two-sided price wherever it quotes the wager's own number, in place of the median of the US books. One per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="pinnacle_fair_2026_11_26",
        name=(
            "high-major: the reference-book fair price (models/trust.py REFERENCE_ON: the pinnacle power-de-vigged price at the wager's own number in place of the US-book median, wherever pinnacle quotes both sides; pinnacle quotes never selectable) raises the closing-line value of the card's team selections against the last capture before tip (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="pinnacle_fair_2026_11_26",
        name=(
            "mid-major: the reference-book fair price (models/trust.py REFERENCE_ON: the pinnacle power-de-vigged price at the wager's own number in place of the US-book median, wherever pinnacle quotes both sides; pinnacle quotes never selectable) raises the closing-line value of the card's team selections against the last capture before tip (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="pinnacle_fair_2026_11_26",
        name=(
            "low-major: the reference-book fair price (models/trust.py REFERENCE_ON: the pinnacle power-de-vigged price at the wager's own number in place of the US-book median, wherever pinnacle quotes both sides; pinnacle quotes never selectable) raises the closing-line value of the card's team selections against the last capture before tip (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 123 (Cooper, 2026-11-26, "find a way to add torvik yourself"): T-Rank's daily ratings, read through the cbbdata API with Cooper's account, join the second-opinion consensus as a named table and as dated copies the layer audit can read. One per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="torvik_second_opinion_2026_11_26",
        name=(
            "high-major: adding T-Rank (through the cbbdata API) to the second-opinion consensus the card blends at card_factors.BLEND_WEIGHT lowers the card's walk-forward margin error against final scores and raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="torvik_second_opinion_2026_11_26",
        name=(
            "mid-major: adding T-Rank (through the cbbdata API) to the second-opinion consensus the card blends at card_factors.BLEND_WEIGHT lowers the card's walk-forward margin error against final scores and raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="torvik_second_opinion_2026_11_26",
        name=(
            "low-major: adding T-Rank (through the cbbdata API) to the second-opinion consensus the card blends at card_factors.BLEND_WEIGHT lowers the card's walk-forward margin error against final scores and raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-11-26",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 126 (72-hour review, 2026-12-01): first-half game totals need a 5% edge on the card. One per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="half_total_2026_12_01",
        name=(
            "high-major: a 5% edge bar on first-half game totals (models/card_bars.py rule half_total; the card's first-half totals went 20-34 over its first 54 graded picks) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-01",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="half_total_2026_12_01",
        name=(
            "mid-major: a 5% edge bar on first-half game totals (models/card_bars.py rule half_total; the card's first-half totals went 20-34 over its first 54 graded picks) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-01",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="half_total_2026_12_01",
        name=(
            "low-major: a 5% edge bar on first-half game totals (models/card_bars.py rule half_total; the card's first-half totals went 20-34 over its first 54 graded picks) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-01",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    # decision 128 (72-hour review, 2026-12-04): first-half spreads need a 5% edge on the card. One per tier, forward only.
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="half_spread_2026_12_04",
        name=(
            "high-major: a 5% edge bar on first-half spreads (models/card_bars.py rule half_spread; the card's first-half spread picks claiming under 5% went 10-18 over its first 28 graded) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-04",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="half_spread_2026_12_04",
        name=(
            "mid-major: a 5% edge bar on first-half spreads (models/card_bars.py rule half_spread; the card's first-half spread picks claiming under 5% went 10-18 over its first 28 graded) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-04",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="half_spread_2026_12_04",
        name=(
            "low-major: a 5% edge bar on first-half spreads (models/card_bars.py rule half_spread; the card's first-half spread picks claiming under 5% went 10-18 over its first 28 graded) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-04",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="ladder_fair_2026_12_09",
        name=(
            "high-major: an alternate rung's fair price taken as the less favourable of its own two-sided de-vig and the price its main market implies on a normal (models/trust.py LADDER_ON; the card's alternate ladders lost 1.6% to 3.3% of closing-line value in every tier to 2026-12-07) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="ladder_fair_2026_12_09",
        name=(
            "mid-major: an alternate rung's fair price taken as the less favourable of its own two-sided de-vig and the price its main market implies on a normal (models/trust.py LADDER_ON; the card's alternate ladders lost 1.6% to 3.3% of closing-line value in every tier to 2026-12-07) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="ladder_fair_2026_12_09",
        name=(
            "low-major: an alternate rung's fair price taken as the less favourable of its own two-sided de-vig and the price its main market implies on a normal (models/trust.py LADDER_ON; the card's alternate ladders lost 1.6% to 3.3% of closing-line value in every tier to 2026-12-07) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="evening_bar_2026_12_09",
        name=(
            "high-major: raising the evening card's new-game bar from 4% to 6% (models/card_bars.py EVENING_NEW_GAME_EDGE; the evening card lost 17.1u over 268 picks to 2026-12-07 against the morning card's +35.5u over 288) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="evening_bar_2026_12_09",
        name=(
            "mid-major: raising the evening card's new-game bar from 4% to 6% (models/card_bars.py EVENING_NEW_GAME_EDGE; the evening card lost 17.1u over 268 picks to 2026-12-07 against the morning card's +35.5u over 288) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="evening_bar_2026_12_09",
        name=(
            "low-major: raising the evening card's new-game bar from 4% to 6% (models/card_bars.py EVENING_NEW_GAME_EDGE; the evening card lost 17.1u over 268 picks to 2026-12-07 against the morning card's +35.5u over 288) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="projection_lean_2026_12_09",
        name=(
            "high-major: declaring the kenpom and market_ratings candidate layers on (card_factors.DECLARED_ON), with KENPOM_BLEND_WEIGHT 0.65 -> 0.7 and MARKET_BLEND_WEIGHT 0.5 -> 0.4 from the 2026-12-07 layer audit's best scales, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="projection_lean_2026_12_09",
        name=(
            "mid-major: declaring the kenpom and market_ratings candidate layers on (card_factors.DECLARED_ON), with KENPOM_BLEND_WEIGHT 0.65 -> 0.7 and MARKET_BLEND_WEIGHT 0.5 -> 0.4 from the 2026-12-07 layer audit's best scales, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="projection_lean_2026_12_09",
        name=(
            "low-major: declaring the kenpom and market_ratings candidate layers on (card_factors.DECLARED_ON), with KENPOM_BLEND_WEIGHT 0.65 -> 0.7 and MARKET_BLEND_WEIGHT 0.5 -> 0.4 from the 2026-12-07 layer audit's best scales, raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="spread_bias_off_2026_12_09",
        name=(
            "high-major: declaring the spread_bias correction off (card_factors.DECLARED_OFF; the 2026-12-07 layer audit measured it hurting the margin and total against the final score, z -1.48) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="spread_bias_off_2026_12_09",
        name=(
            "mid-major: declaring the spread_bias correction off (card_factors.DECLARED_OFF; the 2026-12-07 layer audit measured it hurting the margin and total against the final score, z -1.48) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="spread_bias_off_2026_12_09",
        name=(
            "low-major: declaring the spread_bias correction off (card_factors.DECLARED_OFF; the 2026-12-07 layer audit measured it hurting the margin and total against the final score, z -1.48) raises the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="tier_bars_2026_12_09",
        name=(
            "high-major: the decision-131 tier bars (models/card_bars.py rules mid_alt, a 7% bar on mid-major full-game alternate spreads that went 21-41 -12.8u over 62 picks, and high_floor, a 4% floor on high-major picks whose sub-4% claims lost 6.1u over 74) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="tier_bars_2026_12_09",
        name=(
            "mid-major: the decision-131 tier bars (models/card_bars.py rules mid_alt, a 7% bar on mid-major full-game alternate spreads that went 21-41 -12.8u over 62 picks, and high_floor, a 4% floor on high-major picks whose sub-4% claims lost 6.1u over 74) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="tier_bars_2026_12_09",
        name=(
            "low-major: the decision-131 tier bars (models/card_bars.py rules mid_alt, a 7% bar on mid-major full-game alternate spreads that went 21-41 -12.8u over 62 picks, and high_floor, a 4% floor on high-major picks whose sub-4% claims lost 6.1u over 74) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-09",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    # ---------------------------------------------------------------------
    E.Hypothesis(
        search="layer_scales_2026_12_31",
        name=(
            "high-major: the decision-138 per-tier layer weights (models/layer_audit.tune, each on-card layer's move scaled by a ridge fit on the 28-day audit window's D-I finals, shrunk toward x1.00, clamped 0.25-2.0, applied only when a walk-forward check cut the squared error) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-31",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="layer_scales_2026_12_31",
        name=(
            "mid-major: the decision-138 per-tier layer weights (models/layer_audit.tune, each on-card layer's move scaled by a ridge fit on the 28-day audit window's D-I finals, shrunk toward x1.00, clamped 0.25-2.0, applied only when a walk-forward check cut the squared error) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-31",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
    E.Hypothesis(
        search="layer_scales_2026_12_31",
        name=(
            "low-major: the decision-138 per-tier layer weights (models/layer_audit.tune, each on-card layer's move scaled by a ridge fit on the 28-day audit window's D-I finals, shrunk toward x1.00, clamped 0.25-2.0, applied only when a walk-forward check cut the squared error) raise the return of the card's team selections against the card-time price (forward ledger only)"
        ),
        tested_on="2026-12-31",
        seasons=FORWARD,
        outcome="pending",
        predicted_direction="higher",
        stage="discovery",
    ),
)


#: Quantities the player-prop run will compute and print and may NEVER report
#: as a finding. Each costs no hypothesis, and each is refused as one by
#: `ExperimentLedger.record()` — see this module's docstring, and
#: `DescriptiveOnly` for why the refusal is what makes the exemption honest.
DESCRIPTIVE_ONLY: tuple[E.DescriptiveOnly, ...] = (
    E.DescriptiveOnly(
        search="player_props_diagnostics",
        name="the over/under split within every priced cell",
        declared_on="2026-09-05",
        rationale=(
            "A mandatory disclosure, never netted: a cell that is +4% on overs "
            "and -4% on unders is a side bias, not an edge. Reading either half "
            "on its own doubles the cells without doubling the family, which is "
            "the subgroup search this ledger exists to price."
        ),
    ),
    E.DescriptiveOnly(
        search="player_props_diagnostics",
        name="calibration by |z| bucket",
        declared_on="2026-09-05",
        rationale=(
            "z = (line - mu)/sd IS the edge statistic. The design refuses to "
            "gate on it, because deleting the wagers where model and book most "
            "disagree makes the reported calibration true by construction. "
            "Printing it as a diagnostic is safe; reading a good bucket as a "
            "result is the same selection wearing a different hat."
        ),
    ),
    E.DescriptiveOnly(
        search="player_props_diagnostics",
        name="mean(actual)/mean(mu) per cell, and its matched non-quoted comparison",
        declared_on="2026-09-05",
        rationale=(
            "It reads settled outcomes, so it cannot run at T-60 and it deletes "
            "the cells where the answer was bad — which makes the Bonferroni "
            "correction anticonservative rather than conservative. It has no "
            "power to refuse anything and no standing to be a finding. The "
            "matched non-quoted arm exists to say what the ratio MEANS (level "
            "drift versus selection-by-being-quoted), not to score the model."
        ),
    ),
    E.DescriptiveOnly(
        search="player_props_diagnostics",
        name="the refusal census, per tier and per reason",
        declared_on="2026-09-05",
        rationale=(
            "A count of what the model declined to price, R1 through R5, with "
            "a missing entry (no opinion) counted separately from a refusal. "
            "It describes coverage. It is not a claim about returns, and the "
            "per-tier name-resolution rate inside it is a stop condition — the "
            "run halts if it moves more than 2pp across tiers — never a result."
        ),
    ),
    E.DescriptiveOnly(
        search="player_props_diagnostics",
        name="the minutes-projection R-squared and residual SD",
        declared_on="2026-09-05",
        rationale=(
            "A fit statistic on an input, not a return on a wager. The minutes "
            "model is explicitly unable to know whether a player will play, so "
            "a flattering R-squared here would say nothing about edge and "
            "everything about how predictable rotation minutes are."
        ),
    ),
    E.DescriptiveOnly(
        search="player_props_diagnostics",
        name="the robustness row for minutes half-life in {2, 3, 4, 5}",
        declared_on="2026-09-05",
        rationale=(
            "Half-life 4 is DECLARED, not selected: the fit-window curve is "
            "flat within 1% from 2 to 5. Printing the four is robustness. "
            "Picking the best of four after the fact is a four-way search "
            "reported as one number, and it is precisely how the rival design "
            "spent a holdout season on a 0.08% difference."
        ),
    ),
    E.DescriptiveOnly(
        search="player_props_diagnostics",
        name="every unapplied diagnostic column (pace ratio, opponent allowance)",
        declared_on="2026-09-05",
        rationale=(
            "Computed and stored, never applied to a price. They exist so a "
            "later session inherits the evidence rather than the temptation, "
            "and the bar to admit one was declared in advance: more than 2% of "
            "held-out RMSE, fitted on seasons strictly earlier than the "
            "validation season. Measured today at 0.13-0.29%. A column that "
            "priced nothing cannot have earned anything."
        ),
    ),
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(OUTPUTS_DIR))
    args = parser.parse_args(argv)

    path = Path(args.output_dir) / E.LEDGER_FILENAME
    ledger = E.load(path)
    before = ledger.count
    # The entry count as loaded, handed to save() as the floor it may not
    # write below. save() used to re-read the file instead, which compared
    # this object's count with itself; see its docstring.
    loaded = len(ledger.hypotheses)
    # Declared BEFORE the hypotheses are recorded, so that a name appearing in
    # both lists is refused by `record()` on this very run rather than shipping
    # and being noticed by whoever reads the report.
    declared = ledger.declare(*DESCRIPTIVE_ONLY)
    added = ledger.record(*HYPOTHESES)
    E.save(ledger, path, floor=loaded)

    print(
        f"Experiment ledger: {before} distinct hypotheses before, "
        f"{ledger.count} after ({added} new)."
    )
    print(
        f"Any new 95% interval must be widened by "
        f"x{ledger.correction_factor():.2f} before it means what it says."
    )
    # The same factor unrounded, because two decimals hide the size of what an
    # append costs the intervals already published. 62 -> 95 hypotheses reads
    # as x1.71 -> x1.77 rounded and as x1.7095 -> x1.7689 exactly, and it is
    # the exact pair that decides whether a bound crosses zero.
    print(f"Exactly: x{ledger.correction_factor():.4f} over {ledger.count} hypotheses.")
    print(
        f"Descriptive-only: {len(ledger.descriptive_only)} quantities declared "
        f"({declared} new). They cost no hypotheses and can never be reported "
        f"as a finding; record() refuses to promote one."
    )
    print(f"Wrote {path}")
    report = Path(args.output_dir) / "cbb_experiment_ledger.md"
    report.write_text(E.render(ledger), encoding="utf-8")
    print(f"Wrote {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
