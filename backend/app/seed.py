"""Adds a little made-up data to try the API with. Run: python -m app.seed"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Customer, Frame, Order, OrderStage


def add_demo_data(db: Session) -> bool:
    """Add the demo data. Returns False, and adds nothing, if it is already there."""
    if db.scalar(select(Frame.id).where(Frame.sku == "DEMO-101")) is not None:
        return False

    asha = Customer(full_name="Asha Demo", phone="5550100001", email="asha@example.com")
    rohan = Customer(full_name="Rohan Demo", phone="5550100001")
    meera = Customer(full_name="Meera Demo", phone="5550100002")

    harbour = Frame(
        sku="DEMO-101",
        brand="Northlight",
        model="Harbour",
        colour="Black",
        price=Decimal("2499.00"),
        stock=5,
    )
    dune = Frame(
        sku="DEMO-102",
        brand="Copperline",
        model="Dune",
        colour="Brown",
        price=Decimal("1799.50"),
        stock=1,
    )
    willow = Frame(
        sku="DEMO-103",
        brand="Copperline",
        model="Willow",
        colour="Green",
        price=Decimal("3200.00"),
        stock=0,
    )
    db.add_all([asha, rohan, meera, harbour, dune, willow])
    db.flush()  # sends the rows to the database, which gives each one its id

    # The stock numbers above are what is left after these orders.
    for customer, frame, stage in [
        (asha, harbour, OrderStage.COLLECTED),
        (rohan, dune, OrderStage.IN_PROGRESS),
        (meera, willow, OrderStage.PLACED),
    ]:
        db.add(
            Order(
                customer_id=customer.id,
                frame_id=frame.id,
                price=frame.price,
                stage=stage,
            )
        )
    db.commit()
    return True


if __name__ == "__main__":
    with SessionLocal() as session:
        if add_demo_data(session):
            print("Added 3 customers, 3 frames and 3 orders.")
        else:
            print("The demo data is already there, so nothing was added.")
