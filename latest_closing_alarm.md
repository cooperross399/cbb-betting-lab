# CBB closing-line alarm

As of 2026-12-17. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (697 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 388 | 388 | -0.3% | -0.9% to +0.3% | 57% | 212 / 108 / 70 |
| high-major | spread | 1,450 | 637 | +0.03 | -0.21 to +0.28 | 40% | 632 / 457 / 361 |
| high-major | total_points | 1,396 | 569 | -0.20 | -0.49 to +0.09 | 37% | 676 / 424 / 296 |
| high-major | alternate_spread | 15,329 | 667 | -1.9% | -2.6% to -1.3% | 35% | 0 / 0 / 15,329 |
| high-major | alternate_total_points | 13,688 | 591 | -2.8% | -3.4% to -2.2% | 19% | 0 / 0 / 13,688 |
| high-major | team_total | 2,308 | 655 | -3.1% | -3.7% to -2.5% | 20% | 0 / 0 / 2,308 |
| mid-major | moneyline | 607 | 606 | -0.0% | -0.5% to +0.4% | 50% | 303 / 173 / 131 |
| mid-major | spread | 1,560 | 696 | +0.20 | +0.01 to +0.39 | 46% | 773 / 444 / 343 |
| mid-major | total_points | 1,587 | 655 | -0.09 | -0.37 to +0.19 | 40% | 757 / 438 / 392 |
| mid-major | alternate_spread | 14,305 | 713 | -1.7% | -2.2% to -1.1% | 32% | 0 / 0 / 14,305 |
| mid-major | alternate_total_points | 15,642 | 662 | -2.7% | -3.4% to -2.1% | 20% | 0 / 0 / 15,642 |
| mid-major | team_total | 2,733 | 715 | -3.3% | -3.9% to -2.8% | 17% | 0 / 0 / 2,733 |
| low-major | moneyline | 299 | 299 | -0.1% | -0.8% to +0.7% | 46% | 125 / 93 / 81 |
| low-major | spread | 646 | 314 | +0.25 | -0.03 to +0.54 | 44% | 285 / 175 / 186 |
| low-major | total_points | 755 | 323 | -0.15 | -0.68 to +0.37 | 41% | 337 / 206 / 212 |
| low-major | alternate_spread | 6,303 | 327 | -1.5% | -2.4% to -0.7% | 34% | 0 / 0 / 6,303 |
| low-major | alternate_total_points | 7,686 | 328 | -2.7% | -3.6% to -1.8% | 20% | 0 / 0 / 7,686 |
| low-major | team_total | 1,122 | 327 | -3.1% | -3.9% to -2.3% | 15% | 0 / 0 / 1,122 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
