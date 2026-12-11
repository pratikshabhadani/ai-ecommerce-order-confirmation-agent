import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.getenv("DATABASE_PATH", "orders.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Replace TEST_PHONE_NUMBER with the phone number you enter in Bolna's
# "Get a call from agent" screen. Keep the leading +91.
orders = [
    ("ORD1001", "Aarav Sharma", "+916205217824", "Wireless Earbuds", 149900, "INR", "pending"),
    ("ORD1002", "Saksham Bhadani", "+917945628917", "Smart Watch", 329900, "INR", "pending"),
    ("ORD1003", "Madhu Devi", "+919835743891", "Bluetooth Speaker", 219900, "INR", "pending"),
    ("ORD1004", "Sanjay Kumar", "+919435638208", "Power Bank", 99900, "INR", "pending"),
    ("ORD1005", "Vivaan Kumar", "+919999999991", "Phone Case", 49900, "INR", "pending"),
    ("ORD1006", "Ira Patel", "+919999999992", "USB-C Charger", 79900, "INR", "pending"),
    ("ORD1007", "Reyansh Das", "+919999999993", "Wireless Mouse", 89900, "INR", "pending"),
    ("ORD1008", "Sara Khan", "+919999999994", "Keyboard", 189900, "INR", "pending"),
    ("ORD1009", "Arjun Mehta", "+919999999995", "Laptop Stand", 129900, "INR", "pending"),
    ("ORD1010", "Myra Joshi", "+919999999996", "Desk Lamp", 109900, "INR", "pending"),
]

conn = sqlite3.connect(DB_PATH)
conn.execute("""
CREATE TABLE IF NOT EXISTS orders (
 order_id TEXT PRIMARY KEY, customer_name TEXT NOT NULL,
 phone_number TEXT NOT NULL UNIQUE, product_name TEXT NOT NULL,
 price_paise INTEGER NOT NULL CHECK(price_paise >= 0),
 currency TEXT NOT NULL DEFAULT 'INR',
 status TEXT NOT NULL DEFAULT 'pending'
 CHECK(status IN ('pending','confirmed','cancelled'))
)
""")
conn.execute("""
CREATE TABLE IF NOT EXISTS order_events (
 event_id INTEGER PRIMARY KEY AUTOINCREMENT,
 order_id TEXT NOT NULL, action TEXT NOT NULL,
 previous_status TEXT NOT NULL, new_status TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(order_id) REFERENCES orders(order_id)
)
""")
for row in orders:
    conn.execute("""
    INSERT INTO orders(order_id, customer_name, phone_number, product_name, price_paise, currency, status)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(order_id) DO UPDATE SET
      customer_name=excluded.customer_name, phone_number=excluded.phone_number,
      product_name=excluded.product_name, price_paise=excluded.price_paise,
      currency=excluded.currency, status=excluded.status
    """, row)
conn.commit()
conn.close()
print(f"Seeded {len(orders)} sample orders in {DB_PATH}")
