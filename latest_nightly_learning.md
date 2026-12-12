# What the model learned from 2026-12-11

**17 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-11. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 1 | 27.5 | +27.5 | 17.1 | +17.1 | 0.0% |
| mid-major | 5 | 13.1 | +9.1 | 11.5 | +7.5 | 60.0% |
| low-major | 11 | 6.8 | +2.7 | 20.4 | +11.8 | 100.0% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- Kentucky Christian at Liberty: projected +40.6 (home), finished +71; total 156.1 projected, 165 scored.
- Tennessee at Purdue: projected -0.5 (home), finished +27; total 135.9 projected, 153 scored.
- Wichita State at Kansas State: projected -10.6 (home), finished +6; total 153.9 projected, 144 scored.
- Cumberland at North Alabama: projected +33.3 (home), finished +47; total 156.5 projected, 189 scored.
- Lamar at Oregon State: projected +13.7 (home), finished +27; total 166.7 projected, 207 scored.

## What the ratings took from it

Refitted on 1,640 game(s) this season, through 2026-12-11 (was 1,629, through 2026-12-10). 110 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 18% → 18%, defence 33% → 32%, tempo 17% → 17%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Purdue | high-major | +21.24 | +23.46 | +2.23 |
| Kansas State | high-major | +5.97 | +7.22 | +1.25 |
| Oregon State | mid-major | +14.15 | +15.13 | +0.99 |
| San Diego State | mid-major | +19.30 | +20.22 | +0.92 |
| Denver | low-major | -4.23 | -3.37 | +0.87 |
| Army | low-major | -16.86 | -16.01 | +0.86 |
| NC State | high-major | +19.15 | +19.81 | +0.66 |
| San Diego | mid-major | +5.39 | +5.97 | +0.58 |
| UC Irvine | low-major | +6.13 | +6.56 | +0.43 |
| Drake | mid-major | +0.18 | +0.47 | +0.29 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Tennessee | high-major | +20.45 | +18.45 | -1.99 |
| Wichita State | mid-major | +19.05 | +17.63 | -1.42 |
| UNC Greensboro | low-major | -9.98 | -11.10 | -1.12 |
| Montana State | low-major | +6.00 | +5.07 | -0.93 |
| Lamar | low-major | +1.63 | +0.71 | -0.92 |
| Columbia | mid-major | +0.97 | +0.19 | -0.77 |
| UTSA | mid-major | -10.27 | -10.82 | -0.55 |
| Prairie View A&M | low-major | -12.32 | -12.85 | -0.53 |
| Western Illinois | low-major | -20.49 | -20.74 | -0.25 |
| North Carolina Central | low-major | -19.81 | -20.01 | -0.20 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.015 (seed 0.046, 183,040 settled forward row(s), 90,902 closing-line row(s)); low-major 0.095 (seed 0.011, 99,090 settled forward row(s), 48,998 closing-line row(s)); mid-major 0.027 (seed 0.032, 214,474 settled forward row(s), 105,262 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2026-12-12): on the card: Home court, Last five games, Rest, Who is missing, Second opinion, Ratings from the betting lines, KenPom's projection, Margin stretch.
- Switched from the declared card: Margin stretch.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
| 2026-11-28 | 76 | 9.56 | 15.12 | 76.3% | 24% |
| 2026-11-29 | 50 | 9.43 | 14.80 | 84.0% | 24% |
| 2026-11-30 | 15 | 12.95 | 16.10 | 93.3% | 24% |
| 2026-12-01 | 65 | 8.94 | 13.96 | 80.0% | 23% |
| 2026-12-02 | 71 | 11.18 | 13.65 | 77.5% | 23% |
| 2026-12-03 | 29 | 11.86 | 11.15 | 55.2% | 21% |
| 2026-12-04 | 21 | 7.85 | 15.70 | 76.2% | 21% |
| 2026-12-05 | 120 | 10.56 | 12.20 | 70.0% | 20% |
| 2026-12-06 | 41 | 11.35 | 12.99 | 70.7% | 19% |
| 2026-12-07 | 20 | 10.19 | 17.22 | 90.0% | 19% |
| 2026-12-08 | 56 | 9.89 | 12.95 | 82.1% | 18% |
| 2026-12-09 | 54 | 11.20 | 12.82 | 83.3% | 18% |
| 2026-12-10 | 19 | 8.57 | 11.86 | 89.5% | 18% |
| 2026-12-11 | 17 | 9.86 | 17.56 | 82.3% | 18% |
