#!/usr/bin/env python
"""Initialize database with tables and pgvector extension."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.database import init_db
from app.config import settings


async def main():
    print("Initializing database...")
    print(f"Database URL: {settings.database_url}")

    try:
        await init_db()
        print("✅ Database initialized successfully!")
        print("Tables created:")
        print("  - businesses")
        print("  - categories")
        print("  - sources")
        print("  - product_types")
        print("  - products")
        print("  - product_variations")
        print("  - product_images")
        print("  - warehouses")
        print("  - inventory")
        print("\npgvector extension enabled for image embeddings.")
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())