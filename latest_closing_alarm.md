# CBB closing-line alarm

As of 2026-12-18. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (705 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 388 | 388 | -0.3% | -0.9% to +0.3% | 57% | 212 / 108 / 70 |
| high-major | spread | 1,461 | 642 | +0.04 | -0.20 to +0.29 | 41% | 635 / 459 / 367 |
| high-major | total_points | 1,406 | 574 | -0.19 | -0.48 to +0.09 | 37% | 684 / 425 / 297 |
| high-major | alternate_spread | 15,466 | 672 | -1.9% | -2.6% to -1.2% | 35% | 0 / 0 / 15,466 |
| high-major | alternate_total_points | 13,833 | 596 | -2.8% | -3.4% to -2.2% | 19% | 0 / 0 / 13,833 |
| high-major | team_total | 2,320 | 660 | -3.1% | -3.7% to -2.5% | 21% | 0 / 0 / 2,320 |
| mid-major | moneyline | 609 | 608 | -0.0% | -0.5% to +0.4% | 50% | 304 / 173 / 132 |
| mid-major | spread | 1,568 | 699 | +0.20 | +0.01 to +0.39 | 46% | 778 / 445 / 345 |
| mid-major | total_points | 1,593 | 657 | -0.09 | -0.37 to +0.19 | 40% | 760 / 438 / 395 |
| mid-major | alternate_spread | 14,364 | 717 | -1.7% | -2.2% to -1.1% | 32% | 0 / 0 / 14,364 |
| mid-major | alternate_total_points | 15,708 | 664 | -2.7% | -3.3% to -2.1% | 20% | 0 / 0 / 15,708 |
| mid-major | team_total | 2,741 | 720 | -3.3% | -3.9% to -2.8% | 18% | 0 / 0 / 2,741 |
| low-major | moneyline | 303 | 303 | -0.0% | -0.8% to +0.7% | 47% | 125 / 93 / 85 |
| low-major | spread | 658 | 318 | +0.27 | -0.02 to +0.56 | 45% | 288 / 180 / 190 |
| low-major | total_points | 764 | 326 | -0.14 | -0.66 to +0.39 | 41% | 341 / 208 / 215 |
| low-major | alternate_spread | 6,398 | 331 | -1.5% | -2.3% to -0.7% | 34% | 0 / 0 / 6,398 |
| low-major | alternate_total_points | 7,793 | 331 | -2.7% | -3.6% to -1.8% | 21% | 0 / 0 / 7,793 |
| low-major | team_total | 1,130 | 331 | -3.1% | -3.9% to -2.3% | 15% | 0 / 0 / 1,130 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
