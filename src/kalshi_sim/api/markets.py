"""Kalshi-shaped market data endpoints under /trade-api/v2/markets*"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..clients.kalshi_client import KalshiClient, get_kalshi_client
from ..db import get_db
from ..models.api import GetMarketsResponse, MarketResponse
from ..models.db import Market as DBMarket
from ..services.sync import get_local_markets, sync_markets

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trade-api/v2", tags=["markets"])


@router.get("/markets", response_model=GetMarketsResponse)
async def list_markets(
    limit: int = Query(20, ge=1, le=200),
    status: str = Query("open", description="open|closed|settled|..."),
    cursor: Optional[str] = None,
    db=Depends(get_db),
    client: KalshiClient = Depends(get_kalshi_client),
):
    """Kalshi-compatible GET /trade-api/v2/markets.

    Returns live synced data. On first call after cold start we trigger a sync
    so curl immediately shows real Kalshi markets.
    """
    # Naive: if no local markets, do an immediate sync (foundation simplicity)
    # Upstream accepts "open"; local DB stores "active" etc. Use appropriate value for each.
    sync_status = status
    db_status = "active" if status in ("open", "active") else status
    local = get_local_markets(db, limit=limit, status=db_status if db_status != "all" else None)
    if not local:
        logger.info("No local markets — performing initial sync")
        await sync_markets(db, client, limit=limit, status=sync_status)
        local = get_local_markets(db, limit=limit, status=db_status if db_status != "all" else None)

    markets = []
    for m in local:
        markets.append(
            MarketResponse(
                ticker=m.ticker,
                event_ticker=m.event_ticker,
                market_type=m.market_type,
                title=m.title,
                subtitle=m.subtitle,
                yes_sub_title=m.yes_sub_title,
                no_sub_title=m.no_sub_title,
                status=m.status,
                yes_bid_dollars=m.yes_bid_dollars,
                yes_ask_dollars=m.yes_ask_dollars,
                no_bid_dollars=m.no_bid_dollars,
                no_ask_dollars=m.no_ask_dollars,
                last_price_dollars=m.last_price_dollars,
                volume_fp=m.volume_fp,
                volume_24h_fp=m.volume_24h_fp,
                open_interest_fp=m.open_interest_fp,
                notional_value_dollars=m.notional_value_dollars,
                rules_primary=m.rules_primary,
                rules_secondary=m.rules_secondary,
                simulated=True,
            )
        )

    return GetMarketsResponse(markets=markets, cursor="")


@router.get("/markets/{ticker}", response_model=MarketResponse)
async def get_market(ticker: str, db: "Session" = Depends(get_db)) -> MarketResponse:
    m = db.get(DBMarket, ticker)
    if not m:
        # fallback: return 404 or empty stub (for now let it 404 cleanly)
        from fastapi import HTTPException
        raise HTTPException(404, f"Market {ticker} not found (try /markets first to sync)")
    return MarketResponse(
        ticker=m.ticker,
        event_ticker=m.event_ticker,
        yes_sub_title=m.yes_sub_title,
        no_sub_title=m.no_sub_title,
        status=m.status,
        yes_bid_dollars=m.yes_bid_dollars,
        yes_ask_dollars=m.yes_ask_dollars,
        no_bid_dollars=m.no_bid_dollars,
        no_ask_dollars=m.no_ask_dollars,
        last_price_dollars=m.last_price_dollars,
        volume_fp=m.volume_fp,
        simulated=True,
    )
