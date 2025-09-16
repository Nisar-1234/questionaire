#!/usr/bin/env python3
"""
Demo script showing how to use the file upload API.

This script demonstrates how to start the server and test the file upload
endpoint using HTTP requests.
"""

import asyncio
import uvicorn
import sys
from pathlib import Path

# Add the src directory to the path for imports
src_path = Path(__file__).parent / "apps" / "src"
sys.path.insert(0, str(src_path))

# Set environment variables for demo
import os
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///demo_qgenai.db"
os.environ["ENVIRONMENT"] = "development"

from main import app


def create_sample_pdf():
    """Create a sample PDF file for testing."""
    sample_content = """
# Sample Physics Chapter: Wave Optics

## Introduction
Wave optics is the branch of optics that studies the wave nature of light.

## Key Concepts
1. Interference of light
2. Diffraction patterns
3. Polarization
4. Young's double-slit experiment

## Problems
1. Calculate the wavelength of light if the frequency is 5 × 10^14 Hz.
2. Explain the concept of coherent light sources.
3. Derive the formula for fringe width in Young's double-slit experiment.

This is sample content for testing the file upload functionality.
    """.strip()

    # Create sample file
    sample_file = Path("sample_physics_chapter.txt")
    with open(sample_file, "w", encoding="utf-8") as f:
        f.write(sample_content)

    print(f"✅ Created sample file: {sample_file}")
    return sample_file


def print_api_info():
    """Print API information and usage examples."""
    print("\n" + "=" * 60)
    print("🚀 QGenAI File Upload API Demo")
    print("=" * 60)
    print("\n📋 API Endpoints:")
    print("• Health Check: GET  http://localhost:8001/api/v1/health")
    print("• File Upload:  POST http://localhost:8001/api/v1/files/upload")
    print("• List Files:   GET  http://localhost:8001/api/v1/files/list")
    print("• Get Metadata: GET  http://localhost:8001/api/v1/files/metadata/{file_id}")
    print("• Delete File:  DEL  http://localhost:8001/api/v1/files/{file_id}")

    print("\n📚 Interactive API Documentation:")
    print("• Swagger UI: http://localhost:8001/docs")
    print("• ReDoc:      http://localhost:8001/redoc")

    print("\n🧪 Testing with curl:")
    print("""
# Test file upload
curl -X POST "http://localhost:8001/api/v1/files/upload" \\
     -F "file=@sample_physics_chapter.txt" \\
     -F "grade=12" \\
     -F "subject=Physics" \\
     -F "chapter=Wave Optics" \\
     -F "board=CBSE"

# List uploaded files
curl -X GET "http://localhost:8001/api/v1/files/list"

# Get file metadata (replace {file_id} with actual ID)
curl -X GET "http://localhost:8001/api/v1/files/metadata/1"
    """)

    print("\n🔧 Testing with Python requests:")
    print("""
import requests

# Upload file
with open('sample_physics_chapter.txt', 'rb') as f:
    response = requests.post(
        'http://localhost:8001/api/v1/files/upload',
        files={'file': f},
        data={
            'grade': 12,
            'subject': 'Physics',
            'chapter': 'Wave Optics',
            'board': 'CBSE'
        }
    )
    print(response.json())
    """)

    print("\n📁 Folder Structure Created:")
    print("upload/artifacts/cbse/12/physics/wave_optics/filename.txt")

    print("\n" + "=" * 60)


async def main():
    """Main demo function."""
    print("🎬 Starting QGenAI File Upload API Demo...")

    # Create sample file
    sample_file = create_sample_pdf()

    # Print API information
    print_api_info()

    print("🚀 Starting server at http://localhost:8001")
    print("   Press Ctrl+C to stop the server")
    print("   Use the endpoints above to test file upload functionality")

    try:
        # Start the server
        config = uvicorn.Config(
            app,
            host="0.0.0.0",
            port=8001,
            log_level="info"
        )
        server = uvicorn.Server(config)
        await server.serve()

    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")

    finally:
        # Cleanup
        if sample_file.exists():
            sample_file.unlink()
            print(f"🧹 Cleaned up sample file: {sample_file}")


if __name__ == "__main__":
    asyncio.run(main())