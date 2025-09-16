#!/usr/bin/env python3
"""
Test script for Pydantic schemas.

This script tests all the Pydantic schemas by creating sample data,
validating input/output, and testing edge cases.
"""

import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict

# Add the src directory to the path for imports
src_path = Path(__file__).parent / "apps" / "src"
sys.path.insert(0, str(src_path))

# Import all schemas
from schemas.grade_schemas import GradeCreate, GradeResponse
from schemas.subject_schemas import SubjectCreate, SubjectResponse
from schemas.book_schemas import BookCreate, BookResponse
from schemas.chapter_schemas import ChapterCreate, ChapterResponse
from schemas.file_schemas import FileUploadResponse
from schemas.question_schemas import (
    QuestionGenerationRequest,
    QuestionGenerationResponse,
    TaxonomyLevel,
    QuestionType,
    DifficultyLevel,
    GenerationStatus
)


def test_grade_schemas():
    """Test Grade schemas."""
    print("🧪 Testing Grade schemas...")

    # Test GradeCreate
    grade_data = {
        "name": "Class 10",
        "code": "CL10",
        "description": "Secondary School Certificate",
        "is_active": True
    }

    grade_create = GradeCreate(**grade_data)
    assert grade_create.name == "Class 10"
    assert grade_create.code == "CL10"
    print("  ✅ GradeCreate validation passed")

    # Test GradeResponse
    response_data = {
        "id": 1,
        "name": "Class 10",
        "code": "CL10",
        "description": "Secondary School Certificate",
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }

    grade_response = GradeResponse(**response_data)
    assert grade_response.status == "success"
    print("  ✅ GradeResponse validation passed")

    # Test validation errors
    try:
        GradeCreate(name="", code="CL10")
        assert False, "Should have raised validation error"
    except ValueError:
        print("  ✅ Empty name validation works")

    try:
        GradeCreate(name="Class 10", code="CL-10!")
        assert False, "Should have raised validation error"
    except ValueError:
        print("  ✅ Invalid code validation works")


def test_subject_schemas():
    """Test Subject schemas."""
    print("🧪 Testing Subject schemas...")

    # Test SubjectCreate
    subject_data = {
        "name": "Physics",
        "code": "PHY",
        "description": "Natural science that studies matter",
        "is_active": True
    }

    subject_create = SubjectCreate(**subject_data)
    assert subject_create.name == "Physics"
    print("  ✅ SubjectCreate validation passed")

    # Test SubjectResponse
    response_data = {
        "id": 1,
        "name": "Physics",
        "code": "PHY",
        "description": "Natural science that studies matter",
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }

    subject_response = SubjectResponse(**response_data)
    assert subject_response.status == "success"
    print("  ✅ SubjectResponse validation passed")


def test_book_schemas():
    """Test Book schemas."""
    print("🧪 Testing Book schemas...")

    # Test BookCreate
    book_data = {
        "title": "Modern Physics",
        "isbn": "9781234567890",
        "description": "Comprehensive physics textbook",
        "grade_id": 2,
        "subject_id": 1,
        "is_active": True
    }

    book_create = BookCreate(**book_data)
    assert book_create.isbn == "9781234567890"
    print("  ✅ BookCreate validation passed")

    # Test ISBN validation
    book_with_formatted_isbn = BookCreate(
        title="Test Book",
        isbn="978-1-234-56789-0",
        grade_id=1,
        subject_id=1
    )
    assert book_with_formatted_isbn.isbn == "9781234567890"
    print("  ✅ ISBN formatting works")

    # Test BookResponse
    response_data = {
        "id": 1,
        "title": "Modern Physics",
        "isbn": "9781234567890",
        "grade_id": 2,
        "subject_id": 1,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }

    book_response = BookResponse(**response_data)
    assert book_response.status == "success"
    print("  ✅ BookResponse validation passed")


def test_chapter_schemas():
    """Test Chapter schemas."""
    print("🧪 Testing Chapter schemas...")

    # Test ChapterCreate
    chapter_data = {
        "title": "Wave Optics",
        "number": 1,
        "description": "Study of light waves",
        "book_id": 1,
        "is_active": True
    }

    chapter_create = ChapterCreate(**chapter_data)
    assert chapter_create.number == 1
    print("  ✅ ChapterCreate validation passed")

    # Test number validation
    try:
        ChapterCreate(
            title="Invalid Chapter",
            number=-1,
            book_id=1
        )
        assert False, "Should have raised validation error"
    except ValueError:
        print("  ✅ Negative chapter number validation works")

    # Test ChapterResponse
    response_data = {
        "id": 1,
        "title": "Wave Optics",
        "number": 1,
        "book_id": 1,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }

    chapter_response = ChapterResponse(**response_data)
    assert chapter_response.status == "success"
    print("  ✅ ChapterResponse validation passed")


def test_file_schemas():
    """Test File schemas."""
    print("🧪 Testing File schemas...")

    # Test FileUploadResponse
    file_data = {
        "file_name": "physics_chapter.pdf",
        "file_size": 1048576,
        "artifact_path": "/uploads/artifacts/physics_chapter.pdf",
        "file_type": "application/pdf",
        "created_at": datetime.now(timezone.utc)
    }

    file_response = FileUploadResponse(**file_data)
    assert file_response.status == "success"
    assert file_response.file_size == 1048576
    print("  ✅ FileUploadResponse validation passed")

    # Test file size validation
    try:
        FileUploadResponse(
            file_name="huge_file.pdf",
            file_size=100 * 1024 * 1024,  # 100MB
            artifact_path="/path/to/file",
            created_at=datetime.now(timezone.utc)
        )
        assert False, "Should have raised validation error for large file"
    except ValueError:
        print("  ✅ File size validation works")

    # Test forbidden characters in filename
    try:
        FileUploadResponse(
            file_name="../malicious.pdf",
            file_size=1024,
            artifact_path="/path/to/file",
            created_at=datetime.now(timezone.utc)
        )
        assert False, "Should have raised validation error for malicious filename"
    except ValueError:
        print("  ✅ Malicious filename validation works")


def test_question_schemas():
    """Test Question schemas."""
    print("🧪 Testing Question schemas...")

    # Test QuestionGenerationRequest
    request_data = {
        "file_id": "file_123",
        "taxonomy_level": [TaxonomyLevel.UNDERSTAND, TaxonomyLevel.APPLY],
        "num_questions": 10,
        "question_type": [QuestionType.MULTIPLE_CHOICE, QuestionType.SHORT_ANSWER],
        "difficulty_levels": [DifficultyLevel.MEDIUM],
        "subject_id": 1,
        "grade_id": 2
    }

    question_request = QuestionGenerationRequest(**request_data)
    assert len(question_request.taxonomy_level) == 2
    assert question_request.num_questions == 10
    print("  ✅ QuestionGenerationRequest validation passed")

    # Test QuestionGenerationResponse
    response_data = {
        "taxonomy_level": [TaxonomyLevel.UNDERSTAND],
        "num_questions": 5,
        "question_type": [QuestionType.MULTIPLE_CHOICE],
        "questions_file": "/artifacts/questions_123.json",
        "status": GenerationStatus.COMPLETED,
        "created_at": datetime.now(timezone.utc),
        "questions_generated": 5,
        "processing_time_seconds": 30.5,
        "quality_score": 0.85
    }

    question_response = QuestionGenerationResponse(**response_data)
    assert question_response.status == GenerationStatus.COMPLETED
    assert question_response.quality_score == 0.85
    print("  ✅ QuestionGenerationResponse validation passed")

    # Test enum validation
    try:
        QuestionGenerationRequest(
            taxonomy_level=["invalid_level"],
            num_questions=5,
            question_type=[QuestionType.MULTIPLE_CHOICE]
        )
        assert False, "Should have raised validation error for invalid enum"
    except ValueError:
        print("  ✅ Enum validation works")


def test_edge_cases():
    """Test edge cases and boundary conditions."""
    print("🧪 Testing edge cases...")

    # Test minimum values
    min_chapter = ChapterCreate(
        title="A",
        number=0,
        book_id=1
    )
    assert min_chapter.number == 0
    print("  ✅ Minimum chapter number (0) works")

    # Test maximum questions
    max_questions = QuestionGenerationRequest(
        num_questions=50,
        taxonomy_level=[TaxonomyLevel.REMEMBER],
        question_type=[QuestionType.TRUE_FALSE]
    )
    assert max_questions.num_questions == 50
    print("  ✅ Maximum question count (50) works")

    # Test empty optional fields
    minimal_grade = GradeCreate(name="Test Grade")
    assert minimal_grade.code is None
    assert minimal_grade.is_active is True
    print("  ✅ Optional fields work correctly")


def run_all_tests():
    """Run all schema tests."""
    print("🚀 Starting Pydantic schema tests...")
    print("=" * 50)

    try:
        test_grade_schemas()
        test_subject_schemas()
        test_book_schemas()
        test_chapter_schemas()
        test_file_schemas()
        test_question_schemas()
        test_edge_cases()

        print("=" * 50)
        print("🎉 All schema tests passed successfully!")
        return True

    except Exception as e:
        print("=" * 50)
        print(f"❌ Schema tests failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)