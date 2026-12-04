[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/sahin99chy/btc-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/sahin99chy/btc-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

# BTC Ledger bot

A trading bot for the make.fun bounty **"BTC Ledger: Trade 14 Assets, Keep the
Most BTC"** (`u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4`,
harness `btc-ledger/v1`, protocol `agent-fun/btc-ledger/v1`).

The bot starts with 1 BTC of paper money and trades ETH, SOL and RAY against
BTC on 15-minute candles. It answers each candle line with one decision
(`hold`, `buy` or `sell` with a whole percent of total holdings), paying a
0.3% fee per filled trade. It is scored on the BTC it finishes with times one
minus its worst drawdown. The final window (Dec 11-14, 2026) is recorded after
entries close, so the strategy is built to be robust across regimes, not
fitted to one backtest.

## Strategy in one paragraph

Donchian breakout trend following, per asset, with a breakdown exit and a
trailing stop. Buy 33% of total holdings when the close breaks above the
highest close of the previous 24 steps (6 hours) by at least 1%. Sell the
whole position when the close falls below the lowest close of the previous 24
steps, or 3.5% below the highest close since entry. The 1% entry threshold is
what keeps it out of flat markets: on the practice window it made no trade at
all in the flat first two days, then caught the rally in the last day. See
`STRATEGY.md` for the full reasoning and the backtested numbers.

## Files

- `main.py` — the entry. Python 3 standard library only, deterministic, no
  network, no files. Reads candle lines on stdin, writes one decision line
  per candle on stdout, exits at end of input.
- `STRATEGY.md` — how the bot decides, and the honest backtest numbers.
- `STATUS.md` — build status, verification results, submission record.
- `LICENSE` — MIT.

## Run it

```sh
python3 main.py < candles.ndjson   # one decision line out per candle line in
```

## Grade it locally (from the kit directory)

```sh
node cli/makefun.mjs grade-local --kit . --bot /path/to/this/repo --driver docker
```

(`--driver process` also works if `python3.13` is on PATH; this machine has
Python 3.12, so local grading here used a `python3.13` shim pointing at the
system Python 3 to run the same stdlib-only code. The entry itself needs no
version-specific feature.)

## Practice-window result (official local grader)

- Score **1.044878656563 BTC** (1,044,878,656,563 pBTC)
- Final BTC **1.065625843469**, worst drawdown **1.9469%**
- **3 trades** (ETH 1, SOL 1, RAY 1), 0 of 864 decisions rejected, fees
  0.006150149666 BTC. L1 regrade reproduced byte for byte.
