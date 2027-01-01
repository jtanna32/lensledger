"""Tests for /customers. All names and numbers are made up."""

import pytest

PARENT = {
    "full_name": "Demo Parent",
    "phone": "+1 202-555-0101",
    "email": "parent@example.com",
}


def add(client, **changes):
    response = client.post("/customers", json=PARENT | changes)
    assert response.status_code == 201, response.text
    return response.json()


def names(response):
    assert response.status_code == 200, response.text
    return [customer["full_name"] for customer in response.json()]


def test_create_then_read(client):
    created = add(client, full_name="  Demo Parent ")

    assert created["full_name"] == "Demo Parent"
    assert created["phone"] == "+12025550101"
    assert client.get(f"/customers/{created['id']}").json() == created


@pytest.mark.parametrize(
    "changes",
    [
        {"full_name": "   "},
        {"full_name": "A\x00sha"},
        {"phone": "12ab"},
        {"phone": None},
        {"email": "nope"},
    ],
)
def test_create_rejects_bad_data(client, changes):
    response = client.post("/customers", json=PARENT | changes)

    assert response.status_code == 422
    assert client.get("/customers").json() == []


def test_same_name_and_phone_is_a_duplicate(client):
    add(client)

    response = client.post(
        "/customers",
        json=PARENT | {"full_name": "demo parent", "phone": "+12025550101"},
    )

    assert response.status_code == 409


def test_family_can_share_a_phone(client):
    add(client)
    add(client, full_name="Demo Child")

    assert names(client.get("/customers")) == ["Demo Child", "Demo Parent"]


@pytest.mark.parametrize(
    ("search", "expected"),
    [
        ("PARENT", ["Demo Parent"]),
        ("202-555 01", ["Demo Parent"]),
        ("303", ["Demo Neighbour"]),
        ("%", []),
        ("-", []),
    ],
)
def test_search(client, search, expected):
    add(client)
    add(client, full_name="Demo Neighbour", phone="3035550102")

    response = client.get("/customers", params={"search": search})

    assert names(response) == expected


def test_search_rejects_nul_character(client):
    assert client.get("/customers?search=%00").status_code == 422


def test_list_in_pages(client):
    for name in ["Demo C", "Demo A", "Demo B"]:
        add(client, full_name=name)

    assert names(client.get("/customers?limit=2")) == ["Demo A", "Demo B"]
    assert names(client.get("/customers?limit=2&offset=2")) == ["Demo C"]


def test_update_changes_only_the_fields_sent(client):
    before = add(client)

    response = client.patch(f"/customers/{before['id']}", json={"phone": "2025550103"})

    assert response.status_code == 200
    after = response.json()
    assert after["updated_at"] > before["updated_at"]
    assert after == before | {
        "phone": "2025550103",
        "updated_at": after["updated_at"],
    }


def test_update_can_clear_email_but_not_name(client):
    url = f"/customers/{add(client)['id']}"

    assert client.patch(url, json={"email": None}).json()["email"] is None
    assert client.patch(url, json={"full_name": None}).status_code == 422


def test_update_cannot_create_a_duplicate(client):
    add(client)
    child = add(client, full_name="Demo Child")

    response = client.patch(
        f"/customers/{child['id']}", json={"full_name": "Demo Parent"}
    )

    assert response.status_code == 409


def test_unknown_customer(client):
    assert client.get("/customers/999").status_code == 404
    assert client.patch("/customers/999", json={}).status_code == 404
    assert client.get("/customers/99999999999").status_code == 422
