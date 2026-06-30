"""Seed Postgres with Products, Employees, Sales (~100 rows each) via Faker.

Run:  python -m db.seed
"""
import random
from datetime import date, timedelta

from faker import Faker

from db.postgres import get_connection

fake = Faker()
Faker.seed(42)
random.seed(42)

CATEGORIES = ["Electronics", "Home", "Office", "Sports", "Toys", "Beauty"]
DEPARTMENTS = ["Sales", "Marketing", "Support", "Engineering"]

DDL = """
DROP TABLE IF EXISTS sales CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS employees CASCADE;

CREATE TABLE products (
    product_id  SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    category    TEXT NOT NULL,
    price       NUMERIC(10,2) NOT NULL
);

CREATE TABLE employees (
    employee_id SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    department  TEXT NOT NULL,
    hire_date   DATE NOT NULL
);

CREATE TABLE sales (
    sale_id      SERIAL PRIMARY KEY,
    product_id   INTEGER NOT NULL REFERENCES products(product_id),
    employee_id  INTEGER NOT NULL REFERENCES employees(employee_id),
    quantity     INTEGER NOT NULL,
    total_amount NUMERIC(12,2) NOT NULL,
    sale_date    DATE NOT NULL
);
"""


def seed():
    conn = get_connection()
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute(DDL)

            # Products
            products = []
            for _ in range(100):
                price = round(random.uniform(99, 99999), 2)
                products.append((fake.unique.catch_phrase()[:60],
                                 random.choice(CATEGORIES), price))
            cur.executemany(
                "INSERT INTO products (name, category, price) VALUES (%s,%s,%s)",
                products,
            )

            # Employees (weighted toward Sales so the demo query is rich)
            employees = []
            for _ in range(100):
                dept = random.choices(DEPARTMENTS, weights=[5, 2, 2, 2])[0]
                hire = fake.date_between(start_date="-6y", end_date="-1m")
                employees.append((fake.name(), dept, hire))
            cur.executemany(
                "INSERT INTO employees (name, department, hire_date) VALUES (%s,%s,%s)",
                employees,
            )

            # Sales — spread across the last 6 months so "last month" returns data
            today = date.today()
            start = today - timedelta(days=180)
            span = (today - start).days
            sales = []
            for _ in range(100):
                pid = random.randint(1, 100)
                eid = random.randint(1, 100)
                qty = random.randint(1, 20)
                unit = round(random.uniform(99, 9999), 2)
                total = round(qty * unit, 2)
                sdate = start + timedelta(days=random.randint(0, span))
                sales.append((pid, eid, qty, total, sdate))
            cur.executemany(
                "INSERT INTO sales (product_id, employee_id, quantity, total_amount, sale_date) "
                "VALUES (%s,%s,%s,%s,%s)",
                sales,
            )

        conn.commit()
        print("Seeded: 100 products, 100 employees, 100 sales.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    seed()
