"""The /orders endpoints."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.database import DbSession
from app.models import Order, OrderStage
from app.routers.common import MAX_INT, RecordId
from app.routers.customers import get_customer_or_404
from app.routers.frames import get_frame_or_404
from app.schemas import OrderCreate, OrderRead, StageChange

router = APIRouter(prefix="/orders", tags=["orders"])

# For each stage, the stages an order may move to next.
NEXT_STAGES = {
    OrderStage.PLACED: [OrderStage.IN_PROGRESS, OrderStage.CANCELLED],
    OrderStage.IN_PROGRESS: [OrderStage.READY, OrderStage.CANCELLED],
    OrderStage.READY: [OrderStage.COLLECTED, OrderStage.CANCELLED],
    OrderStage.COLLECTED: [],
    OrderStage.CANCELLED: [],
}


def get_order_or_404(db: DbSession, order_id: int, lock: bool = False) -> Order:
    order = db.get(Order, order_id, with_for_update=lock)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(data: OrderCreate, db: DbSession):
    customer = get_customer_or_404(db, data.customer_id)
    # Locked, so two orders cannot both take the last frame.
    frame = get_frame_or_404(db, data.frame_id, lock=True)
    if frame.stock == 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "This frame is out of stock")

    frame.stock -= 1
    order = Order(
        customer_id=customer.id,
        frame_id=frame.id,
        price=frame.price,
        stage=OrderStage.PLACED,
    )
    db.add(order)
    # One commit saves both changes: either both happen or neither does.
    db.commit()
    db.refresh(order)
    return order


@router.get("", response_model=list[OrderRead])
def list_orders(
    db: DbSession,
    stage: OrderStage | None = None,
    customer_id: Annotated[int | None, Query(ge=1, le=MAX_INT)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_INT)] = 0,
):
    query = select(Order).order_by(Order.id.desc())
    if stage is not None:
        query = query.where(Order.stage == stage)
    if customer_id is not None:
        query = query.where(Order.customer_id == customer_id)
    return db.scalars(query.limit(limit).offset(offset)).all()


@router.get("/{order_id}", response_model=OrderRead)
def read_order(order_id: RecordId, db: DbSession):
    return get_order_or_404(db, order_id)


@router.post("/{order_id}/stage", response_model=OrderRead)
def change_stage(order_id: RecordId, data: StageChange, db: DbSession):
    # Locked, so cancelling twice at once cannot put the frame back twice.
    order = get_order_or_404(db, order_id, lock=True)
    if data.stage not in NEXT_STAGES[order.stage]:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"An order cannot move from {order.stage} to {data.stage}",
        )

    order.stage = data.stage
    if data.stage == OrderStage.CANCELLED:
        frame = get_frame_or_404(db, order.frame_id, lock=True)
        frame.stock += 1
    db.commit()
    db.refresh(order)
    return order
