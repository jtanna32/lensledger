"""The /frames endpoints."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from app.database import DbSession
from app.models import Frame
from app.routers.common import MAX_INT, RecordId, commit_or_409
from app.schemas import NO_NUL, FrameCreate, FrameRead, FrameUpdate, StockChange

router = APIRouter(prefix="/frames", tags=["frames"])


def get_frame_or_404(db: DbSession, frame_id: int, lock: bool = False) -> Frame:
    frame = db.get(Frame, frame_id, with_for_update=lock)
    if frame is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Frame not found")
    return frame


def save(db: DbSession, frame: Frame) -> None:
    commit_or_409(
        db,
        unique_rule="uq_frames_sku",
        message="A frame with this SKU already exists",
    )
    db.refresh(frame)


@router.post("", response_model=FrameRead, status_code=status.HTTP_201_CREATED)
def create_frame(data: FrameCreate, db: DbSession):
    frame = Frame(**data.model_dump())
    db.add(frame)
    save(db, frame)
    return frame


@router.get("", response_model=list[FrameRead])
def list_frames(
    db: DbSession,
    search: Annotated[
        str | None,
        Query(description="Part of a SKU, brand or model", pattern=NO_NUL),
    ] = None,
    in_stock: Annotated[
        bool | None, Query(description="true: has stock, false: sold out")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_INT)] = 0,
):
    query = select(Frame).order_by(Frame.brand, Frame.model, Frame.id)
    if search and search.strip():
        text = search.strip()
        query = query.where(
            or_(
                Frame.sku.icontains(text, autoescape=True),
                Frame.brand.icontains(text, autoescape=True),
                Frame.model.icontains(text, autoescape=True),
            )
        )
    if in_stock is not None:
        query = query.where(Frame.stock > 0 if in_stock else Frame.stock == 0)
    return db.scalars(query.limit(limit).offset(offset)).all()


@router.get("/{frame_id}", response_model=FrameRead)
def read_frame(frame_id: RecordId, db: DbSession):
    return get_frame_or_404(db, frame_id)


@router.patch("/{frame_id}", response_model=FrameRead)
def update_frame(frame_id: RecordId, data: FrameUpdate, db: DbSession):
    frame = get_frame_or_404(db, frame_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(frame, field, value)
    save(db, frame)
    return frame


@router.post("/{frame_id}/stock", response_model=FrameRead)
def change_stock(frame_id: RecordId, data: StockChange, db: DbSession):
    # The lock makes a second request for the same frame wait until this one is
    # saved. Without it, two sales could both read "1 left" and both succeed.
    frame = get_frame_or_404(db, frame_id, lock=True)
    new_stock = frame.stock + data.change
    if not 0 <= new_stock <= MAX_INT:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Cannot change stock by {data.change}: there are {frame.stock} in stock",
        )
    frame.stock = new_stock
    save(db, frame)
    return frame
