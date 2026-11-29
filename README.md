# BTC scalp race bot

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/vhwg06/btc-scalp-race-20261129/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/vhwg06/btc-scalp-race-20261129/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

Entry for make.fun bounty `btc-race-4h-20261129-1500`: a trading bot for
Coinbase Wrapped BTC (cbBTC) vs USDC on 1-minute bars, $1,000 paper money,
long only, no leverage. See the bounty: https://make.fun/bounty/btc-race-4h-20261129-1500

## Strategy

A sticky-reference grid over a long core position (`main.py`, Python 3.13,
standard library only):

1. **Bar 0:** buy the full $1,000 of cash. The core position captures the
   market drift.
2. **Grid:** keep a reference price `ref` (the close at which the last grid
   trade was decided). On each new close:
   - sell a $100 slice when the close is ≥ `ref` × (1 + 8 bps), as long as
     the position left afterwards is still worth ≥ $500;
   - buy a $100 slice when the close is ≤ `ref` × (1 − 8 bps), as long as
     the cash covers it.
   
   After any grid trade `ref` moves to that bar's close; it never moves
   otherwise, so in a steady trend the bot sells a few slices into strength
   and buys them back on pullbacks instead of chasing the price.
3. **Costs:** a $100 slice costs ~15 bps round-trip (4 bps fee + 2 bps
   slippage + ~1.4 bps pool impact at ~$700k depth), so an 8 bps step
   captures ~16 bps gross per round trip.

## Local dev-window grade

Graded with the kit harness (`node cli/makefun.mjs grade-local --kit <kit>
--bot . --driver process --worktree`):

- **Net PnL: +$4.55** (dev gate needs > $0)
- **Trades: 73** (race guardrail needs ≥ 20 per 4 h; the most active 4 h
  block of the dev window gives 25)
- **Max drawdown: 2.25%** (guardrail ≤ 25%)

## Files

- `main.py` — the bot (entrypoint, run as `python3 -P -s main.py`)
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK shim
- `.makefun/owner.json` — claim file naming the payout wallet
