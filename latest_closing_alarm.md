# CBB closing-line alarm

As of 2026-11-29. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (418 capture(s) read). Intervals are clustered by game and corrected across 230 cumulative hypotheses (x1.8867). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 237 | 237 | +0.1% | -0.5% to +0.7% | 65% | 132 / 62 / 44 |
| high-major | spread | 850 | 366 | -0.06 | -0.43 to +0.30 | 40% | 310 / 290 / 250 |
| high-major | total_points | 821 | 327 | -0.28 | -0.70 to +0.13 | 35% | 359 / 263 / 199 |
| high-major | alternate_spread | 8,942 | 380 | -2.3% | -3.4% to -1.3% | 34% | 0 / 0 / 8,942 |
| high-major | alternate_total_points | 7,808 | 348 | -2.8% | -3.6% to -1.9% | 22% | 0 / 0 / 7,808 |
| high-major | team_total | 1,211 | 375 | -3.1% | -4.0% to -2.3% | 22% | 0 / 0 / 1,211 |
| mid-major | moneyline | 336 | 336 | +0.0% | -0.5% to +0.6% | 54% | 137 / 109 / 90 |
| mid-major | spread | 827 | 365 | +0.20 | -0.07 to +0.47 | 48% | 357 / 259 / 211 |
| mid-major | total_points | 866 | 357 | -0.17 | -0.60 to +0.26 | 38% | 369 / 241 / 256 |
| mid-major | alternate_spread | 7,606 | 375 | -1.8% | -2.6% to -1.0% | 32% | 0 / 0 / 7,606 |
| mid-major | alternate_total_points | 8,411 | 358 | -2.9% | -3.8% to -2.0% | 21% | 0 / 0 / 8,411 |
| mid-major | team_total | 1,299 | 375 | -3.4% | -4.2% to -2.6% | 19% | 0 / 0 / 1,299 |
| low-major | moneyline | 129 | 129 | +0.5% | -0.7% to +1.6% | 52% | 44 / 49 / 36 |
| low-major | spread | 290 | 140 | +0.37 | -0.11 to +0.85 | 50% | 105 / 83 / 102 |
| low-major | total_points | 310 | 139 | -0.45 | -1.31 to +0.42 | 36% | 117 / 89 / 104 |
| low-major | alternate_spread | 2,780 | 142 | -1.2% | -2.7% to +0.2% | 38% | 0 / 0 / 2,780 |
| low-major | alternate_total_points | 3,140 | 144 | -3.3% | -4.9% to -1.7% | 19% | 0 / 0 / 3,140 |
| low-major | team_total | 385 | 137 | -3.5% | -4.9% to -2.1% | 14% | 0 / 0 / 385 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
