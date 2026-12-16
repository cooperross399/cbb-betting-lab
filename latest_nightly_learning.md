# What the model learned from 2026-12-15

**45 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-15. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 2 | 9.1 | -9.1 | 15.2 | -0.4 | 0.0% |
| mid-major | 9 | 6.5 | -2.6 | 13.2 | +3.2 | 77.8% |
| low-major | 34 | 9.4 | +8.4 | 12.2 | -1.4 | 100.0% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- Westminster (MO) at Lindenwood: projected +30.9 (home), finished +56; total 144.4 projected, 152 scored.
- Regis College at Stonehill: projected +31.3 (home), finished +54; total 141.2 projected, 146 scored.
- Weber State at BYU: projected +28.3 (home), finished +49; total 167.2 projected, 163 scored.
- Bluefield at Radford: projected +30.8 (home), finished +50; total 142.5 projected, 136 scored.
- Texas College at Prairie View A&M: projected +32.8 (home), finished +52; total 150.0 projected, 154 scored.

## What the ratings took from it

Refitted on 1,794 game(s) this season, through 2026-12-15 (was 1,759, through 2026-12-14). 209 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 16% → 16%, defence 31% → 31%, tempo 16% → 16%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Texas Tech | high-major | +25.23 | +26.80 | +1.57 |
| Campbell | mid-major | -2.77 | -1.36 | +1.41 |
| Clemson | high-major | +8.49 | +9.81 | +1.32 |
| BYU | high-major | +26.26 | +27.49 | +1.23 |
| Little Rock | low-major | -8.20 | -7.09 | +1.11 |
| Mississippi State | high-major | +15.35 | +16.42 | +1.07 |
| St. Thomas | low-major | +3.80 | +4.85 | +1.05 |
| East Tennessee State | low-major | -1.18 | -0.23 | +0.95 |
| Morehead State | low-major | -13.66 | -12.75 | +0.91 |
| East Texas A&M | low-major | -10.49 | -9.64 | +0.86 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Incarnate Word | low-major | -13.65 | -15.32 | -1.67 |
| Duke | high-major | +33.10 | +31.62 | -1.48 |
| South Carolina | high-major | +13.15 | +11.68 | -1.48 |
| Weber State | low-major | -9.72 | -11.08 | -1.37 |
| UC San Diego | low-major | -1.14 | -2.48 | -1.34 |
| Mississippi Valley State | low-major | -21.30 | -22.41 | -1.12 |
| Morgan State | low-major | -23.51 | -24.53 | -1.02 |
| North Alabama | low-major | -11.64 | -12.64 | -1.00 |
| Milwaukee | low-major | -7.28 | -8.27 | -0.99 |
| Northern Kentucky | low-major | -8.17 | -9.06 | -0.89 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.015 (seed 0.046, 205,642 settled forward row(s), 98,128 closing-line row(s)); low-major 0.097 (seed 0.011, 107,548 settled forward row(s), 52,494 closing-line row(s)); mid-major 0.044 (seed 0.032, 236,088 settled forward row(s), 113,116 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2026-12-16): on the card: Home court, Last five games, Rest, Who is missing, Second opinion, Ratings from the betting lines, KenPom's projection, Margin stretch.
- Switched from the declared card: Margin stretch.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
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
| 2026-12-12 | 102 | 9.42 | 13.90 | 73.5% | 16% |
| 2026-12-13 | 36 | 11.99 | 12.64 | 80.6% | 16% |
| 2026-12-14 | 16 | 9.24 | 13.96 | 81.2% | 16% |
| 2026-12-15 | 45 | 8.83 | 12.51 | 91.1% | 16% |
