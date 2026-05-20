"""Pydantic v2 models for Kalshi Trade API v2 request/response shapes.

These mirror the real OpenAPI as closely as possible for drop-in SDK compatibility.
See https://docs.kalshi.com for authoritative schemas.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

# --- Market shapes (exact fidelity for /trade-api/v2/markets) ---

class PriceRange(BaseModel):
    start: str
    end: str
    step: str


class MarketResponse(BaseModel):
    """Single market object as returned by Kalshi GET /markets and /markets/{ticker}."""

    ticker: str
    event_ticker: str
    market_type: str = "binary"
    title: Optional[str] = None
    subtitle: Optional[str] = None
    yes_sub_title: str
    no_sub_title: str

    created_time: Optional[datetime] = None
    updated_time: Optional[datetime] = None
    open_time: Optional[datetime] = None
    close_time: Optional[datetime] = None
    latest_expiration_time: Optional[datetime] = None

    status: str
    yes_bid_dollars: str = "0.0000"
    yes_ask_dollars: str = "0.0000"
    no_bid_dollars: str = "0.0000"
    no_ask_dollars: str = "0.0000"
    yes_bid_size_fp: str = "0.00"
    yes_ask_size_fp: str = "0.00"
    last_price_dollars: str = "0.0000"
    previous_yes_bid_dollars: str = "0.0000"
    previous_yes_ask_dollars: str = "0.0000"
    previous_price_dollars: str = "0.0000"

    volume_fp: str = "0.00"
    volume_24h_fp: str = "0.00"
    open_interest_fp: str = "0.00"
    notional_value_dollars: str = "1.0000"
    liquidity_dollars: str = "0.0000"

    result: str = ""
    can_close_early: bool = False
    fractional_trading_enabled: bool = True
    is_provisional: bool = False

    rules_primary: Optional[str] = None
    rules_secondary: Optional[str] = None
    price_level_structure: Optional[str] = None
    price_ranges: list[PriceRange] = Field(default_factory=list)

    # Extra sim-only flag for clarity in responses (can be stripped later)
    simulated: bool = True


class GetMarketsResponse(BaseModel):
    """Exact shape of Kalshi GET /trade-api/v2/markets response."""

    markets: list[MarketResponse]
    cursor: str = ""


# --- Order / trading stubs (Phase 1 minimal) ---

class OrderCreateRequest(BaseModel):
    """Stub request body for order creation (will be expanded in Phase 2)."""

    ticker: str
    side: str = Field(..., pattern="^(yes|no)$")
    action: str = Field(default="buy", pattern="^(buy|sell)$")
    price_dollars: str  # "0.65" etc.
    count: int = Field(..., ge=1)


class OrderResponse(BaseModel):
    """Minimal response for created/resting order."""

    order_id: str
    ticker: str
    side: str
    price_dollars: str
    count: int
    status: str = "open"
    simulated: bool = True


# --- API Key generation stub response ---

class GenerateApiKeyRequest(BaseModel):
    name: str = "paper-trading-key"
    scopes: list[str] = Field(default_factory=lambda: ["read", "write"])


class GenerateApiKeyResponse(BaseModel):
    """Returned once. Private key is PEM; never stored server-side after return."""

    api_key_id: str
    private_key: str  # full PEM — user must save immediately
    name: Optional[str] = None
    simulated: bool = True
    note: str = "This private key is shown only once. Store it securely. (Phase 1 stub)"
