"""
Text extraction service for processing PDF documents.

This module provides comprehensive text extraction capabilities from PDF files
using multiple extraction methods (PyPDF2, pdfplumber, and LangChain).
"""

import re
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

import pdfplumber
import PyPDF2
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException

from database_connection.database_connection import FileMetadata, Chapter
from schemas.text_extraction_schemas import (
    TextExtractionRequest,
    TextExtractionResponse,
    ExtractionMethod,
    ExtractionStatus
)
from utils.config_service import get_settings


class TextExtractionService:
    """Service for extracting and processing text from PDF documents."""

    def __init__(self):
        """Initialize the text extraction service."""
        self.settings = get_settings()
        self.base_upload_path = Path("upload/artifacts")

    def _clean_text(self, raw_text: str) -> str:
        """
        Clean and normalize extracted text.

        Args:
            raw_text: Raw extracted text

        Returns:
            Cleaned and normalized text
        """
        if not raw_text:
            return ""

        # Remove excessive whitespace and normalize line breaks
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', raw_text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n[ \t]+', '\n', text)

        # Remove common PDF artifacts
        text = re.sub(r'^\s*Page \d+.*?\n', '', text, flags=re.MULTILINE | re.IGNORECASE)
        text = re.sub(r'^\s*\d+\s*$', '', text, flags=re.MULTILINE)

        # Remove header/footer patterns (common academic document patterns)
        text = re.sub(r'^[A-Z\s]{3,}$', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*Chapter \d+.*?\n', '', text, flags=re.MULTILINE | re.IGNORECASE)
        text = re.sub(r'^\s*www\.[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\s*$', '', text, flags=re.MULTILINE)

        # Clean up remaining whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = text.strip()

        return text

    def _calculate_text_statistics(self, text: str) -> Dict[str, Any]:
        """
        Calculate comprehensive statistics for extracted text.

        Args:
            text: The text to analyze

        Returns:
            Dictionary containing text statistics
        """
        if not text:
            return {
                "word_count": 0,
                "sentence_count": 0,
                "paragraph_count": 0,
                "unique_words": 0,
                "character_count": 0,
                "avg_words_per_sentence": 0,
                "avg_sentence_length": 0
            }

        # Basic counts
        word_count = len(text.split())
        character_count = len(text)
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        paragraph_count = len(paragraphs)

        # Sentence counting (basic)
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        sentence_count = len(sentences)

        # Unique words
        words = re.findall(r'\b\w+\b', text.lower())
        unique_words = len(set(words))

        # Averages
        avg_words_per_sentence = word_count / max(sentence_count, 1)
        avg_sentence_length = sum(len(s) for s in sentences) / max(sentence_count, 1)

        return {
            "word_count": word_count,
            "sentence_count": sentence_count,
            "paragraph_count": paragraph_count,
            "unique_words": unique_words,
            "character_count": character_count,
            "avg_words_per_sentence": round(avg_words_per_sentence, 2),
            "avg_sentence_length": round(avg_sentence_length, 2)
        }

    def _extract_with_pypdf2(self, file_path: Path) -> Tuple[str, int, List[str]]:
        """
        Extract text using PyPDF2.

        Args:
            file_path: Path to the PDF file

        Returns:
            Tuple of (extracted_text, pages_processed, warnings)
        """
        warnings = []
        extracted_text = ""
        pages_processed = 0

        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                pages_processed = len(pdf_reader.pages)

                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            extracted_text += page_text + "\n\n"
                    except Exception as e:
                        warnings.append(f"Failed to extract text from page {page_num + 1}: {str(e)}")

        except Exception as e:
            warnings.append(f"PyPDF2 extraction error: {str(e)}")

        return extracted_text.strip(), pages_processed, warnings

    def _extract_with_pdfplumber(self, file_path: Path) -> Tuple[str, int, List[str], int]:
        """
        Extract text using pdfplumber with table detection.

        Args:
            file_path: Path to the PDF file

        Returns:
            Tuple of (extracted_text, pages_processed, warnings, tables_extracted)
        """
        warnings = []
        extracted_text = ""
        pages_processed = 0
        tables_extracted = 0

        try:
            with pdfplumber.open(file_path) as pdf:
                pages_processed = len(pdf.pages)

                for page_num, page in enumerate(pdf.pages):
                    try:
                        # Extract text
                        page_text = page.extract_text()
                        if page_text:
                            extracted_text += page_text + "\n\n"

                        # Extract tables if present
                        tables = page.extract_tables()
                        if tables:
                            tables_extracted += len(tables)
                            for table in tables:
                                # Convert table to text format
                                table_text = "\n".join(["\t".join(str(cell) if cell else "" for cell in row) for row in table])
                                extracted_text += f"\n[TABLE]\n{table_text}\n[/TABLE]\n\n"

                    except Exception as e:
                        warnings.append(f"Failed to extract from page {page_num + 1}: {str(e)}")

        except Exception as e:
            warnings.append(f"pdfplumber extraction error: {str(e)}")

        return extracted_text.strip(), pages_processed, warnings, tables_extracted

    def _extract_with_langchain(self, file_path: Path) -> Tuple[str, int, List[str]]:
        """
        Extract text using LangChain document processing.

        Args:
            file_path: Path to the PDF file

        Returns:
            Tuple of (extracted_text, pages_processed, warnings)
        """
        warnings = []
        extracted_text = ""
        pages_processed = 0

        try:
            # Use PyPDF2 as base and then apply LangChain processing
            raw_text, pages_processed, base_warnings = self._extract_with_pypdf2(file_path)
            warnings.extend(base_warnings)

            if raw_text:
                # Create a document and apply text splitting for better structure
                doc = Document(page_content=raw_text)

                # Use recursive character text splitter for better chunking
                text_splitter = RecursiveCharacterTextSplitter(
                    chunk_size=1000,
                    chunk_overlap=200,
                    separators=["\n\n", "\n", ". ", " ", ""]
                )

                chunks = text_splitter.split_documents([doc])
                extracted_text = "\n\n".join([chunk.page_content for chunk in chunks])
            else:
                warnings.append("No text content found for LangChain processing")

        except Exception as e:
            warnings.append(f"LangChain extraction error: {str(e)}")

        return extracted_text.strip(), pages_processed, warnings

    def _save_text_files(self, folder_path: Path, raw_text: str, cleaned_text: str) -> Tuple[str, str]:
        """
        Save raw and cleaned text to files.

        Args:
            folder_path: Directory to save files
            raw_text: Raw extracted text
            cleaned_text: Cleaned text

        Returns:
            Tuple of (raw_file_path, cleaned_file_path)
        """
        # Ensure folder exists
        folder_path.mkdir(parents=True, exist_ok=True)

        # Save raw text
        raw_file_path = folder_path / "raw_text.txt"
        with open(raw_file_path, 'w', encoding='utf-8') as f:
            f.write(raw_text)

        # Save cleaned text
        cleaned_file_path = folder_path / "cleaned_text.txt"
        with open(cleaned_file_path, 'w', encoding='utf-8') as f:
            f.write(cleaned_text)

        return str(raw_file_path), str(cleaned_file_path)

    def _calculate_quality_scores(self, raw_text: str, cleaned_text: str, warnings: List[str]) -> Tuple[float, float]:
        """
        Calculate quality and confidence scores for the extraction.

        Args:
            raw_text: Raw extracted text
            cleaned_text: Cleaned text
            warnings: List of warnings during extraction

        Returns:
            Tuple of (extraction_confidence, text_quality_score)
        """
        # Base confidence starts high and decreases with issues
        extraction_confidence = 1.0

        # Reduce confidence based on warnings
        if warnings:
            confidence_reduction = min(0.3, len(warnings) * 0.1)
            extraction_confidence -= confidence_reduction

        # Reduce confidence if text is very short (might indicate extraction issues)
        if len(raw_text) < 100:
            extraction_confidence -= 0.4

        # Text quality based on cleaning effectiveness and content
        text_quality_score = 1.0

        if not cleaned_text:
            text_quality_score = 0.0
        else:
            # Check ratio of cleaned to raw text (too much reduction might indicate issues)
            if raw_text:
                cleaning_ratio = len(cleaned_text) / len(raw_text)
                if cleaning_ratio < 0.5:  # Lost more than 50% of content
                    text_quality_score -= 0.3
                elif cleaning_ratio > 0.95:  # Almost no cleaning happened
                    text_quality_score -= 0.1

            # Check for common extraction artifacts
            artifacts = [
                r'[^\w\s.,;:!?()\[\]{}"\'-]',  # Strange characters
                r'\b\w{50,}\b',  # Very long words (likely concatenated)
                r'\d{10,}'  # Very long numbers
            ]

            for pattern in artifacts:
                if re.search(pattern, cleaned_text):
                    text_quality_score -= 0.1

        # Ensure scores are within valid range
        extraction_confidence = max(0.0, min(1.0, extraction_confidence))
        text_quality_score = max(0.0, min(1.0, text_quality_score))

        return extraction_confidence, text_quality_score

    async def _get_file_metadata(self, db: AsyncSession, file_id: Optional[int] = None, chapter_id: Optional[int] = None) -> Optional[FileMetadata]:
        """
        Get file metadata from database.

        Args:
            db: Database session
            file_id: File ID to look up
            chapter_id: Chapter ID to find associated files

        Returns:
            FileMetadata object or None
        """
        try:
            if file_id:
                result = await db.execute(
                    select(FileMetadata).where(FileMetadata.id == file_id)
                )
                return result.scalars().first()
            elif chapter_id:
                # Get the first file associated with this chapter
                result = await db.execute(
                    select(FileMetadata).where(FileMetadata.chapter_id == chapter_id)
                )
                return result.scalars().first()
        except Exception:
            pass
        return None

    async def extract_text(self, request: TextExtractionRequest, db: AsyncSession) -> TextExtractionResponse:
        """
        Main text extraction method.

        Args:
            request: Text extraction request
            db: Database session

        Returns:
            TextExtractionResponse with extraction results

        Raises:
            HTTPException: If extraction fails
        """
        start_time = time.time()
        extraction_id = f"ext_{uuid.uuid4().hex[:8]}"

        try:
            # Get file metadata
            file_metadata = await self._get_file_metadata(
                db,
                file_id=request.file_id,
                chapter_id=request.chapter_id
            )

            if not file_metadata:
                raise HTTPException(
                    status_code=404,
                    detail="File not found or no files associated with chapter"
                )

            # Check if file exists
            file_path = Path(file_metadata.storage_path)
            if not file_path.exists():
                raise HTTPException(
                    status_code=404,
                    detail=f"File not found at path: {file_metadata.storage_path}"
                )

            # Determine folder for saving text files
            folder_path = file_path.parent

            # Extract text based on method
            warnings = []
            tables_extracted = 0

            if request.extraction_method == ExtractionMethod.PYPDF2:
                raw_text, pages_processed, extract_warnings = self._extract_with_pypdf2(file_path)
                warnings.extend(extract_warnings)

            elif request.extraction_method == ExtractionMethod.PDFPLUMBER:
                raw_text, pages_processed, extract_warnings, tables_extracted = self._extract_with_pdfplumber(file_path)
                warnings.extend(extract_warnings)

            elif request.extraction_method == ExtractionMethod.LANGCHAIN:
                raw_text, pages_processed, extract_warnings = self._extract_with_langchain(file_path)
                warnings.extend(extract_warnings)

            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported extraction method: {request.extraction_method}"
                )

            # Clean text if requested
            cleaned_text = ""
            if request.clean_text:
                cleaned_text = self._clean_text(raw_text)
            else:
                cleaned_text = raw_text

            # Calculate processing time
            processing_time = time.time() - start_time

            # Save artifacts if requested
            raw_text_file = None
            cleaned_text_file = None
            if request.save_artifacts:
                raw_text_file, cleaned_text_file = self._save_text_files(
                    folder_path, raw_text, cleaned_text
                )

            # Calculate statistics and quality scores
            text_statistics = self._calculate_text_statistics(cleaned_text)
            extraction_confidence, text_quality_score = self._calculate_quality_scores(
                raw_text, cleaned_text, warnings
            )

            # Create text preview
            text_preview = cleaned_text[:500] if len(cleaned_text) > 500 else cleaned_text

            # Create response
            response = TextExtractionResponse(
                extraction_id=extraction_id,
                status=ExtractionStatus.COMPLETED,
                extraction_method=request.extraction_method,
                created_at=datetime.now(),
                source_file_id=file_metadata.id,
                source_file_name=file_metadata.original_name,
                chapter_id=file_metadata.chapter_id,
                raw_text_length=len(raw_text),
                cleaned_text_length=len(cleaned_text),
                raw_text_file=raw_text_file,
                cleaned_text_file=cleaned_text_file,
                pages_processed=pages_processed,
                processing_time_seconds=round(processing_time, 2),
                tables_extracted=tables_extracted if request.extract_tables else None,
                extraction_confidence=extraction_confidence,
                text_quality_score=text_quality_score,
                error_message=None,
                warnings=warnings if warnings else None,
                text_statistics=text_statistics,
                text_preview=text_preview
            )

            return response

        except HTTPException:
            raise
        except Exception as e:
            # Return failed status for unexpected errors
            processing_time = time.time() - start_time

            return TextExtractionResponse(
                extraction_id=extraction_id,
                status=ExtractionStatus.FAILED,
                extraction_method=request.extraction_method,
                created_at=datetime.now(),
                source_file_id=request.file_id,
                source_file_name=None,
                chapter_id=request.chapter_id,
                raw_text_length=0,
                cleaned_text_length=0,
                raw_text_file=None,
                cleaned_text_file=None,
                pages_processed=0,
                processing_time_seconds=round(processing_time, 2),
                tables_extracted=0,
                extraction_confidence=0.0,
                text_quality_score=0.0,
                error_message=str(e),
                warnings=None,
                text_statistics=None,
                text_preview=None
            )

    async def extract_text_from_pdf(self, file_path: str) -> str:
        """
        Public method to extract text from a PDF file.

        Args:
            file_path: Path to the PDF file

        Returns:
            Extracted text content

        Raises:
            HTTPException: If extraction fails
        """
        try:
            # Check if file exists
            pdf_path = Path(file_path)
            if not pdf_path.exists():
                raise HTTPException(
                    status_code=404,
                    detail=f"PDF file not found: {file_path}"
                )

            # Try pdfplumber first (generally better quality)
            try:
                extracted_text = ""
                with pdfplumber.open(pdf_path) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            extracted_text += page_text + "\n\n"

                if extracted_text.strip():
                    return self._clean_text(extracted_text)

            except Exception as e:
                print(f"⚠️ pdfplumber failed: {e}, trying PyPDF2...")

            # Fallback to PyPDF2
            try:
                extracted_text = ""
                with open(pdf_path, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            extracted_text += page_text + "\n\n"

                if extracted_text.strip():
                    return self._clean_text(extracted_text)

            except Exception as e:
                print(f"⚠️ PyPDF2 also failed: {e}")

            raise HTTPException(
                status_code=500,
                detail="Failed to extract text using any available method"
            )

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Text extraction error: {str(e)}"
            )

    async def extract_with_method(self, file_path: str, method: str) -> Dict[str, Any]:
        """
        Extract text using a specific method.

        Args:
            file_path: Path to the PDF file
            method: Extraction method ("pypdf2" or "pdfplumber")

        Returns:
            Dictionary with extraction results

        Raises:
            HTTPException: If extraction fails
        """
        try:
            pdf_path = Path(file_path)
            if not pdf_path.exists():
                raise HTTPException(
                    status_code=404,
                    detail=f"PDF file not found: {file_path}"
                )

            extracted_text = ""
            pages_processed = 0
            metadata = {}

            if method.lower() == "pdfplumber":
                with pdfplumber.open(pdf_path) as pdf:
                    pages_processed = len(pdf.pages)
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            extracted_text += page_text + "\n\n"

                    metadata = {
                        "total_pages": pages_processed,
                        "method": "pdfplumber",
                        "extraction_quality": "high" if extracted_text.strip() else "low"
                    }

            elif method.lower() == "pypdf2":
                with open(pdf_path, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    pages_processed = len(reader.pages)
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            extracted_text += page_text + "\n\n"

                    metadata = {
                        "total_pages": pages_processed,
                        "method": "PyPDF2",
                        "extraction_quality": "medium" if extracted_text.strip() else "low"
                    }

            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown extraction method: {method}"
                )

            cleaned_text = self._clean_text(extracted_text)

            return {
                "text": cleaned_text,
                "pages_processed": pages_processed,
                "metadata": metadata,
                "raw_text_length": len(extracted_text),
                "cleaned_text_length": len(cleaned_text),
                "extraction_successful": bool(cleaned_text.strip())
            }

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Text extraction with {method} failed: {str(e)}"
            )

    async def clean_extracted_text(self, raw_text: str) -> str:
        """
        Public method to clean raw extracted text.

        Args:
            raw_text: Raw text to clean

        Returns:
            Cleaned text
        """
        return self._clean_text(raw_text)