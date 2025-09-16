"""
File service for handling file uploads and artifact management.

This module provides services for uploading files, creating folder structures,
extracting metadata, and saving file information to the database.
"""

import hashlib
import mimetypes
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database_connection.database_connection import FileMetadata, Chapter
from schemas.file_schemas import FileUploadResponse
from utils.config_service import get_settings


class FileService:
    """Service class for file upload and management operations."""

    def __init__(self):
        """Initialize file service with configuration."""
        self.settings = get_settings()
        self.base_upload_path = Path("upload/artifacts")
        self.max_file_size = self.settings.FILE_MAX_SIZE_BYTES
        self.allowed_extensions = {".pdf", ".docx", ".txt", ".doc"}
        self.allowed_mime_types = {
            "application/pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword",
            "text/plain"
        }

    def _validate_file(self, file: UploadFile) -> None:
        """
        Validate uploaded file for security and format compliance.

        Args:
            file: The uploaded file to validate

        Raises:
            HTTPException: If file validation fails
        """
        # Check file size
        if hasattr(file, 'size') and file.size and file.size > self.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"File size {file.size} exceeds maximum allowed size {self.max_file_size}"
            )

        # Check file extension
        if file.filename:
            file_ext = Path(file.filename).suffix.lower()
            if file_ext not in self.allowed_extensions:
                raise HTTPException(
                    status_code=400,
                    detail=f"File extension {file_ext} not allowed. Allowed: {self.allowed_extensions}"
                )

        # Check MIME type
        if file.content_type and file.content_type not in self.allowed_mime_types:
            raise HTTPException(
                status_code=400,
                detail=f"MIME type {file.content_type} not allowed"
            )

        # Basic security check for filename
        if file.filename:
            forbidden_chars = ['..', '/', '\\', '<', '>', ':', '"', '|', '?', '*']
            for char in forbidden_chars:
                if char in file.filename:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Filename contains forbidden character: {char}"
                    )

    def _sanitize_path_component(self, component: str) -> str:
        """
        Sanitize a path component to make it filesystem-safe.

        Args:
            component: The path component to sanitize

        Returns:
            Sanitized path component
        """
        # Remove/replace problematic characters
        sanitized = component.replace(" ", "_").replace("-", "_")
        sanitized = "".join(c for c in sanitized if c.isalnum() or c == "_")
        return sanitized.lower()

    def _create_folder_structure(self, board: str, grade: str, subject: str, chapter: str) -> Path:
        """
        Create the folder structure for file storage.

        Args:
            board: Educational board (e.g., "CBSE")
            grade: Grade level (e.g., "10")
            subject: Subject name (e.g., "Physics")
            chapter: Chapter name (e.g., "Wave_Optics")

        Returns:
            Path to the created directory
        """
        # Sanitize path components
        sanitized_board = self._sanitize_path_component(board)
        sanitized_grade = self._sanitize_path_component(str(grade))
        sanitized_subject = self._sanitize_path_component(subject)
        sanitized_chapter = self._sanitize_path_component(chapter)

        # Create folder path
        folder_path = self.base_upload_path / sanitized_board / sanitized_grade / sanitized_subject / sanitized_chapter

        # Create directories if they don't exist
        folder_path.mkdir(parents=True, exist_ok=True)

        return folder_path

    def _generate_unique_filename(self, original_filename: str, folder_path: Path) -> str:
        """
        Generate a unique filename to avoid conflicts.

        Args:
            original_filename: Original name of the file
            folder_path: Path where the file will be stored

        Returns:
            Unique filename
        """
        base_name = Path(original_filename).stem
        extension = Path(original_filename).suffix

        # Start with the original filename
        unique_filename = original_filename
        counter = 1

        # Add counter if file already exists
        while (folder_path / unique_filename).exists():
            unique_filename = f"{base_name}_{counter}{extension}"
            counter += 1

        return unique_filename

    async def validate_file(self, filename: str, content_type: str, file_size: int) -> dict:
        """
        Public method to validate file parameters.

        Args:
            filename: Name of the file
            content_type: MIME type of the file
            file_size: Size of the file in bytes

        Returns:
            Dictionary with validation results

        Raises:
            HTTPException: If file validation fails
        """
        # Check file size
        if file_size > self.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"File size {file_size} exceeds maximum allowed size {self.max_file_size}"
            )

        # Check file extension
        file_ext = Path(filename).suffix.lower()
        if file_ext not in self.allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File extension {file_ext} not allowed. Allowed: {self.allowed_extensions}"
            )

        # Check MIME type
        if content_type not in self.allowed_mime_types:
            raise HTTPException(
                status_code=400,
                detail=f"MIME type {content_type} not allowed"
            )

        # Basic security check for filename
        forbidden_chars = ['..', '/', '\\', '<', '>', ':', '"', '|', '?', '*']
        for char in forbidden_chars:
            if char in filename:
                raise HTTPException(
                    status_code=400,
                    detail=f"Filename contains forbidden character: {char}"
                )

        return {
            "valid": True,
            "filename": filename,
            "content_type": content_type,
            "file_size": file_size,
            "file_extension": file_ext,
            "validation_passed": True
        }

    def _calculate_file_hash(self, file_path: Path) -> str:
        """
        Calculate SHA-256 hash of the file for integrity checking.

        Args:
            file_path: Path to the file

        Returns:
            Hexadecimal hash string
        """
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()

    async def _find_chapter_id(self, db: AsyncSession, chapter_name: str) -> Optional[int]:
        """
        Find chapter ID by name for database linking.

        Args:
            db: Database session
            chapter_name: Name of the chapter

        Returns:
            Chapter ID if found, None otherwise
        """
        try:
            result = await db.execute(
                select(Chapter).where(Chapter.title.ilike(f"%{chapter_name}%"))
            )
            chapter = result.scalars().first()
            return chapter.id if chapter else None
        except Exception:
            return None

    async def upload_file(
        self,
        file: UploadFile,
        grade: int,
        subject: str,
        chapter: str,
        board: str = "CBSE",
        db: Optional[AsyncSession] = None
    ) -> FileUploadResponse:
        """
        Upload file and save metadata to database.

        Args:
            file: The uploaded file
            grade: Grade level
            subject: Subject name
            chapter: Chapter name
            board: Educational board (default: CBSE)
            db: Database session

        Returns:
            FileUploadResponse with metadata

        Raises:
            HTTPException: If upload fails
        """
        try:
            # Validate the uploaded file
            self._validate_file(file)

            # Create folder structure
            folder_path = self._create_folder_structure(board, str(grade), subject, chapter)

            # Generate unique filename
            if not file.filename:
                raise HTTPException(status_code=400, detail="Filename is required")

            unique_filename = self._generate_unique_filename(file.filename, folder_path)
            file_path = folder_path / unique_filename

            # Save file to disk
            file_size = 0
            with open(file_path, "wb") as buffer:
                content = await file.read()
                file_size = len(content)
                buffer.write(content)

            # Validate file size after reading
            if file_size > self.max_file_size:
                # Remove the file if it's too large
                file_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=413,
                    detail=f"File size {file_size} exceeds maximum allowed size {self.max_file_size}"
                )

            # Calculate file hash for integrity (currently not stored but available for future use)
            # file_hash = self._calculate_file_hash(file_path)

            # Determine MIME type
            mime_type = mimetypes.guess_type(str(file_path))[0] or file.content_type

            # Create relative path for storage (handle potential path issues)
            try:
                relative_path = file_path.relative_to(Path.cwd())
                artifact_path = str(relative_path)
            except ValueError:
                # If relative path fails, use the full path relative to base_upload_path
                artifact_path = str(file_path)

            # Prepare file metadata
            file_metadata = {
                "file_name": unique_filename,
                "original_name": file.filename,
                "file_size": file_size,
                "file_type": mime_type,
                "storage_path": str(file_path),
                "artifact_path": artifact_path,
                "board": board,
                "grade_name": str(grade),
                "subject_name": subject,
                "chapter_name": chapter,
                "upload_status": "success",
                "processing_status": "pending"
            }

            # Save to database if session provided
            if db:
                try:
                    # Try to find matching chapter
                    chapter_id = await self._find_chapter_id(db, chapter)

                    # Create database record
                    db_file = FileMetadata(
                        **file_metadata,
                        chapter_id=chapter_id
                    )

                    db.add(db_file)
                    await db.commit()
                    await db.refresh(db_file)

                    # Update metadata with database ID
                    file_metadata["file_id"] = str(db_file.id)
                    file_metadata["created_at"] = db_file.created_at

                except Exception as db_error:
                    await db.rollback()
                    # File was saved but database save failed
                    file_metadata["processing_status"] = "db_error"
                    file_metadata["error_message"] = f"Database save failed: {str(db_error)}"

            # Create response
            response_data = {
                "file_name": file_metadata["original_name"],
                "file_size": file_metadata["file_size"],
                "artifact_path": file_metadata["artifact_path"],
                "file_type": file_metadata["file_type"],
                "status": file_metadata["upload_status"],
                "created_at": file_metadata.get("created_at", datetime.now()),
                "file_id": file_metadata.get("file_id"),
                "processing_status": file_metadata["processing_status"],
                "error_message": file_metadata.get("error_message")
            }

            return FileUploadResponse(**response_data)

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"File upload failed: {str(e)}"
            )

    async def get_file_metadata(self, file_id: int, db: AsyncSession) -> Optional[FileMetadata]:
        """
        Retrieve file metadata from database.

        Args:
            file_id: File ID
            db: Database session

        Returns:
            FileMetadata object or None
        """
        try:
            result = await db.execute(
                select(FileMetadata).where(FileMetadata.id == file_id)
            )
            return result.scalars().first()
        except Exception:
            return None

    def delete_file(self, file_path: str) -> bool:
        """
        Delete file from filesystem.

        Args:
            file_path: Path to the file to delete

        Returns:
            True if successful, False otherwise
        """
        try:
            path = Path(file_path)
            if path.exists() and path.is_file():
                path.unlink()
                return True
            return False
        except Exception:
            return False