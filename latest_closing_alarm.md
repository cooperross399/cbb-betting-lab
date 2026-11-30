# CBB closing-line alarm

As of 2026-11-30. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (427 capture(s) read). Intervals are clustered by game and corrected across 230 cumulative hypotheses (x1.8867). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 248 | 248 | -0.1% | -0.8% to +0.7% | 65% | 138 / 63 / 48 |
| high-major | spread | 889 | 383 | -0.05 | -0.41 to +0.30 | 40% | 320 / 302 / 267 |
| high-major | total_points | 855 | 342 | -0.28 | -0.68 to +0.13 | 35% | 374 / 271 / 210 |
| high-major | alternate_spread | 9,393 | 399 | -2.3% | -3.3% to -1.3% | 35% | 0 / 0 / 9,393 |
| high-major | alternate_total_points | 8,088 | 362 | -2.7% | -3.6% to -1.9% | 22% | 0 / 0 / 8,088 |
| high-major | team_total | 1,249 | 393 | -3.1% | -4.0% to -2.2% | 22% | 0 / 0 / 1,249 |
| mid-major | moneyline | 367 | 367 | -0.0% | -0.6% to +0.5% | 54% | 151 / 122 / 94 |
| mid-major | spread | 911 | 400 | +0.22 | -0.04 to +0.47 | 49% | 382 / 295 / 234 |
| mid-major | total_points | 957 | 391 | -0.19 | -0.59 to +0.22 | 38% | 402 / 268 / 287 |
| mid-major | alternate_spread | 8,322 | 409 | -1.7% | -2.5% to -1.0% | 34% | 0 / 0 / 8,322 |
| mid-major | alternate_total_points | 9,319 | 395 | -2.9% | -3.8% to -2.0% | 20% | 0 / 0 / 9,319 |
| mid-major | team_total | 1,357 | 409 | -3.4% | -4.2% to -2.6% | 19% | 0 / 0 / 1,357 |
| low-major | moneyline | 146 | 146 | +0.3% | -0.8% to +1.5% | 51% | 49 / 52 / 45 |
| low-major | spread | 326 | 157 | +0.35 | -0.09 to +0.79 | 48% | 115 / 100 / 111 |
| low-major | total_points | 354 | 156 | -0.27 | -1.24 to +0.69 | 36% | 131 / 102 / 121 |
| low-major | alternate_spread | 3,162 | 159 | -1.4% | -2.7% to +0.0% | 36% | 0 / 0 / 3,162 |
| low-major | alternate_total_points | 3,578 | 161 | -3.1% | -4.7% to -1.5% | 19% | 0 / 0 / 3,578 |
| low-major | team_total | 413 | 153 | -3.4% | -4.8% to -1.9% | 15% | 0 / 0 / 413 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
