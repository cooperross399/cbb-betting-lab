# What the model learned from 2026-12-29

**77 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-29. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 3 | 4.9 | +4.3 | 14.7 | -11.1 | 100.0% |
| mid-major | 28 | 13.5 | +5.0 | 15.1 | +9.6 | 82.1% |
| low-major | 46 | 11.7 | +3.9 | 14.5 | +1.6 | 89.1% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- SUNY ESF at Le Moyne: projected +29.0 (home), finished +74; total 145.8 projected, 176 scored.
- East West at Ball State: projected +36.3 (home), finished +74; total 150.7 projected, 160 scored.
- Fresno State at UC Irvine: projected +11.0 (home), finished +46; total 149.4 projected, 142 scored.
- Mississippi Valley State at Baylor: projected +31.4 (home), finished +63; total 142.4 projected, 161 scored.
- Spartanburg Methodist at UNC Asheville: projected +32.1 (home), finished +63; total 151.8 projected, 159 scored.

## What the ratings took from it

Refitted on 2,180 game(s) this season, through 2026-12-29 (was 2,126, through 2026-12-28). 264 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 13% → 12%, defence 28% → 28%, tempo 14% → 13%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| UC Irvine | low-major | +8.09 | +11.01 | +2.92 |
| Baylor | high-major | +20.81 | +22.56 | +1.75 |
| Murray State | mid-major | +18.06 | +19.80 | +1.74 |
| Rutgers | high-major | +13.81 | +15.48 | +1.67 |
| Iowa State | high-major | +25.69 | +27.36 | +1.67 |
| Northern Iowa | mid-major | -1.74 | -0.10 | +1.64 |
| Harvard | mid-major | -4.11 | -2.48 | +1.63 |
| Georgia | high-major | +16.69 | +18.29 | +1.59 |
| Michigan State | high-major | +27.86 | +29.44 | +1.58 |
| Alcorn State | low-major | -28.98 | -27.57 | +1.41 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Fresno State | mid-major | +0.01 | -2.41 | -2.42 |
| Delaware State | low-major | -17.66 | -19.80 | -2.14 |
| Dartmouth | mid-major | -5.60 | -7.39 | -1.79 |
| UIC | mid-major | +5.06 | +3.35 | -1.71 |
| Mississippi Valley State | low-major | -20.85 | -22.51 | -1.66 |
| Bryant | low-major | -15.07 | -16.66 | -1.59 |
| Evansville | mid-major | -4.16 | -5.74 | -1.58 |
| Pennsylvania | mid-major | +4.42 | +2.85 | -1.57 |
| North Florida | low-major | -7.47 | -9.02 | -1.55 |
| UMBC | low-major | -14.75 | -16.28 | -1.53 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.032 (seed 0.046, 267,670 settled forward row(s), 123,276 closing-line row(s)); low-major 0.090 (seed 0.011, 133,640 settled forward row(s), 63,360 closing-line row(s)); mid-major 0.027 (seed 0.032, 291,146 settled forward row(s), 135,628 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2026-12-30): on the card: Home court, Last five games, Rest, Who is missing, Second opinion, Travel and time zones, Ratings from the betting lines, KenPom's projection, Margin stretch, Spread bias against the market.
- Switched from the declared card: Travel and time zones, Margin stretch, Spread bias against the market.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
| 2026-12-13 | 36 | 11.99 | 12.64 | 80.6% | 16% |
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
