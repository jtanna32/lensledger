# LensLedger backend

A REST API built with FastAPI, SQLAlchemy and PostgreSQL. It currently handles
customers, frames with stock, and orders.

## Run it on a Mac

You need Python 3.12 or newer and PostgreSQL. With [Homebrew](https://brew.sh):

```bash
brew install python@3.12 postgresql@17
brew services start postgresql@17
export PATH="$(brew --prefix postgresql@17)/bin:$PATH"
```

Then, from the root of the repository:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt

createdb lensledger
createdb lensledger_test

python -m alembic upgrade head
python -m app.seed
python -m uvicorn app.main:app --reload --port 8001
```

Open http://127.0.0.1:8001/docs to try every endpoint in the browser.

`python -m app.seed` adds a little made-up data. You can leave it out, and running
it again adds nothing. The `python -m` in front of each command makes sure the
project's own tools run, and not another copy on your computer.

## Run it on Linux

Install Python 3.12 and PostgreSQL with your package manager, then follow the
same steps from `cd backend`. Your Linux user needs a PostgreSQL role that may
create databases:

```bash
sudo -u postgres createuser --createdb "$USER"
```

If PostgreSQL asks for a password, or runs on another host or port, copy
`.env.example` to `.env` and put the right addresses there.

## Run the tests

```bash
python -m pytest
```

The tests use the `lensledger_test` database and empty it as they run. They
never touch `lensledger`.

## Endpoints

| Method | Path | What it does |
|---|---|---|
| POST | `/customers` | Create a customer |
| GET | `/customers` | List customers, with `search`, `limit` and `offset` |
| GET | `/customers/{id}` | Read one customer |
| PATCH | `/customers/{id}` | Change only the fields you send |
| POST | `/frames` | Create a frame |
| GET | `/frames` | List frames, with `search`, `in_stock`, `limit` and `offset` |
| GET | `/frames/{id}` | Read one frame |
| PATCH | `/frames/{id}` | Change only the fields you send, except stock |
| POST | `/frames/{id}/stock` | Add or remove stock, for example `{"change": -1}` |
| POST | `/orders` | Order one frame for one customer |
| GET | `/orders` | List orders, newest first, with `stage`, `customer_id`, `limit` and `offset` |
| GET | `/orders/{id}` | Read one order |
| POST | `/orders/{id}/stage` | Move an order on, for example `{"stage": "ready"}` |
| GET | `/health` | Check that the API is running |

Family members may share a phone number. The same name with the same phone is a
duplicate and returns `409 Conflict`.

Each frame has its own SKU, the shop's code for it. Stock can never go below
zero: removing more than the shop has returns `409 Conflict`. Prices come back as
text, such as `"2499.00"`, so that no rounding happens on the way.

An order moves one step at a time: `placed`, `in_progress`, `ready`, `collected`.
It can become `cancelled` at any step before `collected`. Any other move returns
`409 Conflict`. Placing an order takes one frame out of stock, and cancelling it
puts the frame back. The order keeps the price from the day it was placed.

## Change the database

Edit `app/models.py`, then create a migration, read it, and apply it:

```bash
python -m alembic revision --autogenerate -m "describe the change"
python -m alembic upgrade head
```
