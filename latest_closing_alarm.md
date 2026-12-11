# CBB closing-line alarm

As of 2026-12-11. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (583 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 358 | 358 | -0.3% | -0.9% to +0.4% | 58% | 188 / 104 / 68 |
| high-major | spread | 1,276 | 565 | +0.04 | -0.23 to +0.31 | 41% | 500 / 431 / 345 |
| high-major | total_points | 1,236 | 505 | -0.21 | -0.52 to +0.10 | 36% | 542 / 406 / 288 |
| high-major | alternate_spread | 13,891 | 588 | -2.0% | -2.8% to -1.2% | 35% | 0 / 0 / 13,891 |
| high-major | alternate_total_points | 12,239 | 525 | -2.8% | -3.4% to -2.2% | 19% | 0 / 0 / 12,239 |
| high-major | team_total | 2,136 | 585 | -3.0% | -3.7% to -2.4% | 21% | 0 / 0 / 2,136 |
| mid-major | moneyline | 544 | 543 | -0.0% | -0.5% to +0.5% | 51% | 250 / 165 / 129 |
| mid-major | spread | 1,378 | 615 | +0.21 | -0.00 to +0.41 | 46% | 613 / 426 / 339 |
| mid-major | total_points | 1,420 | 584 | -0.09 | -0.39 to +0.21 | 40% | 621 / 417 / 382 |
| mid-major | alternate_spread | 12,841 | 632 | -1.7% | -2.3% to -1.0% | 32% | 0 / 0 / 12,841 |
| mid-major | alternate_total_points | 14,176 | 591 | -2.7% | -3.4% to -2.1% | 20% | 0 / 0 / 14,176 |
| mid-major | team_total | 2,572 | 635 | -3.3% | -3.9% to -2.7% | 18% | 0 / 0 / 2,572 |
| low-major | moneyline | 275 | 275 | -0.1% | -0.8% to +0.7% | 47% | 106 / 89 / 80 |
| low-major | spread | 595 | 287 | +0.24 | -0.06 to +0.54 | 45% | 248 / 167 / 180 |
| low-major | total_points | 669 | 288 | -0.10 | -0.68 to +0.47 | 41% | 269 / 191 / 209 |
| low-major | alternate_spread | 5,886 | 297 | -1.6% | -2.5% to -0.7% | 33% | 0 / 0 / 5,886 |
| low-major | alternate_total_points | 7,011 | 293 | -2.7% | -3.7% to -1.7% | 21% | 0 / 0 / 7,011 |
| low-major | team_total | 1,044 | 293 | -3.1% | -4.0% to -2.3% | 15% | 0 / 0 / 1,044 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
