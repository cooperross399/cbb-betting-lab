# CBB closing-line alarm

As of 2026-12-23. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (780 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 425 | 424 | -0.3% | -0.9% to +0.3% | 54% | 239 / 110 / 78 |
| high-major | spread | 1,637 | 725 | +0.07 | -0.15 to +0.29 | 41% | 722 / 494 / 421 |
| high-major | total_points | 1,578 | 649 | -0.17 | -0.43 to +0.10 | 38% | 767 / 469 / 342 |
| high-major | alternate_spread | 17,295 | 765 | -1.8% | -2.4% to -1.1% | 36% | 0 / 0 / 17,295 |
| high-major | alternate_total_points | 15,670 | 671 | -2.7% | -3.3% to -2.2% | 19% | 0 / 0 / 15,670 |
| high-major | team_total | 2,565 | 745 | -3.0% | -3.6% to -2.5% | 21% | 0 / 0 / 2,565 |
| mid-major | moneyline | 678 | 677 | -0.1% | -0.5% to +0.3% | 48% | 342 / 188 / 148 |
| mid-major | spread | 1,753 | 784 | +0.19 | +0.01 to +0.37 | 45% | 856 / 485 / 412 |
| mid-major | total_points | 1,782 | 737 | -0.06 | -0.32 to +0.20 | 40% | 847 / 495 / 440 |
| mid-major | alternate_spread | 15,998 | 808 | -1.7% | -2.2% to -1.2% | 31% | 0 / 0 / 15,998 |
| mid-major | alternate_total_points | 17,410 | 742 | -2.7% | -3.2% to -2.1% | 20% | 0 / 0 / 17,410 |
| mid-major | team_total | 2,984 | 809 | -3.3% | -3.9% to -2.8% | 17% | 0 / 0 / 2,984 |
| low-major | moneyline | 349 | 349 | -0.1% | -0.7% to +0.6% | 46% | 140 / 102 / 107 |
| low-major | spread | 763 | 366 | +0.23 | -0.03 to +0.50 | 44% | 330 / 201 / 232 |
| low-major | total_points | 860 | 367 | -0.14 | -0.62 to +0.34 | 41% | 384 / 234 / 242 |
| low-major | alternate_spread | 7,296 | 381 | -1.6% | -2.4% to -0.8% | 33% | 0 / 0 / 7,296 |
| low-major | alternate_total_points | 8,680 | 372 | -2.7% | -3.6% to -1.9% | 21% | 0 / 0 / 8,680 |
| low-major | team_total | 1,215 | 376 | -3.2% | -3.9% to -2.4% | 16% | 0 / 0 / 1,215 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
