#!/usr/bin/env python3
"""
Simple runner script for the QGenAI FastAPI application.
"""

import uvicorn
from main import app

if __name__ == "__main__":
    print("🚀 Starting Simplified QGenAI FastAPI application...")
    print("📝 API Documentation: http://localhost:8000/docs")
    print("🔗 Health check: http://localhost:8000/health")
    print("📤 Upload PDF: POST http://localhost:8000/upload")
    print("🧠 Generate Questions: POST http://localhost:8000/generate")
    print("=" * 60)

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )