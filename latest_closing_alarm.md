# CBB closing-line alarm

As of 2026-12-04. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (485 capture(s) read). Intervals are clustered by game and corrected across 236 cumulative hypotheses (x1.8901). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 288 | 288 | -0.1% | -0.7% to +0.6% | 63% | 165 / 73 / 52 |
| high-major | spread | 1,034 | 449 | +0.02 | -0.30 to +0.34 | 41% | 390 / 344 / 300 |
| high-major | total_points | 988 | 399 | -0.24 | -0.60 to +0.12 | 36% | 444 / 305 / 239 |
| high-major | alternate_spread | 11,046 | 466 | -2.1% | -3.0% to -1.2% | 35% | 0 / 0 / 11,046 |
| high-major | alternate_total_points | 9,627 | 417 | -2.8% | -3.5% to -2.0% | 19% | 0 / 0 / 9,627 |
| high-major | team_total | 1,651 | 461 | -2.9% | -3.7% to -2.2% | 22% | 0 / 0 / 1,651 |
| mid-major | moneyline | 429 | 428 | +0.0% | -0.5% to +0.5% | 54% | 189 / 130 / 110 |
| mid-major | spread | 1,085 | 479 | +0.23 | -0.01 to +0.47 | 48% | 480 / 331 / 274 |
| mid-major | total_points | 1,128 | 459 | -0.15 | -0.51 to +0.21 | 39% | 488 / 315 / 325 |
| mid-major | alternate_spread | 10,011 | 492 | -1.6% | -2.3% to -0.9% | 34% | 0 / 0 / 10,011 |
| mid-major | alternate_total_points | 11,129 | 464 | -2.9% | -3.6% to -2.1% | 19% | 0 / 0 / 11,129 |
| mid-major | team_total | 1,914 | 491 | -3.3% | -4.0% to -2.6% | 18% | 0 / 0 / 1,914 |
| low-major | moneyline | 184 | 184 | +0.2% | -0.9% to +1.2% | 49% | 63 / 66 / 55 |
| low-major | spread | 398 | 196 | +0.31 | -0.08 to +0.69 | 47% | 153 / 112 / 133 |
| low-major | total_points | 455 | 196 | -0.20 | -0.98 to +0.58 | 38% | 181 / 125 / 149 |
| low-major | alternate_spread | 3,943 | 202 | -1.4% | -2.6% to -0.2% | 35% | 0 / 0 / 3,943 |
| low-major | alternate_total_points | 4,632 | 201 | -2.9% | -4.2% to -1.6% | 19% | 0 / 0 / 4,632 |
| low-major | team_total | 646 | 195 | -3.3% | -4.4% to -2.2% | 14% | 0 / 0 / 646 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
