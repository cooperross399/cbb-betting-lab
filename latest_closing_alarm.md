# CBB closing-line alarm

As of 2026-12-13. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (625 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 380 | 380 | -0.3% | -0.9% to +0.3% | 58% | 206 / 107 / 69 |
| high-major | spread | 1,355 | 596 | +0.04 | -0.22 to +0.30 | 41% | 572 / 433 / 350 |
| high-major | total_points | 1,317 | 532 | -0.20 | -0.50 to +0.10 | 37% | 617 / 411 / 289 |
| high-major | alternate_spread | 14,476 | 619 | -2.0% | -2.7% to -1.3% | 35% | 0 / 0 / 14,476 |
| high-major | alternate_total_points | 12,863 | 554 | -2.8% | -3.3% to -2.2% | 19% | 0 / 0 / 12,863 |
| high-major | team_total | 2,186 | 615 | -3.0% | -3.6% to -2.4% | 20% | 0 / 0 / 2,186 |
| mid-major | moneyline | 579 | 578 | -0.0% | -0.5% to +0.4% | 51% | 283 / 167 / 129 |
| mid-major | spread | 1,483 | 660 | +0.19 | -0.01 to +0.39 | 46% | 710 / 432 / 341 |
| mid-major | total_points | 1,512 | 620 | -0.07 | -0.36 to +0.23 | 41% | 702 / 424 / 386 |
| mid-major | alternate_spread | 13,579 | 675 | -1.7% | -2.3% to -1.1% | 31% | 0 / 0 / 13,579 |
| mid-major | alternate_total_points | 14,858 | 628 | -2.7% | -3.3% to -2.1% | 20% | 0 / 0 / 14,858 |
| mid-major | team_total | 2,641 | 678 | -3.3% | -3.9% to -2.7% | 18% | 0 / 0 / 2,641 |
| low-major | moneyline | 287 | 287 | -0.1% | -0.8% to +0.7% | 46% | 115 / 91 / 81 |
| low-major | spread | 622 | 299 | +0.25 | -0.04 to +0.55 | 45% | 269 / 169 / 184 |
| low-major | total_points | 708 | 303 | -0.15 | -0.71 to +0.41 | 41% | 302 / 196 / 210 |
| low-major | alternate_spread | 6,082 | 310 | -1.6% | -2.4% to -0.7% | 33% | 0 / 0 / 6,082 |
| low-major | alternate_total_points | 7,279 | 308 | -2.7% | -3.7% to -1.8% | 21% | 0 / 0 / 7,279 |
| low-major | team_total | 1,079 | 308 | -3.1% | -4.0% to -2.3% | 15% | 0 / 0 / 1,079 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
