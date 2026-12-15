# CBB closing-line alarm

As of 2026-12-15. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (661 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 382 | 382 | -0.3% | -0.9% to +0.3% | 58% | 207 / 107 / 70 |
| high-major | spread | 1,378 | 606 | +0.05 | -0.21 to +0.30 | 41% | 579 / 443 / 356 |
| high-major | total_points | 1,338 | 542 | -0.20 | -0.50 to +0.10 | 37% | 627 / 416 / 295 |
| high-major | alternate_spread | 14,698 | 632 | -2.0% | -2.7% to -1.2% | 35% | 0 / 0 / 14,698 |
| high-major | alternate_total_points | 13,125 | 564 | -2.8% | -3.4% to -2.2% | 19% | 0 / 0 / 13,125 |
| high-major | team_total | 2,233 | 626 | -3.1% | -3.7% to -2.4% | 21% | 0 / 0 / 2,233 |
| mid-major | moneyline | 590 | 589 | -0.0% | -0.5% to +0.4% | 50% | 291 / 169 / 130 |
| mid-major | spread | 1,507 | 672 | +0.19 | -0.00 to +0.39 | 46% | 728 / 437 / 342 |
| mid-major | total_points | 1,533 | 630 | -0.08 | -0.36 to +0.21 | 40% | 712 / 432 / 389 |
| mid-major | alternate_spread | 13,802 | 688 | -1.7% | -2.3% to -1.1% | 32% | 0 / 0 / 13,802 |
| mid-major | alternate_total_points | 15,103 | 638 | -2.7% | -3.3% to -2.1% | 20% | 0 / 0 / 15,103 |
| mid-major | team_total | 2,673 | 689 | -3.3% | -3.9% to -2.7% | 18% | 0 / 0 / 2,673 |
| low-major | moneyline | 296 | 296 | -0.1% | -0.8% to +0.6% | 46% | 123 / 92 / 81 |
| low-major | spread | 638 | 308 | +0.24 | -0.05 to +0.53 | 44% | 278 / 174 / 186 |
| low-major | total_points | 727 | 312 | -0.15 | -0.70 to +0.39 | 41% | 315 / 201 / 211 |
| low-major | alternate_spread | 6,232 | 319 | -1.6% | -2.4% to -0.7% | 33% | 0 / 0 / 6,232 |
| low-major | alternate_total_points | 7,472 | 317 | -2.7% | -3.6% to -1.8% | 21% | 0 / 0 / 7,472 |
| low-major | team_total | 1,108 | 318 | -3.1% | -3.9% to -2.3% | 15% | 0 / 0 / 1,108 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
