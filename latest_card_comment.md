**NCAA Division I men's basketball — 2027-01-01, evening slot.** Decision: `no-selections`. The card itself rendered without a problem; `latest_status.json` carries the run's health, which this process cannot see.
# CBB card — 2027-01-01 (evening)

This card is **accumulating evidence, not making recommendations.**

`the_odds_api:cbb` allowlists 35 market(s): alternate_spread, alternate_team_total, alternate_total_points, championship_winner, moneyline, moneyline_h1, moneyline_h2, player_assists, player_blocks, player_blocks_steals, player_double_double, player_field_goals, player_first_basket, player_first_team_basket, player_frees_attempts, player_frees_made, player_points, player_points_assists, player_points_rebounds, player_pra, player_rebounds, player_rebounds_assists, player_steals, player_threes, player_triple_double, player_turnovers, spread, spread_h1, spread_h2, team_total, team_total_h1, team_total_h2, total_points, total_points_h1, total_points_h2, each behind a verified human acceptance receipt.

## Selections

**None.** No wager on this slate cleared every bar.

These are the bars they met, in the order the bars are applied. A wager is counted under the **first** bar it meets and is asked nothing after it, so a market stopped by the allowlist was never put to the model at all:

* the model has no opinion on this selection — 3,332 wager(s)
* no price on it clears the declared edge threshold — 1,578 wager(s)
* every clearing price is outside the declared band — 4 wager(s)
* the game has tipped, is imminent, or has no readable tip time — 44 wager(s)

None of the above is a pass, an avoid, or a no-value call. Where a gate stopped a market the card names the gate, and where the edge threshold stopped one that is a statement about the prices this run could actually reach at card time and not a view about the bet. **Claude may withdraw an allowlist and may never grant one.** No selection, no lean, no pass and no stake.

## Exposure

0 position(s) across 0 game(s); the cap is 1 per game and 20 per slate. 0 wager(s) cleared every bar and were held back by a cap. Spread, moneyline, team total, game total and a player's points are one event seen five ways: these are counted per game and per slate, and their edges are never summed.

## The accounting identity

4,958 priced = 3,332 no opinion + 1,578 below threshold + 0 unparseable + 4 ambiguous + 44 gated + 0 bets (reconciles).

The unit is a **wager**, plus the price rows on this slate day that could not be made into one: 4,958 wager(s) and 0 unreadable row(s). A wager is one bet however many books hang it — twenty-one books quoting one game is not twenty-one bets, and counting quotes as bets is what made every interval in the NHL lab's first store √2.83 too narrow.

**This is the second of two identities and they are deliberately not merged.** The board section below carries the first, over the provider's *outcomes*: `outcomes = staged + unwired market + unknown selection + unreadable price + unplaceable event`. It reconciles on its own. Folding it into this one would put two populations on either side of a single equals sign — the outcomes are counted across every day the read saw, and these wagers are this slate day only — and an identity whose two sides describe different populations reconciles over whichever population survived. The count that joins them is the off-slate figure below.

| Bar | Wagers | Bucket |
|:---|---:|:---|
| the market is not allowlisted by a reviewed policy | 0 | gated |
| the model has no opinion on this selection | 3,332 | no_opinion |
| no price on it clears the declared edge threshold | 1,578 | below_threshold |
| every clearing price is outside the declared band | 4 | ambiguous |
| availability cannot be confirmed | 0 | gated |
| the game has tipped, is imminent, or has no readable tip time | 44 | gated |
| a position is already taken on this game | 0 | gated |
| the slate's declared position cap is already full | 0 | gated |

1,932 staged row(s) belong to a slate day other than 2027-01-01 and were not considered here. The bulk endpoint returns every upcoming game, not tonight's; a row for tomorrow frozen under today's date would look unfrozen tomorrow and be priced twice.

## The gates, each of which fails closed

**Availability.** **cannot produce a selection** — no availability report exists for this game. Division I men's basketball has no mandated injury report, and roughly two thirds of the division is never covered by the conference reports that do exist. This is not a pass, an avoid or a no-value call: it is a market the lab prices, freezes and settles but may not bet.

Measured, not assumed: ESPN's men's-college-basketball injuries endpoint returns zero records permanently (against 76 for the NBA in the NBA's own off-season), CollegeBasketballData has no availability endpoint at all, and the conference reports that do exist cover roughly 115 of 365 teams, conference games only. Nothing can reach `confirmed`, so no player prop can produce a selection.

**Tip time.** Tip guard, run against each game's own tip: 12 game(s) judged — imminent=2, started=7, upcoming=3. Only `upcoming` may carry a stake. `imminent` is a game tipping inside 60 minutes of the run — the T-60 lead the historical store was bought at and the lead every measured number rests on — and it carries no stake, exactly like a game that has already started. `unconfirmed` is a tip time this lab could not read and it quarantines the same way.

It is judged twice — once when the bars are applied and once again on a freshly read clock immediately before this card was written — because this sport tips games every fifteen minutes for twelve hours and a slate takes minutes to fetch.

**Venue.** A game whose venue state is unknown or contradictory is quarantined rather than defaulted to neutral. Venue has three values in this sport and not two: of 709 games flagged neutral in 2025-26, 39 were in a participant's own city and 7 in their own arena.

**Tier.** Tiers from season(s) [2024, 2025, 2026], strictly before this one: high_major=34, low_major=11, mid_major=9. A game takes the higher of its two sides' tiers, because the board's attention follows the stronger programme.

No pooled headline across the whole of Division I is ever reported. High-major, mid-major and low-major are different distributions, and `unplaced` is a state reported separately rather than folded into a tier's number.

## The board this card was made from

Source: the provider.

12 game(s) priced on this slate day, out of 54 the read saw — the board carries every upcoming game, not tonight's. 14,506 staged quote(s) over 66 event block(s).

66 event(s), 653 bookmaker block(s), 14,506 outcome(s) = 14,506 staged + 0 unwired market + 0 unknown selection + 0 unreadable price + 0 unplaceable event (reconciles).

Every outcome in this response was staged.

331 credit(s) actually spent over 14 request(s); the pessimistic pre-flight bound was 1,161; 4994893 remaining.

The cap is enforced inside the provider adapter before every request, against the **measured** running total from the response headers, never against the pre-flight estimate.

Ladders, halves and props were asked for on 12 of 12 game(s).

Reference prices: 46 quote(s) from `pinnacle`, read for the fair price only.

Frozen: `2027-01-01.csv`, from 1,534 wager(s) offered. **The first opinion of the day for a game is never retroactively replaced** — this run may add a game the earlier slot could not reach and may never re-price one it did.

The whole board, every book, was written to `/home/runner/work/cbb-betting-lab/cbb-betting-lab/data/staging/cbb/2027-01-01_evening.csv` — which the card cannot read. Line shopping and price survival are measured from there; the freeze keeps one row per wager at the best price, which is the price this card would have taken.

## Each book's ladder against itself

**34 quote(s) are dominated on their own book's ladder**: another rung on the same side offers a better line at a better price. This is a fact about the book's prices and is never an edge or a selection.
- UNC Asheville Bulldogs at South Carolina Upstate Spartans: williamhill_us spread (game) away +11.5 at -210 is beaten by +13.5 at -110
- UNC Asheville Bulldogs at South Carolina Upstate Spartans: williamhill_us spread (game) away +12.5 at -280 is beaten by +13.5 at -110
- UNC Asheville Bulldogs at South Carolina Upstate Spartans: williamhill_us spread (game) away +10.5 at -170 is beaten by +13.5 at -110
- UNC Asheville Bulldogs at South Carolina Upstate Spartans: williamhill_us spread (game) home -13.5 at -120 is beaten by -11.5 at +160
- UNC Asheville Bulldogs at South Carolina Upstate Spartans: betmgm total_points (game) over +141.5 at -130 is beaten by +140.5 at -115
- UNC Asheville Bulldogs at South Carolina Upstate Spartans: hardrockbet total_points (game) over +140.5 at -110 is beaten by +139.5 at +110
- UNC Asheville Bulldogs at South Carolina Upstate Spartans: betmgm total_points (game) under +140.5 at -115 is beaten by +141.5 at +100
- UNC Asheville Bulldogs at South Carolina Upstate Spartans: hardrockbet total_points (game) under +139.5 at -145 is beaten by +140.5 at -120
- Iona Gaels at Siena Saints: courtside total_points (game) over +165.5 at -120 is beaten by +164.5 at -110
- Iona Gaels at Siena Saints: williamhill_us total_points (game) over +167.5 at -110 is beaten by +166.5 at +100
- and 24 more.

## What the model said

Model `cbb_betting_lab.models.ratings:matchups_for` asked about 54 event(s) on 2027-01-01: 12 resolved to a scheduled game, 42 named no game on the schedule that day, 0 name(s) did not resolve. It returned 12 matchup(s), 12 priceable. History: 43,592 team-game row(s) strictly before 2027-01-01, through 2026-12-31, from `/home/runner/work/cbb-betting-lab/cbb-betting-lab/data/processed/cbb_team_games.csv`.

4,958 of 4,958 priced wager(s) carry a modelled opinion. An absent opinion is **not** a probability of zero: it is the model declining, or never being asked.

Design 4's structural check was not asked: this card built no player distribution.

Design 13's per-tier resolution rate was not asked: this card holds no player projection to tier.

No scoring-event dispersion was chosen on this card: it built no player distribution.

The model had an opinion on every priced wager.

3,332 wager(s) the model priced were taken out of the edge bar's reach before it read them, so the identity above counts them under `no_opinion` with the wagers the model declined:

| Withdrawn before the edge bar | Wagers |
|:---|---:|
| no fair price: fewer than the trust table's minimum of books quote both sides | 3,332 |

Recorded verdicts in force: calibration_correction=off, champion_model=off, conference_tier_fits=off, endgame_segment_model=off, november_prior_schedule=off, overtime_segment_model=off, props_selectable_when_unconfirmed=off, schedule_state_adjustment=off, venue_home_effect=off.

Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.037 (seed 0.046, 273,680 settled forward row(s), 128,366 closing-line row(s)); low-major 0.087 (seed 0.011, 147,036 settled forward row(s), 68,906 closing-line row(s)); mid-major 0.017 (seed 0.032, 303,178 settled forward row(s), 141,326 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.

Line movement: 2,430 event(s) carry a move since their first capture; 136 lean(s) the market moved against were halved before the edge bar (a move of at least 2% on a moneyline or 1 point(s) on a spread or total).

No earlier card for this slate day was available to this run, so nothing is claimed about whether the selections changed.

## What this card is not

* It is not a recommendation. This card is **accumulating evidence, not making recommendations.**
* An excluded market is **never** reported as a pass, an avoid, or a no-value call. Where a market produced nothing, the card says which gate stopped it.
* No number here is a measured edge. Every number above is a count of what this run did, and each one is stated with what it is out of.
* Nothing here is wired to a sportsbook, and no bet was placed.
* Every market above was allowlisted by a reviewed policy with a human acceptance receipt behind it — verified when the policy was loaded, not asserted: a receipt file naming the market, citing an evidence record whose sha256 still matches the file on disk, signed by a person who is not Claude, and dated. A policy with one allowlisted market lacking any of that loads manual-only in its entirety. Claude may withdraw an allowlist and may never grant one.

---
Run: https://github.com/cooperross399/cbb-betting-lab/actions/runs/53187169733
