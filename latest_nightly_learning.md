# What the model learned from 2026-12-08

**56 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-08. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 5 | 12.7 | -12.7 | 9.7 | -1.4 | 80.0% |
| mid-major | 11 | 14.9 | +3.4 | 14.1 | +0.1 | 72.7% |
| low-major | 40 | 8.0 | +1.7 | 12.9 | -4.3 | 90.0% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- UTSA at SMU: projected +20.5 (home), finished +57; total 161.0 projected, 149 scored.
- Nebraska at Penn State: projected -0.5 (home), finished -29; total 153.6 projected, 167 scored.
- Grace (CA) at San Francisco: projected +33.2 (home), finished +61; total 138.6 projected, 161 scored.
- Binghamton at Delaware State: projected -5.2 (home), finished +17; total 134.9 projected, 131 scored.
- Hofstra at Columbia: projected +10.9 (home), finished -10; total 133.7 projected, 128 scored.

## What the ratings took from it

Refitted on 1,577 game(s) this season, through 2026-12-08 (was 1,534, through 2026-12-07). 229 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 19% → 18%, defence 33% → 33%, tempo 18% → 18%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| SMU | high-major | +14.82 | +17.66 | +2.84 |
| Idaho | low-major | -3.81 | -1.41 | +2.40 |
| Delaware State | low-major | -20.11 | -17.96 | +2.15 |
| Nebraska | high-major | +23.51 | +25.54 | +2.03 |
| Providence | high-major | +11.58 | +13.30 | +1.71 |
| Wake Forest | high-major | +14.47 | +16.18 | +1.71 |
| Hofstra | mid-major | -2.92 | -1.27 | +1.65 |
| Syracuse | high-major | +11.99 | +13.45 | +1.46 |
| Kentucky | high-major | +16.01 | +17.20 | +1.19 |
| Notre Dame | high-major | +14.51 | +15.66 | +1.15 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| UTSA | mid-major | -7.31 | -10.34 | -3.03 |
| North Dakota State | low-major | -4.18 | -6.12 | -1.94 |
| Penn State | high-major | +8.93 | +7.11 | -1.81 |
| Fairfield | low-major | -7.00 | -8.76 | -1.77 |
| Hampton | mid-major | -13.75 | -15.51 | -1.77 |
| Binghamton | low-major | -14.44 | -16.20 | -1.76 |
| Columbia | mid-major | +2.78 | +1.02 | -1.76 |
| Long Island University | low-major | -10.84 | -12.18 | -1.35 |
| Colgate | low-major | +1.36 | +0.02 | -1.34 |
| Bryant | low-major | -14.38 | -15.64 | -1.25 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.016 (seed 0.046, 168,954 settled forward row(s), 82,536 closing-line row(s)); low-major 0.093 (seed 0.011, 88,958 settled forward row(s), 44,382 closing-line row(s)); mid-major 0.008 (seed 0.032, 190,694 settled forward row(s), 94,790 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2026-12-09): on the card: Home court, Rest, Who is missing, Second opinion, Close-game luck, KenPom's projection, Spread bias against the market.
- Switched from the declared card: Last five games, Close-game luck, KenPom's projection.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
| 2026-11-25 | 58 | 9.14 | 14.55 | 63.8% | 27% |
| 2026-11-26 | 23 | 8.16 | 12.16 | 69.6% | 27% |
| 2026-11-27 | 55 | 11.37 | 12.22 | 72.7% | 27% |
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
| 2026-12-08 | 56 | 9.76 | 12.88 | 85.7% | 18% |
