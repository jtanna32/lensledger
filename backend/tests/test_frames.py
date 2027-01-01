"""Tests for /frames. All brands, models and prices are made up."""

from concurrent.futures import ThreadPoolExecutor

import pytest

FRAME = {
    "sku": "NL-101-BLK",
    "brand": "Northlight",
    "model": "Harbour",
    "colour": "Black",
    "price": "2499.00",
    "stock": 3,
}


def add(client, **changes):
    response = client.post("/frames", json=FRAME | changes)
    assert response.status_code == 201, response.text
    return response.json()


def change_stock(client, frame, change):
    return client.post(f"/frames/{frame['id']}/stock", json={"change": change})


def test_create_then_read(client):
    created = add(client, sku=" nl-101-blk ")

    assert created["sku"] == "NL-101-BLK"
    assert created["price"] == "2499.00"
    assert created["stock"] == 3
    assert client.get(f"/frames/{created['id']}").json() == created


@pytest.mark.parametrize(
    "changes",
    [
        {"sku": "has space"},
        {"brand": " "},
        {"price": "-1"},
        {"price": "10.999"},
        {"stock": -1},
    ],
)
def test_create_rejects_bad_data(client, changes):
    assert client.post("/frames", json=FRAME | changes).status_code == 422


def test_sku_must_be_unique(client):
    add(client)
    other = add(client, sku="NL-102")

    assert client.post("/frames", json=FRAME | {"sku": "nl-101-blk"}).status_code == 409
    response = client.patch(f"/frames/{other['id']}", json={"sku": "NL-101-BLK"})
    assert response.status_code == 409


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, ["CO-7", "NL-101-BLK"]),
        ({"search": "north"}, ["NL-101-BLK"]),
        ({"search": "co-"}, ["CO-7"]),
        ({"in_stock": True}, ["NL-101-BLK"]),
        ({"in_stock": False}, ["CO-7"]),
    ],
)
def test_list_and_filter(client, params, expected):
    add(client)
    add(client, sku="CO-7", brand="Copperline", model="Dune", stock=0)

    response = client.get("/frames", params=params)

    assert [frame["sku"] for frame in response.json()] == expected


def test_update_changes_price_but_never_stock(client):
    frame = add(client)
    url = f"/frames/{frame['id']}"

    updated = client.patch(url, json={"price": "1999.50"}).json()

    assert (updated["price"], updated["stock"]) == ("1999.50", 3)
    assert client.patch(url, json={"stock": 50}).status_code == 422


def test_stock_goes_up_and_down_but_not_below_zero(client):
    frame = add(client, stock=3)

    assert change_stock(client, frame, 2).json()["stock"] == 5
    assert change_stock(client, frame, -5).json()["stock"] == 0
    assert change_stock(client, frame, -1).status_code == 409
    assert client.get(f"/frames/{frame['id']}").json()["stock"] == 0


def test_sales_at_the_same_moment_cannot_oversell(client):
    frame = add(client, stock=3)

    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = pool.map(lambda _: change_stock(client, frame, -1), range(8))
        codes = sorted(response.status_code for response in responses)

    assert codes == [200] * 3 + [409] * 5
    assert client.get(f"/frames/{frame['id']}").json()["stock"] == 0


def test_unknown_frame(client):
    assert client.get("/frames/999").status_code == 404
    assert client.patch("/frames/999", json={}).status_code == 404
    assert change_stock(client, {"id": 999}, 1).status_code == 404
