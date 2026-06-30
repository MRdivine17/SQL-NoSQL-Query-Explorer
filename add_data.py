"""Add your own data to BOTH databases at once (Postgres + Mongo, kept in sync).

This APPENDS rows — it does not drop/wipe anything (unlike db/seed.py).
Postgres assigns the id (SERIAL); the same id is mirrored into Mongo so the SQL
and NoSQL answers stay identical.

USAGE
-----
1) Quick edit:  change DEFAULT_DATA below, then run:
       python add_data.py

2) Custom file: put your rows in a JSON file and pass it:
       python add_data.py my_data.json

JSON / DEFAULT_DATA shape
-------------------------
{
  "products":  [ {"name": "...", "category": "...", "price": 0} ],
  "employees": [ {"name": "...", "department": "...", "hire_date": "YYYY-MM-DD"} ],
  "sales":     [ {"product_id": 1, "employee_id": 1, "quantity": 1,
                  "total_amount": 0, "sale_date": "YYYY-MM-DD"} ]
}

Notes
- For "sales", product_id and employee_id MUST reference rows that already exist
  (either seeded, or products/employees you add in the SAME run — added first).
- Any section you omit is simply skipped.
"""
import json
import sys
from datetime import datetime

from db.postgres import get_connection
from db.mongo import get_db

# ─────────────────────────────────────────────────────────────────────────────
# Edit this for the quick path (python add_data.py). Or pass a JSON file instead.
# ─────────────────────────────────────────────────────────────────────────────
DEFAULT_DATA = {
    "products": [
        {"name": "Steel Water Bottle", "category": "Sports", "price": 499.00},
        {"name": "Standing Desk",      "category": "Office", "price": 12999.00},
    ],
    "employees": [
        {"name": "Arjun Mehta", "department": "Sales", "hire_date": "2025-03-01"},
    ],
    "sales": [
        # product_id / employee_id must already exist (e.g. 1 and 1 from the seed)
        {"product_id": 1, "employee_id": 1, "quantity": 3,
         "total_amount": 1497.00, "sale_date": "2026-06-15"},
    ],
}


def _dt(s):
    return datetime.strptime(s, "%Y-%m-%d")


def add_data(data: dict):
    conn = get_connection()
    conn.autocommit = False
    mdb = get_db()
    counts = {"products": 0, "employees": 0, "sales": 0}
    try:
        with conn.cursor() as cur:
            # products
            for p in data.get("products", []):
                cur.execute(
                    "INSERT INTO products (name, category, price) "
                    "VALUES (%s,%s,%s) RETURNING product_id",
                    (p["name"], p["category"], p["price"]))
                pid = cur.fetchone()[0]
                mdb.products.insert_one(
                    {"product_id": pid, "name": p["name"],
                     "category": p["category"], "price": p["price"]})
                counts["products"] += 1

            # employees
            for e in data.get("employees", []):
                cur.execute(
                    "INSERT INTO employees (name, department, hire_date) "
                    "VALUES (%s,%s,%s) RETURNING employee_id",
                    (e["name"], e["department"], e["hire_date"]))
                eid = cur.fetchone()[0]
                mdb.employees.insert_one(
                    {"employee_id": eid, "name": e["name"],
                     "department": e["department"], "hire_date": _dt(e["hire_date"])})
                counts["employees"] += 1

            # sales
            for s in data.get("sales", []):
                cur.execute(
                    "INSERT INTO sales (product_id, employee_id, quantity, "
                    "total_amount, sale_date) VALUES (%s,%s,%s,%s,%s) RETURNING sale_id",
                    (s["product_id"], s["employee_id"], s["quantity"],
                     s["total_amount"], s["sale_date"]))
                sid = cur.fetchone()[0]
                mdb.sales.insert_one(
                    {"sale_id": sid, "product_id": s["product_id"],
                     "employee_id": s["employee_id"], "quantity": s["quantity"],
                     "total_amount": s["total_amount"], "sale_date": _dt(s["sale_date"])})
                counts["sales"] += 1

        conn.commit()
        print(f"Added -> products: {counts['products']}, "
              f"employees: {counts['employees']}, sales: {counts['sales']} "
              f"(into BOTH Postgres and Mongo).")
    except Exception:
        conn.rollback()
        print("Failed — rolled back Postgres. (Check that referenced "
              "product_id/employee_id exist.)")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            payload = json.load(f)
        print(f"Loaded data from {sys.argv[1]}")
    else:
        payload = DEFAULT_DATA
        print("Using DEFAULT_DATA (edit add_data.py, or pass a JSON file).")
    add_data(payload)
