"""
Text extraction controller for handling PDF text extraction API endpoints.

This module provides FastAPI endpoints for text extraction operations
including raw text extraction, cleaning, and saving to artifact folders.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from database_connection.database_connection import get_db
from schemas.text_extraction_schemas import TextExtractionRequest, TextExtractionResponse
from services.question_service.text_extraction_service import TextExtractionService

# Create router for text extraction endpoints
router = APIRouter(prefix="/text-extraction", tags=["Text Extraction"])


@router.post("/extract", response_model=TextExtractionResponse, status_code=status.HTTP_200_OK)
async def extract_text(
    request: TextExtractionRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Extract text from PDF documents with cleaning and normalization.

    This endpoint accepts either a chapter_id or file_id to extract text from
    associated PDF documents. The extracted text can be cleaned and saved to
    artifact folders based on the request parameters.

    Args:
        request: Text extraction request with source and processing options
        db: Database session dependency

    Returns:
        TextExtractionResponse: Comprehensive extraction results with metadata

    Raises:
        HTTPException: 400 for invalid requests, 404 for missing files, 500 for processing errors

    Example:
        ```json
        {
            "file_id": 123,
            "extraction_method": "pdfplumber",
            "clean_text": true,
            "save_artifacts": true,
            "preserve_formatting": false,
            "extract_tables": true
        }
        ```

    Response includes:
        - Extraction metadata (ID, status, timestamps)
        - Source file information
        - Text length statistics
        - File locations for raw and cleaned text
        - Processing metrics and quality scores
        - Text preview and statistics
    """
    try:
        # Initialize text extraction service
        extraction_service = TextExtractionService()

        # Perform text extraction
        result = await extraction_service.extract_text(request, db)

        return result

    except HTTPException:
        # Re-raise HTTP exceptions (like 404, 400) as-is
        raise
    except Exception as e:
        # Handle unexpected errors
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Text extraction failed: {str(e)}"
        )


@router.get("/status/{extraction_id}", response_model=dict)
async def get_extraction_status(extraction_id: str):
    """
    Get the status of a text extraction operation.

    Note: This is a placeholder endpoint. In a production system, you would
    typically store extraction jobs in a queue or database to track their status.

    Args:
        extraction_id: Unique identifier for the extraction operation

    Returns:
        Dictionary with extraction status information

    Raises:
        HTTPException: 404 if extraction ID not found
    """
    # This is a placeholder - in a real implementation, you would:
    # 1. Store extraction jobs in database/redis
    # 2. Track their progress
    # 3. Return actual status

    return {
        "extraction_id": extraction_id,
        "status": "completed",
        "message": "This is a placeholder endpoint. Implement job tracking for production use."
    }


@router.get("/methods", response_model=dict)
async def get_extraction_methods():
    """
    Get available text extraction methods and their descriptions.

    Returns:
        Dictionary containing available extraction methods and their capabilities
    """
    return {
        "extraction_methods": {
            "pdfplumber": {
                "name": "PDF Plumber",
                "description": "Advanced PDF text extraction with table detection",
                "features": ["Text extraction", "Table extraction", "Layout preservation", "Metadata extraction"],
                "best_for": "Complex PDFs with tables and structured content",
                "performance": "Medium speed, high accuracy"
            },
            "pypdf2": {
                "name": "PyPDF2",
                "description": "Fast and reliable basic PDF text extraction",
                "features": ["Text extraction", "Page-by-page processing", "Lightweight"],
                "best_for": "Simple text-based PDFs, batch processing",
                "performance": "High speed, medium accuracy"
            },
            "langchain": {
                "name": "LangChain",
                "description": "AI-enhanced text extraction with intelligent chunking",
                "features": ["Text extraction", "Intelligent chunking", "Document structure analysis"],
                "best_for": "Large documents for AI processing, semantic analysis",
                "performance": "Medium speed, high accuracy"
            }
        },
        "recommendations": {
            "academic_papers": "pdfplumber",
            "textbooks": "langchain",
            "simple_documents": "pypdf2",
            "documents_with_tables": "pdfplumber"
        }
    }


@router.post("/bulk-extract", response_model=list[TextExtractionResponse])
async def bulk_extract_text(
    requests: list[TextExtractionRequest],
    db: AsyncSession = Depends(get_db)
):
    """
    Extract text from multiple PDF documents in batch.

    This endpoint allows processing multiple files at once, which is useful
    for batch processing of educational materials or large document sets.

    Args:
        requests: List of text extraction requests
        db: Database session dependency

    Returns:
        List of TextExtractionResponse objects

    Raises:
        HTTPException: 400 for invalid requests, 500 for processing errors

    Note:
        - All requests are processed sequentially
        - Failed extractions are included in results with error status
        - Maximum batch size is recommended to be 10 files to avoid timeouts
    """
    if len(requests) > 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum batch size is 10 files"
        )

    extraction_service = TextExtractionService()
    results = []

    for request in requests:
        try:
            result = await extraction_service.extract_text(request, db)
            results.append(result)
        except Exception as e:
            # Add failed result to batch
            error_result = TextExtractionResponse(
                extraction_id=f"failed_{len(results)}",
                status="failed",
                extraction_method=request.extraction_method,
                created_at=None,
                source_file_id=request.file_id,
                source_file_name=None,
                chapter_id=request.chapter_id,
                raw_text_length=0,
                cleaned_text_length=0,
                raw_text_file=None,
                cleaned_text_file=None,
                pages_processed=0,
                processing_time_seconds=0,
                tables_extracted=0,
                extraction_confidence=0.0,
                text_quality_score=0.0,
                error_message=str(e),
                warnings=None,
                text_statistics=None,
                text_preview=None
            )
            results.append(error_result)

    return results


@router.get("/health", response_model=dict)
async def text_extraction_health():
    """
    Health check endpoint for text extraction service.

    Returns:
        Dictionary with health status and available extraction methods
    """
    try:
        # Test basic imports to ensure dependencies are available
        import pdfplumber
        import PyPDF2
        from langchain.schema import Document

        return {
            "status": "healthy",
            "service": "text_extraction",
            "dependencies": {
                "pdfplumber": "available",
                "pypdf2": "available",
                "langchain": "available"
            },
            "extraction_methods": ["pdfplumber", "pypdf2", "langchain"]
        }
    except ImportError as e:
        return {
            "status": "degraded",
            "service": "text_extraction",
            "error": f"Missing dependency: {str(e)}",
            "extraction_methods": []
        }