# CBB closing-line alarm

As of 2026-12-12. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (601 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 360 | 360 | -0.3% | -0.9% to +0.3% | 58% | 190 / 104 / 68 |
| high-major | spread | 1,283 | 568 | +0.04 | -0.24 to +0.31 | 41% | 506 / 431 / 346 |
| high-major | total_points | 1,241 | 506 | -0.22 | -0.53 to +0.09 | 36% | 547 / 406 / 288 |
| high-major | alternate_spread | 13,962 | 591 | -2.0% | -2.8% to -1.2% | 35% | 0 / 0 / 13,962 |
| high-major | alternate_total_points | 12,273 | 527 | -2.8% | -3.4% to -2.2% | 19% | 0 / 0 / 12,273 |
| high-major | team_total | 2,141 | 587 | -3.0% | -3.7% to -2.4% | 21% | 0 / 0 / 2,141 |
| mid-major | moneyline | 550 | 549 | -0.0% | -0.5% to +0.4% | 51% | 255 / 166 / 129 |
| mid-major | spread | 1,397 | 623 | +0.20 | -0.00 to +0.41 | 46% | 630 / 428 / 339 |
| mid-major | total_points | 1,432 | 590 | -0.07 | -0.38 to +0.23 | 40% | 632 / 417 / 383 |
| mid-major | alternate_spread | 12,953 | 639 | -1.7% | -2.3% to -1.0% | 32% | 0 / 0 / 12,953 |
| mid-major | alternate_total_points | 14,233 | 597 | -2.7% | -3.4% to -2.1% | 20% | 0 / 0 / 14,233 |
| mid-major | team_total | 2,582 | 642 | -3.3% | -3.9% to -2.7% | 18% | 0 / 0 / 2,582 |
| low-major | moneyline | 277 | 277 | -0.1% | -0.8% to +0.7% | 47% | 108 / 89 / 80 |
| low-major | spread | 601 | 289 | +0.24 | -0.05 to +0.54 | 45% | 254 / 167 / 180 |
| low-major | total_points | 676 | 290 | -0.10 | -0.67 to +0.47 | 42% | 274 / 193 / 209 |
| low-major | alternate_spread | 5,939 | 299 | -1.6% | -2.4% to -0.7% | 33% | 0 / 0 / 5,939 |
| low-major | alternate_total_points | 7,064 | 295 | -2.7% | -3.6% to -1.7% | 21% | 0 / 0 / 7,064 |
| low-major | team_total | 1,047 | 295 | -3.1% | -3.9% to -2.3% | 15% | 0 / 0 / 1,047 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
