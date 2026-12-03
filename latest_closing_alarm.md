# CBB closing-line alarm

As of 2026-12-03. Whether the model's leans (frozen full-game team rows with an edge of at least 2%) beat the closing line, per tier and main market, from the settled forward ledger and the line-movement captures (464 capture(s) read). Intervals are clustered by game and corrected across 233 cumulative hypotheses (x1.8884). Closing-line value is not a return, and a lean that beat the close can still lose.

**Alarm: high_major / alternate_spread, high_major / alternate_total_points, high_major / team_total, mid_major / alternate_spread, mid_major / alternate_total_points, mid_major / team_total, low_major / alternate_spread, low_major / alternate_total_points, low_major / team_total.** The corrected interval of closing-line value lies entirely below zero over enough leans and games. Each is a candidate for withdrawal from the allowlist; this report withdraws nothing, and the closing-line gate takes the cell off the card while the alarm holds.

| Tier | Market | Leans | Games | Mean CLV | Corrected | Beat the close | Survived / gone / unknown |
|:---|:---|---:|---:|---:|:---|---:|:---|
| high-major | moneyline | 288 | 288 | -0.1% | -0.7% to +0.6% | 63% | 165 / 73 / 52 |
| high-major | spread | 1,031 | 448 | +0.02 | -0.30 to +0.34 | 41% | 389 / 342 / 300 |
| high-major | total_points | 984 | 398 | -0.24 | -0.60 to +0.12 | 36% | 443 / 304 / 237 |
| high-major | alternate_spread | 11,021 | 465 | -2.1% | -3.0% to -1.2% | 35% | 0 / 0 / 11,021 |
| high-major | alternate_total_points | 9,602 | 416 | -2.7% | -3.5% to -2.0% | 19% | 0 / 0 / 9,602 |
| high-major | team_total | 1,648 | 460 | -2.9% | -3.7% to -2.2% | 22% | 0 / 0 / 1,648 |
| mid-major | moneyline | 424 | 423 | +0.0% | -0.5% to +0.5% | 54% | 186 / 130 / 108 |
| mid-major | spread | 1,072 | 473 | +0.23 | -0.01 to +0.47 | 48% | 475 / 327 / 270 |
| mid-major | total_points | 1,116 | 455 | -0.16 | -0.52 to +0.20 | 38% | 487 / 307 / 322 |
| mid-major | alternate_spread | 9,883 | 486 | -1.6% | -2.3% to -0.9% | 34% | 0 / 0 / 9,883 |
| mid-major | alternate_total_points | 11,031 | 460 | -2.9% | -3.7% to -2.1% | 19% | 0 / 0 / 11,031 |
| mid-major | team_total | 1,906 | 486 | -3.3% | -4.0% to -2.6% | 18% | 0 / 0 / 1,906 |
| low-major | moneyline | 171 | 171 | +0.2% | -0.8% to +1.3% | 49% | 61 / 59 / 51 |
| low-major | spread | 377 | 182 | +0.30 | -0.10 to +0.70 | 47% | 148 / 106 / 123 |
| low-major | total_points | 419 | 180 | -0.27 | -1.10 to +0.56 | 37% | 173 / 110 / 136 |
| low-major | alternate_spread | 3,728 | 188 | -1.4% | -2.6% to -0.2% | 35% | 0 / 0 / 3,728 |
| low-major | alternate_total_points | 4,267 | 185 | -3.0% | -4.4% to -1.7% | 18% | 0 / 0 / 4,267 |
| low-major | team_total | 622 | 180 | -3.4% | -4.5% to -2.2% | 13% | 0 / 0 / 622 |

Spread and total values are points; moneyline values are probability, the closing de-vigged price minus the frozen price's implied probability. Alternate ladders and team totals are probability too: the main market's close, read at the row's own number through a normal, minus the frozen price's implied probability, so their hold counts against them. A tripped cell is taken off the card by the closing-line gate. Unknown survival means the next capture did not cover the event, and is never counted as gone.
