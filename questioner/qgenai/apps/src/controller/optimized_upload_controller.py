"""
Optimized unified upload controller for QGenAI.

This module consolidates all upload-related operations into a single,
streamlined API endpoint with optional parameters for different use cases.
"""

from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from database_connection.database_connection import get_db
from services.common_service.file_service import FileService
# from schemas.file_schemas import FileUploadResponse

# Create router for unified upload operations
router = APIRouter(
    prefix="/api/v1/upload",
    tags=["upload"],
    responses={404: {"description": "Not found"}},
)

# Initialize file service
file_service = FileService()


@router.post("")
async def upload_document(
    file: UploadFile = File(..., description="Document file to upload (PDF, DOCX, TXT)"),
    grade: Optional[int] = Form(default=None, description="Grade level (1-12)", ge=1, le=12),
    subject: Optional[str] = Form(default=None, description="Subject name"),
    chapter: Optional[str] = Form(default=None, description="Chapter name"),
    board: Optional[str] = Form(default="CBSE", description="Educational board"),
    curriculum_context: Optional[bool] = Form(default=False, description="Enable curriculum-specific processing"),
    sync_processing: Optional[bool] = Form(default=False, description="Process document synchronously"),
    db: AsyncSession = Depends(get_db)
):
    """
    Unified document upload endpoint.

    Supports multiple upload modes:
    - **Simple Upload**: Just file upload without metadata
    - **Curriculum Upload**: Upload with educational context (grade, subject, chapter)
    - **Sync Processing**: Immediate processing vs background processing

    **File Storage Structure:**
    ```
    upload/artifacts/{board}/{grade}/{subject}/{chapter}/filename.ext
    ```

    **Supported File Types:**
    - PDF (.pdf)
    - Word Documents (.docx, .doc)
    - Text Files (.txt)

    **File Size Limit:** 50MB

    **Processing Modes:**
    - `sync_processing=false`: Background processing (default, faster response)
    - `sync_processing=true`: Synchronous processing (slower, immediate results)

    **Curriculum Context:**
    - `curriculum_context=false`: Simple file storage
    - `curriculum_context=true`: Enhanced processing with educational metadata
    """
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file uploaded")

        # Validate curriculum context requirements
        if curriculum_context and not all([grade, subject, chapter]):
            raise HTTPException(
                status_code=400,
                detail="Grade, subject, and chapter are required when curriculum_context=true"
            )

        # Set defaults for simple upload
        if not curriculum_context:
            grade = grade or 10
            subject = subject or "General"
            chapter = chapter or "Document"

        # Clean string inputs
        subject = (subject or "").strip()
        chapter = (chapter or "").strip()
        board = (board or "CBSE").strip()

        if not subject:
            raise HTTPException(status_code=400, detail="Subject cannot be empty")
        if not chapter:
            raise HTTPException(status_code=400, detail="Chapter cannot be empty")

        # Upload file using service
        result = await file_service.upload_file(
            file=file,
            grade=grade,
            subject=subject,
            chapter=chapter,
            board=board,
            db=db
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Upload failed: {str(e)}"
        )


@router.get("/{document_id}")
async def get_upload_metadata(
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get upload metadata and processing status by document ID."""
    try:
        metadata = await file_service.get_file_metadata(document_id, db)

        if not metadata:
            raise HTTPException(status_code=404, detail="Document not found")

        return {
            "id": metadata.id,
            "file_name": metadata.file_name,
            "original_name": metadata.original_name,
            "file_size": metadata.file_size,
            "file_type": metadata.file_type,
            "storage_path": metadata.storage_path,
            "artifact_path": metadata.artifact_path,
            "board": metadata.board,
            "grade_name": metadata.grade_name,
            "subject_name": metadata.subject_name,
            "chapter_name": metadata.chapter_name,
            "chapter_id": metadata.chapter_id,
            "upload_status": metadata.upload_status,
            "processing_status": metadata.processing_status,
            "is_active": metadata.is_active,
            "created_at": metadata.created_at,
            "updated_at": metadata.updated_at
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve metadata: {str(e)}"
        )


@router.get("")
async def list_uploads(
    grade: Optional[int] = None,
    subject: Optional[str] = None,
    chapter: Optional[str] = None,
    board: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """List uploaded documents with filtering and pagination."""
    try:
        from sqlalchemy import select, func
        from database_connection.database_connection import FileMetadata

        # Validate limit
        if limit > 100:
            limit = 100

        # Build query with filters
        query = select(FileMetadata).where(FileMetadata.is_active)

        if grade is not None:
            query = query.where(FileMetadata.grade_name == str(grade))

        if subject:
            query = query.where(FileMetadata.subject_name.ilike(f"%{subject}%"))

        if chapter:
            query = query.where(FileMetadata.chapter_name.ilike(f"%{chapter}%"))

        if board:
            query = query.where(FileMetadata.board.ilike(f"%{board}%"))

        if status:
            query = query.where(FileMetadata.processing_status == status)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total_count = total_result.scalar()

        # Apply pagination and ordering
        query = query.offset(offset).limit(limit).order_by(FileMetadata.created_at.desc())

        # Execute query
        result = await db.execute(query)
        files = result.scalars().all()

        # Format response
        file_list = []
        for file_meta in files:
            file_list.append({
                "id": file_meta.id,
                "file_name": file_meta.file_name,
                "original_name": file_meta.original_name,
                "file_size": file_meta.file_size,
                "file_type": file_meta.file_type,
                "board": file_meta.board,
                "grade_name": file_meta.grade_name,
                "subject_name": file_meta.subject_name,
                "chapter_name": file_meta.chapter_name,
                "upload_status": file_meta.upload_status,
                "processing_status": file_meta.processing_status,
                "created_at": file_meta.created_at
            })

        return {
            "uploads": file_list,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "has_more": (offset + limit) < total_count
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list uploads: {str(e)}"
        )


@router.delete("/{document_id}")
async def delete_upload(
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete uploaded document and its metadata."""
    try:
        # Get file metadata
        metadata = await file_service.get_file_metadata(document_id, db)

        if not metadata:
            raise HTTPException(status_code=404, detail="Document not found")

        if not metadata.is_active:
            raise HTTPException(status_code=400, detail="Document already deleted")

        # Mark as inactive in database
        metadata.is_active = False
        metadata.processing_status = "deleted"
        await db.commit()

        # Try to delete physical file
        file_deleted = file_service.delete_file(metadata.storage_path)

        return {
            "success": True,
            "message": "Document deleted successfully",
            "document_id": document_id,
            "file_name": metadata.file_name,
            "physical_file_deleted": file_deleted
        }

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete document: {str(e)}"
        )