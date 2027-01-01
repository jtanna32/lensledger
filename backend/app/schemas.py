"""The shape of the JSON that comes in and goes out of the API."""

import re
from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    StringConstraints,
)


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
