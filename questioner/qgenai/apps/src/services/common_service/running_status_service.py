"""
Running status service for pipeline tracking and logging.

This module provides comprehensive status tracking and logging capabilities
for the educational content processing pipeline from upload to question generation.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from threading import Lock
import traceback

from fastapi import HTTPException

from schemas.status_schemas import (
    PipelineStep,
    StepStatus,
    PipelineStatus,
    LogLevel,
    PipelineStepInfo,
    PipelineStatusResponse,
    LogEntry,
    PipelineStartRequest,
    StepUpdateRequest
)


class RunningStatusService:
    """
    Service for tracking pipeline status and logging operations.

    Provides functionality for:
    - Pipeline status tracking across all steps
    - Detailed logging to artifact-specific log files
    - Real-time progress monitoring
    - Step-wise status updates
    - Error tracking and recovery information
    """

    def __init__(self):
        """Initialize the running status service."""
        # In-memory storage for active pipelines
        self._active_pipelines: Dict[str, PipelineStatusResponse] = {}
        self._pipeline_locks: Dict[str, Lock] = {}
        self._global_lock = Lock()

        # Log format settings
        self.log_format = "{timestamp} {level:<8} [{step}] {message}"
        self.timestamp_format = "%Y-%m-%d %H:%M:%S"

    def _get_pipeline_lock(self, artifact_id: str) -> Lock:
        """Get or create a lock for the specified artifact."""
        with self._global_lock:
            if artifact_id not in self._pipeline_locks:
                self._pipeline_locks[artifact_id] = Lock()
            return self._pipeline_locks[artifact_id]

    def _create_log_file_path(self, artifact_id: str) -> Path:
        """
        Create the log file path for an artifact.

        Args:
            artifact_id: Unique artifact identifier

        Returns:
            Path object for the log file
        """
        base_dir = Path("upload/artifacts")
        log_path = base_dir / artifact_id / "log.txt"

        # Create directories if they don't exist
        log_path.parent.mkdir(parents=True, exist_ok=True)

        return log_path

    def _write_log_entry(
        self,
        artifact_id: str,
        level: LogLevel,
        message: str,
        step: Optional[PipelineStep] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Write a log entry to the artifact's log file.

        Args:
            artifact_id: Artifact identifier
            level: Log level
            message: Log message
            step: Pipeline step (optional)
            details: Additional details (optional)
        """
        try:
            log_path = self._create_log_file_path(artifact_id)
            timestamp = datetime.now().strftime(self.timestamp_format)

            # Format log entry
            log_line = self.log_format.format(
                timestamp=timestamp,
                level=level.value.upper(),
                step=step.value if step else "SYSTEM",
                message=message
            )

            # Add details if provided
            if details:
                details_str = json.dumps(details, separators=(',', ':'))
                log_line += f" | Details: {details_str}"

            # Write to file
            with open(log_path, 'a', encoding='utf-8') as f:
                f.write(log_line + "\n")

        except Exception as e:
            # If logging fails, print to console as fallback
            print(f"❌ Failed to write log for {artifact_id}: {e}")

    def _read_recent_logs(self, artifact_id: str, max_lines: int = 10) -> List[str]:
        """
        Read recent log entries from the artifact's log file.

        Args:
            artifact_id: Artifact identifier
            max_lines: Maximum number of lines to return

        Returns:
            List of recent log lines
        """
        try:
            log_path = self._create_log_file_path(artifact_id)

            if not log_path.exists():
                return []

            with open(log_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            # Return last max_lines lines
            recent_lines = lines[-max_lines:] if len(lines) > max_lines else lines
            return [line.strip() for line in recent_lines]

        except Exception as e:
            print(f"⚠️  Failed to read logs for {artifact_id}: {e}")
            return []

    def _calculate_total_progress(self, steps: List[PipelineStepInfo]) -> float:
        """
        Calculate total pipeline progress based on individual step progress.

        Args:
            steps: List of pipeline steps with progress info

        Returns:
            Overall progress percentage (0-100)
        """
        if not steps:
            return 0.0

        total_weight = len(steps)
        weighted_progress = 0.0

        for step in steps:
            if step.status == StepStatus.COMPLETED:
                weighted_progress += 100.0
            elif step.status == StepStatus.IN_PROGRESS:
                weighted_progress += step.progress_percentage or 0.0
            # PENDING, FAILED, SKIPPED contribute 0

        return weighted_progress / total_weight

    def _determine_pipeline_status(self, steps: List[PipelineStepInfo]) -> tuple[PipelineStatus, Optional[PipelineStep]]:
        """
        Determine overall pipeline status and current step.

        Args:
            steps: List of pipeline steps

        Returns:
            Tuple of (pipeline_status, current_step)
        """
        if not steps:
            return PipelineStatus.PENDING, None

        has_failed = any(step.status == StepStatus.FAILED for step in steps)
        if has_failed:
            return PipelineStatus.FAILED, None

        has_in_progress = any(step.status == StepStatus.IN_PROGRESS for step in steps)
        if has_in_progress:
            current_step = next(
                (step.step for step in steps if step.status == StepStatus.IN_PROGRESS),
                None
            )
            return PipelineStatus.RUNNING, current_step

        all_completed_or_skipped = all(
            step.status in [StepStatus.COMPLETED, StepStatus.SKIPPED]
            for step in steps
        )
        if all_completed_or_skipped:
            return PipelineStatus.COMPLETED, None

        # Has pending steps
        return PipelineStatus.PENDING, None

    def start_pipeline(
        self,
        request: PipelineStartRequest
    ) -> PipelineStatusResponse:
        """
        Start a new pipeline tracking session.

        Args:
            request: Pipeline start request with artifact and context info

        Returns:
            Initial pipeline status response
        """
        artifact_id = request.artifact_id
        lock = self._get_pipeline_lock(artifact_id)

        with lock:
            try:
                # Initialize pipeline steps
                steps = []
                for step in request.steps_to_execute:
                    step_info = PipelineStepInfo(
                        step=step,
                        status=StepStatus.PENDING,
                        started_at=None,
                        completed_at=None,
                        duration_seconds=None,
                        progress_percentage=0.0,
                        message=f"Waiting to start {step.value}",
                        error_message=None,
                        metadata={}
                    )
                    steps.append(step_info)

                # Create initial pipeline status
                now = datetime.now(timezone.utc)
                pipeline_status = PipelineStatusResponse(
                    artifact_id=artifact_id,
                    pipeline_status=PipelineStatus.PENDING,
                    current_step=None,
                    started_at=now,
                    last_updated=now,
                    completed_at=None,
                    total_duration_seconds=None,
                    steps=steps,
                    total_progress_percentage=0.0,
                    file_info=request.file_info,
                    educational_context=request.educational_context,
                    results={},
                    log_file_path=str(self._create_log_file_path(artifact_id)),
                    recent_logs=[]
                )

                # Store in memory
                self._active_pipelines[artifact_id] = pipeline_status

                # Log pipeline start
                self._write_log_entry(
                    artifact_id=artifact_id,
                    level=LogLevel.INFO,
                    message=f"Pipeline started for artifact {artifact_id}",
                    details={
                        "steps_to_execute": [step.value for step in request.steps_to_execute],
                        "file_info": request.file_info,
                        "educational_context": request.educational_context
                    }
                )

                return pipeline_status

            except Exception as e:
                error_msg = f"Failed to start pipeline for {artifact_id}: {str(e)}"
                self._write_log_entry(
                    artifact_id=artifact_id,
                    level=LogLevel.ERROR,
                    message=error_msg,
                    details={"error": str(e), "traceback": traceback.format_exc()}
                )
                raise HTTPException(status_code=500, detail=error_msg)

    def update_step_status(
        self,
        artifact_id: str,
        update_request: StepUpdateRequest
    ) -> PipelineStatusResponse:
        """
        Update the status of a specific pipeline step.

        Args:
            artifact_id: Artifact identifier
            update_request: Step update information

        Returns:
            Updated pipeline status response
        """
        lock = self._get_pipeline_lock(artifact_id)

        with lock:
            try:
                if artifact_id not in self._active_pipelines:
                    raise HTTPException(
                        status_code=404,
                        detail=f"No active pipeline found for artifact {artifact_id}"
                    )

                pipeline = self._active_pipelines[artifact_id]
                now = datetime.now(timezone.utc)

                # Find and update the step
                step_found = False
                for step_info in pipeline.steps:
                    if step_info.step == update_request.step:
                        step_found = True

                        # Update step status
                        old_status = step_info.status
                        step_info.status = update_request.status
                        step_info.message = update_request.message
                        step_info.error_message = update_request.error_message
                        step_info.metadata.update(update_request.metadata or {})

                        if update_request.progress_percentage is not None:
                            step_info.progress_percentage = update_request.progress_percentage

                        # Update timestamps
                        if old_status == StepStatus.PENDING and update_request.status == StepStatus.IN_PROGRESS:
                            step_info.started_at = now

                        if update_request.status in [StepStatus.COMPLETED, StepStatus.FAILED, StepStatus.SKIPPED]:
                            step_info.completed_at = now
                            if step_info.started_at:
                                step_info.duration_seconds = (now - step_info.started_at).total_seconds()

                        break

                if not step_found:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Step {update_request.step.value} not found in pipeline"
                    )

                # Update pipeline status
                pipeline.last_updated = now
                pipeline.pipeline_status, pipeline.current_step = self._determine_pipeline_status(pipeline.steps)
                pipeline.total_progress_percentage = self._calculate_total_progress(pipeline.steps)

                # Update completion info if pipeline is done
                if pipeline.pipeline_status in [PipelineStatus.COMPLETED, PipelineStatus.FAILED]:
                    pipeline.completed_at = now
                    pipeline.total_duration_seconds = (now - pipeline.started_at).total_seconds()
                    pipeline.current_step = None

                # Update recent logs
                pipeline.recent_logs = self._read_recent_logs(artifact_id)

                # Log the update
                log_message = f"Step {update_request.step.value} status updated to {update_request.status.value}"
                if update_request.message:
                    log_message += f": {update_request.message}"

                self._write_log_entry(
                    artifact_id=artifact_id,
                    level=LogLevel.INFO if update_request.status != StepStatus.FAILED else LogLevel.ERROR,
                    message=log_message,
                    step=update_request.step,
                    details={
                        "status": update_request.status.value,
                        "progress": update_request.progress_percentage,
                        "metadata": update_request.metadata
                    }
                )

                return pipeline

            except HTTPException:
                raise
            except Exception as e:
                error_msg = f"Failed to update step {update_request.step.value} for {artifact_id}: {str(e)}"
                self._write_log_entry(
                    artifact_id=artifact_id,
                    level=LogLevel.ERROR,
                    message=error_msg,
                    step=update_request.step,
                    details={"error": str(e), "traceback": traceback.format_exc()}
                )
                raise HTTPException(status_code=500, detail=error_msg)

    def get_pipeline_status(self, artifact_id: str) -> PipelineStatusResponse:
        """
        Get current pipeline status for an artifact.

        Args:
            artifact_id: Artifact identifier

        Returns:
            Current pipeline status response
        """
        lock = self._get_pipeline_lock(artifact_id)

        with lock:
            try:
                if artifact_id not in self._active_pipelines:
                    raise HTTPException(
                        status_code=404,
                        detail=f"No pipeline found for artifact {artifact_id}"
                    )

                pipeline = self._active_pipelines[artifact_id]

                # Update recent logs
                pipeline.recent_logs = self._read_recent_logs(artifact_id)
                pipeline.last_updated = datetime.now(timezone.utc)

                return pipeline

            except HTTPException:
                raise
            except Exception as e:
                error_msg = f"Failed to get pipeline status for {artifact_id}: {str(e)}"
                raise HTTPException(status_code=500, detail=error_msg)

    def log_message(
        self,
        artifact_id: str,
        level: LogLevel,
        message: str,
        step: Optional[PipelineStep] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a message for an artifact.

        Args:
            artifact_id: Artifact identifier
            level: Log level
            message: Log message
            step: Pipeline step (optional)
            details: Additional details (optional)
        """
        try:
            self._write_log_entry(
                artifact_id=artifact_id,
                level=level,
                message=message,
                step=step,
                details=details
            )

            # Update recent logs in memory if pipeline is active
            if artifact_id in self._active_pipelines:
                lock = self._get_pipeline_lock(artifact_id)
                with lock:
                    pipeline = self._active_pipelines[artifact_id]
                    pipeline.recent_logs = self._read_recent_logs(artifact_id)
                    pipeline.last_updated = datetime.now(timezone.utc)

        except Exception as e:
            print(f"❌ Failed to log message for {artifact_id}: {e}")

    def get_full_logs(self, artifact_id: str) -> List[str]:
        """
        Get all log entries for an artifact.

        Args:
            artifact_id: Artifact identifier

        Returns:
            List of all log lines
        """
        try:
            log_path = self._create_log_file_path(artifact_id)

            if not log_path.exists():
                return []

            with open(log_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            return [line.strip() for line in lines]

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to read logs for {artifact_id}: {str(e)}"
            )

    def cleanup_pipeline(self, artifact_id: str) -> None:
        """
        Clean up pipeline tracking data for an artifact.

        Args:
            artifact_id: Artifact identifier
        """
        try:
            with self._global_lock:
                if artifact_id in self._active_pipelines:
                    del self._active_pipelines[artifact_id]
                if artifact_id in self._pipeline_locks:
                    del self._pipeline_locks[artifact_id]

            self._write_log_entry(
                artifact_id=artifact_id,
                level=LogLevel.INFO,
                message=f"Pipeline tracking cleanup completed for {artifact_id}"
            )

        except Exception as e:
            print(f"⚠️  Failed to cleanup pipeline for {artifact_id}: {e}")

    def get_active_pipelines(self) -> List[str]:
        """
        Get list of currently active pipeline artifact IDs.

        Returns:
            List of active artifact IDs
        """
        with self._global_lock:
            return list(self._active_pipelines.keys())

    def update_pipeline_results(
        self,
        artifact_id: str,
        results: Dict[str, Any]
    ) -> None:
        """
        Update pipeline results information.

        Args:
            artifact_id: Artifact identifier
            results: Results data to store
        """
        if artifact_id in self._active_pipelines:
            lock = self._get_pipeline_lock(artifact_id)
            with lock:
                pipeline = self._active_pipelines[artifact_id]
                pipeline.results.update(results)
                pipeline.last_updated = datetime.now(timezone.utc)

                self._write_log_entry(
                    artifact_id=artifact_id,
                    level=LogLevel.INFO,
                    message="Pipeline results updated",
                    details=results
                )


# Global service instance
_running_status_service: Optional[RunningStatusService] = None


def get_running_status_service() -> RunningStatusService:
    """
    Get or create the global running status service instance.

    Returns:
        RunningStatusService instance
    """
    global _running_status_service
    if _running_status_service is None:
        _running_status_service = RunningStatusService()
    return _running_status_service


# Convenience functions for common operations
def start_pipeline_tracking(
    artifact_id: str,
    file_info: Optional[Dict[str, Any]] = None,
    educational_context: Optional[Dict[str, Any]] = None,
    steps: Optional[List[PipelineStep]] = None
) -> PipelineStatusResponse:
    """
    Convenience function to start pipeline tracking.

    Args:
        artifact_id: Unique artifact identifier
        file_info: File information
        educational_context: Educational context
        steps: Steps to execute

    Returns:
        Initial pipeline status
    """
    service = get_running_status_service()

    request = PipelineStartRequest(
        artifact_id=artifact_id,
        file_info=file_info or {},
        educational_context=educational_context or {},
        steps_to_execute=steps or [step for step in PipelineStep]
    )

    return service.start_pipeline(request)


def update_step(
    artifact_id: str,
    step: PipelineStep,
    status: StepStatus,
    message: Optional[str] = None,
    progress: Optional[float] = None,
    error_message: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> PipelineStatusResponse:
    """
    Convenience function to update step status.

    Args:
        artifact_id: Artifact identifier
        step: Pipeline step
        status: New status
        message: Status message
        progress: Progress percentage
        error_message: Error message if failed
        metadata: Additional metadata

    Returns:
        Updated pipeline status
    """
    service = get_running_status_service()

    update_request = StepUpdateRequest(
        step=step,
        status=status,
        progress_percentage=progress,
        message=message,
        error_message=error_message,
        metadata=metadata or {}
    )

    return service.update_step_status(artifact_id, update_request)


def log_info(artifact_id: str, message: str, step: Optional[PipelineStep] = None, details: Optional[Dict[str, Any]] = None) -> None:
    """Log an info message."""
    service = get_running_status_service()
    service.log_message(artifact_id, LogLevel.INFO, message, step, details)


def log_warning(artifact_id: str, message: str, step: Optional[PipelineStep] = None, details: Optional[Dict[str, Any]] = None) -> None:
    """Log a warning message."""
    service = get_running_status_service()
    service.log_message(artifact_id, LogLevel.WARNING, message, step, details)


def log_error(artifact_id: str, message: str, step: Optional[PipelineStep] = None, details: Optional[Dict[str, Any]] = None) -> None:
    """Log an error message."""
    service = get_running_status_service()
    service.log_message(artifact_id, LogLevel.ERROR, message, step, details)