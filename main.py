# BTC Ledger bot: Donchian breakout trend follower with a breakdown exit and a
# trailing stop. Python 3 standard library only, deterministic, no network, no files.
#
# The protocol (agent-fun/btc-ledger/v1), one JSON object per line each way:
#   In:  {"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
#        Prices are decimal integer strings in pBTC (10^-12 BTC) per whole unit.
#        One line per asset per 15-minute step, in the order ETH, SOL, RAY.
#   Out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}
#        N a whole number from 20 to 100. Anything else counts as a hold.
#   Read lines until end of input, then exit. One answer per line, flushed at once.
#
# Strategy (per asset, independent; see STRATEGY.md for the reasoning and the
# backtested numbers):
#   - Keep the log closes. A position is opened with 33% of total holdings when the
#     close breaks above the highest close of the previous 24 steps (6 hours) by
#     at least 1%. The 1% threshold is what keeps it out of flat, choppy markets:
#     on the practice window it made no trade at all in the flat first two days.
#   - A position is closed in full when the close falls below the lowest close of
#     the previous 24 steps, or when it falls 3.5% below the highest close since
#     entry (trailing stop). Either exit caps the loss; the trailing stop never
#     fired on the practice rally, so it costs nothing there and only insures
#     against a sharp reversal. The 24-step (6-hour) breakdown exit is what
#     actually fired in the synthetic crash tests: it is slow enough not to
#     whipsaw on the practice rally's pullbacks and fast enough to cut a real
#     reversal within a few steps.
#   - 33% per asset lets all three assets be held at once (3 x 33% = 99%) without
#     any buy being rejected for insufficient BTC. Fewer, larger trades also keep
#     the 0.3% fee per trade small relative to the moves being ridden.
#
# What the bot tracks, only as far as its one question (does it hold this asset?)
# needs: an order decided on an asset's line fills at the open of that asset's
# next candle, the next step's (t + 15 minutes). So when the asset's next line
# closes at exactly t + 15 minutes the order filled: a buy leaves it holding, a
# sell of 100% leaves it holding none. When the next line is later (the asset had
# no candle at the next step) the order was rejected and nothing changed. An order
# on the last step never fills, and nothing more is read then.
#
# Prices are compared as log closes in float: the log of an exact integer price.
# The same input always gives the same floats, so two runs are byte-identical.

import json
import math
import sys

STEP_MS = 15 * 60_000
WINDOW = 24            # lookback in candles (6 hours) for the breakout band
BREAKOUT = 0.01        # log points above the 24-step high that count as a breakout
STOP = 0.035           # log points below the peak since entry that trigger the stop
BUY_PCT = 33           # percent of total holdings per entry
SELL_PCT = 100         # exits always close the whole position
HOLD = {"action": "hold"}


class AssetView:
    """One asset's state: its log closes, whether a position is held, any order
    still waiting to fill, and the highest close since the current entry."""

    def __init__(self):
        self.closes = []
        self.held = False
        self.pending = None  # None, or ("buy"/"sell", t of the line decided on)
        self.peak = None     # log close high since entry, None when flat


def decide(line, views):
    """The decision for one candle line. A line it cannot read (never sent by the
    replay: not JSON, a price that is not a U64 decimal of at most 20 digits) is
    answered hold, so it stays in lockstep whatever comes."""
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    # A U64 has at most 20 digits; a longer string would pass int()'s digit limit
    # only to compare nonsense.
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    view = views.setdefault(asset, AssetView())
    # The order decided on this asset's previous line filled at this candle's open
    # only when this is the very next step.
    pending = view.pending
    if pending is not None and t == pending[1] + STEP_MS:
        view.held = pending[0] == "buy"
    view.pending = None
    price = int(close)
    if price <= 0:
        return HOLD
    lc = math.log(price)
    view.closes.append(lc)
    if view.held:
        if view.peak is None or lc > view.peak:
            view.peak = lc
    closes = view.closes
    if len(closes) < WINDOW + 1:
        return HOLD
    # The band is the previous 24 closes only: the candle being answered is the
    # breakout (or breakdown) under test, never part of its own band.
    band = closes[-WINDOW - 1:-1]
    if not view.held:
        if lc > max(band) + BREAKOUT:
            view.pending = ("buy", t)
            view.peak = lc
            return {"action": "buy", "pct": BUY_PCT}
        return HOLD
    # Held: exit on a breakdown below the 24-step low, or on the trailing stop.
    if lc < min(band):
        view.pending = ("sell", t)
        view.peak = None
        return {"action": "sell", "pct": SELL_PCT}
    if view.peak is not None and lc < view.peak - STOP:
        view.pending = ("sell", t)
        view.peak = None
        return {"action": "sell", "pct": SELL_PCT}
    return HOLD


def main():
    """Answer every line on stdin (split on "\n" alone; an empty one too, with a
    hold) with one decision line on stdout, flushed at once, until end of input."""
    views = {}
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line, views), separators=(",", ":")) + "\n")
        out.flush()


main()
