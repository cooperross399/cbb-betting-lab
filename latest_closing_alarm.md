# CBB closing-line alarm

As of 2026-12-02. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (456 capture(s) read). Intervals are clustered by game and corrected across 233 cumulative hypotheses (x1.8884). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 266 | 266 | -0.1% | -0.8% to +0.6% | 64% | 150 / 66 / 51 |
| high-major | spread | 945 | 410 | -0.04 | -0.37 to +0.30 | 40% | 344 / 313 / 288 |
| high-major | total_points | 919 | 368 | -0.25 | -0.63 to +0.13 | 36% | 401 / 293 / 225 |
| high-major | alternate_spread | 10,135 | 428 | -2.3% | -3.2% to -1.3% | 34% | 0 / 0 / 10,135 |
| high-major | alternate_total_points | 8,852 | 386 | -2.7% | -3.5% to -2.0% | 20% | 0 / 0 / 8,852 |
| high-major | team_total | 1,450 | 421 | -3.1% | -3.9% to -2.3% | 20% | 0 / 0 / 1,450 |
| mid-major | moneyline | 384 | 384 | -0.0% | -0.6% to +0.5% | 53% | 164 / 124 / 96 |
| mid-major | spread | 952 | 421 | +0.21 | -0.04 to +0.45 | 48% | 403 / 303 / 246 |
| mid-major | total_points | 1,013 | 413 | -0.17 | -0.56 to +0.22 | 39% | 427 / 279 / 307 |
| mid-major | alternate_spread | 8,792 | 431 | -1.7% | -2.5% to -1.0% | 33% | 0 / 0 / 8,792 |
| mid-major | alternate_total_points | 9,997 | 417 | -2.9% | -3.7% to -2.1% | 19% | 0 / 0 / 9,997 |
| mid-major | team_total | 1,574 | 432 | -3.4% | -4.1% to -2.7% | 17% | 0 / 0 / 1,574 |
| low-major | moneyline | 150 | 150 | +0.3% | -0.8% to +1.4% | 50% | 51 / 52 / 47 |
| low-major | spread | 336 | 162 | +0.35 | -0.08 to +0.78 | 48% | 122 / 101 / 113 |
| low-major | total_points | 367 | 160 | -0.26 | -1.20 to +0.67 | 37% | 139 / 104 / 124 |
| low-major | alternate_spread | 3,300 | 165 | -1.4% | -2.7% to -0.1% | 35% | 0 / 0 / 3,300 |
| low-major | alternate_total_points | 3,745 | 165 | -3.0% | -4.6% to -1.5% | 18% | 0 / 0 / 3,745 |
| low-major | team_total | 472 | 159 | -3.3% | -4.6% to -2.1% | 14% | 0 / 0 / 472 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
