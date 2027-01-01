"""The shape of the JSON that comes in and goes out of the API."""

import re
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
)

from app.models import OrderStage
from app.routers.common import MAX_INT


def remove_phone_separators(value: str) -> str:
    """Turn "+91 98765-43210" into "+919876543210"."""
    return re.sub(r"[\s().-]", "", value)


def check_phone(value: str) -> str:
    phone = remove_phone_separators(value)
    if not re.fullmatch(r"\+?[0-9]{7,15}", phone):
        raise ValueError("phone must have 7 to 15 digits, with an optional + in front")
    return phone


# PostgreSQL text cannot hold the invisible NUL character, so reject it early.
NO_NUL = r"^[^\x00]*$"

Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=120, pattern=NO_NUL
    ),
]
Phone = Annotated[str, AfterValidator(check_phone)]


class CustomerCreate(BaseModel):
    full_name: Name
    phone: Phone
    email: EmailStr | None = None


class CustomerUpdate(BaseModel):
    """Every field may be left out. Only the fields that are sent get changed.

    Sending null clears the email. Name and phone are required for a customer,
    so their types do not allow null.
    """

    full_name: Name = None
    phone: Phone = None
    email: EmailStr | None = None


class CustomerRead(BaseModel):
    # Lets Pydantic read values from a Customer database object.
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    phone: str
    email: str | None
    created_at: datetime
    updated_at: datetime


# A SKU is the shop's own code for an item. It is always stored in capitals.
Sku = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        max_length=40,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9-]*$",
    ),
]
BrandOrModel = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=80, pattern=NO_NUL
    ),
]
Colour = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=40, pattern=NO_NUL
    ),
]
Price = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]

MAX_STOCK_CHANGE = 10_000  # catches typing mistakes such as an extra zero


class FrameCreate(BaseModel):
    sku: Sku
    brand: BrandOrModel
    model: BrandOrModel
    colour: Colour
    price: Price
    stock: Annotated[int, Field(ge=0, le=MAX_STOCK_CHANGE)] = 0


class FrameUpdate(BaseModel):
    """Every field may be left out, but none may be null.

    Stock is not here on purpose. It changes through its own endpoint.
    """

    # Refuse unknown fields, so that sending stock here is an error and not ignored.
    model_config = ConfigDict(extra="forbid")

    sku: Sku = None
    brand: BrandOrModel = None
    model: BrandOrModel = None
    colour: Colour = None
    price: Price = None


class StockChange(BaseModel):
    """5 means five frames arrived. -1 means one frame was sold."""

    change: Annotated[int, Field(ge=-MAX_STOCK_CHANGE, le=MAX_STOCK_CHANGE)]


class FrameRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    brand: str
    model: str
    colour: str
    price: Decimal
    stock: int
    created_at: datetime
    updated_at: datetime


class OrderCreate(BaseModel):
    customer_id: Annotated[int, Field(ge=1, le=MAX_INT)]
    frame_id: Annotated[int, Field(ge=1, le=MAX_INT)]


class StageChange(BaseModel):
    stage: OrderStage


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    frame_id: int
    price: Decimal
    stage: OrderStage
    created_at: datetime
    updated_at: datetime
