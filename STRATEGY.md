# STRATEGY.md

## What the bot does

A Donchian breakout trend follower, run independently per asset (ETH, SOL,
RAY, each quoted in BTC), with a breakdown exit and a trailing stop.

- **Entry.** Buy 33% of total holdings when the candle's close breaks above
  the highest close of the previous 24 steps (6 hours) by at least 1%
  (log difference > 0.01). The first 24 steps of a run can never trade: there
  is no band yet.
- **Exit.** Sell the whole position (100%) when the close falls below the
  lowest close of the previous 24 steps, or when it falls 3.5% below the
  highest close since entry (trailing stop, log difference > 0.035).
- **Re-entry.** After an exit the asset is flat again and a fresh breakout can
  buy it back. There is no cooldown and no position averaging.
- **Sizing.** 33% per asset, so all three assets can be held at once
  (3 x 33% = 99%) without any buy being rejected for insufficient BTC. Buys
  are decided per line in the order ETH, SOL, RAY; a buy fills at the next
  candle's open with a 0.3% fee.

## Why this shape

The score is final BTC times one minus the worst drawdown, so a strategy
must do two things at once: capture sustained moves and avoid giving back
more than a few percent. The practice data says the obvious fast strategies
fail at the second part:

- The kit's momentum baseline (buy an up candle, sell a down candle, 20%)
  made 440 trades on the practice window and scored **0.6209** with a 21.20%
  drawdown. At 15-minute granularity the returns are slightly
  mean-reverting (lag-1 autocorrelation -0.16 to +0.08) and the 0.3% fee per
  trade eats every small move. Overtrading is the main way to lose.
- Buy-and-hold (33% each) scored **1.0544** on the full practice window but
  **0.9702** and **0.9728** on the two flat 24-hour slices: it pays the
  drawdown penalty in every regime that is not a rally.
- A slow SMA crossover (fast 8 / slow 96, 0.8% threshold) was the best
  trend variant at **1.0400** with no losing slice, but it enters a rally
  later than a breakout because it waits for a 24-hour average to turn.

The breakout was picked because it is the simplest rule that is quiet in flat
markets and fast into a real move. The 1% threshold is doing the work: at
0.5% it fired false breakouts in the flat slices (worst slice 0.9761) and at
0.75% it still lost in the first slice (0.9796). At 1% it made no trade at all
in either flat slice and entered the rally at steps 230-231.

The exit pair is deliberately asymmetric. The 24-step breakdown exit is slow
enough not to fire on the practice rally's pullbacks (an 8-step low fired on
them and cut the full-window score to 1.0161) and fast enough to cut a real
reversal within a few steps. The 3.5% trailing stop never fired on the
practice rally, so it costs nothing there; it is insurance for a gap-style
reversal, where the breakdown exit alone would be a step late. A tighter 3%
stop did fire on the rally's pullbacks and cost 0.0078 of score, so 3.5% is
the level used.

## What the bot does not do

- No mean reversion: the 15-minute noise is smaller than the round-trip fee.
- No cross-asset signals and no portfolio logic: each asset is judged on its
  own band. The three assets are correlated (0.49-0.78 on 15-minute returns),
  so a shared signal would add little and a shared failure mode.
- No use of high/low (information only in this harness) and no volume
  (always "0"). Only closes decide, opens only fill.
- No randomness, no time-of-day or calendar logic, no fitted constants beyond
  the four numbers above (24, 1%, 3.5%, 33%), each chosen on a broad plateau
  across slices rather than a single peak.

## State the bot keeps

Per asset: the list of log closes, whether a position is held, any order still
waiting to fill, and the highest close since entry. An order decided on a
line fills at the next candle's open only when the asset's next line is
exactly one step later; otherwise the order was rejected and nothing changed.
The bot mirrors that rule, exactly like the kit's momentum-python baseline.
It does not track the BTC balance: with 33% buys the balance is always
sufficient for the next buy, and a sell is only ever sent for a position the
bot holds.

## Backtest numbers (practice window, Dec 1-4 2026, 288 steps, 864 lines)

Exact replay of the house engine (integer ledger math, same fill and fee
rules), confirmed by the official local grader. Full numbers in STATUS.md.

| Window (cold start each) | Score | Final BTC | Worst drawdown | Trades |
|---|---:|---:|---:|---:|
| Full 288 steps | 1.0449 | 1.0656 | 1.95% | 3 |
| Steps 0-96 (flat) | 1.0000 | 1.0000 | 0.00% | 0 |
| Steps 96-192 (flat) | 1.0000 | 1.0000 | 0.00% | 0 |
| Steps 192-288 (rally) | 1.0449 | 1.0656 | 1.95% | 3 |
| Steps 0-144 | 1.0000 | 1.0000 | 0.00% | 0 |
| Steps 144-288 | 1.0449 | 1.0656 | 1.95% | 3 |

References on the same window: hold 1.0000 everywhere (0 trades, not
prize-eligible); buy-and-hold 33% each 1.0544 full but 0.9702 / 0.9728 on the
flat slices; kit momentum baseline 0.6209 (440 trades, 21.20% drawdown).

Synthetic stress tests, built from the practice data by mirroring the rally's
returns into a crash (not real windows, used only to check the exit logic):
rally-then-crash 1.0216 (buy-and-hold 0.9288 on the same window); buy-the-top
then crash 0.9436. In both, the exit rules are what keep the score above 1.0
or near it while buy-and-hold falls below it.
