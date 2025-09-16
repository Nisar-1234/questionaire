"""
Optimized metadata controller for QGenAI.

This module consolidates all curriculum and metadata operations into a
streamlined API structure.
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException

# Create router for metadata operations
router = APIRouter(
    prefix="/api/v1/metadata",
    tags=["metadata"],
    responses={404: {"description": "Not found"}},
)


@router.get("/grades")
async def get_grades() -> List[Dict[str, Any]]:
    """Get all available grade levels."""
    grades = [
        {"id": i, "name": f"Class {i}", "display_name": f"Grade {i}"}
        for i in range(1, 13)
    ]
    return grades


@router.get("/subjects")
async def get_subjects(grade: Optional[int] = None) -> List[Dict[str, Any]]:
    """Get subjects, optionally filtered by grade."""
    # Core subjects available across all grades
    core_subjects = [
        {"id": 1, "name": "Mathematics", "code": "MATH"},
        {"id": 2, "name": "Science", "code": "SCI"},
        {"id": 3, "name": "English", "code": "ENG"},
        {"id": 4, "name": "Social Studies", "code": "SST"},
    ]

    # Advanced subjects for higher grades
    advanced_subjects = [
        {"id": 5, "name": "Physics", "code": "PHY"},
        {"id": 6, "name": "Chemistry", "code": "CHEM"},
        {"id": 7, "name": "Biology", "code": "BIO"},
        {"id": 8, "name": "Computer Science", "code": "CS"},
        {"id": 9, "name": "Economics", "code": "ECO"},
        {"id": 10, "name": "History", "code": "HIST"},
        {"id": 11, "name": "Geography", "code": "GEO"},
    ]

    # Filter subjects based on grade
    if grade is None:
        return core_subjects + advanced_subjects
    elif grade <= 8:
        return core_subjects
    else:
        return core_subjects + advanced_subjects


@router.get("/books")
async def get_books(
    subject: Optional[str] = None,
    grade: Optional[int] = None
) -> List[Dict[str, Any]]:
    """Get books, optionally filtered by subject and grade."""
    # Sample book data - in production, this would come from database
    books = [
        {
            "id": 1,
            "name": "NCERT Mathematics",
            "subject": "Mathematics",
            "grade": 10,
            "board": "CBSE",
            "publisher": "NCERT"
        },
        {
            "id": 2,
            "name": "NCERT Physics",
            "subject": "Physics",
            "grade": 12,
            "board": "CBSE",
            "publisher": "NCERT"
        },
        {
            "id": 3,
            "name": "NCERT Chemistry",
            "subject": "Chemistry",
            "grade": 11,
            "board": "CBSE",
            "publisher": "NCERT"
        },
    ]

    # Apply filters
    filtered_books = books
    if subject:
        filtered_books = [b for b in filtered_books if b["subject"].lower() == subject.lower()]
    if grade:
        filtered_books = [b for b in filtered_books if b["grade"] == grade]

    return filtered_books


@router.get("/chapters")
async def get_chapters(
    book_id: Optional[int] = None,
    subject: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Get chapters, optionally filtered by book or subject."""
    # Sample chapter data - in production, this would come from database
    chapters = [
        {
            "id": 1,
            "name": "Real Numbers",
            "number": 1,
            "book_id": 1,
            "subject": "Mathematics",
            "description": "Introduction to real numbers and their properties"
        },
        {
            "id": 2,
            "name": "Polynomials",
            "number": 2,
            "book_id": 1,
            "subject": "Mathematics",
            "description": "Algebraic expressions and polynomial operations"
        },
        {
            "id": 3,
            "name": "Light - Reflection and Refraction",
            "number": 10,
            "book_id": 2,
            "subject": "Physics",
            "description": "Properties of light and optical phenomena"
        },
    ]

    # Apply filters
    filtered_chapters = chapters
    if book_id:
        filtered_chapters = [c for c in filtered_chapters if c["book_id"] == book_id]
    if subject:
        filtered_chapters = [c for c in filtered_chapters if c["subject"].lower() == subject.lower()]

    return filtered_chapters


@router.get("/question-types")
async def get_question_types() -> List[Dict[str, Any]]:
    """Get all available question types."""
    return [
        {
            "id": "mcq",
            "name": "Multiple Choice Questions",
            "description": "Questions with 4 options and single correct answer",
            "options_count": 4
        },
        {
            "id": "short_answer",
            "name": "Short Answer Questions",
            "description": "Brief descriptive questions (2-5 marks)",
            "word_limit": "50-100 words"
        },
        {
            "id": "long_answer",
            "name": "Long Answer Questions",
            "description": "Detailed descriptive questions (6-10 marks)",
            "word_limit": "200-300 words"
        },
        {
            "id": "numerical",
            "name": "Numerical Problems",
            "description": "Mathematical problems requiring calculations",
            "requires_steps": True
        },
        {
            "id": "fill_blanks",
            "name": "Fill in the Blanks",
            "description": "Complete the sentence with appropriate words",
            "blanks_count": "1-3"
        },
        {
            "id": "true_false",
            "name": "True/False",
            "description": "Statement-based questions with reasoning",
            "requires_justification": True
        }
    ]


@router.get("/difficulty-levels")
async def get_difficulty_levels() -> List[Dict[str, Any]]:
    """Get all available difficulty levels."""
    return [
        {
            "id": "easy",
            "name": "Easy",
            "description": "Basic recall and understanding questions",
            "score_range": "60-70%",
            "bloom_levels": ["remember", "understand"]
        },
        {
            "id": "medium",
            "name": "Medium",
            "description": "Application and analysis questions",
            "score_range": "70-85%",
            "bloom_levels": ["apply", "analyze"]
        },
        {
            "id": "hard",
            "name": "Hard",
            "description": "Evaluation and creation questions",
            "score_range": "85-95%",
            "bloom_levels": ["evaluate", "create"]
        }
    ]


@router.get("/bloom-taxonomy")
async def get_bloom_taxonomy() -> List[Dict[str, Any]]:
    """Get Bloom's taxonomy levels with descriptions."""
    return [
        {
            "id": "remember",
            "level": 1,
            "name": "Remember",
            "description": "Recall facts, basic concepts, and answers",
            "keywords": ["define", "list", "state", "identify", "recall", "recognize"],
            "question_starters": ["What is...", "List the...", "Define..."]
        },
        {
            "id": "understand",
            "level": 2,
            "name": "Understand",
            "description": "Explain ideas or concepts",
            "keywords": ["explain", "describe", "summarize", "interpret", "classify"],
            "question_starters": ["Explain why...", "Describe the...", "What is meant by..."]
        },
        {
            "id": "apply",
            "level": 3,
            "name": "Apply",
            "description": "Use information in new situations",
            "keywords": ["apply", "use", "implement", "solve", "demonstrate"],
            "question_starters": ["How would you use...", "Apply the concept...", "Solve the problem..."]
        },
        {
            "id": "analyze",
            "level": 4,
            "name": "Analyze",
            "description": "Draw connections among ideas",
            "keywords": ["analyze", "compare", "contrast", "examine", "categorize"],
            "question_starters": ["Compare and contrast...", "Analyze the...", "What are the parts..."]
        },
        {
            "id": "evaluate",
            "level": 5,
            "name": "Evaluate",
            "description": "Justify a stand or decision",
            "keywords": ["evaluate", "judge", "critique", "assess", "justify"],
            "question_starters": ["Evaluate the...", "Judge the effectiveness...", "Critique the..."]
        },
        {
            "id": "create",
            "level": 6,
            "name": "Create",
            "description": "Produce new or original work",
            "keywords": ["create", "design", "construct", "develop", "formulate"],
            "question_starters": ["Design a...", "Create a plan...", "Develop a..."]
        }
    ]


@router.get("/boards")
async def get_boards() -> List[Dict[str, Any]]:
    """Get all supported educational boards."""
    return [
        {
            "id": "cbse",
            "name": "CBSE",
            "full_name": "Central Board of Secondary Education",
            "country": "India",
            "description": "National level board of education in India"
        },
        {
            "id": "icse",
            "name": "ICSE",
            "full_name": "Indian Certificate of Secondary Education",
            "country": "India",
            "description": "Private board of education in India"
        },
        {
            "id": "state",
            "name": "State Board",
            "full_name": "State Board of Education",
            "country": "India",
            "description": "Regional state-level education boards"
        }
    ]


@router.get("/defaults")
async def get_defaults() -> Dict[str, Any]:
    """Get default values for question generation."""
    return {
        "board": "CBSE",
        "grade": 10,
        "subject": "Mathematics",
        "question_type": "mcq",
        "difficulty_level": "medium",
        "bloom_level": "understand",
        "num_questions": 5,
        "language": "english",
        "include_solutions": True,
        "include_explanations": True
    }


@router.get("/curriculum-hierarchy")
async def get_curriculum_hierarchy() -> Dict[str, Any]:
    """Get complete curriculum hierarchy with nested structure."""
    return {
        "boards": [
            {
                "id": "cbse",
                "name": "CBSE",
                "grades": [
                    {
                        "id": 10,
                        "name": "Class 10",
                        "subjects": [
                            {
                                "id": "mathematics",
                                "name": "Mathematics",
                                "books": [
                                    {
                                        "id": 1,
                                        "name": "NCERT Mathematics Class 10",
                                        "chapters": [
                                            {"id": 1, "name": "Real Numbers", "number": 1},
                                            {"id": 2, "name": "Polynomials", "number": 2}
                                        ]
                                    }
                                ]
                            },
                            {
                                "id": "science",
                                "name": "Science",
                                "books": [
                                    {
                                        "id": 2,
                                        "name": "NCERT Science Class 10",
                                        "chapters": [
                                            {"id": 3, "name": "Light - Reflection and Refraction", "number": 10}
                                        ]
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }
        ]
    }


@router.get("/stats")
async def get_metadata_stats() -> Dict[str, Any]:
    """Get statistics about available metadata."""
    return {
        "total_boards": 3,
        "total_grades": 12,
        "total_subjects": 11,
        "total_books": 50,
        "total_chapters": 500,
        "question_types": 6,
        "difficulty_levels": 3,
        "bloom_levels": 6,
        "supported_languages": ["english", "hindi"],
        "supported_formats": ["pdf", "docx", "excel", "json"]
    }