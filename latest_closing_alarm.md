# CBB closing-line alarm

As of 2026-12-24. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (791 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 427 | 426 | -0.3% | -0.9% to +0.3% | 55% | 239 / 112 / 78 |
| high-major | spread | 1,643 | 728 | +0.07 | -0.15 to +0.29 | 41% | 725 / 495 / 423 |
| high-major | total_points | 1,585 | 652 | -0.17 | -0.43 to +0.10 | 38% | 771 / 470 / 344 |
| high-major | alternate_spread | 17,371 | 768 | -1.8% | -2.4% to -1.1% | 36% | 0 / 0 / 17,371 |
| high-major | alternate_total_points | 15,757 | 674 | -2.8% | -3.3% to -2.2% | 19% | 0 / 0 / 15,757 |
| high-major | team_total | 2,590 | 749 | -3.0% | -3.6% to -2.5% | 21% | 0 / 0 / 2,590 |
| mid-major | moneyline | 682 | 681 | -0.1% | -0.5% to +0.3% | 48% | 345 / 189 / 148 |
| mid-major | spread | 1,760 | 788 | +0.19 | +0.01 to +0.37 | 45% | 859 / 486 / 415 |
| mid-major | total_points | 1,789 | 740 | -0.06 | -0.32 to +0.20 | 40% | 851 / 496 / 442 |
| mid-major | alternate_spread | 16,081 | 812 | -1.7% | -2.2% to -1.2% | 32% | 0 / 0 / 16,081 |
| mid-major | alternate_total_points | 17,505 | 745 | -2.7% | -3.2% to -2.1% | 20% | 0 / 0 / 17,505 |
| mid-major | team_total | 3,013 | 813 | -3.3% | -3.9% to -2.8% | 17% | 0 / 0 / 3,013 |
| low-major | moneyline | 350 | 350 | -0.1% | -0.7% to +0.6% | 46% | 140 / 103 / 107 |
| low-major | spread | 766 | 367 | +0.24 | -0.02 to +0.51 | 44% | 330 / 204 / 232 |
| low-major | total_points | 860 | 367 | -0.14 | -0.62 to +0.34 | 41% | 384 / 234 / 242 |
| low-major | alternate_spread | 7,326 | 382 | -1.5% | -2.3% to -0.8% | 33% | 0 / 0 / 7,326 |
| low-major | alternate_total_points | 8,680 | 372 | -2.7% | -3.6% to -1.9% | 21% | 0 / 0 / 8,680 |
| low-major | team_total | 1,227 | 377 | -3.1% | -3.9% to -2.3% | 16% | 0 / 0 / 1,227 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
