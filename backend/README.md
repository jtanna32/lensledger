# LensLedger backend

A REST API built with FastAPI, SQLAlchemy and PostgreSQL. It currently handles
customers, and frames with stock.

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
pip install -r requirements-dev.txt

createdb lensledger
createdb lensledger_test

alembic upgrade head
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to try every endpoint in the browser.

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
pytest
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
| GET | `/health` | Check that the API is running |

Family members may share a phone number. The same name with the same phone is a
duplicate and returns `409 Conflict`.

Each frame has its own SKU, the shop's code for it. Stock can never go below
zero: removing more than the shop has returns `409 Conflict`. Prices come back as
text, such as `"2499.00"`, so that no rounding happens on the way.

## Change the database

Edit `app/models.py`, then create a migration, read it, and apply it:

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```
