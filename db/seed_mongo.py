"""Seed MongoDB with the same products/employees/sales data (~100 docs each).

Mirrors db/seed.py so SQL and NoSQL answers match. Run:  python -m db.seed_mongo
"""
import random
from datetime import date, datetime, timedelta

from faker import Faker

from db.mongo import get_db

fake = Faker()
Faker.seed(42)
random.seed(42)

CATEGORIES = ["Electronics", "Home", "Office", "Sports", "Toys", "Beauty"]
DEPARTMENTS = ["Sales", "Marketing", "Support", "Engineering"]


def _dt(d: date) -> datetime:
    return datetime(d.year, d.month, d.day)


def seed():
    db = get_db()
    db.products.drop()
    db.employees.drop()
    db.sales.drop()

    products = []
    for i in range(1, 101):
        products.append({
            "product_id": i,
            "name": fake.unique.catch_phrase()[:60],
            "category": random.choice(CATEGORIES),
            "price": round(random.uniform(99, 99999), 2),
        })
    db.products.insert_many(products)

    employees = []
    for i in range(1, 101):
        dept = random.choices(DEPARTMENTS, weights=[5, 2, 2, 2])[0]
        hire = fake.date_between(start_date="-6y", end_date="-1m")
        employees.append({
            "employee_id": i,
            "name": fake.name(),
            "department": dept,
            "hire_date": _dt(hire),
        })
    db.employees.insert_many(employees)

    today = date.today()
    start = today - timedelta(days=180)
    span = (today - start).days
    sales = []
    for i in range(1, 101):
        qty = random.randint(1, 20)
        unit = round(random.uniform(99, 9999), 2)
        sdate = start + timedelta(days=random.randint(0, span))
        sales.append({
            "sale_id": i,
            "product_id": random.randint(1, 100),
            "employee_id": random.randint(1, 100),
            "quantity": qty,
            "total_amount": round(qty * unit, 2),
            "sale_date": _dt(sdate),
        })
    db.sales.insert_many(sales)

    print("Seeded Mongo: 100 products, 100 employees, 100 sales.")


if __name__ == "__main__":
    seed()
