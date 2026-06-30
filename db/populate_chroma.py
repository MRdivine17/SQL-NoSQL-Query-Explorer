"""Populate ChromaDB 'schema_docs' with natural-language schema descriptions.

Covers BOTH engines (Postgres tables + Mongo collections) so the Schema Lookup
node can pull context regardless of which backend the user targets.

Run:  python -m db.populate_chroma
"""
from db.chroma_client import get_collection

# Each doc = one table/collection or one notable column, in plain English.
SCHEMA_DOCS = [
    # ---- products ----
    ("products_table",
     "The products table (Mongo collection 'products') is the catalog of items "
     "the company sells. One row per product."),
    ("products_product_id",
     "products.product_id is an INTEGER primary key uniquely identifying a product. "
     "It is referenced by sales.product_id as a foreign key."),
    ("products_name",
     "products.name is a TEXT column with the product's display name."),
    ("products_category",
     "products.category is a TEXT column grouping products, e.g. Electronics, "
     "Home, Office, Sports, Toys, Beauty."),
    ("products_price",
     "products.price is a NUMERIC column with the unit list price in rupees."),

    # ---- employees ----
    ("employees_table",
     "The employees table (Mongo collection 'employees') lists staff. One row per "
     "employee. Salespeople have department = 'Sales'."),
    ("employees_employee_id",
     "employees.employee_id is an INTEGER primary key. Referenced by "
     "sales.employee_id as a foreign key linking a sale to the staffer who made it."),
    ("employees_name",
     "employees.name is a TEXT column with the employee's full name."),
    ("employees_department",
     "employees.department is a TEXT column, e.g. Sales, Marketing, Support, "
     "Engineering. Filter on 'Sales' to find salespeople."),
    ("employees_hire_date",
     "employees.hire_date is a DATE column for when the employee joined."),

    # ---- sales ----
    ("sales_table",
     "The sales table (Mongo collection 'sales') records each transaction. One row "
     "per sale. Join to employees via employee_id and to products via product_id."),
    ("sales_sale_id",
     "sales.sale_id is an INTEGER primary key for each transaction."),
    ("sales_product_id",
     "sales.product_id is an INTEGER foreign key referencing products.product_id."),
    ("sales_employee_id",
     "sales.employee_id is an INTEGER foreign key referencing employees.employee_id "
     "— the salesperson responsible for the transaction."),
    ("sales_quantity",
     "sales.quantity is an INTEGER count of units sold in the transaction."),
    ("sales_total_amount",
     "sales.total_amount is a NUMERIC column: revenue in rupees for the transaction. "
     "Sum it to measure performance; the top salesperson has the highest SUM."),
    ("sales_sale_date",
     "sales.sale_date is a DATE column used for time-based filtering, e.g. "
     "'last month' means the previous calendar month relative to today."),
]


def populate():
    col = get_collection()
    # Wipe and reload for idempotency.
    existing = col.get()
    if existing["ids"]:
        col.delete(ids=existing["ids"])

    ids = [d[0] for d in SCHEMA_DOCS]
    docs = [d[1] for d in SCHEMA_DOCS]
    col.add(ids=ids, documents=docs)  # Chroma embeds with its local model
    print(f"Populated ChromaDB 'schema_docs' with {len(docs)} schema descriptions.")


if __name__ == "__main__":
    populate()
