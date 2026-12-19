# CBB closing-line alarm

As of 2026-12-19. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (718 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 391 | 391 | -0.3% | -0.9% to +0.3% | 57% | 214 / 108 / 71 |
| high-major | spread | 1,476 | 648 | +0.05 | -0.20 to +0.29 | 41% | 641 / 461 / 374 |
| high-major | total_points | 1,416 | 579 | -0.19 | -0.48 to +0.09 | 37% | 691 / 425 / 300 |
| high-major | alternate_spread | 15,603 | 679 | -1.9% | -2.6% to -1.2% | 35% | 0 / 0 / 15,603 |
| high-major | alternate_total_points | 13,962 | 600 | -2.8% | -3.4% to -2.2% | 19% | 0 / 0 / 13,962 |
| high-major | team_total | 2,332 | 666 | -3.1% | -3.7% to -2.5% | 20% | 0 / 0 / 2,332 |
| mid-major | moneyline | 620 | 619 | -0.1% | -0.5% to +0.4% | 49% | 311 / 175 / 134 |
| mid-major | spread | 1,599 | 713 | +0.19 | +0.00 to +0.38 | 45% | 794 / 450 / 355 |
| mid-major | total_points | 1,618 | 669 | -0.08 | -0.36 to +0.20 | 40% | 769 / 448 / 401 |
| mid-major | alternate_spread | 14,625 | 730 | -1.7% | -2.3% to -1.1% | 31% | 0 / 0 / 14,625 |
| mid-major | alternate_total_points | 15,920 | 677 | -2.7% | -3.3% to -2.1% | 20% | 0 / 0 / 15,920 |
| mid-major | team_total | 2,767 | 734 | -3.3% | -3.9% to -2.8% | 17% | 0 / 0 / 2,767 |
| low-major | moneyline | 306 | 306 | -0.0% | -0.8% to +0.7% | 46% | 126 / 93 / 87 |
| low-major | spread | 667 | 322 | +0.27 | -0.02 to +0.55 | 45% | 292 / 180 / 195 |
| low-major | total_points | 779 | 331 | -0.15 | -0.67 to +0.36 | 41% | 350 / 211 / 218 |
| low-major | alternate_spread | 6,465 | 336 | -1.5% | -2.4% to -0.7% | 34% | 0 / 0 / 6,465 |
| low-major | alternate_total_points | 7,935 | 337 | -2.7% | -3.7% to -1.8% | 21% | 0 / 0 / 7,935 |
| low-major | team_total | 1,141 | 336 | -3.2% | -4.0% to -2.4% | 15% | 0 / 0 / 1,141 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
