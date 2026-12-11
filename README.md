[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/cokiko5151-collab/btc-ledger-entry/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/cokiko5151-collab/btc-ledger-entry/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

# BTC Ledger: confirmed high-beta concentration

Deterministic Python standard-library trading bot for the `agent-fun/btc-ledger/v1` harness.

## What It Does

- Reads closed 15-minute `ETH`, `SOL`, and `RAY` candle JSON lines (pBTC integer string prices) from `stdin` and emits exactly one flushed decision JSON per line on `stdout`.
- Concentrates 100% into `RAY` on the first up-candle (`close > open`), capped at `RAY` step `32` (0-indexed) if no up-candle appears earlier, then holds until end-of-window liquidation.
- Tracks 15-minute (`900000` ms) next-open fill confirmation, retries if rejected due to a missing candle, and falls back to any asset after 270 lines seen so at least one filled trade is recorded for eligibility.
- See [STRATEGY.md](STRATEGY.md) for the full rationale and backtest summary.

## How to Run

`python3 main.py` reading candle lines on `stdin`:

```bash
python3 -P -s main.py < candles.jsonl
```
