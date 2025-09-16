"""
Pydantic schemas for running status and pipeline tracking.

This module contains schemas for tracking the status of the educational
content processing pipeline from upload to question generation.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field


class PipelineStep(str, Enum):
    """Pipeline steps in the educational content processing workflow."""
    UPLOAD = "upload"
    PROCESS = "process"
    VECTORSTORE = "vectorstore"
    GENERATE_QUESTIONS = "generate_questions"


class StepStatus(str, Enum):
    """Status of individual pipeline steps."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PipelineStatus(str, Enum):
    """Overall pipeline status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class LogLevel(str, Enum):
    """Log levels for pipeline logging."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class PipelineStepInfo(BaseModel):
    """Information about a single pipeline step."""

    step: PipelineStep = Field(..., description="Pipeline step name")
    status: StepStatus = Field(..., description="Current status of the step")
    started_at: Optional[datetime] = Field(None, description="When the step started")
    completed_at: Optional[datetime] = Field(None, description="When the step completed")
    duration_seconds: Optional[float] = Field(None, description="Step duration in seconds")
    progress_percentage: Optional[float] = Field(
        None,
        ge=0.0,
        le=100.0,
        description="Progress percentage (0-100)"
    )
    message: Optional[str] = Field(None, description="Status message or description")
    error_message: Optional[str] = Field(None, description="Error message if step failed")
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Additional step-specific metadata"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "step": "process",
                "status": "completed",
                "started_at": "2024-01-15T10:30:00Z",
                "completed_at": "2024-01-15T10:31:30Z",
                "duration_seconds": 90.0,
                "progress_percentage": 100.0,
                "message": "Text extraction completed successfully",
                "error_message": None,
                "metadata": {
                    "pages_processed": 25,
                    "text_length": 15432,
                    "extraction_method": "pdfplumber"
                }
            }
        }
    }


class PipelineStatusResponse(BaseModel):
    """Complete pipeline status response."""

    artifact_id: str = Field(..., description="Unique artifact identifier")
    pipeline_status: PipelineStatus = Field(..., description="Overall pipeline status")
    current_step: Optional[PipelineStep] = Field(None, description="Currently executing step")

    # Timing information
    started_at: datetime = Field(..., description="When the pipeline started")
    last_updated: datetime = Field(..., description="Last status update time")
    completed_at: Optional[datetime] = Field(None, description="When the pipeline completed")
    total_duration_seconds: Optional[float] = Field(None, description="Total pipeline duration")

    # Step details
    steps: List[PipelineStepInfo] = Field(
        default_factory=list,
        description="Detailed information for each pipeline step"
    )

    # Progress tracking
    total_progress_percentage: float = Field(
        0.0,
        ge=0.0,
        le=100.0,
        description="Overall pipeline progress (0-100)"
    )

    # File and context information
    file_info: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Original file information"
    )
    educational_context: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Educational context (grade, subject, chapter)"
    )

    # Results
    results: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Pipeline results and output information"
    )

    # Logging
    log_file_path: Optional[str] = Field(None, description="Path to detailed log file")
    recent_logs: List[str] = Field(
        default_factory=list,
        description="Recent log entries (last 10)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "artifact_id": "artifact_abc123",
                "pipeline_status": "running",
                "current_step": "vectorstore",
                "started_at": "2024-01-15T10:30:00Z",
                "last_updated": "2024-01-15T10:32:15Z",
                "completed_at": None,
                "total_duration_seconds": None,
                "steps": [
                    {
                        "step": "upload",
                        "status": "completed",
                        "started_at": "2024-01-15T10:30:00Z",
                        "completed_at": "2024-01-15T10:30:15Z",
                        "duration_seconds": 15.0,
                        "progress_percentage": 100.0,
                        "message": "File uploaded successfully"
                    },
                    {
                        "step": "process",
                        "status": "completed",
                        "started_at": "2024-01-15T10:30:15Z",
                        "completed_at": "2024-01-15T10:31:45Z",
                        "duration_seconds": 90.0,
                        "progress_percentage": 100.0,
                        "message": "Text extraction completed"
                    },
                    {
                        "step": "vectorstore",
                        "status": "in_progress",
                        "started_at": "2024-01-15T10:31:45Z",
                        "completed_at": None,
                        "duration_seconds": None,
                        "progress_percentage": 65.0,
                        "message": "Processing chunks 13/20"
                    },
                    {
                        "step": "generate_questions",
                        "status": "pending",
                        "started_at": None,
                        "completed_at": None,
                        "duration_seconds": None,
                        "progress_percentage": 0.0,
                        "message": "Waiting for vectorstore completion"
                    }
                ],
                "total_progress_percentage": 62.5,
                "file_info": {
                    "original_name": "physics_chapter1.pdf",
                    "file_size": 2048576,
                    "file_type": "application/pdf"
                },
                "educational_context": {
                    "grade": "Class 12",
                    "subject": "Physics",
                    "chapter": "Wave Optics"
                },
                "results": {},
                "log_file_path": "upload/artifacts/artifact_abc123/log.txt",
                "recent_logs": [
                    "2024-01-15 10:32:15 INFO: Processing chunk 13 of 20",
                    "2024-01-15 10:32:10 INFO: Generated embeddings for chunk 12",
                    "2024-01-15 10:32:05 INFO: Processing chunk 12 of 20"
                ]
            }
        }
    }


class LogEntry(BaseModel):
    """Individual log entry for pipeline tracking."""

    timestamp: datetime = Field(..., description="When the log entry was created")
    level: LogLevel = Field(..., description="Log level")
    step: Optional[PipelineStep] = Field(None, description="Pipeline step if applicable")
    message: str = Field(..., description="Log message")
    details: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Additional log details"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "timestamp": "2024-01-15T10:32:15Z",
                "level": "info",
                "step": "vectorstore",
                "message": "Successfully inserted 15 text chunks into ChromaDB",
                "details": {
                    "chunks_count": 15,
                    "total_tokens": 3420,
                    "embedding_model": "text-embedding-3-small"
                }
            }
        }
    }


class PipelineStartRequest(BaseModel):
    """Request to start a new pipeline tracking session."""

    artifact_id: str = Field(..., description="Unique artifact identifier")
    file_info: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="File information"
    )
    educational_context: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Educational context"
    )
    steps_to_execute: Optional[List[PipelineStep]] = Field(
        default_factory=lambda: [step for step in PipelineStep],
        description="Steps to execute in this pipeline"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "artifact_id": "artifact_abc123",
                "file_info": {
                    "original_name": "physics_chapter1.pdf",
                    "file_size": 2048576,
                    "file_type": "application/pdf"
                },
                "educational_context": {
                    "grade_id": 12,
                    "subject_id": 1,
                    "chapter_id": 5,
                    "grade_name": "Class 12",
                    "subject_name": "Physics",
                    "chapter_name": "Wave Optics"
                },
                "steps_to_execute": ["upload", "process", "vectorstore", "generate_questions"]
            }
        }
    }


class StepUpdateRequest(BaseModel):
    """Request to update a specific pipeline step."""

    step: PipelineStep = Field(..., description="Step to update")
    status: StepStatus = Field(..., description="New status for the step")
    progress_percentage: Optional[float] = Field(
        None,
        ge=0.0,
        le=100.0,
        description="Progress percentage"
    )
    message: Optional[str] = Field(None, description="Status message")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Additional metadata"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "step": "process",
                "status": "in_progress",
                "progress_percentage": 75.0,
                "message": "Extracting text from page 18 of 24",
                "error_message": None,
                "metadata": {
                    "current_page": 18,
                    "total_pages": 24,
                    "extraction_method": "pdfplumber"
                }
            }
        }
    }