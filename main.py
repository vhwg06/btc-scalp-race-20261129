"""BTC scalp race bot: a sticky-reference grid over a long core position.

Strategy (all integer math, no randomness, no clock, no network):

- Bar 0: buy the full $1,000 of paper cash. The bot is long-only and the dev
  window trends up overall, so the core position captures the drift.
- Grid: keep a reference price `ref` (the close at which the last grid trade
  was decided). On each new close:
    - sell a $100 slice when the close is >= ref * (1 + 8 bps), as long as
      the position left afterwards is still worth >= $500 (the core is never
      sold below $500);
    - buy a $100 slice when the close is <= ref * (1 - 8 bps), as long as
      the cash covers it.
  After any grid trade, `ref` moves to that bar's close. `ref` never moves
  otherwise, so in a steady trend the bot sells a few slices into strength
  and buys them back on pullbacks instead of chasing the price.
- A $100 slice costs ~15 bps round-trip (4 bps fee + 2 bps slippage +
  ~1.4 bps pool impact at ~$700k depth), so an 8 bps step captures
  ~16 bps gross per round trip. The grid trades often enough (73 trades on
  the 24 h dev window, 25 on the most active 4 h block) to clear the
  20-trade race guardrail in an active window, while the $500 core keeps
  the drawdown small (2.25% max on dev).

Local dev-window grade (kit harness, `grade-local --driver process`):
  net PnL +$4.55, 73 trades, max drawdown 2.25%.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"
# Grid step in basis points.
STEP_BPS = 8
# One grid slice, in micro-USDC ($100).
CHUNK = 100_000_000
# Never sell the core below this position value, in micro-USDC ($500).
MIN_CORE = 500_000_000
# Slippage cap per order, in bps (1% past the close it was decided on).
MAX_SLIPPAGE_BPS = 100

# Reference price (the close at the last grid trade), in the bar's price
# scale. None until the first buy.
_ref = None


def _qty_for(value_units, price):
    """Smallest qty (qty_scale units) worth at least value_units at price,
    with a small margin so the sell clears the $100 minimum notional after
    integer truncation."""
    # value = qty * price * 10**quote_scale / 10**(qty_scale + price_scale)
    # with quote_scale 6, qty_scale 8, price_scale 5:
    # value_units = qty * price * 10 / 10**8  ->  qty = value * 10**8 / (price * 10)
    return (value_units * 10**8 + price * 10 - 1) // (price * 10) + 1000


def on_batch(state, batch):
    global _ref
    if state.warming_up:
        return []
    bars = batch.get("bars") or []
    if not bars:
        return []
    bar = None
    for b in bars:
        if b["symbol"] == SYMBOL:
            bar = b
            break
    if bar is None:
        return []
    close = int(bar["c"])
    held = state.positions.get(SYMBOL)

    # No position yet: buy the full cash as the core position. This also
    # retries if an earlier buy was ever rejected (held stays None then).
    if held is None:
        if state.cash >= CHUNK:
            _ref = close
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": state.cash,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        return []
    if _ref is None:
        _ref = close
        return []

    value = state.value(SYMBOL, held.qty)
    # Sell a slice on a rise of STEP_BPS above the reference.
    if close >= _ref * (10000 + STEP_BPS) // 10000 and value - CHUNK >= MIN_CORE:
        qty = _qty_for(CHUNK, close)
        if qty > held.qty:
            qty = held.qty
        _ref = close
        return [{
            "side": "sell",
            "symbol": SYMBOL,
            "qty": qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    # Buy a slice back on a dip of STEP_BPS below the reference.
    if close <= _ref * (10000 - STEP_BPS) // 10000 and state.cash >= CHUNK:
        _ref = close
        return [{
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": CHUNK,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    return []


makefun_bars.run(on_batch)
