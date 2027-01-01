"""Tests for /orders. All names, brands and prices are made up."""

from concurrent.futures import ThreadPoolExecutor

import pytest


@pytest.fixture
def customer(client):
    data = {"full_name": "Demo Customer One", "phone": "2025550101"}
    return client.post("/customers", json=data).json()


@pytest.fixture
def frame(client):
    data = {
        "sku": "NL-101",
        "brand": "Northlight",
        "model": "Harbour",
        "colour": "Black",
        "price": "2499.00",
        "stock": 2,
    }
    return client.post("/frames", json=data).json()


def place(client, customer, frame):
    data = {"customer_id": customer["id"], "frame_id": frame["id"]}
    return client.post("/orders", json=data)


def move(client, order, stage):
    return client.post(f"/orders/{order['id']}/stage", json={"stage": stage})


def stock_of(client, frame):
    return client.get(f"/frames/{frame['id']}").json()["stock"]


def test_placing_an_order_takes_one_frame(client, customer, frame):
    response = place(client, customer, frame)

    assert response.status_code == 201
    order = response.json()
    assert order["stage"] == "placed"
    assert order["price"] == "2499.00"
    assert client.get(f"/orders/{order['id']}").json() == order
    assert stock_of(client, frame) == 1


def test_order_keeps_its_price(client, customer, frame):
    order = place(client, customer, frame).json()

    client.patch(f"/frames/{frame['id']}", json={"price": "3000.00"})

    assert client.get(f"/orders/{order['id']}").json()["price"] == "2499.00"


def test_order_needs_a_real_customer_and_frame(client, customer, frame):
    assert place(client, {"id": 999}, frame).status_code == 404
    assert place(client, customer, {"id": 999}).status_code == 404
    assert stock_of(client, frame) == 2


def test_order_moves_through_every_stage(client, customer, frame):
    order = place(client, customer, frame).json()

    for stage in ["in_progress", "ready", "collected"]:
        response = move(client, order, stage)
        assert response.status_code == 200
        assert response.json()["stage"] == stage

    assert move(client, order, "cancelled").status_code == 409
    assert stock_of(client, frame) == 1


def test_order_cannot_skip_repeat_or_invent_a_stage(client, customer, frame):
    order = place(client, customer, frame).json()

    assert move(client, order, "ready").status_code == 409
    assert move(client, order, "placed").status_code == 409
    assert move(client, order, "lost").status_code == 422
    assert client.get(f"/orders/{order['id']}").json()["stage"] == "placed"


@pytest.mark.parametrize("steps", [[], ["in_progress"], ["in_progress", "ready"]])
def test_cancelling_puts_the_frame_back(client, customer, frame, steps):
    order = place(client, customer, frame).json()
    for stage in steps:
        move(client, order, stage)

    assert move(client, order, "cancelled").json()["stage"] == "cancelled"
    assert stock_of(client, frame) == 2


def test_orders_at_the_same_moment_cannot_oversell(client, customer, frame):
    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = pool.map(lambda _: place(client, customer, frame), range(8))
        codes = sorted(response.status_code for response in responses)

    assert codes == [201] * 2 + [409] * 6
    assert stock_of(client, frame) == 0
    assert len(client.get("/orders").json()) == 2


def test_cancelling_twice_at_once_returns_one_frame(client, customer, frame):
    order = place(client, customer, frame).json()

    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = pool.map(lambda _: move(client, order, "cancelled"), range(8))
        codes = sorted(response.status_code for response in responses)

    assert codes == [200] + [409] * 7
    assert stock_of(client, frame) == 2


def test_list_newest_first_and_filter(client, customer, frame):
    data = {"full_name": "Demo Customer Two", "phone": "2025550101"}
    other = client.post("/customers", json=data).json()
    first = place(client, customer, frame).json()
    second = place(client, other, frame).json()
    move(client, second, "in_progress")

    def ids(**params):
        return [order["id"] for order in client.get("/orders", params=params).json()]

    assert ids() == [second["id"], first["id"]]
    assert ids(stage="placed") == [first["id"]]
    assert ids(customer_id=other["id"]) == [second["id"]]


def test_unknown_order(client):
    assert client.get("/orders/999").status_code == 404
    assert move(client, {"id": 999}, "ready").status_code == 404
