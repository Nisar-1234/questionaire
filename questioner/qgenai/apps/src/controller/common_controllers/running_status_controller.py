"""
FastAPI controller for running status and pipeline tracking operations.

This module provides API endpoints for monitoring pipeline status,
retrieving logs, and managing the educational content processing workflow.
"""

from typing import Dict, Any, List
from fastapi import APIRouter, Path, Query, HTTPException, status
from fastapi.responses import PlainTextResponse

from schemas.status_schemas import (
    PipelineStatusResponse,
    PipelineStartRequest,
    StepUpdateRequest,
    PipelineStep,
    StepStatus,
    LogLevel
)
from services.common_service.running_status_service import get_running_status_service

# Create router for status tracking endpoints
router = APIRouter(
    prefix="/api/v1/status",
    tags=["Pipeline Status & Logging"],
    responses={
        404: {"description": "Pipeline not found"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"}
    }
)


@router.get("/{artifact_id}", response_model=PipelineStatusResponse)
async def get_pipeline_status(
    artifact_id: str = Path(..., description="Unique artifact identifier")
) -> PipelineStatusResponse:
    """
    Get the current pipeline status for an artifact.

    This endpoint provides comprehensive status information for the entire
    educational content processing pipeline, including step-wise progress,
    timing information, and recent log entries.

    **Path Parameters:**
    - **artifact_id**: Unique identifier for the artifact being processed

    **Response:**
    - Complete pipeline status with all steps
    - Current progress and timing information
    - Recent log entries for quick status overview
    - Educational context and file information

    **Pipeline Steps Tracked:**
    1. **upload**: File upload and validation
    2. **process**: Text extraction and content processing
    3. **vectorstore**: Chunking and embedding into ChromaDB
    4. **generate_questions**: AI-powered question generation

    **Example Usage:**
    ```bash
    curl -X GET "http://localhost:8000/api/v1/status/artifact_abc123"
    ```

    **Response Example:**
    ```json
    {
      "artifact_id": "artifact_abc123",
      "pipeline_status": "running",
      "current_step": "vectorstore",
      "total_progress_percentage": 62.5,
      "steps": [
        {
          "step": "upload",
          "status": "completed",
          "progress_percentage": 100.0,
          "message": "File uploaded successfully"
        },
        {
          "step": "process",
          "status": "completed",
          "progress_percentage": 100.0,
          "message": "Text extraction completed"
        },
        {
          "step": "vectorstore",
          "status": "in_progress",
          "progress_percentage": 65.0,
          "message": "Processing chunks 13/20"
        },
        {
          "step": "generate_questions",
          "status": "pending",
          "progress_percentage": 0.0,
          "message": "Waiting for vectorstore completion"
        }
      ],
      "recent_logs": [
        "2024-01-15 10:32:15 INFO     [vectorstore] Processing chunk 13 of 20",
        "2024-01-15 10:32:10 INFO     [vectorstore] Generated embeddings for chunk 12"
      ]
    }
    ```
    """
    try:
        service = get_running_status_service()
        return service.get_pipeline_status(artifact_id)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve pipeline status: {str(e)}"
        )


@router.post("/start", response_model=PipelineStatusResponse)
async def start_pipeline_tracking(
    request: PipelineStartRequest
) -> PipelineStatusResponse:
    """
    Start tracking a new pipeline for an artifact.

    This endpoint initializes pipeline tracking for a new artifact,
    setting up logging and status monitoring for all processing steps.

    **Request Body:**
    - **artifact_id**: Unique identifier for the artifact
    - **file_info**: Information about the uploaded file
    - **educational_context**: Grade, subject, chapter information
    - **steps_to_execute**: List of pipeline steps to track

    **Response:**
    - Initial pipeline status with all steps in pending state
    - Log file path for detailed logging
    - Pipeline tracking session information

    **Example Usage:**
    ```bash
    curl -X POST "http://localhost:8000/api/v1/status/start" \\
         -H "Content-Type: application/json" \\
         -d '{
           "artifact_id": "artifact_abc123",
           "file_info": {
             "original_name": "physics_chapter1.pdf",
             "file_size": 2048576,
             "file_type": "application/pdf"
           },
           "educational_context": {
             "grade_name": "Class 12",
             "subject_name": "Physics",
             "chapter_name": "Wave Optics"
           }
         }'
    ```
    """
    try:
        service = get_running_status_service()
        return service.start_pipeline(request)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start pipeline tracking: {str(e)}"
        )


@router.put("/{artifact_id}/step", response_model=PipelineStatusResponse)
async def update_step_status(
    artifact_id: str = Path(..., description="Unique artifact identifier"),
    request: StepUpdateRequest = ...
) -> PipelineStatusResponse:
    """
    Update the status of a specific pipeline step.

    This endpoint allows updating progress, status, and metadata for
    individual pipeline steps, enabling real-time progress tracking.

    **Path Parameters:**
    - **artifact_id**: Unique identifier for the artifact

    **Request Body:**
    - **step**: Pipeline step to update (upload, process, vectorstore, generate_questions)
    - **status**: New status (pending, in_progress, completed, failed, skipped)
    - **progress_percentage**: Progress percentage (0-100)
    - **message**: Status message or description
    - **error_message**: Error message if step failed
    - **metadata**: Additional step-specific metadata

    **Response:**
    - Updated pipeline status with recalculated progress
    - Updated timing information
    - Refreshed recent logs

    **Example Usage:**
    ```bash
    curl -X PUT "http://localhost:8000/api/v1/status/artifact_abc123/step" \\
         -H "Content-Type: application/json" \\
         -d '{
           "step": "process",
           "status": "in_progress",
           "progress_percentage": 75.0,
           "message": "Extracting text from page 18 of 24",
           "metadata": {
             "current_page": 18,
             "total_pages": 24,
             "extraction_method": "pdfplumber"
           }
         }'
    ```
    """
    try:
        service = get_running_status_service()
        return service.update_step_status(artifact_id, request)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update step status: {str(e)}"
        )


@router.get("/{artifact_id}/logs", response_class=PlainTextResponse)
async def get_full_logs(
    artifact_id: str = Path(..., description="Unique artifact identifier"),
    format: str = Query("text", description="Log format (text or json)")
) -> str:
    """
    Get complete log file contents for an artifact.

    This endpoint returns the full log file content for detailed
    analysis and debugging of the pipeline processing.

    **Path Parameters:**
    - **artifact_id**: Unique identifier for the artifact

    **Query Parameters:**
    - **format**: Log format - "text" (default) or "json"

    **Response:**
    - Complete log file contents as plain text or JSON
    - Each log entry includes timestamp, level, step, and message
    - Additional details provided for complex operations

    **Log File Location:**
    ```
    upload/artifacts/{artifact_id}/log.txt
    ```

    **Log Entry Format:**
    ```
    2024-01-15 10:32:15 INFO     [vectorstore] Successfully inserted 15 text chunks into ChromaDB | Details: {"chunks_count":15,"total_tokens":3420}
    2024-01-15 10:32:10 INFO     [vectorstore] Generated embeddings for chunk 12 of 20
    2024-01-15 10:32:05 INFO     [vectorstore] Processing chunk 12 of 20
    ```

    **Example Usage:**
    ```bash
    # Get logs as plain text
    curl -X GET "http://localhost:8000/api/v1/status/artifact_abc123/logs"

    # Get logs as JSON (if supported)
    curl -X GET "http://localhost:8000/api/v1/status/artifact_abc123/logs?format=json"
    ```
    """
    try:
        service = get_running_status_service()
        log_lines = service.get_full_logs(artifact_id)

        if format.lower() == "json":
            import json
            return json.dumps({"artifact_id": artifact_id, "logs": log_lines}, indent=2)
        else:
            return "\n".join(log_lines)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve logs: {str(e)}"
        )


@router.post("/{artifact_id}/log")
async def add_log_entry(
    artifact_id: str = Path(..., description="Unique artifact identifier"),
    level: LogLevel = Query(LogLevel.INFO, description="Log level"),
    message: str = Query(..., description="Log message"),
    step: PipelineStep = Query(None, description="Pipeline step (optional)"),
    details: str = Query(None, description="Additional details as JSON string")
) -> Dict[str, Any]:
    """
    Add a custom log entry for an artifact.

    This endpoint allows adding custom log entries for debugging,
    monitoring, or recording additional information during processing.

    **Path Parameters:**
    - **artifact_id**: Unique identifier for the artifact

    **Query Parameters:**
    - **level**: Log level (debug, info, warning, error, critical)
    - **message**: Log message content
    - **step**: Pipeline step (optional)
    - **details**: Additional details as JSON string (optional)

    **Response:**
    - Confirmation of log entry addition
    - Timestamp of the log entry

    **Example Usage:**
    ```bash
    curl -X POST "http://localhost:8000/api/v1/status/artifact_abc123/log" \\
         -H "Content-Type: application/x-www-form-urlencoded" \\
         -d "level=warning&message=Low quality PDF detected&step=process&details={\"pages_with_issues\":[5,12,18]}"
    ```
    """
    try:
        service = get_running_status_service()

        # Parse details if provided
        details_dict = None
        if details:
            try:
                import json
                details_dict = json.loads(details)
            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Invalid JSON format in details parameter"
                )

        # Add log entry
        service.log_message(
            artifact_id=artifact_id,
            level=level,
            message=message,
            step=step,
            details=details_dict
        )

        return {
            "success": True,
            "artifact_id": artifact_id,
            "message": "Log entry added successfully",
            "timestamp": str(datetime.now())
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add log entry: {str(e)}"
        )


@router.get("/active", response_model=List[str])
async def get_active_pipelines() -> List[str]:
    """
    Get list of currently active pipeline artifact IDs.

    This endpoint returns all artifact IDs that have active pipeline
    tracking sessions, useful for monitoring and management.

    **Response:**
    - List of active artifact IDs
    - Empty list if no pipelines are currently active

    **Example Usage:**
    ```bash
    curl -X GET "http://localhost:8000/api/v1/status/active"
    ```

    **Response Example:**
    ```json
    ["artifact_abc123", "artifact_def456", "artifact_ghi789"]
    ```
    """
    try:
        service = get_running_status_service()
        return service.get_active_pipelines()

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get active pipelines: {str(e)}"
        )


@router.delete("/{artifact_id}")
async def cleanup_pipeline(
    artifact_id: str = Path(..., description="Unique artifact identifier")
) -> Dict[str, Any]:
    """
    Clean up pipeline tracking data for an artifact.

    This endpoint removes the artifact from active pipeline tracking,
    freeing up memory resources. Log files are preserved on disk.

    **Path Parameters:**
    - **artifact_id**: Unique identifier for the artifact

    **Response:**
    - Confirmation of cleanup completion
    - Information about preserved log files

    **Note:**
    - Log files remain accessible at: `upload/artifacts/{artifact_id}/log.txt`
    - Only in-memory tracking data is removed
    - Pipeline can be restarted if needed

    **Example Usage:**
    ```bash
    curl -X DELETE "http://localhost:8000/api/v1/status/artifact_abc123"
    ```
    """
    try:
        service = get_running_status_service()
        service.cleanup_pipeline(artifact_id)

        return {
            "success": True,
            "artifact_id": artifact_id,
            "message": "Pipeline tracking cleaned up successfully",
            "note": f"Log file preserved at: upload/artifacts/{artifact_id}/log.txt"
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cleanup pipeline: {str(e)}"
        )


@router.put("/{artifact_id}/results")
async def update_pipeline_results(
    artifact_id: str = Path(..., description="Unique artifact identifier"),
    results: Dict[str, Any] = ...
) -> Dict[str, Any]:
    """
    Update pipeline results information for an artifact.

    This endpoint allows storing final results, output file paths,
    and summary information for completed pipeline steps.

    **Path Parameters:**
    - **artifact_id**: Unique identifier for the artifact

    **Request Body:**
    - **results**: Dictionary containing results data

    **Response:**
    - Confirmation of results update
    - Timestamp of the update

    **Example Usage:**
    ```bash
    curl -X PUT "http://localhost:8000/api/v1/status/artifact_abc123/results" \\
         -H "Content-Type: application/json" \\
         -d '{
           "questions_generated": 15,
           "questions_file": "upload/artifacts/cbse/class_12/physics/wave_optics/questions.json",
           "vectorstore_chunks": 20,
           "processing_time_total": 125.5
         }'
    ```
    """
    try:
        service = get_running_status_service()
        service.update_pipeline_results(artifact_id, results)

        return {
            "success": True,
            "artifact_id": artifact_id,
            "message": "Pipeline results updated successfully",
            "timestamp": str(datetime.now())
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update pipeline results: {str(e)}"
        )


# Import datetime for response timestamps
from datetime import datetime