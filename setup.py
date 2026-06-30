"""One-shot setup: seed Postgres, seed Mongo, populate ChromaDB.

Run after `docker compose up -d` and after creating .env:
    python setup.py
"""
from db.seed import seed as seed_pg
from db.seed_mongo import seed as seed_mongo
from db.populate_chroma import populate as populate_chroma


def main():
    print("1/3 Seeding Postgres...")
    seed_pg()
    print("2/3 Seeding Mongo...")
    try:
        seed_mongo()
    except Exception as e:
        print(f"   (skipped Mongo: {e})")
    print("3/3 Populating ChromaDB...")
    populate_chroma()
    print("Done.")


if __name__ == "__main__":
    main()
