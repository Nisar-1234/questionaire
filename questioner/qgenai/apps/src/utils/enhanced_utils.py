"""
Enhanced utilities for QGenAI application.
Provides additional utility functions for file handling, data processing, and system operations.
"""

import os
import hashlib
import mimetypes
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple, Union
import asyncio
import aiofiles
import json
import csv
from pathlib import Path
import tempfile
import zipfile
from PIL import Image
import pandas as pd

class FileUtils:
    """Utilities for file operations."""

    @staticmethod
    def calculate_file_hash(file_path: str, algorithm: str = "sha256") -> str:
        """Calculate hash of a file."""
        hash_obj = hashlib.new(algorithm)

        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_obj.update(chunk)

        return hash_obj.hexdigest()

    @staticmethod
    async def calculate_file_hash_async(file_path: str, algorithm: str = "sha256") -> str:
        """Calculate hash of a file asynchronously."""
        hash_obj = hashlib.new(algorithm)

        async with aiofiles.open(file_path, 'rb') as f:
            while chunk := await f.read(4096):
                hash_obj.update(chunk)

        return hash_obj.hexdigest()

    @staticmethod
    def get_file_info(file_path: str) -> Dict[str, Any]:
        """Get comprehensive file information."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        stat = os.stat(file_path)
        mime_type, _ = mimetypes.guess_type(file_path)

        return {
            "path": file_path,
            "name": os.path.basename(file_path),
            "size": stat.st_size,
            "size_human": FileUtils.format_file_size(stat.st_size),
            "mime_type": mime_type,
            "extension": Path(file_path).suffix.lower(),
            "created": datetime.fromtimestamp(stat.st_ctime),
            "modified": datetime.fromtimestamp(stat.st_mtime),
            "is_readable": os.access(file_path, os.R_OK),
            "is_writable": os.access(file_path, os.W_OK)
        }

    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """Format file size in human readable format."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} PB"

    @staticmethod
    def create_directory_structure(paths: List[str]):
        """Create multiple directory paths."""
        for path in paths:
            os.makedirs(path, exist_ok=True)

    @staticmethod
    def cleanup_old_files(directory: str, days_old: int = 7, pattern: str = "*"):
        """Clean up old files in a directory."""
        if not os.path.exists(directory):
            return []

        cutoff_time = datetime.now() - timedelta(days=days_old)
        deleted_files = []

        for file_path in Path(directory).glob(pattern):
            if file_path.is_file():
                file_modified = datetime.fromtimestamp(file_path.stat().st_mtime)
                if file_modified < cutoff_time:
                    try:
                        file_path.unlink()
                        deleted_files.append(str(file_path))
                    except Exception as e:
                        print(f"Failed to delete {file_path}: {e}")

        return deleted_files

    @staticmethod
    def create_archive(source_dir: str, archive_path: str, include_patterns: List[str] = None):
        """Create a ZIP archive from a directory."""
        with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            source_path = Path(source_dir)

            for file_path in source_path.rglob('*'):
                if file_path.is_file():
                    # Check include patterns if specified
                    if include_patterns:
                        if not any(file_path.match(pattern) for pattern in include_patterns):
                            continue

                    arcname = file_path.relative_to(source_path)
                    zipf.write(file_path, arcname)

class DataProcessingUtils:
    """Utilities for data processing and manipulation."""

    @staticmethod
    def clean_text(text: str, remove_extra_whitespace: bool = True,
                   remove_special_chars: bool = False) -> str:
        """Clean and normalize text."""
        if not text:
            return ""

        # Remove extra whitespace
        if remove_extra_whitespace:
            text = ' '.join(text.split())

        # Remove special characters (keeping basic punctuation)
        if remove_special_chars:
            import re
            text = re.sub(r'[^\w\s\.\,\!\?\-\(\)]', '', text)

        return text.strip()

    @staticmethod
    def extract_keywords(text: str, top_n: int = 10) -> List[str]:
        """Extract keywords from text using simple frequency analysis."""
        import re
        from collections import Counter

        # Simple keyword extraction (can be enhanced with NLP libraries)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())

        # Filter out common stop words
        stop_words = {
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
            'with', 'by', 'from', 'this', 'that', 'these', 'those', 'is',
            'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has',
            'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'
        }

        filtered_words = [word for word in words if word not in stop_words]
        word_counts = Counter(filtered_words)

        return [word for word, count in word_counts.most_common(top_n)]

    @staticmethod
    def split_text_into_chunks(text: str, chunk_size: int = 1000,
                              overlap: int = 100) -> List[str]:
        """Split text into overlapping chunks."""
        if len(text) <= chunk_size:
            return [text]

        chunks = []
        start = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))

            # Try to break at sentence boundary
            if end < len(text):
                for i in range(end, max(start, end - 100), -1):
                    if text[i] in '.!?':
                        end = i + 1
                        break

            chunks.append(text[start:end])
            start = max(start + chunk_size - overlap, end - overlap)

            if start >= len(text):
                break

        return chunks

    @staticmethod
    def merge_similar_strings(strings: List[str], similarity_threshold: float = 0.8) -> List[str]:
        """Merge similar strings based on similarity threshold."""
        from difflib import SequenceMatcher

        if not strings:
            return []

        merged = []
        used_indices = set()

        for i, string1 in enumerate(strings):
            if i in used_indices:
                continue

            similar_group = [string1]
            used_indices.add(i)

            for j, string2 in enumerate(strings[i+1:], i+1):
                if j in used_indices:
                    continue

                similarity = SequenceMatcher(None, string1.lower(), string2.lower()).ratio()
                if similarity >= similarity_threshold:
                    similar_group.append(string2)
                    used_indices.add(j)

            # Use the longest string as representative
            merged.append(max(similar_group, key=len))

        return merged

class SystemUtils:
    """System-related utilities."""

    @staticmethod
    def get_system_info() -> Dict[str, Any]:
        """Get system information."""
        import platform
        import psutil

        return {
            "platform": platform.platform(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": psutil.virtual_memory().total,
            "memory_available": psutil.virtual_memory().available,
            "disk_usage": dict(psutil.disk_usage('/' if os.name != 'nt' else 'C:\\')),
            "timestamp": datetime.now().isoformat()
        }

    @staticmethod
    def check_disk_space(path: str, min_free_gb: float = 1.0) -> Tuple[bool, float]:
        """Check if there's enough disk space."""
        import shutil

        free_bytes = shutil.disk_usage(path).free
        free_gb = free_bytes / (1024**3)

        return free_gb >= min_free_gb, free_gb

    @staticmethod
    def create_temp_directory() -> str:
        """Create a temporary directory."""
        return tempfile.mkdtemp(prefix="qgenai_")

    @staticmethod
    async def run_with_timeout(coro, timeout_seconds: float):
        """Run coroutine with timeout."""
        try:
            return await asyncio.wait_for(coro, timeout=timeout_seconds)
        except asyncio.TimeoutError:
            raise TimeoutError(f"Operation timed out after {timeout_seconds} seconds")

class ExportUtils:
    """Utilities for exporting data in various formats."""

    @staticmethod
    def export_to_csv(data: List[Dict[str, Any]], file_path: str,
                     fieldnames: Optional[List[str]] = None):
        """Export data to CSV format."""
        if not data:
            return

        if not fieldnames:
            fieldnames = list(data[0].keys()) if data else []

        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

    @staticmethod
    def export_to_json(data: Any, file_path: str, indent: int = 2):
        """Export data to JSON format."""
        with open(file_path, 'w', encoding='utf-8') as jsonfile:
            json.dump(data, jsonfile, indent=indent, default=str, ensure_ascii=False)

    @staticmethod
    def export_to_excel(data: Dict[str, List[Dict[str, Any]]], file_path: str):
        """Export data to Excel format with multiple sheets."""
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            for sheet_name, sheet_data in data.items():
                if sheet_data:
                    df = pd.DataFrame(sheet_data)
                    df.to_excel(writer, sheet_name=sheet_name[:31], index=False)

class ValidationUtils:
    """Utilities for data validation."""

    @staticmethod
    def validate_file_type(file_path: str, allowed_types: List[str]) -> bool:
        """Validate file type against allowed types."""
        file_extension = Path(file_path).suffix.lower()
        return file_extension in [f".{ext.lower()}" for ext in allowed_types]

    @staticmethod
    def validate_file_size(file_path: str, max_size_mb: float) -> bool:
        """Validate file size."""
        if not os.path.exists(file_path):
            return False

        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        return file_size_mb <= max_size_mb

    @staticmethod
    def validate_image(image_path: str) -> Dict[str, Any]:
        """Validate and get image information."""
        try:
            with Image.open(image_path) as img:
                return {
                    "valid": True,
                    "format": img.format,
                    "size": img.size,
                    "mode": img.mode,
                    "has_transparency": img.mode in ('RGBA', 'LA') or 'transparency' in img.info
                }
        except Exception as e:
            return {
                "valid": False,
                "error": str(e)
            }

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize filename for safe storage."""
        import re

        # Remove or replace problematic characters
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)

        # Remove leading/trailing dots and spaces
        sanitized = sanitized.strip('. ')

        # Ensure filename is not empty
        if not sanitized:
            sanitized = "untitled"

        return sanitized

class CacheUtils:
    """Simple caching utilities."""

    def __init__(self, cache_dir: str = "cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def get_cache_path(self, key: str) -> str:
        """Get cache file path for a key."""
        safe_key = ValidationUtils.sanitize_filename(key)
        return os.path.join(self.cache_dir, f"{safe_key}.json")

    def get(self, key: str, max_age_hours: float = 24) -> Optional[Any]:
        """Get cached data if not expired."""
        cache_path = self.get_cache_path(key)

        if not os.path.exists(cache_path):
            return None

        # Check if cache is expired
        cache_modified = datetime.fromtimestamp(os.path.getmtime(cache_path))
        if datetime.now() - cache_modified > timedelta(hours=max_age_hours):
            return None

        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None

    def set(self, key: str, data: Any):
        """Set cached data."""
        cache_path = self.get_cache_path(key)

        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, default=str, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Failed to cache data for key {key}: {e}")

    def clear_expired(self, max_age_hours: float = 24) -> List[str]:
        """Clear expired cache files."""
        cleared_files = []
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)

        for cache_file in Path(self.cache_dir).glob("*.json"):
            if cache_file.is_file():
                file_modified = datetime.fromtimestamp(cache_file.stat().st_mtime)
                if file_modified < cutoff_time:
                    try:
                        cache_file.unlink()
                        cleared_files.append(str(cache_file))
                    except Exception as e:
                        print(f"Failed to clear cache file {cache_file}: {e}")

        return cleared_files

# Global utility instances
file_utils = FileUtils()
data_utils = DataProcessingUtils()
system_utils = SystemUtils()
export_utils = ExportUtils()
validation_utils = ValidationUtils()
cache_utils = CacheUtils()