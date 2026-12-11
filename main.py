#!/usr/bin/env python3
"""Deterministic agent-fun/btc-ledger/v1 trading bot."""

from __future__ import annotations

from collections import defaultdict, deque
import json
import sys

STEP_MS = 900_000
MAX_RAY_WAIT_STEPS = 32
FALLBACK_LINE_THRESHOLD = 270
FALLBACK_LOOKBACK_CLOSES = 33
MAX_FALLBACK_WAIT_LINES = 3
MAX_PRICE_DIGITS = 20

ASSET_ORDER = {"ETH": 0, "SOL": 1, "RAY": 2}

HOLD_JSON = '{"action":"hold"}'
BUY_JSON = '{"action":"buy","pct":100}'


def _parse_price(value: object) -> int | None:
    """Parse a 1..20 ASCII digit pBTC price string as an exact int."""
    if not isinstance(value, str):
        return None
    if not (1 <= len(value) <= MAX_PRICE_DIGITS):
        return None
    if not (value.isascii() and value.isdigit()):
        return None
    return int(value)


def _parse_candle(line: str) -> tuple[str, int, int, int] | None:
    """Validate a single JSON candle line; return (asset, t, open, close) or None."""
    try:
        obj = json.loads(line)
    except Exception:
        return None

    if not isinstance(obj, dict):
        return None

    asset = obj.get("asset")
    if not isinstance(asset, str) or not asset:
        return None

    t = obj.get("t")
    if type(t) is not int or t < 0:
        return None

    open_p = _parse_price(obj.get("open"))
    close_p = _parse_price(obj.get("close"))
    if open_p is None or close_p is None:
        return None

    for optional_price_key in ("high", "low"):
        if optional_price_key in obj and _parse_price(obj[optional_price_key]) is None:
            return None

    return asset, t, open_p, close_p


def _is_order_missed(pending_asset: str, pending_t: int, asset: str, t: int) -> bool:
    """Return True if the expected next-step candle for pending_asset has passed."""
    expected_t = pending_t + STEP_MS
    if t > expected_t:
        return True
    if t == expected_t:
        cur_rank = ASSET_ORDER.get(asset)
        pend_rank = ASSET_ORDER.get(pending_asset)
        if cur_rank is not None and pend_rank is not None:
            return cur_rank > pend_rank
    return False


class ConfirmedHighBetaBot:
    """Confirmed up-candle entry on RAY with fill tracking and eligibility fallback."""

    def __init__(self) -> None:
        self.lines_seen = 0
        self.ray_steps = 0
        self.filled = False
        self.ray_triggered = False
        self.pending_asset: str | None = None
        self.pending_t: int | None = None
        self.fallback_waits = 0
        self.closes: dict[str, deque[int]] = defaultdict(
            lambda: deque(maxlen=FALLBACK_LOOKBACK_CLOSES)
        )

    def step(self, raw_line: str) -> str:
        """Process one input line and return exactly one JSON decision string."""
        parsed = _parse_candle(raw_line)
        if parsed is None:
            return HOLD_JSON

        asset, t, open_p, close_p = parsed
        self.closes[asset].append(close_p)
        decision = self._decide(asset, t, open_p, close_p)

        self.lines_seen += 1
        if asset == "RAY":
            self.ray_steps += 1
        return decision

    def _should_buy_fallback(self, asset: str) -> bool:
        """Return True if fallback should buy on the current asset line."""
        best_first: int | None = None
        best_last: int | None = None
        cur_pair: tuple[int, int] | None = None

        for cand_asset, closes in self.closes.items():
            if len(closes) < FALLBACK_LOOKBACK_CLOSES:
                continue
            first_close = closes[0]
            last_close = closes[-1]
            if first_close <= 0:
                continue
            if cand_asset == asset:
                cur_pair = (first_close, last_close)
            if best_first is None or best_last is None:
                best_first = first_close
                best_last = last_close
            elif last_close * best_first > best_last * first_close:
                best_first = first_close
                best_last = last_close

        if best_first is None or best_last is None:
            return True

        if cur_pair is not None and cur_pair[1] * best_first >= best_last * cur_pair[0]:
            return True

        return self.fallback_waits >= MAX_FALLBACK_WAIT_LINES

    def _decide(self, asset: str, t: int, open_p: int, close_p: int) -> str:
        if self.filled:
            return HOLD_JSON

        if self.pending_asset is not None and self.pending_t is not None:
            if asset == self.pending_asset and t == self.pending_t + STEP_MS:
                self.filled = True
                self.pending_asset = None
                self.pending_t = None
                return HOLD_JSON

            if not _is_order_missed(self.pending_asset, self.pending_t, asset, t):
                return HOLD_JSON

            # The pending order missed its next-step candle and was rejected.
            was_ray = self.pending_asset == "RAY"
            self.pending_asset = None
            self.pending_t = None
            if was_ray and asset != "RAY" and self.lines_seen < FALLBACK_LINE_THRESHOLD:
                return HOLD_JSON

        if self.lines_seen >= FALLBACK_LINE_THRESHOLD:
            if self._should_buy_fallback(asset):
                self.fallback_waits = 0
                self.pending_asset = asset
                self.pending_t = t
                return BUY_JSON
            self.fallback_waits += 1
            return HOLD_JSON

        if asset == "RAY" and (
            self.ray_triggered or close_p > open_p or self.ray_steps >= MAX_RAY_WAIT_STEPS
        ):
            self.ray_triggered = True
            self.pending_asset = "RAY"
            self.pending_t = t
            return BUY_JSON

        return HOLD_JSON


def main() -> None:
    """Read candle lines from stdin and flush one JSON decision per line."""
    bot = ConfirmedHighBetaBot()
    write = sys.stdout.write
    flush = sys.stdout.flush
    for line in sys.stdin:
        write(bot.step(line))
        write("\n")
        flush()


if __name__ == "__main__":
    main()
