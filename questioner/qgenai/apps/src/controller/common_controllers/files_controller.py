"""
FastAPI controller for file upload operations.

This module provides REST API endpoints for file upload, metadata retrieval,
and file management operations.
"""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from database_connection.database_connection import get_db
from services.common_service.file_service import FileService
from schemas.file_schemas import FileUploadResponse


# Create router for file operations
router = APIRouter(
    prefix="/api/v1/files",
    tags=["files"],
    responses={404: {"description": "Not found"}},
)

# Initialize file service
file_service = FileService()


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(..., description="PDF file to upload"),
    grade: int = Form(..., description="Grade level (e.g., 10, 12)", ge=1, le=12),
    subject: str = Form(..., description="Subject name (e.g., Physics, Mathematics)"),
    chapter: str = Form(..., description="Chapter name (e.g., Wave Optics)"),
    board: str = Form(default="CBSE", description="Educational board (default: CBSE)"),
    db: AsyncSession = Depends(get_db)
) -> FileUploadResponse:
    """
    Upload a file and save metadata to database.

    This endpoint accepts file uploads along with educational context information.
    Files are saved in a structured folder hierarchy and metadata is stored in the database.

    **File Storage Structure:**
    ```
    upload/artifacts/{board}/{grade}/{subject}/{chapter}/filename.pdf
    ```

    **Supported File Types:**
    - PDF (.pdf)
    - Word Documents (.docx, .doc)
    - Text Files (.txt)

    **File Size Limit:** 50MB

    **Returns:**
    - File metadata including storage path, size, and upload status
    - Database ID for the uploaded file
    - Processing status for further operations

    **Example Usage:**
    ```bash
    curl -X POST "http://localhost:8001/api/v1/files/upload" \
         -F "file=@physics_chapter_1.pdf" \
         -F "grade=12" \
         -F "subject=Physics" \
         -F "chapter=Wave Optics" \
         -F "board=CBSE"
    ```
    """
    try:
        # Validate inputs
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file uploaded")

        if not subject.strip():
            raise HTTPException(status_code=400, detail="Subject cannot be empty")

        if not chapter.strip():
            raise HTTPException(status_code=400, detail="Chapter cannot be empty")

        # Upload file using service
        result = await file_service.upload_file(
            file=file,
            grade=grade,
            subject=subject.strip(),
            chapter=chapter.strip(),
            board=board.strip(),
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


@router.get("/metadata/{file_id}")
async def get_file_metadata(
    file_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Retrieve file metadata by ID.

    **Parameters:**
    - **file_id**: Database ID of the uploaded file

    **Returns:**
    - Complete file metadata including paths, sizes, and processing status
    - Educational context (board, grade, subject, chapter)
    - Upload and processing timestamps
    """
    try:
        metadata = await file_service.get_file_metadata(file_id, db)

        if not metadata:
            raise HTTPException(status_code=404, detail="File metadata not found")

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


@router.get("/list")
async def list_files(
    grade: Optional[int] = None,
    subject: Optional[str] = None,
    chapter: Optional[str] = None,
    board: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """
    List uploaded files with optional filtering.

    **Query Parameters:**
    - **grade**: Filter by grade level
    - **subject**: Filter by subject name
    - **chapter**: Filter by chapter name
    - **board**: Filter by educational board
    - **limit**: Maximum number of results (default: 50, max: 100)
    - **offset**: Number of results to skip (default: 0)

    **Returns:**
    - List of file metadata matching the filters
    - Total count of matching files
    - Pagination information
    """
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

        # Get total count
        count_query = select(func.count()).select_from(
            query.subquery()
        )
        total_result = await db.execute(count_query)
        total_count = total_result.scalar()

        # Apply pagination
        query = query.offset(offset).limit(limit)
        query = query.order_by(FileMetadata.created_at.desc())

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
                "artifact_path": file_meta.artifact_path,
                "board": file_meta.board,
                "grade_name": file_meta.grade_name,
                "subject_name": file_meta.subject_name,
                "chapter_name": file_meta.chapter_name,
                "upload_status": file_meta.upload_status,
                "processing_status": file_meta.processing_status,
                "created_at": file_meta.created_at
            })

        return {
            "files": file_list,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "has_more": (offset + limit) < total_count
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list files: {str(e)}"
        )


@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a file and its metadata.

    **Parameters:**
    - **file_id**: Database ID of the file to delete

    **Returns:**
    - Success confirmation with deletion details

    **Note:**
    - This operation marks the file as inactive in the database
    - The physical file is also removed from the filesystem
    - This action cannot be undone
    """
    try:
        # Get file metadata
        metadata = await file_service.get_file_metadata(file_id, db)

        if not metadata:
            raise HTTPException(status_code=404, detail="File not found")

        if not metadata.is_active:
            raise HTTPException(status_code=400, detail="File already deleted")

        # Mark as inactive in database
        metadata.is_active = False
        metadata.processing_status = "deleted"
        await db.commit()

        # Try to delete physical file
        file_deleted = file_service.delete_file(metadata.storage_path)

        return {
            "success": True,
            "message": "File deleted successfully",
            "file_id": file_id,
            "file_name": metadata.file_name,
            "physical_file_deleted": file_deleted,
            "deleted_at": metadata.updated_at
        }

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete file: {str(e)}"
        )