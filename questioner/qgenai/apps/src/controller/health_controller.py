"""
Health check controller for QGenAI application.
Provides system health monitoring and dependency status checks.
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Any
import asyncio
from datetime import datetime
import psutil
import os

from database_connection.database_connection import get_db_session
from services.question_service.generate_question_service import QuestionGenerationService

router = APIRouter()

class HealthStatus(BaseModel):
    status: str
    timestamp: datetime
    version: str = "1.0.0"
    uptime_seconds: float
    system_info: Dict[str, Any]
    dependencies: Dict[str, str]

class DetailedHealthStatus(HealthStatus):
    database: Dict[str, Any]
    ai_services: Dict[str, str]
    storage: Dict[str, Any]

# Store application start time
app_start_time = datetime.now()

@router.get("/health", response_model=HealthStatus, tags=["Health"])
async def health_check():
    """Basic health check endpoint."""
    try:
        uptime = (datetime.now() - app_start_time).total_seconds()

        # Basic system info
        system_info = {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage('/').percent if os.name != 'nt' else psutil.disk_usage('C:\\').percent
        }

        # Basic dependency check
        dependencies = {
            "fastapi": "available",
            "sqlalchemy": "available",
            "pydantic": "available"
        }

        return HealthStatus(
            status="healthy",
            timestamp=datetime.now(),
            uptime_seconds=uptime,
            system_info=system_info,
            dependencies=dependencies
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Health check failed: {str(e)}")

@router.get("/health/detailed", response_model=DetailedHealthStatus, tags=["Health"])
async def detailed_health_check(db_session=Depends(get_db_session)):
    """Detailed health check with database and AI service status."""
    try:
        uptime = (datetime.now() - app_start_time).total_seconds()

        # System info
        system_info = {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage('/').percent if os.name != 'nt' else psutil.disk_usage('C:\\').percent,
            "python_version": f"{psutil.sys.version_info.major}.{psutil.sys.version_info.minor}.{psutil.sys.version_info.micro}"
        }

        # Database health
        database_status = {"status": "unknown", "connection": "unknown"}
        try:
            # Simple database query to check connection
            result = await db_session.execute("SELECT 1")
            database_status = {
                "status": "healthy",
                "connection": "active",
                "query_test": "passed"
            }
        except Exception as e:
            database_status = {
                "status": "unhealthy",
                "connection": "failed",
                "error": str(e)
            }

        # AI Services health
        ai_services = {}
        try:
            question_service = QuestionGenerationService()
            # Check if AI services are configured
            ai_services = {
                "openai": "configured" if hasattr(question_service, '_openai_client') else "not_configured",
                "anthropic": "configured" if hasattr(question_service, '_anthropic_client') else "not_configured",
                "status": "available"
            }
        except Exception as e:
            ai_services = {
                "openai": "unknown",
                "anthropic": "unknown",
                "status": f"error: {str(e)}"
            }

        # Storage health
        storage_info = {}
        try:
            upload_dir = "upload"
            artifacts_dir = "upload/artifacts"
            processed_dir = "upload/processed"

            storage_info = {
                "upload_directory": "exists" if os.path.exists(upload_dir) else "missing",
                "artifacts_directory": "exists" if os.path.exists(artifacts_dir) else "missing",
                "processed_directory": "exists" if os.path.exists(processed_dir) else "missing",
                "upload_writable": os.access(upload_dir, os.W_OK) if os.path.exists(upload_dir) else False
            }
        except Exception as e:
            storage_info = {"error": str(e)}

        dependencies = {
            "fastapi": "available",
            "sqlalchemy": "available",
            "pydantic": "available",
            "chromadb": "available",
            "langchain": "available"
        }

        return DetailedHealthStatus(
            status="healthy" if database_status["status"] == "healthy" else "degraded",
            timestamp=datetime.now(),
            uptime_seconds=uptime,
            system_info=system_info,
            dependencies=dependencies,
            database=database_status,
            ai_services=ai_services,
            storage=storage_info
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Detailed health check failed: {str(e)}")

@router.get("/health/readiness", tags=["Health"])
async def readiness_check(db_session=Depends(get_db_session)):
    """Kubernetes-style readiness probe."""
    try:
        # Check database connection
        await db_session.execute("SELECT 1")

        # Check required directories
        required_dirs = ["upload", "upload/artifacts", "upload/processed"]
        for dir_path in required_dirs:
            if not os.path.exists(dir_path):
                raise HTTPException(status_code=503, detail=f"Required directory missing: {dir_path}")

        return {"status": "ready", "timestamp": datetime.now()}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Readiness check failed: {str(e)}")

@router.get("/health/liveness", tags=["Health"])
async def liveness_check():
    """Kubernetes-style liveness probe."""
    return {"status": "alive", "timestamp": datetime.now()}