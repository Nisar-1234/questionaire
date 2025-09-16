"""
My Questions controller for QGenAI application.
Provides functionality to retrieve user's previously generated questions.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from enum import Enum

from database_connection.database_connection import get_db_session

router = APIRouter()

class QuestionTypeFilter(str, Enum):
    MCQ = "MCQ"
    SHORT_ANSWER = "Short Answer"
    LONG_ANSWER = "Long Answer"
    NUMERICAL = "Numerical"
    FILL_BLANKS = "Fill in Blanks"
    TRUE_FALSE = "True/False"

class DifficultyFilter(str, Enum):
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"

class BloomLevelFilter(str, Enum):
    REMEMBER = "Remember"
    UNDERSTAND = "Understand"
    APPLY = "Apply"
    ANALYZE = "Analyze"
    EVALUATE = "Evaluate"
    CREATE = "Create"

class QuestionHistoryItem(BaseModel):
    question_id: str
    document_id: str
    document_name: str
    question_type: str
    question: str
    correct_answer: str
    explanation: Optional[str] = None
    difficulty: str
    bloom_level: str
    marks: int
    chapter: Optional[str] = None
    topic: Optional[str] = None
    created_at: datetime
    last_modified: datetime

class QuestionHistoryResponse(BaseModel):
    questions: List[QuestionHistoryItem]
    total_count: int
    page: int
    page_size: int
    has_more: bool

class QuestionStats(BaseModel):
    total_questions: int
    by_type: Dict[str, int]
    by_difficulty: Dict[str, int]
    by_bloom_level: Dict[str, int]
    by_subject: Dict[str, int]
    recent_activity: List[Dict[str, Any]]

class SearchFilters(BaseModel):
    question_types: Optional[List[QuestionTypeFilter]] = None
    difficulty_levels: Optional[List[DifficultyFilter]] = None
    bloom_levels: Optional[List[BloomLevelFilter]] = None
    subjects: Optional[List[str]] = None
    chapters: Optional[List[str]] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    search_text: Optional[str] = None

@router.get("/my-questions", response_model=QuestionHistoryResponse, tags=["My Questions"])
async def get_my_questions(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    document_id: Optional[str] = Query(None, description="Filter by document ID"),
    question_type: Optional[QuestionTypeFilter] = Query(None, description="Filter by question type"),
    difficulty: Optional[DifficultyFilter] = Query(None, description="Filter by difficulty"),
    bloom_level: Optional[BloomLevelFilter] = Query(None, description="Filter by Bloom's level"),
    search: Optional[str] = Query(None, description="Search in question text"),
    sort_by: str = Query("created_at", description="Sort field"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    db_session=Depends(get_db_session)
):
    """Retrieve user's previously generated questions with pagination and filtering."""
    try:
        # Mock data - in real implementation, query database
        all_questions = [
            QuestionHistoryItem(
                question_id="q001",
                document_id="doc123",
                document_name="jesc102.pdf",
                question_type="MCQ",
                question="What is the powerhouse of the cell?",
                correct_answer="Mitochondria",
                explanation="Mitochondria produces ATP energy for cellular activities",
                difficulty="Easy",
                bloom_level="Remember",
                marks=1,
                chapter="Cell Structure",
                topic="Organelles",
                created_at=datetime.now() - timedelta(days=1),
                last_modified=datetime.now() - timedelta(days=1)
            ),
            QuestionHistoryItem(
                question_id="q002",
                document_id="doc123",
                document_name="jesc102.pdf",
                question_type="Short Answer",
                question="Explain the process of photosynthesis",
                correct_answer="Photosynthesis is the process by which plants make food using sunlight, carbon dioxide and water",
                explanation="Complete process involves light and dark reactions",
                difficulty="Medium",
                bloom_level="Understand",
                marks=3,
                chapter="Life Processes",
                topic="Photosynthesis",
                created_at=datetime.now() - timedelta(hours=12),
                last_modified=datetime.now() - timedelta(hours=12)
            ),
            QuestionHistoryItem(
                question_id="q003",
                document_id="doc456",
                document_name="physics_notes.pdf",
                question_type="Numerical",
                question="Calculate the force required to give a mass of 5 kg an acceleration of 2 m/s²",
                correct_answer="10 N",
                explanation="Using Newton's second law: F = ma = 5 × 2 = 10 N",
                difficulty="Medium",
                bloom_level="Apply",
                marks=3,
                chapter="Force and Laws",
                topic="Newton's Laws",
                created_at=datetime.now() - timedelta(hours=6),
                last_modified=datetime.now() - timedelta(hours=6)
            ),
            QuestionHistoryItem(
                question_id="q004",
                document_id="doc789",
                document_name="chemistry_basics.pdf",
                question_type="Fill in Blanks",
                question="The chemical formula of water is _______",
                correct_answer="H₂O",
                explanation="Water molecule consists of 2 hydrogen atoms and 1 oxygen atom",
                difficulty="Easy",
                bloom_level="Remember",
                marks=1,
                chapter="Basic Concepts",
                topic="Chemical Formula",
                created_at=datetime.now() - timedelta(hours=3),
                last_modified=datetime.now() - timedelta(hours=3)
            ),
            QuestionHistoryItem(
                question_id="q005",
                document_id="doc123",
                document_name="jesc102.pdf",
                question_type="True/False",
                question="Energy can be created or destroyed",
                correct_answer="False",
                explanation="Energy can only be converted from one form to another (Conservation of Energy)",
                difficulty="Easy",
                bloom_level="Remember",
                marks=1,
                chapter="Work Energy Power",
                topic="Conservation Laws",
                created_at=datetime.now() - timedelta(hours=1),
                last_modified=datetime.now() - timedelta(hours=1)
            )
        ]

        # Apply filters
        filtered_questions = all_questions

        if document_id:
            filtered_questions = [q for q in filtered_questions if q.document_id == document_id]

        if question_type:
            filtered_questions = [q for q in filtered_questions if q.question_type == question_type.value]

        if difficulty:
            filtered_questions = [q for q in filtered_questions if q.difficulty == difficulty.value]

        if bloom_level:
            filtered_questions = [q for q in filtered_questions if q.bloom_level == bloom_level.value]

        if search:
            search_lower = search.lower()
            filtered_questions = [
                q for q in filtered_questions
                if search_lower in q.question.lower() or
                   search_lower in q.correct_answer.lower() or
                   (q.explanation and search_lower in q.explanation.lower())
            ]

        # Sort questions
        reverse = sort_order.lower() == "desc"
        if sort_by == "created_at":
            filtered_questions.sort(key=lambda x: x.created_at, reverse=reverse)
        elif sort_by == "difficulty":
            difficulty_order = {"Easy": 1, "Medium": 2, "Hard": 3}
            filtered_questions.sort(key=lambda x: difficulty_order.get(x.difficulty, 0), reverse=reverse)
        elif sort_by == "marks":
            filtered_questions.sort(key=lambda x: x.marks, reverse=reverse)

        # Pagination
        total_count = len(filtered_questions)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_questions = filtered_questions[start_idx:end_idx]

        has_more = end_idx < total_count

        return QuestionHistoryResponse(
            questions=paginated_questions,
            total_count=total_count,
            page=page,
            page_size=page_size,
            has_more=has_more
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve questions: {str(e)}")

@router.post("/my-questions/search", response_model=QuestionHistoryResponse, tags=["My Questions"])
async def search_my_questions(
    filters: SearchFilters,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db_session=Depends(get_db_session)
):
    """Advanced search through user's questions with complex filters."""
    try:
        # Mock implementation - in real app, build complex database query
        all_questions = [
            QuestionHistoryItem(
                question_id="q001",
                document_id="doc123",
                document_name="jesc102.pdf",
                question_type="MCQ",
                question="What is the powerhouse of the cell?",
                correct_answer="Mitochondria",
                explanation="Mitochondria produces ATP energy for cellular activities",
                difficulty="Easy",
                bloom_level="Remember",
                marks=1,
                chapter="Cell Structure",
                topic="Organelles",
                created_at=datetime.now() - timedelta(days=1),
                last_modified=datetime.now() - timedelta(days=1)
            )
        ]

        # Apply advanced filters
        filtered_questions = all_questions

        if filters.question_types:
            type_values = [t.value for t in filters.question_types]
            filtered_questions = [q for q in filtered_questions if q.question_type in type_values]

        if filters.difficulty_levels:
            diff_values = [d.value for d in filters.difficulty_levels]
            filtered_questions = [q for q in filtered_questions if q.difficulty in diff_values]

        if filters.bloom_levels:
            bloom_values = [b.value for b in filters.bloom_levels]
            filtered_questions = [q for q in filtered_questions if q.bloom_level in bloom_values]

        if filters.date_from:
            filtered_questions = [q for q in filtered_questions if q.created_at >= filters.date_from]

        if filters.date_to:
            filtered_questions = [q for q in filtered_questions if q.created_at <= filters.date_to]

        if filters.search_text:
            search_lower = filters.search_text.lower()
            filtered_questions = [
                q for q in filtered_questions
                if search_lower in q.question.lower() or
                   search_lower in q.correct_answer.lower()
            ]

        # Pagination
        total_count = len(filtered_questions)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_questions = filtered_questions[start_idx:end_idx]

        return QuestionHistoryResponse(
            questions=paginated_questions,
            total_count=total_count,
            page=page,
            page_size=page_size,
            has_more=end_idx < total_count
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to search questions: {str(e)}")

@router.get("/my-questions/stats", response_model=QuestionStats, tags=["My Questions"])
async def get_question_stats(
    document_id: Optional[str] = Query(None, description="Filter stats by document"),
    days: int = Query(30, ge=1, le=365, description="Stats for last N days"),
    db_session=Depends(get_db_session)
):
    """Get statistics about user's generated questions."""
    try:
        # Mock statistics - in real implementation, aggregate from database
        stats = QuestionStats(
            total_questions=15,
            by_type={
                "MCQ": 8,
                "Short Answer": 3,
                "Numerical": 2,
                "Long Answer": 1,
                "True/False": 1
            },
            by_difficulty={
                "Easy": 7,
                "Medium": 6,
                "Hard": 2
            },
            by_bloom_level={
                "Remember": 5,
                "Understand": 4,
                "Apply": 3,
                "Analyze": 2,
                "Evaluate": 1,
                "Create": 0
            },
            by_subject={
                "Biology": 6,
                "Physics": 5,
                "Chemistry": 4
            },
            recent_activity=[
                {
                    "date": (datetime.now() - timedelta(days=1)).date().isoformat(),
                    "questions_generated": 5,
                    "documents_processed": 1
                },
                {
                    "date": (datetime.now() - timedelta(days=2)).date().isoformat(),
                    "questions_generated": 3,
                    "documents_processed": 1
                },
                {
                    "date": (datetime.now() - timedelta(days=3)).date().isoformat(),
                    "questions_generated": 7,
                    "documents_processed": 2
                }
            ]
        )

        return stats

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get question stats: {str(e)}")

@router.delete("/my-questions/{question_id}", tags=["My Questions"])
async def delete_question(
    question_id: str,
    db_session=Depends(get_db_session)
):
    """Delete a specific question from user's history."""
    try:
        # Mock implementation - in real app, delete from database
        if not question_id.startswith("q"):
            raise HTTPException(status_code=404, detail="Question not found")

        return {
            "message": f"Question {question_id} deleted successfully",
            "question_id": question_id,
            "deleted_at": datetime.now()
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete question: {str(e)}")

@router.get("/my-questions/{question_id}", response_model=QuestionHistoryItem, tags=["My Questions"])
async def get_question_detail(
    question_id: str,
    db_session=Depends(get_db_session)
):
    """Get detailed information about a specific question."""
    try:
        # Mock implementation
        if question_id == "q001":
            return QuestionHistoryItem(
                question_id="q001",
                document_id="doc123",
                document_name="jesc102.pdf",
                question_type="MCQ",
                question="What is the powerhouse of the cell?",
                correct_answer="Mitochondria",
                explanation="Mitochondria produces ATP energy for cellular activities",
                difficulty="Easy",
                bloom_level="Remember",
                marks=1,
                chapter="Cell Structure",
                topic="Organelles",
                created_at=datetime.now() - timedelta(days=1),
                last_modified=datetime.now() - timedelta(days=1)
            )
        else:
            raise HTTPException(status_code=404, detail="Question not found")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get question detail: {str(e)}")

@router.put("/my-questions/{question_id}/favorite", tags=["My Questions"])
async def toggle_favorite(
    question_id: str,
    favorite: bool = Query(..., description="Set favorite status"),
    db_session=Depends(get_db_session)
):
    """Mark/unmark question as favorite."""
    try:
        # Mock implementation
        return {
            "message": f"Question {question_id} {'marked as favorite' if favorite else 'removed from favorites'}",
            "question_id": question_id,
            "is_favorite": favorite,
            "updated_at": datetime.now()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update favorite status: {str(e)}")