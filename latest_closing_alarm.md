# CBB closing-line alarm

As of 2026-12-20. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (731 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 411 | 410 | -0.3% | -0.9% to +0.3% | 55% | 227 / 110 / 76 |
| high-major | spread | 1,531 | 674 | +0.06 | -0.18 to +0.29 | 41% | 665 / 474 / 392 |
| high-major | total_points | 1,467 | 601 | -0.17 | -0.45 to +0.11 | 37% | 713 / 444 / 310 |
| high-major | alternate_spread | 16,106 | 705 | -1.9% | -2.5% to -1.2% | 35% | 0 / 0 / 16,106 |
| high-major | alternate_total_points | 14,571 | 622 | -2.7% | -3.3% to -2.2% | 19% | 0 / 0 / 14,571 |
| high-major | team_total | 2,416 | 692 | -3.0% | -3.6% to -2.4% | 21% | 0 / 0 / 2,416 |
| mid-major | moneyline | 638 | 637 | -0.1% | -0.5% to +0.3% | 48% | 319 / 181 / 138 |
| mid-major | spread | 1,656 | 737 | +0.19 | +0.00 to +0.37 | 45% | 816 / 459 / 381 |
| mid-major | total_points | 1,680 | 692 | -0.08 | -0.35 to +0.19 | 40% | 790 / 471 / 419 |
| mid-major | alternate_spread | 15,080 | 755 | -1.7% | -2.3% to -1.1% | 31% | 0 / 0 / 15,080 |
| mid-major | alternate_total_points | 16,458 | 698 | -2.7% | -3.3% to -2.1% | 20% | 0 / 0 / 16,458 |
| mid-major | team_total | 2,852 | 759 | -3.3% | -3.9% to -2.8% | 17% | 0 / 0 / 2,852 |
| low-major | moneyline | 325 | 325 | -0.1% | -0.7% to +0.6% | 46% | 131 / 96 / 98 |
| low-major | spread | 707 | 342 | +0.25 | -0.02 to +0.52 | 44% | 309 / 187 / 211 |
| low-major | total_points | 809 | 346 | -0.15 | -0.66 to +0.35 | 41% | 360 / 218 / 231 |
| low-major | alternate_spread | 6,801 | 355 | -1.6% | -2.4% to -0.8% | 33% | 0 / 0 / 6,801 |
| low-major | alternate_total_points | 8,184 | 352 | -2.7% | -3.6% to -1.8% | 21% | 0 / 0 / 8,184 |
| low-major | team_total | 1,166 | 353 | -3.2% | -4.0% to -2.4% | 15% | 0 / 0 / 1,166 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
