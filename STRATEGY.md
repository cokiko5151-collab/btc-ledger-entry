# Strategy: Confirmed High-Beta Concentration

## Competition Scoring & Objective

Under `agent-fun/btc-ledger/v1`, each bot starts with 1 BTC in paper money over a 288-step window of 15-minute candles across `ETH`, `SOL`, and `RAY` (quoted in pBTC, $10^{-12}$ BTC per whole unit). Orders execute at the next candle's open for that asset, pay a **0.3% fee per trade**, and must size between **20% and 100%** of total holdings. Any position held at the end of the window is liquidated at the latest close with the same 0.3% fee. At least one filled trade is required to be prize-eligible.

Final score is:

$$\text{Score} = \text{Final BTC} \times (1 - \text{Worst Drawdown})$$

Drawdown is discounted multiplicatively against final equity rather than rewarded symmetrically: a large peak-to-trough drop permanently compresses final score even if equity recovers later, while holding pure cash yields `1.000` with zero drawdown (but fails the eligibility requirement of at least one filled trade).

## Why Active Trading Loses

Frequent rebalancing or signal-chasing underperforms passive exposure in this environment for three structural reasons:

1. **0.3% fee per trade**: Every round-trip (buy + sell) costs roughly 0.6% in friction before spread or execution timing. Over dozens of rotations across 288 15-minute bars, fees compound into severe drag.
2. **Minimum 20% order size**: Because every order must move at least 20% of total holdings, bots cannot smoothly scale or trim positions; every tactical adjustment incurs substantial fee impact.
3. **15-minute whipsaw & next-open lag**: Signals computed on a closed candle only fill at the following bar's open. Short-horizon momentum strategies repeatedly buy local tops and sell local bottoms in noisy 15-minute crypto-vs-BTC pairs, driving both fee bleed and worst drawdown.

In practice-window evaluation, an active momentum baseline scored roughly **0.621**, well below passive cash hold (**1.000**).

## Why Concentrate on RAY (Highest Beta)

In a **top-3-of-thousands** prize structure, maximizing median return slightly above 1.000 does not win—the payoff goes to the extreme **right tail** of the score distribution.

- `RAY` exhibits the **highest beta against BTC** among `ETH`, `SOL`, and `RAY`.
- Concentrating 100% of capital into the single highest-beta asset maximizes upside convexity during altcoin-outperformance windows rather than diluting variance across lower-beta assets or holding idle cash.
- Taking a **single confirmed entry** and holding until end-of-window liquidation pays the 0.3% fee only twice (entry fill + end-of-window close) instead of bleeding fees on repeated rotations.

## Decision Rules

1. **Up-Candle Confirmation on RAY**:
   - Inspect incoming `RAY` 15-minute candles using exact integer price comparisons (`close > open`).
   - Wait for the first `RAY` candle that closes up (`close > open`), then buy **100%** of holdings.
   - **Why confirm?** Waiting for an initial green candle avoids buying immediately into the opening minutes of a downtrend. Backtests on the practice window and block-bootstrap resamples showed that up-candle confirmation preserves the right-tail upside of immediate buy-and-hold while improving the median score.
2. **32-Step Wait Cap**:
   - Track `RAY` steps seen starting from `0`. If no `RAY` candle closes up within the first 32 `RAY` steps (`0..31`), buy **100%** on the `RAY` line of step `32` anyway so exposure is not delayed too long if a grind-down delays confirmation.
3. **Single Entry & Hold**:
   - Never sell during the window; end-of-window liquidation closes the position.
4. **Fill Tracking & Retry**:
   - Because orders fill at the next candle's open for the same asset (and are rejected if that asset has no candle at the next 15-minute step), the bot verifies whether the next `RAY` candle arrives exactly `900000` ms (15 minutes) later.
   - Once a fill is confirmed, the bot holds for the remainder of the window and never buys again.
   - If the `RAY` line is later than `900000` ms (meaning the order was rejected), the bot retries the 100% buy on that line.
5. **Eligibility Fallback**:
   - Track the last 32 closes (33 consecutive closes) per asset. If `RAY` candles never appear or the buy has still not filled after **270 total candle lines** across assets (out of up to $288 \times 3 = 864$ lines), on each incoming line the bot computes each asset's return over its last 32 closes using exact integer cross-multiplication (skipping assets with fewer than 33 closes; if none qualify, it buys the current line's asset immediately).
   - It buys 100% only when the current line's asset has the strongest recent trend—or, if the strongest asset's line does not arrive within the next 3 lines, buys the current line's asset anyway so prize eligibility is not risked—retrying with the same fill-tracking check if rejected.

## Practice-Window Benchmark

| Strategy | Approx. Score |
| --- | --- |
| Confirmed high-beta concentration (`RAY`, 32-step cap) | **~1.056** |
| Passive cash hold (ineligible, 0 trades) | `1.000` |
| Momentum baseline | `0.621` |
