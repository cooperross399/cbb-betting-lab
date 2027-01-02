**NCAA Division I men's basketball — 2027-01-02, morning slot.** Decision: `selections`. The card itself rendered without a problem; `latest_status.json` carries the run's health, which this process cannot see.
# CBB card — 2027-01-02 (morning)

This card is **accumulating evidence, not making recommendations.**

`the_odds_api:cbb` allowlists 35 market(s): alternate_spread, alternate_team_total, alternate_total_points, championship_winner, moneyline, moneyline_h1, moneyline_h2, player_assists, player_blocks, player_blocks_steals, player_double_double, player_field_goals, player_first_basket, player_first_team_basket, player_frees_attempts, player_frees_made, player_points, player_points_assists, player_points_rebounds, player_pra, player_rebounds, player_rebounds_assists, player_steals, player_threes, player_triple_double, player_turnovers, spread, spread_h1, spread_h2, team_total, team_total_h1, team_total_h2, total_points, total_points_h1, total_points_h2, each behind a verified human acceptance receipt.

## Selections

| Tip (ET) | Game | Market | Selection | Price | Bet down to | Size | When | Book | Model | Edge | Push mass | Prior weight | Tier |
|:---|:---|:---|:---|---:|---:|---:|:---|:---|---:|---:|---:|---:|:---|
| 1:00 PM | Chattanooga Mocs at The Citadel Bulldogs | moneyline (game) | home | +265 | +261 | 0.60u | Near tip | betrivers | 38.4% | +3.16% | 0.00% | 29% | low_major |
| 2:00 PM | Washington Huskies at Michigan Wolverines | alternate_team_total (game) | home_under +81.5 | +265 | +263 | 0.60u | Near tip | fanduel | 34.3% | +5.72% | 0.00% | 27% | high_major |
| 2:00 PM | Bucknell Bison at Navy Midshipmen | moneyline (game) | away | +130 | +127 | 1.00u | Near tip | hardrockbet | 42.3% | +3.57% | 0.00% | 26% | low_major |
| 2:30 PM | Dayton Flyers at Davidson Wildcats | moneyline (game) | home | -200 | -203 | 1.00u | Near tip | fanduel | 82.3% | +2.56% | 0.00% | 25% | mid_major |
| 3:00 PM | Southern Miss Golden Eagles at Georgia Southern Eagles | moneyline (game) | home | -142 | -142 | 1.00u | Near tip | fanduel | 67.9% | +2.10% | 0.00% | 28% | mid_major |
| 3:00 PM | Southern Illinois Salukis at Valparaiso Beacons | spread (game) | home -5.5 | +110 | +110 | 1.00u | Near tip | ballybet | 47.8% | +2.00% | 0.00% | 33% | mid_major |
| 4:00 PM | Jackson St Tigers at Alcorn St Braves | moneyline (game) | home | +210 | +204 | 0.60u | Near tip | hardrockbet | 45.2% | +4.06% | 0.00% | 27% | low_major |
| 4:00 PM | Tennessee Tech Golden Eagles at Furman Paladins | moneyline (game) | home | +112 | +112 | 1.00u | Near tip | fanduel | 53.7% | +2.01% | 0.00% | 28% | low_major |
| 5:00 PM | Delaware St Hornets at Coppin St Eagles | moneyline (game) | home | -120 | -121 | 1.00u | Near tip | fanduel | 65.3% | +2.55% | 0.00% | 33% | low_major |
| 5:00 PM | Indiana St Sycamores at Illinois St Redbirds | spread (game) | home -12.5 | +100 | +100 | 1.00u | Near tip | ballybet | 63.1% | +2.33% | 0.00% | 32% | mid_major |
| 6:00 PM | Delaware Blue Hens at Liberty Flames | spread (game) | home -9.5 | +100 | -101 | 1.00u | Near tip | espnbet | 34.2% | +2.67% | 0.00% | 36% | mid_major |
| 10:00 PM | CSU Bakersfield Roadrunners at Sacramento St Hornets | total_points (game) | under +155.5 | -108 | -109 | 1.00u | Near tip | lowvig | 60.7% | +2.64% | 0.00% | 33% | low_major |

**Total risk: 10.80u across 12 game(s).** It is the sum of the Size column, the units to risk on each pick. Rows are in tip order, and a tip is the provider's listed start time in Eastern; a game whose tip could not be read says *not found* and is listed last.

**Bet down to** is the worst price at which the wager still clears the card's 2% edge bar on the probability the bar read, floored at the price band's -400. Below it the same wager would not be a selection.

**Size** is 1u, scaled up by the trust the model has earned in the game's tier (the trust line above), at most 2u. A tier trusted at zero is the base size. A long price is sized by its price instead: +200 to +500 0.6u, +501 to +1500 0.4u, longer than +1500 0.2u (the NHL Due List ladder on a 1u base). The site's record counts every bet at 1u, or to win 1u on a minus price, up to +199, and at that ladder from +200, whatever trust says. On the evening card a pick on a game the morning card did not pick is bet at half that size.

**When** is *Now* where the market has already moved toward the selection since its first capture today (at least 2% on a moneyline or 1 point(s) on a spread or total), so the price is leaving; otherwise *Near tip*, because over the archive the model's prices improved toward tip on average. Advice only: it moves no probability, no pick and no size.

Each edge is stated **per wager** and none of them is added to another. A game's spread, its moneyline, both team totals, the game total and a starter's points are one event seen six ways; their edges are not additive and their outcomes are not independent.

The push mass is the probability the joint distribution puts on the line landing exactly. The edge above **understates** the true expectation by that amount, because the one definition of edge in this repository has no push term and counting the push against the bet is the conservative direction. It is also the answer to how much of the number is half a point at a key number rather than a differing view of the game.

## Exposure

12 position(s) across 12 game(s); the cap is 1 per game and 20 per slate. 0 wager(s) cleared every bar and were held back by a cap. Spread, moneyline, team total, game total and a player's points are one event seen five ways: these are counted per game and per slate, and their edges are never summed.

## The accounting identity

39,932 priced = 27,644 no opinion + 12,275 below threshold + 0 unparseable + 1 ambiguous + 0 gated + 12 bets (reconciles).

The unit is a **wager**, plus the price rows on this slate day that could not be made into one: 39,932 wager(s) and 0 unreadable row(s). A wager is one bet however many books hang it — twenty-one books quoting one game is not twenty-one bets, and counting quotes as bets is what made every interval in the NHL lab's first store √2.83 too narrow.

**This is the second of two identities and they are deliberately not merged.** The board section below carries the first, over the provider's *outcomes*: `outcomes = staged + unwired market + unknown selection + unreadable price + unplaceable event`. It reconciles on its own. Folding it into this one would put two populations on either side of a single equals sign — the outcomes are counted across every day the read saw, and these wagers are this slate day only — and an identity whose two sides describe different populations reconciles over whichever population survived. The count that joins them is the off-slate figure below.

| Bar | Wagers | Bucket |
|:---|---:|:---|
| the market is not allowlisted by a reviewed policy | 0 | gated |
| the model has no opinion on this selection | 27,644 | no_opinion |
| no price on it clears the declared edge threshold | 12,275 | below_threshold |
| every clearing price is outside the declared band | 1 | ambiguous |
| availability cannot be confirmed | 0 | gated |
| the game has tipped, is imminent, or has no readable tip time | 0 | gated |
| a position is already taken on this game | 0 | gated |
| the slate's declared position cap is already full | 0 | gated |

0 staged row(s) belong to a slate day other than 2027-01-02 and were not considered here. The bulk endpoint returns every upcoming game, not tonight's; a row for tomorrow frozen under today's date would look unfrozen tomorrow and be priced twice.

## The gates, each of which fails closed

**Availability.** **cannot produce a selection** — no availability report exists for this game. Division I men's basketball has no mandated injury report, and roughly two thirds of the division is never covered by the conference reports that do exist. This is not a pass, an avoid or a no-value call: it is a market the lab prices, freezes and settles but may not bet.

Measured, not assumed: ESPN's men's-college-basketball injuries endpoint returns zero records permanently (against 76 for the NBA in the NBA's own off-season), CollegeBasketballData has no availability endpoint at all, and the conference reports that do exist cover roughly 115 of 365 teams, conference games only. Nothing can reach `confirmed`, so no player prop can produce a selection.

**Tip time.** Tip guard, run against each game's own tip: 136 game(s) judged — upcoming=136. Only `upcoming` may carry a stake. `imminent` is a game tipping inside 60 minutes of the run — the T-60 lead the historical store was bought at and the lead every measured number rests on — and it carries no stake, exactly like a game that has already started. `unconfirmed` is a tip time this lab could not read and it quarantines the same way.

It is judged twice — once when the bars are applied and once again on a freshly read clock immediately before this card was written — because this sport tips games every fifteen minutes for twelve hours and a slate takes minutes to fetch.

**Venue.** A game whose venue state is unknown or contradictory is quarantined rather than defaulted to neutral. Venue has three values in this sport and not two: of 709 games flagged neutral in 2025-26, 39 were in a participant's own city and 7 in their own arena.

**Tier.** Tiers from season(s) [2024, 2025, 2026], strictly before this one: high_major=34, low_major=56, mid_major=46. A game takes the higher of its two sides' tiers, because the board's attention follows the stronger programme.

No pooled headline across the whole of Division I is ever reported. High-major, mid-major and low-major are different distributions, and `unplaced` is a state reported separately rather than folded into a tier's number.

## The board this card was made from

Source: the provider.

136 game(s) priced on this slate day, out of 136 the read saw — the board carries every upcoming game, not tonight's. 103,746 staged quote(s) over 272 event block(s).

272 event(s), 3,384 bookmaker block(s), 103,746 outcome(s) = 103,746 staged + 0 unwired market + 0 unknown selection + 0 unreadable price + 0 unplaceable event (reconciles).

Every outcome in this response was staged.

2,877 credit(s) actually spent over 138 request(s); the pessimistic pre-flight bound was 13,065; 4988808 remaining.

The cap is enforced inside the provider adapter before every request, against the **measured** running total from the response headers, never against the pre-flight estimate.

Ladders, halves and props were asked for on 136 of 136 game(s).

Reference prices: 550 quote(s) from `pinnacle`, read for the fair price only.

Frozen: `2027-01-02.csv`, from 39,932 wager(s) offered. **The first opinion of the day for a game is never retroactively replaced** — this run may add a game the earlier slot could not reach and may never re-price one it did.

The whole board, every book, was written to `/home/runner/work/cbb-betting-lab/cbb-betting-lab/data/staging/cbb/2027-01-02_morning.csv` — which the card cannot read. Line shopping and price survival are measured from there; the freeze keeps one row per wager at the best price, which is the price this card would have taken.

## Each book's ladder against itself

**44 quote(s) are dominated on their own book's ladder**: another rung on the same side offers a better line at a better price. This is a fact about the book's prices and is never an edge or a selection.
- Tennessee St Tigers at Eastern Illinois Panthers: bovada total_points (game) over +147 at -115 is beaten by +146.5 at -105
- USC Trojans at Indiana Hoosiers: bovada total_points (game) over +154 at -120 is beaten by +153.5 at -115
- Missouri St Bears at New Mexico St Aggies: bovada spread (game) away +10.5 at -125 is beaten by +11 at -115
- Missouri St Bears at New Mexico St Aggies: bovada total_points (game) under +136.5 at -120 is beaten by +137 at -110
- Grand Canyon Antelopes at UC Davis Aggies: bovada total_points (game) over +156 at -120 is beaten by +155.5 at -110
- Kansas St Wildcats at Baylor Bears: hardrockbet spread (game) home -14.5 at -125 is beaten by -13.5 at -120
- Rutgers Scarlet Knights at Purdue Boilermakers: courtside total_points (game) under +148.5 at -108 is beaten by +149.5 at -105
- Rutgers Scarlet Knights at Purdue Boilermakers: draftkings total_points (game) under +148.5 at -110 is beaten by +149.5 at -107
- Vermont Catamounts at Binghamton Bearcats: bovada spread (game) home +8 at -120 is beaten by +8.5 at -110
- Dayton Flyers at Davidson Wildcats: bovada total_points (game) over +139 at -115 is beaten by +138.5 at -110
- and 34 more.

## What the model said

Model `cbb_betting_lab.models.ratings:matchups_for` asked about 136 event(s) on 2027-01-02: 136 resolved to a scheduled game, 0 named no game on the schedule that day, 0 name(s) did not resolve. It returned 136 matchup(s), 136 priceable. History: 43,618 team-game row(s) strictly before 2027-01-02, through 2027-01-01, from `/home/runner/work/cbb-betting-lab/cbb-betting-lab/data/processed/cbb_team_games.csv`.

32,310 of 39,932 priced wager(s) carry a modelled opinion. An absent opinion is **not** a probability of zero: it is the model declining, or never being asked.

Design 4's structural check was not asked: this card built no player distribution.

Design 13's per-tier resolution rate was not asked: this card holds no player projection to tier.

No scoring-event dispersion was chosen on this card: it built no player distribution.

| Why the model has no opinion | Wagers |
|:---|---:|
| the model was never asked about this event's athletes, so this prop carries no opinion: the model returned matchups only, so it was never asked about any athlete and no projection exists for this day. An absent projection is not a probability of zero | 7,328 |
| refused: this market settles on the scorer of the game's first field goal, which is decided by the starting five and the opening tip. Neither is knowable at T-60 in this sport, no tip-winner data exists in any table here, and a per-minute rate says nothing about minute zero. It is also a mutually exclusive family -- the probabilities across a game's players must sum to at most one, and the store quotes 422 names over 1,180 games, a partial field, so no normalisation exists and independently priced names would over-sum with nothing looking wrong. This is a model refusal, not a data absence: `first_basket_athlete_id` is present on 100% of game-segment rows and the market is perfectly settleable. Not a pass, not an avoid, not a no-value call. | 132 |
| the player model is registered against ten markets and this is not one of them, so it was never asked about this line: player_points, player_rebounds, player_assists, player_threes, player_steals, player_turnovers, player_pra, player_points_rebounds, player_points_assists, player_rebounds_assists. An unregistered market is not a refusal and it is not a pass, an avoid or a no-value call | 92 |
| refused: the store holds two quotes on one player-game. There is nothing to measure, and pricing it would add a pre-registered hypothesis -- widening every other interval in the lab -- in exchange for a sample of one. | 70 |

20,022 wager(s) the model priced were taken out of the edge bar's reach before it read them, so the identity above counts them under `no_opinion` with the wagers the model declined:

| Withdrawn before the edge bar | Wagers |
|:---|---:|
| no fair price: fewer than the trust table's minimum of books quote both sides | 20,022 |

Recorded verdicts in force: calibration_correction=off, champion_model=off, conference_tier_fits=off, endgame_segment_model=off, november_prior_schedule=off, overtime_segment_model=off, props_selectable_when_unconfirmed=off, schedule_state_adjustment=off, venue_home_effect=off.

Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.037 (seed 0.046, 273,680 settled forward row(s), 128,498 closing-line row(s)); low-major 0.094 (seed 0.011, 150,394 settled forward row(s), 70,634 closing-line row(s)); mid-major 0.018 (seed 0.032, 303,938 settled forward row(s), 141,886 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.

Line movement: 2,537 event(s) carry a move since their first capture; 863 lean(s) the market moved against were halved before the edge bar (a move of at least 2% on a moneyline or 1 point(s) on a spread or total).

No earlier card for this slate day was available to this run, so nothing is claimed about whether the selections changed.

## What this card is not

* It is not a recommendation. This card is **accumulating evidence, not making recommendations.**
* An excluded market is **never** reported as a pass, an avoid, or a no-value call. Where a market produced nothing, the card says which gate stopped it.
* No number here is a measured edge. Every number above is a count of what this run did, and each one is stated with what it is out of.
* Nothing here is wired to a sportsbook, and no bet was placed.
* Every market above was allowlisted by a reviewed policy with a human acceptance receipt behind it — verified when the policy was loaded, not asserted: a receipt file naming the market, citing an evidence record whose sha256 still matches the file on disk, signed by a person who is not Claude, and dated. A policy with one allowlisted market lacking any of that loads manual-only in its entirety. Claude may withdraw an allowlist and may never grant one.

---
Run: https://github.com/cooperross399/cbb-betting-lab/actions/runs/53288028156
