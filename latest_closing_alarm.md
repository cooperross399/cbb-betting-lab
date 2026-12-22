# CBB closing-line alarm

As of 2026-12-22. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (766 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 417 | 416 | -0.3% | -0.9% to +0.3% | 55% | 231 / 110 / 78 |
| high-major | spread | 1,576 | 697 | +0.06 | -0.17 to +0.29 | 41% | 682 / 486 / 408 |
| high-major | total_points | 1,533 | 626 | -0.17 | -0.44 to +0.11 | 37% | 743 / 461 / 329 |
| high-major | alternate_spread | 16,614 | 732 | -1.8% | -2.5% to -1.2% | 36% | 0 / 0 / 16,614 |
| high-major | alternate_total_points | 15,183 | 647 | -2.7% | -3.3% to -2.2% | 19% | 0 / 0 / 15,183 |
| high-major | team_total | 2,466 | 716 | -3.0% | -3.6% to -2.5% | 21% | 0 / 0 / 2,466 |
| mid-major | moneyline | 660 | 659 | -0.1% | -0.5% to +0.3% | 48% | 331 / 185 / 144 |
| mid-major | spread | 1,704 | 760 | +0.19 | +0.01 to +0.37 | 45% | 835 / 471 / 398 |
| mid-major | total_points | 1,725 | 713 | -0.07 | -0.34 to +0.19 | 40% | 815 / 484 / 426 |
| mid-major | alternate_spread | 15,560 | 780 | -1.7% | -2.3% to -1.2% | 31% | 0 / 0 / 15,560 |
| mid-major | alternate_total_points | 16,836 | 718 | -2.7% | -3.3% to -2.1% | 20% | 0 / 0 / 16,836 |
| mid-major | team_total | 2,917 | 782 | -3.3% | -3.9% to -2.8% | 17% | 0 / 0 / 2,917 |
| low-major | moneyline | 343 | 343 | -0.1% | -0.7% to +0.6% | 46% | 136 / 102 / 105 |
| low-major | spread | 753 | 361 | +0.23 | -0.03 to +0.50 | 44% | 327 / 199 / 227 |
| low-major | total_points | 841 | 359 | -0.14 | -0.63 to +0.35 | 41% | 373 / 229 / 239 |
| low-major | alternate_spread | 7,216 | 375 | -1.6% | -2.4% to -0.8% | 32% | 0 / 0 / 7,216 |
| low-major | alternate_total_points | 8,525 | 365 | -2.7% | -3.6% to -1.8% | 20% | 0 / 0 / 8,525 |
| low-major | team_total | 1,192 | 369 | -3.2% | -3.9% to -2.4% | 15% | 0 / 0 / 1,192 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
