"""The /customers endpoints."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app.database import DbSession
from app.models import Customer
from app.schemas import (
    NO_NUL,
    CustomerCreate,
    CustomerRead,
    CustomerUpdate,
    remove_phone_separators,
)

router = APIRouter(prefix="/customers", tags=["customers"])

MAX_ID = 2_147_483_647  # the largest value a PostgreSQL integer column can hold
CustomerId = Annotated[int, Path(ge=1, le=MAX_ID)]


def get_customer_or_404(db: DbSession, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


def save_or_409(db: DbSession, customer: Customer) -> None:
    """Commit, and turn a broken uniqueness rule into a clear 409 error."""
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.diag.constraint_name != "uq_customers_phone_name":
            raise
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "A customer with this name and phone already exists",
        ) from error
    db.refresh(customer)


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def create_customer(data: CustomerCreate, db: DbSession):
    customer = Customer(**data.model_dump())
    db.add(customer)
    save_or_409(db, customer)
    return customer


@router.get("", response_model=list[CustomerRead])
def list_customers(
    db: DbSession,
    search: Annotated[
        str | None, Query(description="Part of a name or phone", pattern=NO_NUL)
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_ID)] = 0,
):
    query = select(Customer).order_by(Customer.full_name, Customer.id)
    if search and search.strip():
        # autoescape makes % and _ in the search text match literally.
        matches = [Customer.full_name.icontains(search.strip(), autoescape=True)]
        if phone := remove_phone_separators(search):
            matches.append(Customer.phone.contains(phone, autoescape=True))
        query = query.where(or_(*matches))
    return db.scalars(query.limit(limit).offset(offset)).all()


@router.get("/{customer_id}", response_model=CustomerRead)
def read_customer(customer_id: CustomerId, db: DbSession):
    return get_customer_or_404(db, customer_id)


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer(customer_id: CustomerId, data: CustomerUpdate, db: DbSession):
    customer = get_customer_or_404(db, customer_id)
    # exclude_unset keeps only the fields that were really in the request.
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(customer, field, value)
    save_or_409(db, customer)
    return customer
