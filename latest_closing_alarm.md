# CBB closing-line alarm

As of 2026-12-08. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (545 capture(s) read). Intervals are clustered by game and corrected across 236 cumulative hypotheses (x1.8901). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 317 | 317 | -0.2% | -0.8% to +0.4% | 61% | 175 / 88 / 56 |
| high-major | spread | 1,124 | 494 | +0.01 | -0.29 to +0.30 | 40% | 430 / 381 / 313 |
| high-major | total_points | 1,079 | 438 | -0.23 | -0.56 to +0.11 | 36% | 484 / 340 / 255 |
| high-major | alternate_spread | 12,120 | 513 | -2.1% | -3.0% to -1.3% | 34% | 0 / 0 / 12,120 |
| high-major | alternate_total_points | 10,415 | 456 | -2.8% | -3.4% to -2.1% | 19% | 0 / 0 / 10,415 |
| high-major | team_total | 1,824 | 509 | -3.0% | -3.7% to -2.3% | 21% | 0 / 0 / 1,824 |
| mid-major | moneyline | 472 | 471 | -0.0% | -0.5% to +0.5% | 52% | 210 / 144 / 118 |
| mid-major | spread | 1,188 | 529 | +0.21 | -0.01 to +0.44 | 47% | 525 / 365 / 298 |
| mid-major | total_points | 1,250 | 511 | -0.11 | -0.44 to +0.22 | 40% | 551 / 351 / 348 |
| mid-major | alternate_spread | 10,889 | 544 | -1.6% | -2.3% to -1.0% | 33% | 0 / 0 / 10,889 |
| mid-major | alternate_total_points | 12,368 | 516 | -2.8% | -3.5% to -2.1% | 20% | 0 / 0 / 12,368 |
| mid-major | team_total | 2,053 | 545 | -3.3% | -4.0% to -2.6% | 18% | 0 / 0 / 2,053 |
| low-major | moneyline | 230 | 230 | +0.0% | -0.8% to +0.9% | 47% | 87 / 75 / 68 |
| low-major | spread | 500 | 244 | +0.24 | -0.09 to +0.56 | 45% | 204 / 139 / 157 |
| low-major | total_points | 551 | 242 | -0.11 | -0.77 to +0.55 | 40% | 225 / 151 / 175 |
| low-major | alternate_spread | 4,867 | 251 | -1.6% | -2.7% to -0.6% | 32% | 0 / 0 / 4,867 |
| low-major | alternate_total_points | 5,639 | 246 | -2.7% | -3.8% to -1.6% | 21% | 0 / 0 / 5,639 |
| low-major | team_total | 747 | 246 | -3.3% | -4.3% to -2.3% | 15% | 0 / 0 / 747 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
