"""Stub order endpoints under the Kalshi paths.

POST /trade-api/v2/portfolio/orders
DELETE /trade-api/v2/portfolio/orders/{order_id}
GET /trade-api/v2/portfolio/orders etc.

Phase 1: accepts request, creates a resting order in the in-memory book,
returns success. Full matching + balance check in Phase 2.
"""
import logging
from uuid import uuid4

from fastapi import APIRouter, Depends

from ..models.api import OrderCreateRequest, OrderResponse
from ..services.orderbook import add_resting_order

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trade-api/v2", tags=["orders"])


# Very naive "auth" stub for foundation (real RSA in Phase 2)
async def get_current_user_stub() -> str:
    # In real flow this will resolve from signed headers / ApiKey table
    return "demo-user-1"


@router.post("/portfolio/orders", response_model=OrderResponse)
async def create_order(
    body: OrderCreateRequest,
    user_id: str = Depends(get_current_user_stub),
):
    """Stub: place a paper order. Immediately adds to in-memory orderbook."""
    order_id = str(uuid4())

    add_resting_order(
        ticker=body.ticker,
        order_id=order_id,
        user_id=user_id,
        side=body.side,
        action=body.action,
        price_dollars=body.price_dollars,
        count=body.count,
    )

    logger.info(f"Stub order created: {order_id} for {user_id} on {body.ticker}")

    return OrderResponse(
        order_id=order_id,
        ticker=body.ticker,
        side=body.side,
        price_dollars=body.price_dollars,
        count=body.count,
        status="open",
    )


@router.get("/portfolio/orders")
async def list_orders(user_id: str = Depends(get_current_user_stub)):
    """Stub list — returns current in-memory book snapshot for demo."""
    # In real: query DB orders by user
    return {"orders": [], "note": "Phase 1 stub — see orderbook snapshots via /markets/{t}/orderbook"}


@router.delete("/portfolio/orders/{order_id}")
async def cancel_order(order_id: str, user_id: str = Depends(get_current_user_stub)):
    # TODO: implement removal across all books
    return {"cancelled": order_id, "status": "Phase 1 stub"}
