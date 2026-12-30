# CBB closing-line alarm

As of 2026-12-30. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (866 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 433 | 432 | -0.3% | -0.9% to +0.3% | 55% | 242 / 112 / 81 |
| high-major | spread | 1,715 | 760 | +0.06 | -0.15 to +0.28 | 41% | 748 / 517 / 450 |
| high-major | total_points | 1,657 | 686 | -0.18 | -0.44 to +0.08 | 37% | 808 / 492 / 357 |
| high-major | alternate_spread | 18,013 | 801 | -1.8% | -2.4% to -1.1% | 36% | 0 / 0 / 18,013 |
| high-major | alternate_total_points | 16,466 | 708 | -2.8% | -3.3% to -2.3% | 19% | 0 / 0 / 16,466 |
| high-major | team_total | 2,664 | 780 | -3.0% | -3.6% to -2.5% | 21% | 0 / 0 / 2,664 |
| mid-major | moneyline | 694 | 693 | -0.1% | -0.6% to +0.3% | 47% | 350 / 194 / 150 |
| mid-major | spread | 1,783 | 802 | +0.19 | +0.01 to +0.36 | 45% | 871 / 492 / 420 |
| mid-major | total_points | 1,819 | 752 | -0.06 | -0.32 to +0.20 | 41% | 865 / 504 / 450 |
| mid-major | alternate_spread | 16,288 | 825 | -1.7% | -2.2% to -1.2% | 31% | 0 / 0 / 16,288 |
| mid-major | alternate_total_points | 17,763 | 756 | -2.7% | -3.2% to -2.1% | 20% | 0 / 0 / 17,763 |
| mid-major | team_total | 3,038 | 826 | -3.3% | -3.9% to -2.8% | 17% | 0 / 0 / 3,038 |
| low-major | moneyline | 355 | 355 | -0.1% | -0.7% to +0.6% | 46% | 140 / 103 / 112 |
| low-major | spread | 778 | 372 | +0.23 | -0.03 to +0.49 | 43% | 336 / 206 / 236 |
| low-major | total_points | 875 | 373 | -0.13 | -0.60 to +0.34 | 41% | 390 / 238 / 247 |
| low-major | alternate_spread | 7,412 | 389 | -1.6% | -2.3% to -0.8% | 33% | 0 / 0 / 7,412 |
| low-major | alternate_total_points | 8,835 | 379 | -2.7% | -3.5% to -1.8% | 21% | 0 / 0 / 8,835 |
| low-major | team_total | 1,246 | 383 | -3.1% | -3.9% to -2.3% | 17% | 0 / 0 / 1,246 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
