# What the model learned from 2026-12-21

**64 finished game(s) graded**, each priced walk-forward through the card's own seam and layers, fitted only on games before 2026-12-21. Error is final minus projection, home side, in points.

## How last night's projections did

| Tier | Games | Margin miss (avg) | Margin bias | Total miss (avg) | Total bias | Winner called |
|:---|---:|---:|---:|---:|---:|---:|
| high-major | 3 | 13.2 | -7.3 | 19.8 | -19.8 | 66.7% |
| mid-major | 17 | 15.1 | +5.2 | 10.3 | -0.8 | 64.7% |
| low-major | 44 | 9.3 | +4.4 | 13.8 | +4.7 | 88.6% |

Per tier, never pooled. These are forecast-accuracy figures on free data: they say how close the projections were, not whether any bet had an edge. Bets are graded on the Record tab and in the forward ledger.

**Biggest misses:**
- Prairie View A&M at Texas: projected +32.7 (home), finished +62; total 147.3 projected, 172 scored.
- Nelson American Indian at New Mexico State: projected +35.7 (home), finished +65; total 143.6 projected, 177 scored.
- Trinity College of Jacksonville at Florida International: projected +46.5 (home), finished +75; total 170.8 projected, 171 scored.
- Grace Christian at Eastern Michigan: projected +39.6 (home), finished +67; total 142.4 projected, 135 scored.
- Kentucky Christian at Morehead State: projected +37.0 (home), finished +63; total 157.5 projected, 175 scored.

## What the ratings took from it

Refitted on 2,034 game(s) this season, through 2026-12-21 (was 1,986, through 2026-12-20). 260 team(s) moved by 0.05 points per 100 or more.

Median share of each rating still carried by the preseason prior: offence 14% → 13%, defence 29% → 29%, tempo 15% → 14%. This falls as the season's results take over.

**Biggest risers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Texas | high-major | +26.52 | +28.82 | +2.30 |
| Northwestern State | low-major | -6.43 | -4.37 | +2.06 |
| Duke | high-major | +31.87 | +33.64 | +1.77 |
| Tulsa | mid-major | +10.30 | +12.05 | +1.76 |
| Jacksonville State | mid-major | -5.90 | -4.16 | +1.75 |
| George Washington | mid-major | +16.35 | +18.05 | +1.71 |
| UIC | mid-major | +3.47 | +5.07 | +1.59 |
| Grambling | low-major | -8.22 | -6.69 | +1.53 |
| Florida | high-major | +30.42 | +31.66 | +1.24 |
| Bucknell | low-major | -14.12 | -12.88 | +1.24 |

**Biggest fallers** (net rating, points per 100 on a neutral floor):

| Team | Tier | Before | After | Change |
|:---|:---|---:|---:|---:|
| Prairie View A&M | low-major | -12.71 | -15.21 | -2.50 |
| San Francisco | mid-major | +3.97 | +1.92 | -2.04 |
| Missouri State | mid-major | -7.24 | -9.01 | -1.77 |
| Texas Tech | high-major | +26.75 | +25.07 | -1.68 |
| Cleveland State | low-major | -15.24 | -16.91 | -1.67 |
| Utah State | mid-major | +31.45 | +29.81 | -1.64 |
| SE Louisiana | low-major | -7.92 | -9.50 | -1.58 |
| Wichita State | mid-major | +17.56 | +16.01 | -1.55 |
| Hofstra | mid-major | -1.53 | -2.85 | -1.31 |
| Quinnipiac | low-major | -11.75 | -12.96 | -1.22 |

## The other two learners

- Trust in the model against the price, per tier (0 is the market, 1 is the model as it stands): high-major 0.022 (seed 0.046, 236,336 settled forward row(s), 113,018 closing-line row(s)); low-major 0.081 (seed 0.011, 127,220 settled forward row(s), 60,022 closing-line row(s)); mid-major 0.037 (seed 0.032, 270,440 settled forward row(s), 128,050 closing-line row(s)). Every wager's probability is pulled to market + trust x (model - market) before the edge bar; a wager with no two-sided price carries no trusted opinion.
- Layer audit (2026-12-22): on the card: Home court, Last five games, Rest, Who is missing, Second opinion, Ratings from the betting lines, KenPom's projection, Margin stretch.
- Switched from the declared card: Margin stretch.

## The season so far

| Night | Games | Margin miss | Total miss | Winner called | Prior share |
|:---|---:|---:|---:|---:|---:|
| 2026-12-08 | 56 | 9.89 | 12.95 | 82.1% | 18% |
| 2026-12-09 | 54 | 11.20 | 12.82 | 83.3% | 18% |
| 2026-12-10 | 19 | 8.57 | 11.86 | 89.5% | 18% |
| 2026-12-11 | 17 | 9.86 | 17.56 | 82.3% | 18% |
| 2026-12-12 | 102 | 9.42 | 13.90 | 73.5% | 16% |
| 2026-12-13 | 36 | 11.99 | 12.64 | 80.6% | 16% |
| 2026-12-14 | 16 | 9.24 | 13.96 | 81.2% | 16% |
| 2026-12-15 | 45 | 8.83 | 12.51 | 91.1% | 16% |
| 2026-12-16 | 53 | 10.40 | 16.04 | 88.7% | 15% |
| 2026-12-17 | 18 | 15.63 | 12.18 | 83.3% | 15% |
| 2026-12-18 | 41 | 10.35 | 17.44 | 85.4% | 15% |
| 2026-12-19 | 89 | 11.52 | 12.41 | 71.9% | 15% |
| 2026-12-20 | 37 | 13.03 | 14.16 | 75.7% | 15% |
| 2026-12-21 | 64 | 11.04 | 13.13 | 81.2% | 14% |
