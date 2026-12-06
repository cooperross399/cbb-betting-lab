# CBB closing-line alarm

As of 2026-12-06. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (516 capture(s) read). Intervals are clustered by game and corrected across 236 cumulative hypotheses (x1.8901). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 309 | 309 | -0.2% | -0.8% to +0.5% | 61% | 172 / 83 / 56 |
| high-major | spread | 1,087 | 477 | +0.01 | -0.30 to +0.32 | 40% | 415 / 365 / 307 |
| high-major | total_points | 1,043 | 421 | -0.24 | -0.58 to +0.11 | 36% | 467 / 326 / 250 |
| high-major | alternate_spread | 11,615 | 495 | -2.1% | -3.0% to -1.3% | 34% | 0 / 0 / 11,615 |
| high-major | alternate_total_points | 10,051 | 439 | -2.8% | -3.5% to -2.1% | 19% | 0 / 0 / 10,051 |
| high-major | team_total | 1,720 | 490 | -3.0% | -3.7% to -2.2% | 21% | 0 / 0 / 1,720 |
| mid-major | moneyline | 461 | 460 | -0.0% | -0.5% to +0.5% | 52% | 207 / 140 / 114 |
| mid-major | spread | 1,160 | 516 | +0.20 | -0.02 to +0.43 | 47% | 519 / 355 / 286 |
| mid-major | total_points | 1,222 | 497 | -0.13 | -0.47 to +0.21 | 39% | 534 / 344 / 344 |
| mid-major | alternate_spread | 10,599 | 530 | -1.7% | -2.3% to -1.0% | 33% | 0 / 0 / 10,599 |
| mid-major | alternate_total_points | 11,998 | 502 | -2.8% | -3.6% to -2.1% | 19% | 0 / 0 / 11,998 |
| mid-major | team_total | 1,981 | 530 | -3.3% | -4.0% to -2.6% | 18% | 0 / 0 / 1,981 |
| low-major | moneyline | 221 | 221 | +0.0% | -0.9% to +0.9% | 48% | 83 / 73 / 65 |
| low-major | spread | 478 | 235 | +0.25 | -0.09 to +0.59 | 45% | 195 / 135 / 148 |
| low-major | total_points | 536 | 234 | -0.12 | -0.80 to +0.55 | 40% | 218 / 147 / 171 |
| low-major | alternate_spread | 4,670 | 242 | -1.6% | -2.6% to -0.6% | 33% | 0 / 0 / 4,670 |
| low-major | alternate_total_points | 5,442 | 238 | -2.7% | -3.9% to -1.6% | 21% | 0 / 0 / 5,442 |
| low-major | team_total | 711 | 236 | -3.3% | -4.3% to -2.2% | 14% | 0 / 0 / 711 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
