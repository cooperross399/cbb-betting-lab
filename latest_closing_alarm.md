# CBB closing-line alarm

As of 2027-01-01. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (892 capture(s) read). Intervals are clustered by game and corrected across 254 cumulative hypotheses (x1.8995). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 445 | 444 | -0.3% | -0.9% to +0.3% | 55% | 249 / 112 / 86 |
| high-major | spread | 1,746 | 773 | +0.06 | -0.15 to +0.27 | 41% | 762 / 525 / 459 |
| high-major | total_points | 1,685 | 698 | -0.18 | -0.43 to +0.08 | 37% | 821 / 496 / 368 |
| high-major | alternate_spread | 18,412 | 815 | -1.8% | -2.4% to -1.2% | 36% | 0 / 0 / 18,412 |
| high-major | alternate_total_points | 16,745 | 719 | -2.8% | -3.3% to -2.3% | 19% | 0 / 0 / 16,745 |
| high-major | team_total | 2,716 | 794 | -3.0% | -3.6% to -2.5% | 20% | 0 / 0 / 2,716 |
| mid-major | moneyline | 720 | 719 | -0.2% | -0.6% to +0.2% | 47% | 360 / 203 / 157 |
| mid-major | spread | 1,857 | 832 | +0.18 | +0.01 to +0.35 | 45% | 897 / 513 / 447 |
| mid-major | total_points | 1,899 | 779 | -0.06 | -0.31 to +0.19 | 41% | 897 / 522 / 480 |
| mid-major | alternate_spread | 16,896 | 856 | -1.8% | -2.3% to -1.2% | 31% | 0 / 0 / 16,896 |
| mid-major | alternate_total_points | 18,375 | 783 | -2.7% | -3.2% to -2.1% | 20% | 0 / 0 / 18,375 |
| mid-major | team_total | 3,090 | 855 | -3.4% | -3.9% to -2.8% | 17% | 0 / 0 / 3,090 |
| low-major | moneyline | 383 | 383 | -0.1% | -0.7% to +0.5% | 46% | 154 / 108 / 121 |
| low-major | spread | 836 | 398 | +0.25 | +0.00 to +0.50 | 44% | 358 / 221 / 257 |
| low-major | total_points | 965 | 404 | -0.12 | -0.56 to +0.32 | 41% | 428 / 258 / 279 |
| low-major | alternate_spread | 7,845 | 417 | -1.5% | -2.3% to -0.8% | 33% | 0 / 0 / 7,845 |
| low-major | alternate_total_points | 9,550 | 410 | -2.7% | -3.5% to -1.9% | 21% | 0 / 0 / 9,550 |
| low-major | team_total | 1,312 | 415 | -3.1% | -3.8% to -2.3% | 17% | 0 / 0 / 1,312 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
