"""Database tables, written as Python classes."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, Index, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(16))
    email: Mapped[str | None] = mapped_column(String(254))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


# Family members often share one phone number, so phone alone is not unique.
# The same name with the same phone is treated as the same person.
Index(
    "uq_customers_phone_name",
    Customer.phone,
    func.lower(Customer.full_name),
    unique=True,
)


class Frame(Base):
    """One frame model in one colour, with how many the shop has."""

    __tablename__ = "frames"
    # The database refuses these values even if the Python code has a bug.
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_frames_price"),
        CheckConstraint("stock >= 0", name="ck_frames_stock"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(40))
    brand: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(80))
    colour: Mapped[str] = mapped_column(String(40))
    # Numeric is exact. A float would give rounding mistakes with money.
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    stock: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


Index("uq_frames_sku", Frame.sku, unique=True)
