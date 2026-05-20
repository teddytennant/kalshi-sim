"""Kalshi orderbook endpoint: GET /trade-api/v2/markets/{ticker}/orderbook"""
from fastapi import APIRouter

from ..services.orderbook import get_orderbook

router = APIRouter(prefix="/trade-api/v2", tags=["orderbook"])


@router.get("/markets/{ticker}/orderbook")
async def get_orderbook_endpoint(ticker: str):
    """Returns current (stub) depth for the ticker."""
    ob = get_orderbook(ticker)
    snap = ob.snapshot()
    # Merge latest price from DB if present (Phase 1: caller can enrich)
    return snap
