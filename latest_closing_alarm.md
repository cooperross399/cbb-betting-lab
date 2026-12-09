# CBB closing-line alarm

As of 2026-12-09. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (560 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 337 | 337 | -0.2% | -0.8% to +0.4% | 59% | 184 / 91 / 64 |
| high-major | spread | 1,220 | 536 | +0.03 | -0.25 to +0.31 | 41% | 478 / 408 / 334 |
| high-major | total_points | 1,162 | 476 | -0.22 | -0.54 to +0.11 | 36% | 523 / 365 / 274 |
| high-major | alternate_spread | 13,192 | 558 | -2.0% | -2.8% to -1.2% | 35% | 0 / 0 / 13,192 |
| high-major | alternate_total_points | 11,371 | 496 | -2.8% | -3.4% to -2.1% | 19% | 0 / 0 / 11,371 |
| high-major | team_total | 1,996 | 553 | -3.0% | -3.6% to -2.3% | 21% | 0 / 0 / 1,996 |
| mid-major | moneyline | 505 | 504 | -0.1% | -0.5% to +0.4% | 51% | 230 / 152 / 123 |
| mid-major | spread | 1,280 | 568 | +0.21 | +0.00 to +0.42 | 47% | 567 / 388 / 325 |
| mid-major | total_points | 1,331 | 544 | -0.12 | -0.44 to +0.19 | 40% | 591 / 371 / 369 |
| mid-major | alternate_spread | 11,778 | 584 | -1.6% | -2.3% to -1.0% | 32% | 0 / 0 / 11,778 |
| mid-major | alternate_total_points | 13,237 | 549 | -2.8% | -3.5% to -2.1% | 20% | 0 / 0 / 13,237 |
| mid-major | team_total | 2,316 | 584 | -3.3% | -4.0% to -2.7% | 18% | 0 / 0 / 2,316 |
| low-major | moneyline | 252 | 252 | -0.0% | -0.8% to +0.8% | 47% | 96 / 81 / 75 |
| low-major | spread | 551 | 264 | +0.23 | -0.08 to +0.54 | 45% | 232 / 149 / 170 |
| low-major | total_points | 610 | 266 | -0.09 | -0.70 to +0.52 | 41% | 249 / 167 / 194 |
| low-major | alternate_spread | 5,344 | 273 | -1.6% | -2.5% to -0.6% | 33% | 0 / 0 / 5,344 |
| low-major | alternate_total_points | 6,338 | 270 | -2.6% | -3.7% to -1.6% | 21% | 0 / 0 / 6,338 |
| low-major | team_total | 938 | 269 | -3.1% | -4.0% to -2.3% | 15% | 0 / 0 / 938 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
