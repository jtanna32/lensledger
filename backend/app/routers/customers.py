"""The /customers endpoints."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from app.database import DbSession
from app.models import Customer
from app.routers.common import MAX_INT, RecordId, commit_or_409
from app.schemas import (
    NO_NUL,
    CustomerCreate,
    CustomerRead,
    CustomerUpdate,
    remove_phone_separators,
)

router = APIRouter(prefix="/customers", tags=["customers"])


def get_customer_or_404(db: DbSession, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


def save(db: DbSession, customer: Customer) -> None:
    commit_or_409(
        db,
        unique_rule="uq_customers_phone_name",
        message="A customer with this name and phone already exists",
    )
    db.refresh(customer)


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def create_customer(data: CustomerCreate, db: DbSession):
    customer = Customer(**data.model_dump())
    db.add(customer)
    save(db, customer)
    return customer


@router.get("", response_model=list[CustomerRead])
def list_customers(
    db: DbSession,
    search: Annotated[
        str | None, Query(description="Part of a name or phone", pattern=NO_NUL)
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_INT)] = 0,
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
def read_customer(customer_id: RecordId, db: DbSession):
    return get_customer_or_404(db, customer_id)


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer(customer_id: RecordId, data: CustomerUpdate, db: DbSession):
    customer = get_customer_or_404(db, customer_id)
    # exclude_unset keeps only the fields that were really in the request.
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(customer, field, value)
    save(db, customer)
    return customer
