# CBB closing-line alarm

As of 2026-12-05. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (501 capture(s) read). Intervals are clustered by game and corrected across 236 cumulative hypotheses (x1.8901). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 290 | 290 | -0.1% | -0.8% to +0.6% | 63% | 167 / 73 / 52 |
| high-major | spread | 1,042 | 452 | +0.01 | -0.30 to +0.33 | 41% | 394 / 345 / 303 |
| high-major | total_points | 991 | 401 | -0.24 | -0.60 to +0.12 | 36% | 445 / 306 / 240 |
| high-major | alternate_spread | 11,118 | 469 | -2.1% | -3.0% to -1.2% | 35% | 0 / 0 / 11,118 |
| high-major | alternate_total_points | 9,648 | 419 | -2.7% | -3.5% to -2.0% | 19% | 0 / 0 / 9,648 |
| high-major | team_total | 1,660 | 464 | -2.9% | -3.7% to -2.2% | 22% | 0 / 0 / 1,660 |
| mid-major | moneyline | 432 | 431 | +0.0% | -0.5% to +0.5% | 54% | 192 / 130 / 110 |
| mid-major | spread | 1,092 | 482 | +0.23 | -0.00 to +0.47 | 48% | 483 / 331 / 278 |
| mid-major | total_points | 1,141 | 464 | -0.15 | -0.50 to +0.21 | 39% | 495 / 317 / 329 |
| mid-major | alternate_spread | 10,052 | 494 | -1.6% | -2.3% to -0.9% | 34% | 0 / 0 / 10,052 |
| mid-major | alternate_total_points | 11,241 | 469 | -2.9% | -3.6% to -2.1% | 19% | 0 / 0 / 11,241 |
| mid-major | team_total | 1,923 | 495 | -3.3% | -4.0% to -2.6% | 18% | 0 / 0 / 1,923 |
| low-major | moneyline | 190 | 190 | +0.1% | -0.9% to +1.1% | 47% | 65 / 66 / 59 |
| low-major | spread | 415 | 205 | +0.29 | -0.09 to +0.67 | 46% | 164 / 113 / 138 |
| low-major | total_points | 473 | 203 | -0.19 | -0.94 to +0.56 | 38% | 191 / 125 / 157 |
| low-major | alternate_spread | 4,095 | 210 | -1.5% | -2.7% to -0.3% | 34% | 0 / 0 / 4,095 |
| low-major | alternate_total_points | 4,794 | 208 | -2.9% | -4.2% to -1.6% | 19% | 0 / 0 / 4,794 |
| low-major | team_total | 662 | 204 | -3.3% | -4.4% to -2.2% | 14% | 0 / 0 / 662 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
