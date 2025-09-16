"""
Enhanced logging utilities for QGenAI application.
Provides structured logging, performance monitoring, and audit capabilities.
"""

import logging
import json
import time
import traceback
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable
from functools import wraps
from contextlib import contextmanager
import uuid
import os

class StructuredLogger:
    """
    Enhanced logger with structured logging capabilities.
    Provides JSON formatted logs with contextual information.
    """

    def __init__(self, name: str, log_level: str = "INFO"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, log_level.upper()))

        # Create logs directory if it doesn't exist
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)

        # Configure handlers if not already configured
        if not self.logger.handlers:
            self._setup_handlers()

        self.correlation_id = str(uuid.uuid4())

    def _setup_handlers(self):
        """Setup logging handlers for file and console output."""

        # Console handler with formatted output
        console_handler = logging.StreamHandler()
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(logging.INFO)

        # File handler with JSON output
        file_handler = logging.FileHandler('logs/qgenai.log')
        file_handler.setLevel(logging.DEBUG)

        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)

    def _create_log_entry(self, level: str, message: str, **kwargs) -> Dict[str, Any]:
        """Create structured log entry."""
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "message": message,
            "correlation_id": self.correlation_id,
            "module": self.logger.name,
            **kwargs
        }

    def info(self, message: str, **kwargs):
        """Log info level message."""
        log_entry = self._create_log_entry("INFO", message, **kwargs)
        self.logger.info(json.dumps(log_entry))

    def error(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log error level message with optional exception details."""
        extra_data = kwargs.copy()

        if error:
            extra_data.update({
                "error_type": type(error).__name__,
                "error_message": str(error),
                "traceback": traceback.format_exc()
            })

        log_entry = self._create_log_entry("ERROR", message, **extra_data)
        self.logger.error(json.dumps(log_entry))

    def warning(self, message: str, **kwargs):
        """Log warning level message."""
        log_entry = self._create_log_entry("WARNING", message, **kwargs)
        self.logger.warning(json.dumps(log_entry))

    def debug(self, message: str, **kwargs):
        """Log debug level message."""
        log_entry = self._create_log_entry("DEBUG", message, **kwargs)
        self.logger.debug(json.dumps(log_entry))

    def log_performance(self, operation: str, duration: float, **kwargs):
        """Log performance metrics."""
        self.info(
            f"Performance: {operation}",
            duration_ms=round(duration * 1000, 2),
            operation=operation,
            **kwargs
        )

    def log_api_request(self, method: str, endpoint: str, status_code: int, duration: float, **kwargs):
        """Log API request details."""
        self.info(
            f"API Request: {method} {endpoint}",
            method=method,
            endpoint=endpoint,
            status_code=status_code,
            duration_ms=round(duration * 1000, 2),
            request_type="api",
            **kwargs
        )

    def log_ai_operation(self, operation: str, model: str, tokens_used: Optional[int] = None, **kwargs):
        """Log AI operation details."""
        extra_data = {
            "operation": operation,
            "ai_model": model,
            "operation_type": "ai"
        }

        if tokens_used is not None:
            extra_data["tokens_used"] = tokens_used

        extra_data.update(kwargs)

        self.info(f"AI Operation: {operation}", **extra_data)

    def log_database_operation(self, operation: str, table: str, duration: float, **kwargs):
        """Log database operation details."""
        self.info(
            f"Database: {operation} on {table}",
            operation=operation,
            table=table,
            duration_ms=round(duration * 1000, 2),
            operation_type="database",
            **kwargs
        )

    def set_correlation_id(self, correlation_id: str):
        """Set correlation ID for request tracking."""
        self.correlation_id = correlation_id

class PerformanceMonitor:
    """
    Performance monitoring utilities for tracking operation times
    and resource usage.
    """

    def __init__(self, logger: StructuredLogger):
        self.logger = logger
        self.operation_stack = []

    @contextmanager
    def monitor_operation(self, operation_name: str, **context):
        """Context manager for monitoring operation performance."""
        start_time = time.time()
        operation_id = str(uuid.uuid4())

        self.operation_stack.append({
            "id": operation_id,
            "name": operation_name,
            "start_time": start_time,
            "context": context
        })

        try:
            yield operation_id
        except Exception as e:
            duration = time.time() - start_time
            self.logger.error(
                f"Operation failed: {operation_name}",
                error=e,
                operation_id=operation_id,
                duration=duration,
                **context
            )
            raise
        finally:
            end_time = time.time()
            duration = end_time - start_time

            # Remove from stack
            self.operation_stack = [op for op in self.operation_stack if op["id"] != operation_id]

            self.logger.log_performance(operation_name, duration, operation_id=operation_id, **context)

def performance_monitor(operation_name: str = None, logger: StructuredLogger = None):
    """
    Decorator for monitoring function performance.

    Args:
        operation_name: Name of the operation (defaults to function name)
        logger: Logger instance (defaults to creating a new one)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            nonlocal logger, operation_name

            if logger is None:
                logger = StructuredLogger(func.__module__)

            if operation_name is None:
                operation_name = f"{func.__module__}.{func.__name__}"

            start_time = time.time()
            operation_id = str(uuid.uuid4())

            try:
                logger.debug(
                    f"Starting operation: {operation_name}",
                    operation_id=operation_id,
                    function=func.__name__,
                    module=func.__module__
                )

                result = await func(*args, **kwargs)

                duration = time.time() - start_time
                logger.log_performance(
                    operation_name,
                    duration,
                    operation_id=operation_id,
                    status="success"
                )

                return result

            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"Operation failed: {operation_name}",
                    error=e,
                    operation_id=operation_id,
                    duration=duration,
                    function=func.__name__
                )
                raise

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            nonlocal logger, operation_name

            if logger is None:
                logger = StructuredLogger(func.__module__)

            if operation_name is None:
                operation_name = f"{func.__module__}.{func.__name__}"

            start_time = time.time()
            operation_id = str(uuid.uuid4())

            try:
                logger.debug(
                    f"Starting operation: {operation_name}",
                    operation_id=operation_id,
                    function=func.__name__,
                    module=func.__module__
                )

                result = func(*args, **kwargs)

                duration = time.time() - start_time
                logger.log_performance(
                    operation_name,
                    duration,
                    operation_id=operation_id,
                    status="success"
                )

                return result

            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"Operation failed: {operation_name}",
                    error=e,
                    operation_id=operation_id,
                    duration=duration,
                    function=func.__name__
                )
                raise

        # Return appropriate wrapper based on function type
        if hasattr(func, '__code__') and 'async' in func.__code__.co_flags.__str__():
            return async_wrapper
        else:
            return sync_wrapper

    return decorator

class AuditLogger:
    """
    Audit logging for tracking user actions and system events.
    """

    def __init__(self, logger: StructuredLogger):
        self.logger = logger

    def log_user_action(self, action: str, user_id: Optional[str] = None, resource_type: str = None,
                       resource_id: str = None, **kwargs):
        """Log user action for audit purposes."""
        audit_data = {
            "audit_type": "user_action",
            "action": action,
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            **kwargs
        }

        self.logger.info(f"User Action: {action}", **audit_data)

    def log_system_event(self, event: str, severity: str = "info", **kwargs):
        """Log system event for audit purposes."""
        audit_data = {
            "audit_type": "system_event",
            "event": event,
            "severity": severity,
            **kwargs
        }

        if severity == "error":
            self.logger.error(f"System Event: {event}", **audit_data)
        elif severity == "warning":
            self.logger.warning(f"System Event: {event}", **audit_data)
        else:
            self.logger.info(f"System Event: {event}", **audit_data)

    def log_data_access(self, data_type: str, operation: str, user_id: Optional[str] = None, **kwargs):
        """Log data access for compliance purposes."""
        audit_data = {
            "audit_type": "data_access",
            "data_type": data_type,
            "operation": operation,
            "user_id": user_id,
            **kwargs
        }

        self.logger.info(f"Data Access: {operation} on {data_type}", **audit_data)

class LogAnalyzer:
    """
    Log analysis utilities for extracting insights from log data.
    """

    def __init__(self, log_file_path: str = "logs/qgenai.log"):
        self.log_file_path = log_file_path

    def analyze_performance(self, operation_filter: Optional[str] = None) -> Dict[str, Any]:
        """Analyze performance metrics from logs."""
        performance_data = []

        try:
            with open(self.log_file_path, 'r') as f:
                for line in f:
                    try:
                        log_entry = json.loads(line.strip())
                        if "duration_ms" in log_entry:
                            if not operation_filter or operation_filter in log_entry.get("operation", ""):
                                performance_data.append({
                                    "operation": log_entry.get("operation"),
                                    "duration": log_entry.get("duration_ms"),
                                    "timestamp": log_entry.get("timestamp")
                                })
                    except json.JSONDecodeError:
                        continue
        except FileNotFoundError:
            return {"error": "Log file not found"}

        if not performance_data:
            return {"message": "No performance data found"}

        # Calculate statistics
        durations = [entry["duration"] for entry in performance_data]
        return {
            "total_operations": len(performance_data),
            "average_duration_ms": sum(durations) / len(durations),
            "min_duration_ms": min(durations),
            "max_duration_ms": max(durations),
            "operations_by_type": self._group_by_operation(performance_data)
        }

    def analyze_errors(self, time_window_hours: int = 24) -> Dict[str, Any]:
        """Analyze error patterns from logs."""
        from datetime import datetime, timedelta

        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=time_window_hours)
        errors = []

        try:
            with open(self.log_file_path, 'r') as f:
                for line in f:
                    try:
                        log_entry = json.loads(line.strip())
                        if log_entry.get("level") == "ERROR":
                            log_time = datetime.fromisoformat(log_entry.get("timestamp").replace('Z', '+00:00'))
                            if log_time >= cutoff_time:
                                errors.append(log_entry)
                    except (json.JSONDecodeError, ValueError):
                        continue
        except FileNotFoundError:
            return {"error": "Log file not found"}

        if not errors:
            return {"message": f"No errors found in the last {time_window_hours} hours"}

        # Analyze error patterns
        error_types = {}
        for error in errors:
            error_type = error.get("error_type", "Unknown")
            error_types[error_type] = error_types.get(error_type, 0) + 1

        return {
            "total_errors": len(errors),
            "error_types": error_types,
            "recent_errors": errors[-5:] if len(errors) >= 5 else errors
        }

    def _group_by_operation(self, performance_data: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """Group performance data by operation type."""
        grouped = {}

        for entry in performance_data:
            operation = entry.get("operation", "Unknown")
            if operation not in grouped:
                grouped[operation] = {
                    "count": 0,
                    "total_duration": 0,
                    "durations": []
                }

            grouped[operation]["count"] += 1
            grouped[operation]["total_duration"] += entry["duration"]
            grouped[operation]["durations"].append(entry["duration"])

        # Calculate averages
        for operation in grouped:
            data = grouped[operation]
            data["average_duration"] = data["total_duration"] / data["count"]
            data["min_duration"] = min(data["durations"])
            data["max_duration"] = max(data["durations"])
            del data["durations"]  # Remove raw duration list for cleaner output

        return grouped

# Global logger instances
app_logger = StructuredLogger("qgenai.app")
performance_monitor_instance = PerformanceMonitor(app_logger)
audit_logger = AuditLogger(app_logger)
log_analyzer = LogAnalyzer()

# Convenience functions
def get_logger(name: str) -> StructuredLogger:
    """Get a structured logger instance."""
    return StructuredLogger(name)

def log_api_call(method: str, endpoint: str, status_code: int, duration: float, **kwargs):
    """Log API call details."""
    app_logger.log_api_request(method, endpoint, status_code, duration, **kwargs)

def log_ai_call(operation: str, model: str, tokens_used: Optional[int] = None, **kwargs):
    """Log AI service call details."""
    app_logger.log_ai_operation(operation, model, tokens_used, **kwargs)

def monitor_performance(operation_name: str = None):
    """Decorator for performance monitoring."""
    return performance_monitor(operation_name, app_logger)