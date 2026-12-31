# CBB closing-line alarm

As of 2026-12-31. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (879 capture(s) read). Intervals are clustered by game and corrected across 251 cumulative hypotheses (x1.8980). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 443 | 442 | -0.3% | -0.9% to +0.3% | 55% | 247 / 112 / 86 |
| high-major | spread | 1,742 | 771 | +0.06 | -0.15 to +0.27 | 41% | 761 / 524 / 457 |
| high-major | total_points | 1,679 | 696 | -0.18 | -0.43 to +0.08 | 37% | 819 / 495 / 365 |
| high-major | alternate_spread | 18,355 | 813 | -1.8% | -2.4% to -1.2% | 36% | 0 / 0 / 18,355 |
| high-major | alternate_total_points | 16,712 | 717 | -2.8% | -3.3% to -2.3% | 19% | 0 / 0 / 16,712 |
| high-major | team_total | 2,711 | 792 | -3.0% | -3.6% to -2.5% | 20% | 0 / 0 / 2,711 |
| mid-major | moneyline | 705 | 704 | -0.1% | -0.5% to +0.3% | 48% | 355 / 198 / 152 |
| mid-major | spread | 1,813 | 814 | +0.19 | +0.01 to +0.36 | 45% | 881 / 502 / 430 |
| mid-major | total_points | 1,847 | 762 | -0.06 | -0.32 to +0.19 | 41% | 877 / 510 / 460 |
| mid-major | alternate_spread | 16,485 | 837 | -1.7% | -2.2% to -1.2% | 31% | 0 / 0 / 16,485 |
| mid-major | alternate_total_points | 17,974 | 766 | -2.7% | -3.2% to -2.1% | 20% | 0 / 0 / 17,974 |
| mid-major | team_total | 3,065 | 838 | -3.4% | -3.9% to -2.8% | 17% | 0 / 0 / 3,065 |
| low-major | moneyline | 368 | 368 | -0.0% | -0.7% to +0.6% | 47% | 146 / 107 / 115 |
| low-major | spread | 801 | 384 | +0.25 | -0.01 to +0.50 | 44% | 344 / 211 / 246 |
| low-major | total_points | 919 | 387 | -0.11 | -0.56 to +0.35 | 41% | 414 / 245 / 260 |
| low-major | alternate_spread | 7,607 | 403 | -1.5% | -2.3% to -0.8% | 33% | 0 / 0 / 7,607 |
| low-major | alternate_total_points | 9,192 | 393 | -2.7% | -3.5% to -1.8% | 21% | 0 / 0 / 9,192 |
| low-major | team_total | 1,280 | 399 | -3.0% | -3.8% to -2.3% | 17% | 0 / 0 / 1,280 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
