# CBB closing-line alarm

As of 2026-12-03. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (464 capture(s) read). Intervals are clustered by game and corrected across 233 cumulative hypotheses (x1.8884). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 277 | 277 | -0.0% | -0.7% to +0.6% | 64% | 155 / 72 / 52 |
| high-major | spread | 996 | 433 | +0.02 | -0.31 to +0.35 | 41% | 358 / 338 / 300 |
| high-major | total_points | 958 | 386 | -0.26 | -0.63 to +0.11 | 35% | 421 / 304 / 233 |
| high-major | alternate_spread | 10,635 | 451 | -2.1% | -3.1% to -1.2% | 35% | 0 / 0 / 10,635 |
| high-major | alternate_total_points | 9,252 | 404 | -2.8% | -3.5% to -2.1% | 19% | 0 / 0 / 9,252 |
| high-major | team_total | 1,570 | 444 | -3.0% | -3.7% to -2.2% | 22% | 0 / 0 / 1,570 |
| mid-major | moneyline | 401 | 400 | +0.0% | -0.5% to +0.6% | 54% | 166 / 129 / 106 |
| mid-major | spread | 999 | 442 | +0.24 | -0.00 to +0.49 | 48% | 412 / 320 / 267 |
| mid-major | total_points | 1,056 | 432 | -0.17 | -0.55 to +0.21 | 39% | 436 / 301 / 319 |
| mid-major | alternate_spread | 9,199 | 454 | -1.6% | -2.3% to -0.9% | 34% | 0 / 0 / 9,199 |
| mid-major | alternate_total_points | 10,380 | 435 | -2.9% | -3.7% to -2.1% | 19% | 0 / 0 / 10,380 |
| mid-major | team_total | 1,718 | 454 | -3.3% | -4.1% to -2.6% | 18% | 0 / 0 / 1,718 |
| low-major | moneyline | 160 | 160 | +0.3% | -0.8% to +1.5% | 51% | 51 / 58 / 51 |
| low-major | spread | 353 | 172 | +0.32 | -0.11 to +0.74 | 48% | 127 / 103 / 123 |
| low-major | total_points | 388 | 169 | -0.27 | -1.16 to +0.62 | 36% | 145 / 107 / 136 |
| low-major | alternate_spread | 3,525 | 177 | -1.3% | -2.6% to -0.0% | 37% | 0 / 0 / 3,525 |
| low-major | alternate_total_points | 3,937 | 175 | -3.0% | -4.5% to -1.6% | 18% | 0 / 0 / 3,937 |
| low-major | team_total | 539 | 169 | -3.2% | -4.4% to -2.0% | 14% | 0 / 0 / 539 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
