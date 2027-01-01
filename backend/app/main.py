"""Creates the FastAPI app. Start it with:

python -m uvicorn app.main:app --reload --port 8001
"""

from fastapi import FastAPI

from app.routers import customers, frames, orders

app = FastAPI(
    title="LensLedger API",
    description="Order tracking for optical shops",
    version="0.1.0",
)
app.include_router(customers.router)
app.include_router(frames.router)
app.include_router(orders.router)


@app.get("/health", tags=["health"])
def health():
    """Shows that the API is running. It does not check the database."""
    return {"status": "ok"}
