"""Running example: a small FastAPI service (chapter 13)."""
import asyncio
from typing import Annotated
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="orders")

class OrderIn(BaseModel):
    sku: Annotated[str, Field(pattern=r"^[A-Z]{3}-\d{4}$")]
    quantity: Annotated[int, Field(gt=0, le=100)]
    note: str | None = None

class OrderOut(OrderIn):
    id: int

DB: dict[int, OrderOut] = {}

@app.post("/orders", status_code=201)
async def create_order(order: OrderIn) -> OrderOut:
    await asyncio.sleep(0)                      # stands in for an async DB call
    out = OrderOut(id=len(DB) + 1, **order.model_dump())
    DB[out.id] = out
    return out

@app.get("/orders/{order_id}")
async def get_order(order_id: int) -> OrderOut:
    if order_id not in DB:
        raise HTTPException(status_code=404, detail="order not found")
    return DB[order_id]
