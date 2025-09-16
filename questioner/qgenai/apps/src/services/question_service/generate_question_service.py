"""
Question generation service using LangChain and AI models.

This module provides comprehensive question generation capabilities using
vectorstore retrieval and AI-powered question generation with multiple models.
"""

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import traceback

from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException

from database_connection.database_connection import Chapter, Book, Grade, Subject
from schemas.question_schemas import (
    QuestionGenerationRequest,
    QuestionGenerationResponse,
    TaxonomyLevel,
    QuestionType,
    GenerationStatus
)
from utils.vectorstore_service import get_vectorstore_service
from utils.prompts import get_question_generation_prompt
from utils.config_service import get_settings


class QuestionGenerationService:
    """
    Service for generating educational questions using AI models and vectorstore retrieval.

    Provides functionality for:
    - Retrieving relevant content from vectorstore by chapter
    - Generating questions using LangChain RetrievalQA
    - Supporting multiple AI providers (OpenAI, Anthropic)
    - Saving questions to structured JSON files
    - Comprehensive error handling and logging
    """

    def __init__(self):
        """Initialize the question generation service."""
        self.settings = get_settings()
        self.vectorstore_service = get_vectorstore_service()

        # Initialize AI models
        self.openai_model = self._initialize_openai()
        self.anthropic_model = self._initialize_anthropic()

        # Set primary model (prefer OpenAI, fallback to Anthropic)
        self.primary_model = self.openai_model or self.anthropic_model

        if not self.primary_model:
            print("⚠️  No AI models available. Question generation will not work.")

    def _initialize_openai(self) -> Optional[ChatOpenAI]:
        """Initialize OpenAI model if API key is available."""
        try:
            api_key = self.settings.OPENAI_API_KEY or os.getenv('OPENAI_API_KEY')
            if api_key:
                return ChatOpenAI(
                    api_key=api_key,
                    model="gpt-4o-mini",
                    temperature=0.7,
                    max_tokens=2000
                )
        except Exception as e:
            print(f"⚠️  Failed to initialize OpenAI model: {e}")
        return None

    def _initialize_anthropic(self) -> Optional[ChatAnthropic]:
        """Initialize Anthropic model if API key is available."""
        try:
            api_key = self.settings.ANTHROPIC_API_KEY or os.getenv('ANTHROPIC_API_KEY')
            if api_key:
                return ChatAnthropic(
                    api_key=api_key,
                    model="claude-3-haiku-20240307",
                    temperature=0.7,
                    max_tokens=2000
                )
        except Exception as e:
            print(f"⚠️  Failed to initialize Anthropic model: {e}")
        return None

    async def _get_chapter_context(self, db: AsyncSession, chapter_id: int) -> Dict[str, Any]:
        """
        Retrieve complete chapter context for question generation.

        Args:
            db: Database session
            chapter_id: Chapter ID to get context for

        Returns:
            Dictionary containing chapter, book, grade, and subject information
        """
        try:
            # Get chapter details with joins
            chapter_query = select(Chapter).where(Chapter.id == chapter_id)
            chapter_result = await db.execute(chapter_query)
            chapter = chapter_result.scalars().first()

            if not chapter:
                raise HTTPException(
                    status_code=404,
                    detail=f"Chapter with ID {chapter_id} not found"
                )

            # Get book details
            book_query = select(Book).where(Book.id == chapter.book_id)
            book_result = await db.execute(book_query)
            book = book_result.scalars().first()

            context = {
                "chapter_id": chapter.id,
                "chapter_title": chapter.title,
                "chapter_number": chapter.number,
                "chapter_description": chapter.description,
            }

            if book:
                context.update({
                    "book_id": book.id,
                    "book_title": book.title,
                    "book_isbn": book.isbn,
                    "book_description": book.description,
                })

                # Get grade details
                if book.grade_id:
                    grade_query = select(Grade).where(Grade.id == book.grade_id)
                    grade_result = await db.execute(grade_query)
                    grade = grade_result.scalars().first()

                    if grade:
                        context.update({
                            "grade_id": grade.id,
                            "grade_name": grade.name,
                            "grade_code": grade.code,
                        })

                # Get subject details
                if book.subject_id:
                    subject_query = select(Subject).where(Subject.id == book.subject_id)
                    subject_result = await db.execute(subject_query)
                    subject = subject_result.scalars().first()

                    if subject:
                        context.update({
                            "subject_id": subject.id,
                            "subject_name": subject.name,
                            "subject_code": subject.code,
                        })

            return context

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to retrieve chapter context: {str(e)}"
            )

    def _retrieve_chapter_content(self, chapter_id: int, max_chunks: int = 10) -> str:
        """
        Retrieve text content for a chapter from vectorstore.

        Args:
            chapter_id: Chapter ID to retrieve content for
            max_chunks: Maximum number of chunks to retrieve

        Returns:
            Combined text content from all chunks
        """
        try:
            # Retrieve documents from vectorstore
            results = self.vectorstore_service.retrieve_by_chapter_id(
                chapter_id=chapter_id,
                k=max_chunks
            )

            if not results:
                raise HTTPException(
                    status_code=404,
                    detail=f"No content found for chapter ID {chapter_id} in vectorstore"
                )

            # Combine all chunk content
            combined_content = "\n\n".join([
                result["content"] for result in results
                if result.get("content")
            ])

            if not combined_content.strip():
                raise HTTPException(
                    status_code=404,
                    detail=f"No meaningful content found for chapter ID {chapter_id}"
                )

            return combined_content

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to retrieve chapter content: {str(e)}"
            )

    def _generate_questions_with_ai(
        self,
        content: str,
        context: Dict[str, Any],
        taxonomy_level: TaxonomyLevel,
        question_type: QuestionType,
        num_questions: int
    ) -> Dict[str, Any]:
        """
        Generate questions using AI model with the provided content and context.

        Args:
            content: Text content to generate questions from
            context: Educational context (chapter, subject, grade info)
            taxonomy_level: Bloom's taxonomy level
            question_type: Type of questions to generate
            num_questions: Number of questions to generate

        Returns:
            Dictionary containing generated questions and metadata
        """
        if not self.primary_model:
            raise HTTPException(
                status_code=503,
                detail="No AI models available for question generation"
            )

        try:
            # Create prompt using the prompts module
            prompt_text = get_question_generation_prompt(
                context=content,
                subject=context.get("subject_name", "General"),
                grade=context.get("grade_name", "Grade 10"),
                chapter=context.get("chapter_title", "Unknown Chapter"),
                taxonomy_level=taxonomy_level,
                question_type=question_type,
                num_questions=num_questions
            )

            # Generate questions using the AI model
            response = self.primary_model.invoke(prompt_text)
            response_text = response.content if hasattr(response, 'content') else str(response)

            # Try to parse JSON response
            try:
                # Look for JSON content in the response
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1

                if json_start >= 0 and json_end > json_start:
                    json_content = response_text[json_start:json_end]
                    questions_data = json.loads(json_content)
                else:
                    # Fallback: create structured data from text response
                    questions_data = self._parse_text_response(response_text, taxonomy_level, question_type)

            except json.JSONDecodeError:
                # Fallback: create structured data from text response
                questions_data = self._parse_text_response(response_text, taxonomy_level, question_type)

            # Validate and enhance the questions data
            if "questions" not in questions_data:
                questions_data = {"questions": questions_data.get("questions", [])}

            # Add metadata if missing
            if "metadata" not in questions_data:
                questions_data["metadata"] = {
                    "subject": context.get("subject_name", "General"),
                    "grade": context.get("grade_name", "Grade 10"),
                    "chapter": context.get("chapter_title", "Unknown Chapter"),
                    "taxonomy_level": taxonomy_level.value,
                    "question_type": question_type.value,
                    "total_questions": len(questions_data.get("questions", []))
                }

            return questions_data

        except HTTPException:
            raise
        except Exception as e:
            # Try fallback model if primary fails
            if self.anthropic_model and self.primary_model != self.anthropic_model:
                try:
                    print(f"🔄 Primary model failed, trying Anthropic fallback: {e}")
                    response = self.anthropic_model.invoke(prompt_text)
                    response_text = response.content if hasattr(response, 'content') else str(response)

                    # Parse the fallback response
                    json_start = response_text.find('{')
                    json_end = response_text.rfind('}') + 1

                    if json_start >= 0 and json_end > json_start:
                        json_content = response_text[json_start:json_end]
                        return json.loads(json_content)
                    else:
                        return self._parse_text_response(response_text, taxonomy_level, question_type)

                except Exception as fallback_error:
                    print(f"❌ Fallback model also failed: {fallback_error}")

            raise HTTPException(
                status_code=500,
                detail=f"Failed to generate questions with AI: {str(e)}"
            )

    def _parse_text_response(self, response_text: str, taxonomy_level: TaxonomyLevel, question_type: QuestionType) -> Dict[str, Any]:
        """
        Parse plain text response into structured question format.

        Args:
            response_text: Raw text response from AI
            taxonomy_level: Taxonomy level for questions
            question_type: Type of questions

        Returns:
            Structured questions dictionary
        """
        questions = []
        question_id = 1

        # Simple parsing - split by question markers
        lines = response_text.split('\n')
        current_question = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Look for question markers
            if any(marker in line.lower() for marker in ['question', 'q.', str(question_id) + '.']):
                if current_question:
                    questions.append(current_question)
                    question_id += 1

                current_question = {
                    "id": question_id,
                    "type": question_type.value,
                    "question": line,
                    "taxonomy_level": taxonomy_level.value,
                    "difficulty": "medium",
                    "marks": 2
                }

                if question_type == QuestionType.MULTIPLE_CHOICE:
                    current_question["options"] = []
                    current_question["correct_answer"] = ""
                    current_question["explanation"] = ""

            elif current_question:
                # Add content to current question
                if question_type == QuestionType.MULTIPLE_CHOICE and any(opt in line for opt in ['A)', 'B)', 'C)', 'D)']):
                    current_question["options"].append(line)
                elif 'answer' in line.lower() or 'correct' in line.lower():
                    current_question["correct_answer"] = line
                elif 'explanation' in line.lower():
                    current_question["explanation"] = line

        # Add the last question
        if current_question:
            questions.append(current_question)

        return {
            "questions": questions,
            "metadata": {
                "taxonomy_level": taxonomy_level.value,
                "question_type": question_type.value,
                "total_questions": len(questions)
            }
        }

    def _create_questions_file_path(self, context: Dict[str, Any]) -> Path:
        """
        Create the file path for saving questions following the specified structure.

        Args:
            context: Educational context with board, grade, subject, chapter info

        Returns:
            Path object for the questions file
        """
        # Base directory
        base_dir = Path("upload/artifacts")

        # Build path: upload/artifacts/{board}/{grade}/{subject}/{chapter}/questions.json
        board = context.get("board", "general")
        grade = context.get("grade_name", "unknown_grade").replace(" ", "_").lower()
        subject = context.get("subject_name", "unknown_subject").replace(" ", "_").lower()
        chapter = context.get("chapter_title", "unknown_chapter").replace(" ", "_").lower()

        file_path = base_dir / board / grade / subject / chapter / "questions.json"

        # Create directories if they don't exist
        file_path.parent.mkdir(parents=True, exist_ok=True)

        return file_path

    def _save_questions_to_file(self, questions_data: Dict[str, Any], file_path: Path) -> str:
        """
        Save generated questions to JSON file.

        Args:
            questions_data: Generated questions and metadata
            file_path: Path to save the file

        Returns:
            String path of saved file
        """
        try:
            # Add generation metadata
            questions_data["generation_info"] = {
                "generated_at": datetime.now().isoformat(),
                "service_version": "1.0.0",
                "file_path": str(file_path)
            }

            # Save to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(questions_data, f, indent=2, ensure_ascii=False)

            return str(file_path)

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to save questions to file: {str(e)}"
            )

    async def generate_questions(
        self,
        chapter_id: int,
        taxonomy_level: TaxonomyLevel,
        num_questions: int,
        question_type: QuestionType,
        db: AsyncSession
    ) -> QuestionGenerationResponse:
        """
        Main method to generate questions for a chapter.

        Args:
            chapter_id: Chapter ID to generate questions for
            taxonomy_level: Bloom's taxonomy level
            num_questions: Number of questions to generate
            question_type: Type of questions
            db: Database session

        Returns:
            QuestionGenerationResponse with results and file path
        """
        generation_id = str(uuid.uuid4())
        start_time = datetime.now()

        try:
            # Get chapter context
            context = await self._get_chapter_context(db, chapter_id)

            # Retrieve content from vectorstore
            content = self._retrieve_chapter_content(chapter_id)

            # Generate questions using AI
            questions_data = self._generate_questions_with_ai(
                content=content,
                context=context,
                taxonomy_level=taxonomy_level,
                question_type=question_type,
                num_questions=num_questions
            )

            # Create file path and save questions
            file_path = self._create_questions_file_path(context)
            saved_file_path = self._save_questions_to_file(questions_data, file_path)

            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()

            # Create response
            response = QuestionGenerationResponse(
                generation_id=generation_id,
                taxonomy_level=[taxonomy_level],
                num_questions=num_questions,
                question_type=[question_type],
                questions_file=saved_file_path,
                status=GenerationStatus.COMPLETED,
                created_at=start_time,
                file_id=None,  # No file_id since we're using chapter_id
                questions_generated=len(questions_data.get("questions", [])),
                processing_time_seconds=processing_time,
                error_message=None,
                quality_score=0.85,  # Default quality score
                sample_questions=questions_data.get("questions", [])[:3],  # First 3 as sample
                subject_id=context.get("subject_id"),
                grade_id=context.get("grade_id")
            )

            return response

        except HTTPException:
            raise
        except Exception as e:
            # Calculate processing time even for errors
            processing_time = (datetime.now() - start_time).total_seconds()

            # Return error response
            return QuestionGenerationResponse(
                generation_id=generation_id,
                taxonomy_level=[taxonomy_level],
                num_questions=num_questions,
                question_type=[question_type],
                questions_file=None,
                status=GenerationStatus.FAILED,
                created_at=start_time,
                file_id=None,
                questions_generated=0,
                processing_time_seconds=processing_time,
                error_message=str(e),
                quality_score=None,
                sample_questions=None
            )


# Global service instance
_question_generation_service: Optional[QuestionGenerationService] = None


def get_question_generation_service() -> QuestionGenerationService:
    """
    Get or create the global question generation service instance.

    Returns:
        QuestionGenerationService instance
    """
    global _question_generation_service
    if _question_generation_service is None:
        _question_generation_service = QuestionGenerationService()
    return _question_generation_service