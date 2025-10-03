"""
FastAPI controller for question generation operations.

This module provides API endpoints for generating educational questions
using AI models with vectorstore retrieval and form-based input.
"""

from typing import Dict, Any
from fastapi import APIRouter, Form, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from database_connection.database_connection import get_db_session
from schemas.question_schemas import (
    QuestionGenerationResponse,
    TaxonomyLevel,
    QuestionType,
    GenerationStatus
)
from services.question_service.generate_question_service import get_question_generation_service

# Create router for question generation endpoints
router = APIRouter(
    prefix="/api/v1/questions",
    tags=["Question Generation"],
    responses={
        404: {"description": "Chapter not found"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"}
    }
)


@router.post("/generate", response_model=QuestionGenerationResponse)
async def generate_questions(
    file_id: int = Form(..., description="File ID to generate questions for", ge=1),
    no_of_questions: int = Form(
        5,
        description="Number of questions to generate",
        ge=1,
        le=20
    ),
    question_type: QuestionType = Form(
        QuestionType.MULTIPLE_CHOICE,
        description="Type of questions to generate"
    ),
    difficulty_level: str = Form(
        "medium",
        description="Difficulty level (easy, medium, hard)"
    ),
    blooms_taxonomy: TaxonomyLevel = Form(
        TaxonomyLevel.UNDERSTAND,
        description="Bloom's taxonomy level for questions"
    ),
    db: AsyncSession = Depends(get_db_session)
) -> QuestionGenerationResponse:
    """
    Generate educational questions for a specific file.

    This endpoint generates questions using AI models based on content
    retrieved from the vectorstore for the specified file.

    **Form Parameters:**
    - **file_id**: ID of the file to generate questions for (required)
    - **no_of_questions**: Number of questions to generate (1-20, default: 5)
    - **question_type**: Type of questions (default: multiple_choice)
    - **difficulty_level**: Difficulty level - easy, medium, hard (default: medium)
    - **blooms_taxonomy**: Bloom's taxonomy level (default: understand)

    **Response:**
    - Complete question generation response with file path and metadata
    - Questions are saved to: `upload/artifacts/{board}/{grade}/{subject}/{chapter}/questions.json`

    **Process:**
    1. Retrieves file content from vectorstore
    2. Generates questions using AI models (OpenAI/Anthropic)
    3. Saves questions to structured JSON file
    4. Returns comprehensive response with generation metadata

    **Example Usage:**
    ```bash
    curl -X POST "http://localhost:8000/api/v1/questions/generate" \\
         -H "Content-Type: application/x-www-form-urlencoded" \\
         -d "file_id=1&no_of_questions=10&question_type=multiple_choice&difficulty_level=medium&blooms_taxonomy=understand"
    ```

    **Error Handling:**
    - 404: File not found or no content in vectorstore
    - 422: Invalid input parameters
    - 500: AI model errors or file system issues
    - 503: No AI models available
    """
    try:
        # Get the question generation service
        service = get_question_generation_service()

        # Generate questions
        response = await service.generate_questions(
            file_id=file_id,
            taxonomy_level=blooms_taxonomy,
            num_questions=no_of_questions,
            question_type=question_type,
            difficulty_level=difficulty_level,
            db=db
        )

        return response

    except HTTPException:
        # Re-raise HTTP exceptions from service layer
        raise
    except Exception as e:
        # Handle unexpected errors
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during question generation: {str(e)}"
        )


@router.post("/generate/batch", response_model=Dict[str, Any])
async def generate_questions_batch(
    chapter_ids: str = Form(..., description="Comma-separated chapter IDs"),
    taxonomy_level: TaxonomyLevel = Form(
        TaxonomyLevel.UNDERSTAND,
        description="Bloom's taxonomy level for questions"
    ),
    num_questions: int = Form(
        5,
        description="Number of questions per chapter",
        ge=1,
        le=10
    ),
    question_type: QuestionType = Form(
        QuestionType.MULTIPLE_CHOICE,
        description="Type of questions to generate"
    ),
    db: AsyncSession = Depends(get_db_session)
) -> Dict[str, Any]:
    """
    Generate questions for multiple chapters in batch.

    This endpoint allows generating questions for multiple chapters
    in a single request for efficient processing.

    **Form Parameters:**
    - **chapter_ids**: Comma-separated list of chapter IDs (e.g., "1,2,3")
    - **taxonomy_level**: Bloom's taxonomy level (default: understand)
    - **num_questions**: Number of questions per chapter (1-10, default: 5)
    - **question_type**: Type of questions (default: multiple_choice)

    **Response:**
    - Summary of batch generation results
    - Individual results for each chapter
    - Overall statistics and error information

    **Example Usage:**
    ```bash
    curl -X POST "http://localhost:8000/api/v1/questions/generate/batch" \\
         -H "Content-Type: application/x-www-form-urlencoded" \\
         -d "chapter_ids=1,2,3&taxonomy_level=apply&num_questions=5&question_type=short_answer"
    ```
    """
    try:
        # Parse chapter IDs
        try:
            chapter_id_list = [int(cid.strip()) for cid in chapter_ids.split(',') if cid.strip()]
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid chapter_ids format. Expected comma-separated integers: {str(e)}"
            )

        if not chapter_id_list:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="At least one chapter ID must be provided"
            )

        if len(chapter_id_list) > 10:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Maximum 10 chapters allowed per batch request"
            )

        # Get the question generation service
        service = get_question_generation_service()

        # Process each chapter
        results = []
        successful_generations = 0
        failed_generations = 0
        total_questions_generated = 0

        for chapter_id in chapter_id_list:
            try:
                response = await service.generate_questions(
                    chapter_id=chapter_id,
                    taxonomy_level=taxonomy_level,
                    num_questions=num_questions,
                    question_type=question_type,
                    db=db
                )

                if response.status == GenerationStatus.COMPLETED:
                    successful_generations += 1
                    total_questions_generated += response.questions_generated or 0
                else:
                    failed_generations += 1

                results.append({
                    "chapter_id": chapter_id,
                    "status": response.status.value,
                    "questions_generated": response.questions_generated,
                    "questions_file": response.questions_file,
                    "error_message": response.error_message,
                    "processing_time_seconds": response.processing_time_seconds
                })

            except Exception as e:
                failed_generations += 1
                results.append({
                    "chapter_id": chapter_id,
                    "status": "failed",
                    "questions_generated": 0,
                    "questions_file": None,
                    "error_message": str(e),
                    "processing_time_seconds": 0
                })

        # Create summary response
        batch_response = {
            "batch_id": f"batch_{hash(chapter_ids)}_{int(datetime.now().timestamp())}",
            "total_chapters": len(chapter_id_list),
            "successful_generations": successful_generations,
            "failed_generations": failed_generations,
            "total_questions_generated": total_questions_generated,
            "taxonomy_level": taxonomy_level.value,
            "question_type": question_type.value,
            "num_questions_per_chapter": num_questions,
            "results": results,
            "summary": {
                "success_rate": round((successful_generations / len(chapter_id_list)) * 100, 2),
                "average_questions_per_chapter": round(total_questions_generated / max(successful_generations, 1), 2),
                "processing_completed_at": datetime.now().isoformat()
            }
        }

        return batch_response

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during batch question generation: {str(e)}"
        )


@router.get("/types", response_model=Dict[str, Any])
async def get_question_types() -> Dict[str, Any]:
    """
    Get available question types and taxonomy levels.

    Returns all supported question types and Bloom's taxonomy levels
    that can be used for question generation.

    **Response:**
    - Available question types with descriptions
    - Available taxonomy levels with descriptions
    - Usage examples and recommendations
    """
    return {
        "question_types": {
            QuestionType.MULTIPLE_CHOICE.value: {
                "name": "Multiple Choice",
                "description": "Questions with 4 options (A, B, C, D) and one correct answer",
                "example": "What is the capital of France? A) London B) Berlin C) Paris D) Madrid"
            },
            QuestionType.SHORT_ANSWER.value: {
                "name": "Short Answer",
                "description": "Questions requiring brief 2-3 sentence responses",
                "example": "Explain the process of photosynthesis in plants."
            },
            QuestionType.LONG_ANSWER.value: {
                "name": "Long Answer",
                "description": "Comprehensive questions requiring detailed explanations",
                "example": "Analyze the causes and effects of climate change on global ecosystems."
            },
            QuestionType.TRUE_FALSE.value: {
                "name": "True/False",
                "description": "Statements that are either true or false with justification",
                "example": "True or False: Water boils at 100°C at sea level. Justify your answer."
            },
            QuestionType.FILL_IN_BLANK.value: {
                "name": "Fill in the Blank",
                "description": "Questions with missing words or phrases to complete",
                "example": "The chemical formula for water is _______."
            },
            QuestionType.NUMERICAL.value: {
                "name": "Numerical Problems",
                "description": "Mathematical problems requiring calculations",
                "example": "Calculate the area of a circle with radius 5 cm."
            }
        },
        "taxonomy_levels": {
            TaxonomyLevel.REMEMBER.value: {
                "name": "Remember",
                "description": "Recall facts, terms, basic concepts, and answers",
                "keywords": ["define", "list", "name", "identify", "what", "when", "where"]
            },
            TaxonomyLevel.UNDERSTAND.value: {
                "name": "Understand",
                "description": "Demonstrate understanding by organizing, comparing, interpreting",
                "keywords": ["explain", "describe", "compare", "contrast", "summarize", "interpret"]
            },
            TaxonomyLevel.APPLY.value: {
                "name": "Apply",
                "description": "Use information in new situations by applying knowledge and rules",
                "keywords": ["apply", "calculate", "solve", "use", "demonstrate", "show"]
            },
            TaxonomyLevel.ANALYZE.value: {
                "name": "Analyze",
                "description": "Examine and break information into parts, identify relationships",
                "keywords": ["analyze", "examine", "compare", "investigate", "categorize"]
            },
            TaxonomyLevel.EVALUATE.value: {
                "name": "Evaluate",
                "description": "Make judgments about information quality and validity",
                "keywords": ["evaluate", "judge", "criticize", "assess", "justify", "argue"]
            },
            TaxonomyLevel.CREATE.value: {
                "name": "Create",
                "description": "Compile information in new ways, propose alternative solutions",
                "keywords": ["create", "design", "develop", "compose", "plan", "construct"]
            }
        },
        "recommendations": {
            "beginner": {
                "taxonomy_levels": ["remember", "understand"],
                "question_types": ["multiple_choice", "fill_in_blank", "true_false"]
            },
            "intermediate": {
                "taxonomy_levels": ["understand", "apply", "analyze"],
                "question_types": ["multiple_choice", "short_answer", "numerical"]
            },
            "advanced": {
                "taxonomy_levels": ["analyze", "evaluate", "create"],
                "question_types": ["long_answer", "short_answer", "numerical"]
            }
        }
    }


# Import datetime for batch endpoint
from datetime import datetime