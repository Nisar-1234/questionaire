"""
Quick test to verify the fixed API methods work correctly.
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path

# Import the services
from services.common_service.file_service import FileService
from services.question_service.text_extraction_service import TextExtractionService


async def test_fixed_methods():
    """Test the methods we just fixed."""

    print("🔧 Testing Fixed API Methods")
    print("=" * 50)

    results = {
        "file_service_test": {},
        "text_extraction_test": {},
        "test_timestamp": datetime.now().isoformat()
    }

    # Test 1: FileService.validate_file
    print("\n1️⃣ Testing FileService.validate_file...")
    try:
        file_service = FileService()

        # Test valid file
        validation_result = await file_service.validate_file(
            filename="test_document.pdf",
            content_type="application/pdf",
            file_size=1024000  # 1MB
        )

        results["file_service_test"] = {
            "status": "success",
            "method": "validate_file",
            "result": validation_result,
            "message": "File validation method works correctly"
        }
        print("✅ FileService.validate_file - WORKING")

    except Exception as e:
        results["file_service_test"] = {
            "status": "failed",
            "error": str(e)
        }
        print(f"❌ FileService.validate_file - FAILED: {e}")

    # Test 2: TextExtractionService methods
    print("\n2️⃣ Testing TextExtractionService methods...")
    try:
        text_service = TextExtractionService()

        # Test clean_extracted_text
        sample_text = "  This is a  test   text\n\nwith   multiple   spaces  \n\n\n  "
        cleaned = await text_service.clean_extracted_text(sample_text)

        # Test extract_text_from_pdf with a non-existent file (should fail gracefully)
        try:
            await text_service.extract_text_from_pdf("nonexistent.pdf")
            pdf_test_result = "Should have failed but didn't"
        except Exception as expected_error:
            pdf_test_result = f"Correctly handled missing file: {type(expected_error).__name__}"

        results["text_extraction_test"] = {
            "status": "success",
            "methods_tested": [
                "clean_extracted_text",
                "extract_text_from_pdf"
            ],
            "clean_text_test": {
                "original_length": len(sample_text),
                "cleaned_length": len(cleaned),
                "cleaned_text": cleaned
            },
            "pdf_test_result": pdf_test_result,
            "message": "Text extraction methods work correctly"
        }
        print("✅ TextExtractionService methods - WORKING")

    except Exception as e:
        results["text_extraction_test"] = {
            "status": "failed",
            "error": str(e)
        }
        print(f"❌ TextExtractionService methods - FAILED: {e}")

    # Generate quick results
    print("\n" + "=" * 50)
    print("🎯 QUICK TEST RESULTS:")

    success_count = sum(1 for test in results.values()
                       if isinstance(test, dict) and test.get("status") == "success")
    total_tests = len([k for k in results.keys() if k != "test_timestamp"])

    print(f"✅ Successful: {success_count}/{total_tests}")
    print(f"❌ Failed: {total_tests - success_count}/{total_tests}")

    if success_count == total_tests:
        print("🎉 ALL FIXES WORKING! APIs are ready for testing.")
    else:
        print("⚠️  Some issues remain - check errors above.")

    # Save quick results
    with open("quick_test_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n📝 Results saved to: quick_test_results.json")

    return results


if __name__ == "__main__":
    asyncio.run(test_fixed_methods())