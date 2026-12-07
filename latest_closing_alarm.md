# CBB closing-line alarm

As of 2026-12-07. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (525 capture(s) read). Intervals are clustered by game and corrected across 236 cumulative hypotheses (x1.8901). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 316 | 316 | -0.2% | -0.8% to +0.4% | 61% | 175 / 87 / 56 |
| high-major | spread | 1,115 | 489 | +0.01 | -0.29 to +0.31 | 40% | 428 / 377 / 310 |
| high-major | total_points | 1,070 | 434 | -0.23 | -0.57 to +0.11 | 36% | 479 / 337 / 254 |
| high-major | alternate_spread | 11,967 | 508 | -2.1% | -3.0% to -1.3% | 34% | 0 / 0 / 11,967 |
| high-major | alternate_total_points | 10,312 | 452 | -2.8% | -3.5% to -2.1% | 19% | 0 / 0 / 10,312 |
| high-major | team_total | 1,793 | 504 | -3.0% | -3.7% to -2.3% | 21% | 0 / 0 / 1,793 |
| mid-major | moneyline | 471 | 470 | -0.0% | -0.5% to +0.5% | 52% | 210 / 144 / 117 |
| mid-major | spread | 1,183 | 527 | +0.22 | -0.01 to +0.44 | 47% | 525 / 363 / 295 |
| mid-major | total_points | 1,245 | 507 | -0.11 | -0.44 to +0.22 | 40% | 549 / 349 / 347 |
| mid-major | alternate_spread | 10,831 | 542 | -1.6% | -2.3% to -1.0% | 33% | 0 / 0 / 10,831 |
| mid-major | alternate_total_points | 12,240 | 512 | -2.8% | -3.5% to -2.1% | 20% | 0 / 0 / 12,240 |
| mid-major | team_total | 2,008 | 541 | -3.3% | -4.0% to -2.6% | 18% | 0 / 0 / 2,008 |
| low-major | moneyline | 227 | 227 | -0.0% | -0.9% to +0.9% | 47% | 87 / 73 / 67 |
| low-major | spread | 492 | 241 | +0.23 | -0.10 to +0.57 | 45% | 203 / 136 / 153 |
| low-major | total_points | 545 | 239 | -0.10 | -0.77 to +0.56 | 40% | 223 / 149 / 173 |
| low-major | alternate_spread | 4,796 | 248 | -1.6% | -2.7% to -0.6% | 32% | 0 / 0 / 4,796 |
| low-major | alternate_total_points | 5,532 | 243 | -2.7% | -3.8% to -1.6% | 21% | 0 / 0 / 5,532 |
| low-major | team_total | 721 | 241 | -3.2% | -4.3% to -2.2% | 14% | 0 / 0 / 721 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
