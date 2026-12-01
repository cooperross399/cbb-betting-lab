# CBB closing-line alarm

As of 2026-12-01. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (445 capture(s) read). Intervals are clustered by game and corrected across 233 cumulative hypotheses (x1.8884). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 249 | 249 | -0.1% | -0.8% to +0.7% | 65% | 138 / 64 / 48 |
| high-major | spread | 895 | 385 | -0.04 | -0.40 to +0.31 | 41% | 321 / 303 / 271 |
| high-major | total_points | 858 | 344 | -0.27 | -0.68 to +0.13 | 35% | 376 / 272 / 210 |
| high-major | alternate_spread | 9,464 | 401 | -2.3% | -3.3% to -1.3% | 35% | 0 / 0 / 9,464 |
| high-major | alternate_total_points | 8,127 | 364 | -2.7% | -3.6% to -1.9% | 22% | 0 / 0 / 8,127 |
| high-major | team_total | 1,264 | 395 | -3.1% | -3.9% to -2.2% | 22% | 0 / 0 / 1,264 |
| mid-major | moneyline | 370 | 370 | -0.0% | -0.6% to +0.5% | 54% | 154 / 122 / 94 |
| mid-major | spread | 919 | 404 | +0.21 | -0.04 to +0.47 | 48% | 387 / 297 / 235 |
| mid-major | total_points | 969 | 396 | -0.18 | -0.58 to +0.23 | 39% | 406 / 270 / 293 |
| mid-major | alternate_spread | 8,428 | 414 | -1.7% | -2.5% to -1.0% | 33% | 0 / 0 / 8,428 |
| mid-major | alternate_total_points | 9,439 | 400 | -2.9% | -3.8% to -2.0% | 20% | 0 / 0 / 9,439 |
| mid-major | team_total | 1,384 | 414 | -3.4% | -4.2% to -2.6% | 19% | 0 / 0 / 1,384 |
| low-major | moneyline | 147 | 147 | +0.3% | -0.8% to +1.5% | 50% | 49 / 52 / 46 |
| low-major | spread | 328 | 159 | +0.35 | -0.09 to +0.79 | 48% | 116 / 100 / 112 |
| low-major | total_points | 357 | 157 | -0.27 | -1.22 to +0.69 | 36% | 132 / 102 / 123 |
| low-major | alternate_spread | 3,210 | 161 | -1.4% | -2.7% to -0.0% | 36% | 0 / 0 / 3,210 |
| low-major | alternate_total_points | 3,618 | 162 | -3.1% | -4.6% to -1.5% | 19% | 0 / 0 / 3,618 |
| low-major | team_total | 427 | 155 | -3.3% | -4.7% to -2.0% | 15% | 0 / 0 / 427 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
