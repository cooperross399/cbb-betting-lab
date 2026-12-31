# What the model learned from 2026-12-30

**51 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-30. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 9 | 7.8 | +6.2 | 13.5 | -1.4 | 55.6% |
| mid-major | 15 | 8.6 | +1.9 | 14.0 | +3.3 | 73.3% |
| low-major | 27 | 10.9 | -5.2 | 12.1 | +5.0 | 77.8% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- Thomas at Florida A&M: projected +27.6 (home), finished -10; total 151.1 projected, 158 scored.
- Minnesota Morris at North Dakota: projected +35.3 (home), finished +61; total 162.0 projected, 197 scored.
- Talladega at Alabama State: projected +26.6 (home), finished +2; total 148.4 projected, 142 scored.
- St. John's at Providence: projected -3.0 (home), finished +21; total 147.7 projected, 137 scored.
- Wright State at Cleveland State: projected -10.2 (home), finished -34; total 148.0 projected, 166 scored.

## What the ratings took from it

Refitted on 2,221 game(s) this season, through 2026-12-30 (was 2,180, through 2026-12-29). 197 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 12% → 12%, defence 28% → 27%, tempo 13% → 13%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Providence | high-major | +14.43 | +16.20 | +1.77 |
| Davidson | mid-major | +12.64 | +14.26 | +1.61 |
| Army | low-major | -16.81 | -15.22 | +1.60 |
| St. Bonaventure | mid-major | +3.89 | +5.32 | +1.43 |
| Wright State | low-major | +9.31 | +10.70 | +1.40 |
| Colgate | low-major | -0.48 | +0.77 | +1.26 |
| Oakland | low-major | -9.17 | -8.02 | +1.15 |
| Fordham | mid-major | +4.27 | +5.40 | +1.13 |
| Saint Joseph's | mid-major | +6.33 | +7.25 | +0.92 |
| Akron | mid-major | +8.25 | +9.16 | +0.91 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Duquesne | mid-major | -0.03 | -1.78 | -1.75 |
| Holy Cross | low-major | -18.75 | -20.48 | -1.73 |
| St. John's | high-major | +27.80 | +26.11 | -1.69 |
| Cleveland State | low-major | -17.01 | -18.64 | -1.63 |
| VCU | mid-major | +16.74 | +15.16 | -1.57 |
| Bucknell | low-major | -13.18 | -14.58 | -1.40 |
| Green Bay | low-major | -2.68 | -4.04 | -1.36 |
| Saint Louis | mid-major | +19.20 | +18.08 | -1.12 |
| Purdue Fort Wayne | low-major | -13.36 | -14.36 | -1.00 |
| Oregon | high-major | +15.95 | +14.96 | -0.99 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.039 (seed 0.046, 272,858 settled forward row(s), 127,598 closing-line row(s)); low-major 0.092 (seed 0.011, 140,770 settled forward row(s), 65,302 closing-line row(s)); mid-major 0.028 (seed 0.032, 296,140 settled forward row(s), 137,626 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2026-12-31): on the card: Home court, Last five games, Rest, Who is missing, Second opinion, Travel and time zones, Ratings from the betting lines, KenPom's projection, Margin stretch, Spread bias against the market.
- Switched from the declared card: Travel and time zones, Margin stretch, Spread bias against the market.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
| 2026-12-14 | 16 | 9.24 | 13.96 | 81.2% | 16% |
| 2026-12-15 | 45 | 8.83 | 12.51 | 91.1% | 16% |
| 2026-12-16 | 53 | 10.40 | 16.04 | 88.7% | 15% |
| 2026-12-17 | 18 | 15.63 | 12.18 | 83.3% | 15% |
| 2026-12-18 | 41 | 10.35 | 17.44 | 85.4% | 15% |
| 2026-12-19 | 89 | 11.52 | 12.41 | 71.9% | 15% |
| 2026-12-20 | 37 | 13.03 | 14.16 | 75.7% | 15% |
| 2026-12-21 | 64 | 11.04 | 13.13 | 81.2% | 14% |
| 2026-12-22 | 87 | 8.84 | 12.87 | 88.5% | 14% |
| 2026-12-23 | 10 | 6.80 | 12.57 | 80.0% | 14% |
| 2026-12-27 | 4 | 16.07 | 14.23 | 100.0% | 14% |
| 2026-12-28 | 35 | 12.09 | 11.25 | 100.0% | 14% |
| 2026-12-29 | 77 | 12.13 | 14.72 | 87.0% | 13% |
| 2026-12-30 | 51 | 9.66 | 12.88 | 72.5% | 13% |
