# CBB closing-line alarm

As of 2026-12-16. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (676 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 384 | 384 | -0.3% | -0.9% to +0.3% | 58% | 208 / 108 / 70 |
| high-major | spread | 1,412 | 620 | +0.04 | -0.21 to +0.29 | 41% | 610 / 444 / 358 |
| high-major | total_points | 1,364 | 556 | -0.20 | -0.49 to +0.09 | 37% | 651 / 417 / 296 |
| high-major | alternate_spread | 14,990 | 648 | -1.9% | -2.7% to -1.2% | 35% | 0 / 0 / 14,990 |
| high-major | alternate_total_points | 13,356 | 579 | -2.8% | -3.4% to -2.2% | 19% | 0 / 0 / 13,356 |
| high-major | team_total | 2,257 | 641 | -3.1% | -3.7% to -2.4% | 20% | 0 / 0 / 2,257 |
| mid-major | moneyline | 595 | 594 | -0.0% | -0.5% to +0.4% | 50% | 295 / 170 / 130 |
| mid-major | spread | 1,534 | 683 | +0.20 | +0.01 to +0.39 | 46% | 752 / 440 / 342 |
| mid-major | total_points | 1,559 | 640 | -0.09 | -0.38 to +0.20 | 40% | 734 / 433 / 392 |
| mid-major | alternate_spread | 14,022 | 699 | -1.7% | -2.3% to -1.1% | 32% | 0 / 0 / 14,022 |
| mid-major | alternate_total_points | 15,357 | 648 | -2.7% | -3.4% to -2.1% | 20% | 0 / 0 / 15,357 |
| mid-major | team_total | 2,686 | 699 | -3.3% | -3.9% to -2.7% | 18% | 0 / 0 / 2,686 |
| low-major | moneyline | 298 | 298 | -0.1% | -0.8% to +0.7% | 46% | 125 / 92 / 81 |
| low-major | spread | 644 | 312 | +0.25 | -0.04 to +0.54 | 44% | 283 / 175 / 186 |
| low-major | total_points | 743 | 318 | -0.15 | -0.69 to +0.38 | 41% | 328 / 204 / 211 |
| low-major | alternate_spread | 6,287 | 324 | -1.5% | -2.4% to -0.7% | 33% | 0 / 0 / 6,287 |
| low-major | alternate_total_points | 7,616 | 323 | -2.7% | -3.6% to -1.8% | 21% | 0 / 0 / 7,616 |
| low-major | team_total | 1,116 | 323 | -3.1% | -3.9% to -2.3% | 15% | 0 / 0 / 1,116 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
