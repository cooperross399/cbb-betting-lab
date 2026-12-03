# What the model learned from 2026-12-01

**65 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-01. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 15 | 9.0 | -7.5 | 15.5 | -6.3 | 53.3% |
| mid-major | 14 | 9.7 | +0.1 | 10.5 | -0.5 | 100.0% |
| low-major | 36 | 8.6 | +1.2 | 14.6 | +2.1 | 83.3% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- Norfolk State at Seattle U: projected +17.8 (home), finished +51; total 142.2 projected, 127 scored.
- Ecclesia at Northwestern State: projected +43.1 (home), finished +72; total 153.1 projected, 180 scored.
- Stonehill at Providence: projected +32.1 (home), finished +9; total 142.1 projected, 113 scored.
- Alabama A&M at Chattanooga: projected +11.0 (home), finished -11; total 149.7 projected, 159 scored.
- Texas at Louisville: projected +8.7 (home), finished -13; total 163.9 projected, 141 scored.

## What the ratings took from it

Refitted on 1,281 game(s) this season, through 2026-12-01 (was 1,232, through 2026-11-30). 259 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 24% → 23%, defence 37% → 36%, tempo 21% → 21%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Colorado | high-major | +8.35 | +11.23 | +2.88 |
| Seattle U | mid-major | +8.11 | +10.97 | +2.86 |
| Alabama A&M | low-major | -11.38 | -8.53 | +2.85 |
| Auburn | high-major | +19.56 | +22.11 | +2.55 |
| Pittsburgh | high-major | +16.24 | +18.43 | +2.19 |
| West Georgia | low-major | -17.21 | -15.42 | +1.79 |
| Abilene Christian | low-major | -6.79 | -5.15 | +1.64 |
| Mississippi Valley State | low-major | -24.83 | -23.26 | +1.57 |
| Hofstra | mid-major | -4.02 | -2.45 | +1.57 |
| Duke | high-major | +31.43 | +32.98 | +1.55 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Norfolk State | low-major | -15.62 | -18.75 | -3.13 |
| UTEP | mid-major | +4.19 | +1.44 | -2.75 |
| Clemson | high-major | +10.71 | +8.37 | -2.34 |
| Missouri | high-major | +23.32 | +21.10 | -2.22 |
| Chattanooga | low-major | -1.83 | -3.76 | -1.94 |
| Louisville | high-major | +26.12 | +24.42 | -1.70 |
| Southern Indiana | low-major | -13.79 | -15.42 | -1.63 |
| NC State | high-major | +20.35 | +18.83 | -1.52 |
| Florida | high-major | +31.21 | +29.74 | -1.47 |
| Providence | high-major | +13.38 | +11.91 | -1.47 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.000 (seed 0.046, 125,534 settled forward row(s), 62,534 closing-line row(s)); low-major 0.127 (seed 0.011, 49,746 settled forward row(s), 26,916 closing-line row(s)); mid-major 0.005 (seed 0.032, 138,738 settled forward row(s), 69,934 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2026-12-02): on the card: Home court, Rest, Who is missing, Second opinion, Who is missing, by minutes.
- Switched from the declared card: Last five games, Who is missing, by minutes, Spread bias against the market.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
| 2026-11-18 | 61 | 9.75 | 13.99 | 90.2% | 37% |
| 2026-11-19 | 29 | 9.89 | 10.08 | 58.6% | 37% |
| 2026-11-20 | 51 | 10.57 | 13.87 | 60.8% | 33% |
| 2026-11-21 | 51 | 10.90 | 12.10 | 68.6% | 32% |
| 2026-11-22 | 38 | 10.84 | 13.27 | 63.2% | 37% |
| 2026-11-23 | 34 | 8.59 | 14.72 | 76.5% | 32% |
| 2026-11-24 | 76 | 10.15 | 12.76 | 69.7% | 28% |
| 2026-11-25 | 58 | 9.14 | 14.55 | 63.8% | 27% |
| 2026-11-26 | 23 | 8.16 | 12.16 | 69.6% | 27% |
| 2026-11-27 | 55 | 11.37 | 12.22 | 72.7% | 27% |
| 2026-11-28 | 76 | 9.56 | 15.12 | 76.3% | 24% |
| 2026-11-29 | 50 | 9.43 | 14.80 | 84.0% | 24% |
| 2026-11-30 | 15 | 12.95 | 16.10 | 93.3% | 24% |
| 2026-12-01 | 65 | 8.94 | 13.96 | 80.0% | 23% |
