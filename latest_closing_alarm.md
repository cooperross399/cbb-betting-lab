# CBB closing-line alarm

As of 2026-12-10. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (575 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 356 | 356 | -0.3% | -0.9% to +0.4% | 58% | 187 / 103 / 68 |
| high-major | spread | 1,268 | 562 | +0.03 | -0.25 to +0.30 | 41% | 494 / 430 / 344 |
| high-major | total_points | 1,231 | 502 | -0.21 | -0.52 to +0.10 | 36% | 539 / 404 / 288 |
| high-major | alternate_spread | 13,794 | 585 | -2.0% | -2.8% to -1.3% | 35% | 0 / 0 / 13,794 |
| high-major | alternate_total_points | 12,133 | 522 | -2.8% | -3.4% to -2.1% | 19% | 0 / 0 / 12,133 |
| high-major | team_total | 2,124 | 582 | -3.0% | -3.7% to -2.4% | 21% | 0 / 0 / 2,124 |
| mid-major | moneyline | 540 | 539 | -0.0% | -0.5% to +0.5% | 51% | 248 / 164 / 128 |
| mid-major | spread | 1,370 | 610 | +0.21 | -0.00 to +0.41 | 46% | 608 / 424 / 338 |
| mid-major | total_points | 1,406 | 576 | -0.08 | -0.39 to +0.22 | 40% | 615 / 410 / 381 |
| mid-major | alternate_spread | 12,767 | 627 | -1.7% | -2.3% to -1.0% | 32% | 0 / 0 / 12,767 |
| mid-major | alternate_total_points | 14,025 | 583 | -2.7% | -3.4% to -2.1% | 20% | 0 / 0 / 14,025 |
| mid-major | team_total | 2,535 | 628 | -3.3% | -3.9% to -2.7% | 18% | 0 / 0 / 2,535 |
| low-major | moneyline | 271 | 271 | -0.0% | -0.8% to +0.7% | 47% | 103 / 89 / 79 |
| low-major | spread | 588 | 283 | +0.24 | -0.06 to +0.55 | 45% | 243 / 166 / 179 |
| low-major | total_points | 661 | 285 | -0.11 | -0.69 to +0.47 | 41% | 262 / 190 / 209 |
| low-major | alternate_spread | 5,832 | 293 | -1.6% | -2.5% to -0.7% | 33% | 0 / 0 / 5,832 |
| low-major | alternate_total_points | 6,938 | 290 | -2.7% | -3.7% to -1.7% | 21% | 0 / 0 / 6,938 |
| low-major | team_total | 1,028 | 289 | -3.1% | -4.0% to -2.3% | 15% | 0 / 0 / 1,028 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
