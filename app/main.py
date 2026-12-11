import hmac
import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

import phonenumbers
from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

DB_PATH = Path(os.getenv("DATABASE_PATH", "orders.db"))
API_TOKEN = os.getenv("BOLNA_FUNCTION_TOKEN", "")
app = FastAPI(title="Order Confirmation API", version="1.0.0")


def normalize_phone(raw: str) -> str:
    value = raw.strip()
    try:
        parsed = phonenumbers.parse(value, None if value.startswith("+") else "IN")
    except phonenumbers.NumberParseException as exc:
        raise HTTPException(status_code=422, detail="Invalid phone number") from exc
    if not phonenumbers.is_valid_number(parsed):
        raise HTTPException(status_code=422, detail="Invalid phone number")
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                customer_name TEXT NOT NULL,
                phone_number TEXT NOT NULL UNIQUE,
                product_name TEXT NOT NULL,
                price_paise INTEGER NOT NULL CHECK(price_paise >= 0),
                currency TEXT NOT NULL DEFAULT 'INR',
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'confirmed', 'cancelled'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS order_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL,
                action TEXT NOT NULL,
                previous_status TEXT NOT NULL,
                new_status TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(order_id) REFERENCES orders(order_id)
            )
        """)


@app.on_event("startup")
def startup():
    init_db()


def require_token(authorization: str | None = Header(default=None)):
    if not API_TOKEN:
        raise HTTPException(status_code=503, detail="Backend token is not configured")
    expected = f"Bearer {API_TOKEN}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


class LookupRequest(BaseModel):
    phone_number: str = Field(min_length=8, max_length=20)


class OrderActionRequest(BaseModel):
    order_id: str = Field(min_length=1, max_length=64)
    phone_number: str = Field(min_length=8, max_length=20)


class OrderResponse(BaseModel):
    found: bool
    order_id: str | None = None
    customer_name: str | None = None
    product_name: str | None = None
    price: str | None = None
    status: str | None = None
    message: str


class ActionResponse(BaseModel):
    success: bool
    result: Literal["updated", "already_in_requested_state", "not_found", "conflict"]
    order_id: str | None = None
    status: str | None = None
    message: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/orders/lookup", response_model=OrderResponse, dependencies=[Depends(require_token)])
def lookup_order(payload: LookupRequest):
    phone = normalize_phone(payload.phone_number)
    with db() as conn:
        row = conn.execute(
            """SELECT order_id, customer_name, product_name, price_paise, currency, status
               FROM orders WHERE phone_number = ?""",
            (phone,),
        ).fetchone()
    if row is None:
        return OrderResponse(found=False, message="No order found for this phone number.")
    # The caller/agent must verify the person before speaking these fields aloud.
    price = f"{row['currency']} {row['price_paise'] / 100:,.2f}"
    return OrderResponse(
        found=True,
        order_id=row["order_id"],
        customer_name=row["customer_name"],
        product_name=row["product_name"],
        price=price,
        status=row["status"],
        message="Order found. Verify the customer's identity before disclosing order details.",
    )


def apply_action(payload: OrderActionRequest, target: str, action: str) -> ActionResponse:
    phone = normalize_phone(payload.phone_number)
    with db() as conn:
        row = conn.execute(
            "SELECT order_id, status FROM orders WHERE order_id = ? AND phone_number = ?",
            (payload.order_id, phone),
        ).fetchone()
        if row is None:
            return ActionResponse(
                success=False, result="not_found",
                message="Order was not found for this phone number.",
            )
        current = row["status"]
        if current == target:
            return ActionResponse(
                success=True, result="already_in_requested_state",
                order_id=row["order_id"], status=current,
                message=f"Order is already {target}.",
            )
        if current != "pending":
            return ActionResponse(
                success=False, result="conflict",
                order_id=row["order_id"], status=current,
                message=f"Order cannot be changed because its current status is {current}.",
            )
        cursor = conn.execute(
            "UPDATE orders SET status = ? WHERE order_id = ? AND phone_number = ? AND status = 'pending'",
            (target, row["order_id"], phone),
        )
        if cursor.rowcount != 1:
            latest = conn.execute("SELECT status FROM orders WHERE order_id = ?", (row["order_id"],)).fetchone()
            return ActionResponse(
                success=False, result="conflict", order_id=row["order_id"],
                status=latest["status"] if latest else None,
                message="Order changed concurrently. Do not claim the requested update succeeded.",
            )
        conn.execute(
            """INSERT INTO order_events(order_id, action, previous_status, new_status)
               VALUES (?, ?, 'pending', ?)""",
            (row["order_id"], action, target),
        )
    return ActionResponse(
        success=True, result="updated", order_id=row["order_id"], status=target,
        message=f"Order successfully {target}.",
    )


@app.post("/api/orders/confirm", response_model=ActionResponse, dependencies=[Depends(require_token)])
def confirm_order(payload: OrderActionRequest):
    return apply_action(payload, "confirmed", "confirm")


@app.post("/api/orders/cancel", response_model=ActionResponse, dependencies=[Depends(require_token)])
def cancel_order(payload: OrderActionRequest):
    return apply_action(payload, "cancelled", "cancel")
