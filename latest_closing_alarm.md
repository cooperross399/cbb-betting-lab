# CBB closing-line alarm

As of 2026-12-21. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (744 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 415 | 414 | -0.3% | -0.9% to +0.3% | 55% | 230 / 110 / 77 |
| high-major | spread | 1,551 | 684 | +0.06 | -0.18 to +0.29 | 41% | 669 / 483 / 399 |
| high-major | total_points | 1,494 | 612 | -0.17 | -0.45 to +0.10 | 37% | 727 / 450 / 317 |
| high-major | alternate_spread | 16,332 | 717 | -1.9% | -2.5% to -1.2% | 35% | 0 / 0 / 16,332 |
| high-major | alternate_total_points | 14,838 | 632 | -2.7% | -3.3% to -2.2% | 19% | 0 / 0 / 14,838 |
| high-major | team_total | 2,433 | 703 | -3.0% | -3.6% to -2.5% | 21% | 0 / 0 / 2,433 |
| mid-major | moneyline | 645 | 644 | -0.1% | -0.5% to +0.3% | 49% | 324 / 182 / 139 |
| mid-major | spread | 1,673 | 746 | +0.20 | +0.01 to +0.38 | 45% | 823 / 463 / 387 |
| mid-major | total_points | 1,704 | 704 | -0.07 | -0.34 to +0.19 | 40% | 804 / 478 / 422 |
| mid-major | alternate_spread | 15,236 | 765 | -1.7% | -2.2% to -1.1% | 32% | 0 / 0 / 15,236 |
| mid-major | alternate_total_points | 16,596 | 709 | -2.7% | -3.3% to -2.1% | 20% | 0 / 0 / 16,596 |
| mid-major | team_total | 2,865 | 768 | -3.3% | -3.9% to -2.8% | 17% | 0 / 0 / 2,865 |
| low-major | moneyline | 332 | 332 | -0.1% | -0.7% to +0.6% | 46% | 132 / 98 / 102 |
| low-major | spread | 728 | 350 | +0.23 | -0.04 to +0.51 | 43% | 318 / 189 / 221 |
| low-major | total_points | 821 | 351 | -0.14 | -0.64 to +0.36 | 41% | 364 / 220 / 237 |
| low-major | alternate_spread | 6,978 | 363 | -1.6% | -2.4% to -0.8% | 32% | 0 / 0 / 6,978 |
| low-major | alternate_total_points | 8,300 | 357 | -2.7% | -3.6% to -1.8% | 21% | 0 / 0 / 8,300 |
| low-major | team_total | 1,176 | 360 | -3.2% | -3.9% to -2.4% | 15% | 0 / 0 / 1,176 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
