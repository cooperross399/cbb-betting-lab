# What the model learned from 2026-12-31

**47 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-31. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 2 | 7.0 | +1.4 | 22.0 | +5.1 | 100.0% |
| mid-major | 22 | 11.2 | -3.6 | 14.0 | +5.5 | 63.6% |
| low-major | 23 | 8.5 | -4.4 | 15.1 | -3.3 | 78.3% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- Missouri State at Sam Houston: projected +16.7 (home), finished -6; total 142.1 projected, 146 scored.
- Southeast Missouri State at Eastern Illinois: projected -2.7 (home), finished -24; total 145.1 projected, 152 scored.
- Sarah Lawrence at Columbia: projected +38.9 (home), finished +60; total 155.1 projected, 164 scored.
- Cornell at Gonzaga: projected +25.5 (home), finished +46; total 159.7 projected, 178 scored.
- Louisiana Tech at Coastal Carolina: projected +2.1 (home), finished -18; total 133.7 projected, 154 scored.

## What the ratings took from it

Refitted on 2,259 game(s) this season, through 2026-12-31 (was 2,221, through 2026-12-30). 235 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 12% → 12%, defence 27% → 27%, tempo 13% → 13%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Missouri State | mid-major | -8.88 | -7.03 | +1.84 |
| Troy | mid-major | -6.84 | -5.04 | +1.80 |
| Southeast Missouri State | low-major | -10.41 | -8.81 | +1.59 |
| Jacksonville | low-major | -10.81 | -9.29 | +1.52 |
| Gonzaga | mid-major | +29.67 | +31.18 | +1.51 |
| Louisiana Tech | mid-major | -2.16 | -0.67 | +1.50 |
| North Carolina A&T | mid-major | -11.15 | -9.67 | +1.48 |
| North Alabama | low-major | -12.81 | -11.42 | +1.39 |
| Florida International | mid-major | +0.08 | +1.46 | +1.38 |
| Cal State Northridge | low-major | -0.30 | +0.88 | +1.18 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Sam Houston | mid-major | +7.79 | +6.17 | -1.62 |
| Eastern Illinois | low-major | -20.50 | -22.08 | -1.58 |
| UT Arlington | low-major | -4.90 | -6.39 | -1.49 |
| App State | mid-major | +3.38 | +1.93 | -1.46 |
| Bellarmine | low-major | -7.32 | -8.75 | -1.43 |
| Elon | mid-major | -3.35 | -4.76 | -1.41 |
| Cornell | mid-major | -1.41 | -2.70 | -1.29 |
| Austin Peay | low-major | -4.34 | -5.58 | -1.24 |
| Sacramento State | low-major | -4.53 | -5.73 | -1.20 |
| Coastal Carolina | mid-major | -5.04 | -6.21 | -1.17 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.037 (seed 0.046, 273,680 settled forward row(s), 128,366 closing-line row(s)); low-major 0.087 (seed 0.011, 147,036 settled forward row(s), 68,906 closing-line row(s)); mid-major 0.017 (seed 0.032, 303,178 settled forward row(s), 141,326 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2027-01-01): on the card: Home court, Last five games, Rest, Who is missing, Second opinion, Travel and time zones, Ratings from the betting lines, KenPom's projection, Margin stretch, Spread bias against the market.
- Switched from the declared card: Travel and time zones, Margin stretch, Spread bias against the market.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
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
| 2026-12-31 | 47 | 9.70 | 14.89 | 72.3% | 13% |
