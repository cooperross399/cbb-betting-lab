# What the model learned from 2026-12-12

**102 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-12. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 19 | 7.5 | +3.9 | 13.2 | +1.6 | 63.2% |
| mid-major | 26 | 7.6 | +1.2 | 12.5 | -2.4 | 73.1% |
| low-major | 57 | 10.9 | +4.3 | 14.8 | +1.6 | 77.2% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- Virginia Lynchburg at Wofford: projected +39.1 (home), finished +87; total 173.1 projected, 169 scored.
- Mississippi U for Women at Troy: projected +35.7 (home), finished +10; total 148.0 projected, 158 scored.
- Penn State at Illinois: projected +26.4 (home), finished +52; total 172.6 projected, 178 scored.
- Cal State Fullerton at BYU: projected +16.7 (home), finished +41; total 171.3 projected, 155 scored.
- Butler at Providence: projected +6.4 (home), finished +30; total 147.7 projected, 164 scored.

## What the ratings took from it

Refitted on 1,723 game(s) this season, through 2026-12-12 (was 1,640, through 2026-12-11). 300 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 18% → 16%, defence 32% → 31%, tempo 17% → 16%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Stony Brook | mid-major | -2.06 | +0.71 | +2.77 |
| Buffalo | mid-major | -1.69 | +0.60 | +2.30 |
| Iona | low-major | -8.50 | -6.26 | +2.24 |
| Boston University | low-major | -2.50 | -0.43 | +2.07 |
| Stonehill | low-major | -15.41 | -13.60 | +1.81 |
| Providence | high-major | +13.23 | +15.03 | +1.80 |
| Illinois | high-major | +44.04 | +45.80 | +1.75 |
| Dartmouth | mid-major | -8.87 | -7.15 | +1.73 |
| Tulane | mid-major | -6.22 | -4.51 | +1.71 |
| Utah State | mid-major | +30.26 | +31.94 | +1.67 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Colgate | low-major | +0.12 | -2.28 | -2.40 |
| La Salle | mid-major | -2.66 | -4.93 | -2.28 |
| Purdue Fort Wayne | low-major | -10.02 | -12.19 | -2.17 |
| Samford | low-major | -0.34 | -2.47 | -2.13 |
| Mercyhurst | low-major | -13.35 | -15.46 | -2.11 |
| Utah Valley | low-major | +5.66 | +3.77 | -1.89 |
| Rhode Island | mid-major | +8.69 | +6.83 | -1.87 |
| Penn State | high-major | +6.89 | +5.08 | -1.81 |
| Texas A&M-Corpus Christi | low-major | -0.44 | -2.20 | -1.76 |
| Fresno State | mid-major | +2.77 | +1.01 | -1.75 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.015 (seed 0.046, 192,868 settled forward row(s), 94,988 closing-line row(s)); low-major 0.087 (seed 0.011, 102,568 settled forward row(s), 50,166 closing-line row(s)); mid-major 0.036 (seed 0.032, 227,310 settled forward row(s), 109,692 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2026-12-13): on the card: Home court, Last five games, Rest, Who is missing, Second opinion, Ratings from the betting lines, KenPom's projection, Margin stretch.
- Switched from the declared card: Margin stretch.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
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
| 2026-12-12 | 102 | 9.42 | 13.90 | 73.5% | 16% |
