"""
Optimized export controller for QGenAI.

This module provides a unified export system for questions and documents
in multiple formats through a single parameterized endpoint.
"""

from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from database_connection.database_connection import get_db
# from services.common_service.export_service import ExportService

# Create router for export operations
router = APIRouter(
    prefix="/api/v1/export",
    tags=["export"],
    responses={404: {"description": "Not found"}},
)

# Initialize export service (placeholder)
# export_service = ExportService()


@router.get("/{resource_type}/{resource_id}/{format}")
async def export_resource(
    resource_type: str,
    resource_id: str,
    format: str,
    # Export options
    include_solutions: Optional[bool] = True,
    include_explanations: Optional[bool] = True,
    include_metadata: Optional[bool] = True,
    template: Optional[str] = None,
    language: Optional[str] = "english",
    # Formatting options
    page_size: Optional[str] = "A4",
    orientation: Optional[str] = "portrait",
    font_size: Optional[int] = 12,
    # Content filters
    question_types: Optional[str] = None,
    difficulty_levels: Optional[str] = None,
    bloom_levels: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Unified export endpoint for questions and documents.

    **Resource Types:**
    - `questions`: Export generated question sets
    - `documents`: Export document-based questions

    **Supported Formats:**
    - `pdf`: Formatted PDF document
    - `docx`: Microsoft Word document
    - `excel`: Excel spreadsheet with multiple sheets
    - `json`: Structured JSON data
    - `zip`: Compressed archive with multiple formats

    **Export Templates:**
    - `cbse`: CBSE exam format
    - `icse`: ICSE exam format
    - `state`: State board format
    - `practice`: Practice test format
    - `worksheet`: Student worksheet format

    **Page Options:**
    - `page_size`: A4, A3, Letter, Legal
    - `orientation`: portrait, landscape
    - `font_size`: 8-18 points

    **Content Filters:**
    - `question_types`: Comma-separated list (mcq,short_answer,long_answer)
    - `difficulty_levels`: Comma-separated list (easy,medium,hard)
    - `bloom_levels`: Comma-separated list (remember,understand,apply)

    **Examples:**
    ```
    GET /api/v1/export/questions/job_123/pdf?template=cbse&include_solutions=true
    GET /api/v1/export/documents/doc_456/excel?question_types=mcq,short_answer
    GET /api/v1/export/questions/job_789/zip?include_metadata=true
    ```
    """
    try:
        # Validate resource type
        valid_resource_types = ["questions", "documents"]
        if resource_type not in valid_resource_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid resource_type. Must be one of: {', '.join(valid_resource_types)}"
            )

        # Validate format
        valid_formats = ["pdf", "docx", "excel", "json", "zip"]
        if format not in valid_formats:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid format. Must be one of: {', '.join(valid_formats)}"
            )

        # Validate page size
        valid_page_sizes = ["A4", "A3", "Letter", "Legal"]
        if page_size not in valid_page_sizes:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid page_size. Must be one of: {', '.join(valid_page_sizes)}"
            )

        # Validate orientation
        valid_orientations = ["portrait", "landscape"]
        if orientation not in valid_orientations:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid orientation. Must be one of: {', '.join(valid_orientations)}"
            )

        # Parse filter parameters
        question_types_list = question_types.split(",") if question_types else None
        difficulty_levels_list = difficulty_levels.split(",") if difficulty_levels else None
        bloom_levels_list = bloom_levels.split(",") if bloom_levels else None

        # Prepare export options
        export_options = {
            "include_solutions": include_solutions,
            "include_explanations": include_explanations,
            "include_metadata": include_metadata,
            "template": template,
            "language": language,
            "page_size": page_size,
            "orientation": orientation,
            "font_size": font_size,
            "question_types": question_types_list,
            "difficulty_levels": difficulty_levels_list,
            "bloom_levels": bloom_levels_list
        }

        # Simplified export response
        return {
            "message": f"Export request accepted for {resource_type}/{resource_id}",
            "format": format,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "status": "processing",
            "download_url": f"/api/v1/export/{resource_type}/{resource_id}/{format}/download",
            "estimated_completion": "2-5 minutes"
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Export failed: {str(e)}"
        )


@router.get("/{resource_type}/{resource_id}/formats")
async def get_available_formats(
    resource_type: str,
    resource_id: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get available export formats for a specific resource."""
    try:
        # Validate resource type
        valid_resource_types = ["questions", "documents"]
        if resource_type not in valid_resource_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid resource_type. Must be one of: {', '.join(valid_resource_types)}"
            )

        # Check if resource exists
        resource_exists = await export_service.check_resource_exists(
            resource_type=resource_type,
            resource_id=resource_id,
            db=db
        )

        if not resource_exists:
            raise HTTPException(
                status_code=404,
                detail=f"Resource not found: {resource_type}/{resource_id}"
            )

        # Get available formats based on resource type and content
        formats = await export_service.get_available_formats(
            resource_type=resource_type,
            resource_id=resource_id,
            db=db
        )

        return {
            "resource_type": resource_type,
            "resource_id": resource_id,
            "available_formats": formats,
            "default_format": "pdf",
            "recommended_formats": ["pdf", "docx", "zip"]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get available formats: {str(e)}"
        )


@router.get("/{resource_type}/{resource_id}/preview")
async def preview_export(
    resource_type: str,
    resource_id: str,
    format: str = "json",
    limit: Optional[int] = 5,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get a preview of export content without generating the full file."""
    try:
        # Validate resource type
        valid_resource_types = ["questions", "documents"]
        if resource_type not in valid_resource_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid resource_type. Must be one of: {', '.join(valid_resource_types)}"
            )

        # Validate format for preview
        valid_preview_formats = ["json", "text", "html"]
        if format not in valid_preview_formats:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid preview format. Must be one of: {', '.join(valid_preview_formats)}"
            )

        # Validate limit
        if limit and (limit < 1 or limit > 20):
            raise HTTPException(
                status_code=400,
                detail="Preview limit must be between 1 and 20"
            )

        # Get preview content
        preview = await export_service.get_export_preview(
            resource_type=resource_type,
            resource_id=resource_id,
            format=format,
            limit=limit,
            db=db
        )

        return preview

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate preview: {str(e)}"
        )


@router.post("/{resource_type}/{resource_id}/custom")
async def create_custom_export(
    resource_type: str,
    resource_id: str,
    custom_template: Dict[str, Any],
    format: str = "pdf",
    db: AsyncSession = Depends(get_db)
):
    """Create export with custom template and formatting options."""
    try:
        # Validate resource type
        valid_resource_types = ["questions", "documents"]
        if resource_type not in valid_resource_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid resource_type. Must be one of: {', '.join(valid_resource_types)}"
            )

        # Validate format
        valid_formats = ["pdf", "docx", "html"]
        if format not in valid_formats:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid format for custom export. Must be one of: {', '.join(valid_formats)}"
            )

        # Create custom export
        export_result = await export_service.create_custom_export(
            resource_type=resource_type,
            resource_id=resource_id,
            custom_template=custom_template,
            format=format,
            db=db
        )

        # Return file response
        file_path = export_result["file_path"]
        filename = export_result["filename"]
        media_type = export_result["media_type"]

        return FileResponse(
            path=file_path,
            filename=filename,
            media_type=media_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Custom export failed: {str(e)}"
        )


@router.get("/templates")
async def get_export_templates() -> Dict[str, Any]:
    """Get available export templates and their configurations."""
    return {
        "templates": {
            "cbse": {
                "name": "CBSE Exam Format",
                "description": "Standard CBSE examination paper format",
                "supports": ["pdf", "docx"],
                "features": ["header", "instructions", "marking_scheme", "time_limit"]
            },
            "icse": {
                "name": "ICSE Exam Format",
                "description": "Standard ICSE examination paper format",
                "supports": ["pdf", "docx"],
                "features": ["header", "instructions", "section_wise", "marking_scheme"]
            },
            "practice": {
                "name": "Practice Test",
                "description": "Practice test format with immediate feedback",
                "supports": ["pdf", "docx", "html"],
                "features": ["solutions", "explanations", "hints", "difficulty_indicators"]
            },
            "worksheet": {
                "name": "Student Worksheet",
                "description": "Interactive worksheet format",
                "supports": ["pdf", "docx"],
                "features": ["spaces_for_answers", "hints", "examples", "exercises"]
            }
        },
        "default_options": {
            "page_size": "A4",
            "orientation": "portrait",
            "font_size": 12,
            "include_solutions": True,
            "include_explanations": True
        }
    }


@router.delete("/{resource_type}/{resource_id}/exports")
async def cleanup_exports(
    resource_type: str,
    resource_id: str,
    older_than_days: Optional[int] = 7,
    db: AsyncSession = Depends(get_db)
):
    """Clean up old export files for a resource."""
    try:
        result = await export_service.cleanup_exports(
            resource_type=resource_type,
            resource_id=resource_id,
            older_than_days=older_than_days,
            db=db
        )

        return {
            "success": True,
            "message": f"Cleaned up exports for {resource_type}/{resource_id}",
            "files_deleted": result.get("files_deleted", 0),
            "space_freed": result.get("space_freed", "0 MB")
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to cleanup exports: {str(e)}"
        )