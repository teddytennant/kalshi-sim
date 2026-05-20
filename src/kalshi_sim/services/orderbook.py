"""Simple in-memory order book for Kalshi binary markets (Phase 1 stub).

Kalshi markets are binary (yes/no). The public orderbook endpoint returns
yes bids/asks (and implicitly the complementary no side).

This is a price-time priority stub. Full matching + position updates happen
in paper_trading service (Phase 2).

For foundation we just maintain resting orders in memory and provide
a snapshot that the /orderbook endpoint can return.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class RestingOrder:
    order_id: str
    user_id: str
    side: Literal["yes", "no"]
    action: Literal["buy", "sell"]
    price_dollars: str  # "0.65"
    remaining_count: int
    created_ts: float  # monotonic for time priority


@dataclass
class OrderBook:
    """Per-market orderbook. Only one side (yes) is usually shown in Kalshi depth."""

    ticker: str
    yes_bids: list[RestingOrder] = field(default_factory=list)  # buy yes (price descending)
    yes_asks: list[RestingOrder] = field(default_factory=list)  # sell yes (price ascending)
    # For completeness we could also track no_* but Kalshi normalizes to yes view.

    def snapshot(self) -> dict:
        """Return Kalshi-style orderbook shape for the API."""
        # Sort for best bid/ask
        bids = sorted(self.yes_bids, key=lambda o: (-float(o.price_dollars), o.created_ts))
        asks = sorted(self.yes_asks, key=lambda o: (float(o.price_dollars), o.created_ts))

        # Group by price level (very simplified)
        def levels(ords: list[RestingOrder]) -> list[dict]:
            levels_map: dict[str, int] = {}
            for o in ords:
                levels_map[o.price_dollars] = levels_map.get(o.price_dollars, 0) + o.remaining_count
            return [{"price": p, "size": str(s)} for p, s in sorted(levels_map.items(), reverse=True)]

        return {
            "ticker": self.ticker,
            "yes": {
                "bids": levels(bids)[:20],  # top 20 levels
                "asks": levels(asks)[:20],
            },
            "last_price": None,  # filled by caller from Market
            "simulated": True,
        }


# Global in-memory registry for Phase 1 (later move to Redis keyed by ticker)
_orderbooks: dict[str, OrderBook] = {}


def get_orderbook(ticker: str) -> OrderBook:
    if ticker not in _orderbooks:
        _orderbooks[ticker] = OrderBook(ticker=ticker)
    return _orderbooks[ticker]


def add_resting_order(
    ticker: str,
    order_id: str,
    user_id: str,
    side: Literal["yes", "no"],
    action: Literal["buy", "sell"],
    price_dollars: str,
    count: int,
) -> RestingOrder:
    """Add to the appropriate side of the book."""
    ob = get_orderbook(ticker)
    import time

    ro = RestingOrder(
        order_id=order_id,
        user_id=user_id,
        side=side,
        action=action,
        price_dollars=price_dollars,
        remaining_count=count,
        created_ts=time.monotonic(),
    )
    if side == "yes" and action == "buy":
        ob.yes_bids.append(ro)
    elif side == "yes" and action == "sell":
        ob.yes_asks.append(ro)
    # TODO: handle "no" sides by converting to complementary yes in Phase 2
    return ro


def remove_order(ticker: str, order_id: str) -> bool:
    """Cancel helper."""
    ob = get_orderbook(ticker)
    for lst in (ob.yes_bids, ob.yes_asks):
        for i, o in enumerate(lst):
            if o.order_id == order_id:
                del lst[i]
                return True
    return False
