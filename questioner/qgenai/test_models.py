#!/usr/bin/env python3
"""
Test script for database models.

This script tests the SQLAlchemy models by creating tables,
inserting dummy data, and fetching the data to verify
relationships work correctly.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the src directory to the path for imports
src_path = Path(__file__).parent / "apps" / "src"
sys.path.insert(0, str(src_path))

# Set environment variables for testing
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test_models.db"
os.environ["ENVIRONMENT"] = "test"

from database_connection.database_connection import test_database_models


async def main():
    """Main function to run the database model tests."""
    print("🚀 Starting database model tests...")
    print("=" * 50)

    try:
        await test_database_models()
        print("=" * 50)
        print("🎉 All tests passed successfully!")
    except Exception as e:
        print("=" * 50)
        print(f"❌ Tests failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())