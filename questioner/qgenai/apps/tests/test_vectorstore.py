"""
Tests for vectorstore service functionality.

This module contains comprehensive tests for the VectorstoreService
including text chunking, embedding insertion, and retrieval operations.
"""

import pytest
import tempfile
import asyncio
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

import sys
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

# Set test environment
import os
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test.db"

from utils.vectorstore_service import VectorstoreService, get_vectorstore_service, process_pdf_to_vectorstore
from database_connection.database_connection import FileMetadata, Chapter, Book, Grade, Subject
from sqlalchemy.ext.asyncio import AsyncSession


class TestVectorstoreService:
    """Test cases for VectorstoreService."""

    @pytest.fixture
    def temp_vectorstore_dir(self):
        """Create temporary directory for vectorstore testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def mock_embeddings(self):
        """Mock embeddings model."""
        mock_embeddings = Mock()
        mock_embeddings.embed_documents.return_value = [[0.1, 0.2, 0.3]] * 5  # 5 mock embeddings
        mock_embeddings.embed_query.return_value = [0.1, 0.2, 0.3]
        return mock_embeddings

    @pytest.fixture
    def sample_file_metadata(self):
        """Create sample file metadata."""
        return FileMetadata(
            id=1,
            file_name="test_physics.pdf",
            original_name="Physics Chapter - Wave Optics.pdf",
            file_size=1024000,
            file_type="application/pdf",
            storage_path="/upload/artifacts/cbse/12/physics/wave_optics/test_physics.pdf",
            artifact_path="upload/artifacts/cbse/12/physics/wave_optics/test_physics.pdf",
            board="CBSE",
            grade_name="12",
            subject_name="Physics",
            chapter_name="Wave Optics",
            chapter_id=1,
            upload_status="uploaded",
            processing_status="completed",
            created_at=datetime.now()
        )

    def test_service_initialization(self, temp_vectorstore_dir):
        """Test VectorstoreService initialization."""
        with patch('utils.vectorstore_service.Path') as mock_path:
            mock_path.return_value.mkdir = Mock()
            mock_path.return_value.__truediv__ = lambda self, other: mock_path.return_value
            mock_path.return_value.__str__ = lambda self: temp_vectorstore_dir

            with patch('utils.vectorstore_service.chromadb.PersistentClient') as mock_client:
                with patch('utils.vectorstore_service.Chroma') as mock_chroma:
                    service = VectorstoreService()

                    assert service is not None
                    assert service.text_splitter is not None
                    mock_client.assert_called_once()
                    mock_chroma.assert_called_once()

    def test_chunk_text_basic(self):
        """Test basic text chunking functionality."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma'):
                service = VectorstoreService()

                text = "This is a test document. " * 100  # Create long text
                chunks = service.chunk_text(text)

                assert len(chunks) > 0
                assert all(isinstance(chunk, str) for chunk in chunks)
                assert all(len(chunk) <= 1200 for chunk in chunks)  # Should respect chunk size + overlap

    def test_chunk_text_empty(self):
        """Test chunking empty or None text."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma'):
                service = VectorstoreService()

                assert service.chunk_text("") == []
                assert service.chunk_text("   \n\n   ") == []

    def test_chunk_text_custom_parameters(self):
        """Test chunking with custom parameters."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma'):
                service = VectorstoreService()

                text = "This is a test. " * 50
                chunks = service.chunk_text(text, chunk_size=100, chunk_overlap=20)

                assert len(chunks) > 0
                assert all(len(chunk) <= 120 for chunk in chunks)  # Should respect custom size

    @pytest.mark.asyncio
    async def test_get_educational_metadata(self, sample_file_metadata):
        """Test educational metadata retrieval."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma'):
                service = VectorstoreService()

                # Mock database session
                mock_db = AsyncMock(spec=AsyncSession)

                # Mock chapter data
                mock_chapter = Mock()
                mock_chapter.id = 1
                mock_chapter.number = 1
                mock_chapter.title = "Wave Optics"
                mock_chapter.book_id = 1

                # Mock book data
                mock_book = Mock()
                mock_book.id = 1
                mock_book.title = "Physics Textbook"
                mock_book.isbn = "9781234567890"
                mock_book.grade_id = 1
                mock_book.subject_id = 1

                # Mock grade and subject
                mock_grade = Mock()
                mock_grade.code = "12"
                mock_subject = Mock()
                mock_subject.code = "PHY"

                # Setup database query mocks
                mock_results = [
                    Mock(scalars=Mock(return_value=Mock(first=Mock(return_value=mock_chapter)))),
                    Mock(scalars=Mock(return_value=Mock(first=Mock(return_value=mock_book)))),
                    Mock(scalars=Mock(return_value=Mock(first=Mock(return_value=mock_grade)))),
                    Mock(scalars=Mock(return_value=Mock(first=Mock(return_value=mock_subject)))),
                ]

                mock_db.execute.side_effect = mock_results

                metadata = await service._get_educational_metadata(mock_db, sample_file_metadata)

                assert metadata["file_id"] == 1
                assert metadata["chapter_id"] == 1
                assert metadata["grade_name"] == "12"
                assert metadata["subject_name"] == "Physics"
                assert metadata["chapter_name"] == "Wave Optics"
                assert "file_path" in metadata

    @pytest.mark.asyncio
    async def test_insert_text_chunks(self, sample_file_metadata):
        """Test inserting text chunks into vectorstore."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma') as mock_chroma:
                # Mock vectorstore methods
                mock_vectorstore = Mock()
                mock_vectorstore.add_texts = Mock()
                mock_vectorstore._collection.name = "test_collection"
                mock_chroma.return_value = mock_vectorstore

                service = VectorstoreService()
                service.vectorstore = mock_vectorstore

                # Mock database session
                mock_db = AsyncMock(spec=AsyncSession)
                mock_db.execute.return_value = Mock(
                    scalars=Mock(return_value=Mock(first=Mock(return_value=None)))
                )

                chunks = ["This is chunk 1.", "This is chunk 2.", "This is chunk 3."]

                result = await service.insert_text_chunks(chunks, sample_file_metadata, mock_db)

                assert result["success"] is True
                assert result["chunks_inserted"] == 3
                assert result["file_id"] == 1
                assert "chunk_ids" in result
                mock_vectorstore.add_texts.assert_called_once()

    def test_retrieve_by_chapter_id_with_query(self):
        """Test retrieving documents by chapter ID with query."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma') as mock_chroma:
                # Mock vectorstore and search results
                mock_vectorstore = Mock()
                mock_doc = Mock()
                mock_doc.page_content = "Sample content about wave optics"
                mock_doc.metadata = {
                    "chunk_id": "test_chunk_1",
                    "chunk_index": 0,
                    "file_id": 1,
                    "chapter_id": 1
                }

                mock_vectorstore.similarity_search_with_score.return_value = [
                    (mock_doc, 0.95)
                ]
                mock_chroma.return_value = mock_vectorstore

                service = VectorstoreService()
                service.vectorstore = mock_vectorstore

                results = service.retrieve_by_chapter_id(
                    chapter_id=1,
                    query="wave optics",
                    k=5,
                    score_threshold=0.8
                )

                assert len(results) == 1
                assert results[0]["content"] == "Sample content about wave optics"
                assert results[0]["similarity_score"] == 0.95
                assert results[0]["chunk_id"] == "test_chunk_1"
                mock_vectorstore.similarity_search_with_score.assert_called_once()

    def test_retrieve_by_chapter_id_without_query(self):
        """Test retrieving all documents for a chapter without query."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma') as mock_chroma:
                # Mock vectorstore and get results
                mock_vectorstore = Mock()
                mock_vectorstore.get.return_value = {
                    'documents': ["Content 1", "Content 2"],
                    'metadatas': [
                        {"chunk_id": "chunk_1", "file_id": 1, "chapter_id": 1},
                        {"chunk_id": "chunk_2", "file_id": 1, "chapter_id": 1}
                    ]
                }
                mock_chroma.return_value = mock_vectorstore

                service = VectorstoreService()
                service.vectorstore = mock_vectorstore

                results = service.retrieve_by_chapter_id(chapter_id=1, k=10)

                assert len(results) == 2
                assert results[0]["content"] == "Content 1"
                assert results[0]["similarity_score"] is None  # No scoring without query
                assert results[1]["content"] == "Content 2"
                mock_vectorstore.get.assert_called_once()

    def test_retrieve_by_educational_context(self):
        """Test retrieving documents by educational context."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma') as mock_chroma:
                # Mock vectorstore
                mock_vectorstore = Mock()
                mock_doc = Mock()
                mock_doc.page_content = "Physics content"
                mock_doc.metadata = {
                    "grade_id": 12,
                    "subject_id": 1,
                    "file_id": 1
                }

                mock_vectorstore.similarity_search_with_score.return_value = [
                    (mock_doc, 0.88)
                ]
                mock_chroma.return_value = mock_vectorstore

                service = VectorstoreService()
                service.vectorstore = mock_vectorstore

                results = service.retrieve_by_educational_context(
                    grade_id=12,
                    subject_id=1,
                    query="physics concepts",
                    k=5
                )

                assert len(results) == 1
                assert results[0]["content"] == "Physics content"
                assert results[0]["similarity_score"] == 0.88
                mock_vectorstore.similarity_search_with_score.assert_called_once()

    def test_get_collection_stats(self):
        """Test getting collection statistics."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma') as mock_chroma:
                # Mock vectorstore and collection
                mock_collection = Mock()
                mock_collection.name = "test_collection"
                mock_collection.count.return_value = 150

                mock_vectorstore = Mock()
                mock_vectorstore._collection = mock_collection
                mock_vectorstore.get.return_value = {
                    'metadatas': [
                        {"chapter_id": 1, "file_id": 1, "grade_id": 12, "subject_id": 1},
                        {"chapter_id": 2, "file_id": 2, "grade_id": 12, "subject_id": 1},
                        {"chapter_id": 1, "file_id": 1, "grade_id": 12, "subject_id": 1}
                    ]
                }
                mock_chroma.return_value = mock_vectorstore

                service = VectorstoreService()
                service.vectorstore = mock_vectorstore

                stats = service.get_collection_stats()

                assert stats["collection_name"] == "test_collection"
                assert stats["total_documents"] == 150
                assert stats["unique_chapters"] == 2
                assert stats["unique_files"] == 2
                assert "last_updated" in stats

    def test_delete_by_file_id(self):
        """Test deleting chunks by file ID."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma') as mock_chroma:
                # Mock vectorstore
                mock_vectorstore = Mock()
                mock_vectorstore.get.return_value = {
                    'ids': ['chunk_1', 'chunk_2', 'chunk_3']
                }
                mock_vectorstore.delete = Mock()
                mock_chroma.return_value = mock_vectorstore

                service = VectorstoreService()
                service.vectorstore = mock_vectorstore

                result = service.delete_by_file_id(file_id=1)

                assert result["success"] is True
                assert result["file_id"] == 1
                assert result["chunks_deleted"] == 3
                assert "deleted_chunk_ids" in result
                mock_vectorstore.delete.assert_called_once_with(ids=['chunk_1', 'chunk_2', 'chunk_3'])

    def test_delete_by_chapter_id(self):
        """Test deleting chunks by chapter ID."""
        with patch('utils.vectorstore_service.chromadb.PersistentClient'):
            with patch('utils.vectorstore_service.Chroma') as mock_chroma:
                # Mock vectorstore
                mock_vectorstore = Mock()
                mock_vectorstore.get.return_value = {
                    'ids': ['chunk_a', 'chunk_b']
                }
                mock_vectorstore.delete = Mock()
                mock_chroma.return_value = mock_vectorstore

                service = VectorstoreService()
                service.vectorstore = mock_vectorstore

                result = service.delete_by_chapter_id(chapter_id=1)

                assert result["success"] is True
                assert result["chapter_id"] == 1
                assert result["chunks_deleted"] == 2
                mock_vectorstore.delete.assert_called_once_with(ids=['chunk_a', 'chunk_b'])


class TestVectorstoreConvenienceFunctions:
    """Test convenience functions for vectorstore operations."""

    @pytest.mark.asyncio
    async def test_process_pdf_to_vectorstore(self, sample_file_metadata):
        """Test the convenience function for processing PDF to vectorstore."""
        with patch('utils.vectorstore_service.get_vectorstore_service') as mock_get_service:
            # Mock service
            mock_service = Mock()
            mock_service.chunk_text.return_value = ["Chunk 1", "Chunk 2"]
            mock_service.insert_text_chunks.return_value = {
                "success": True,
                "chunks_inserted": 2,
                "file_id": 1
            }
            mock_get_service.return_value = mock_service

            # Mock database session
            mock_db = AsyncMock(spec=AsyncSession)

            text_content = "This is sample PDF content that will be chunked and vectorized."

            result = await process_pdf_to_vectorstore(
                text_content=text_content,
                file_metadata=sample_file_metadata,
                db=mock_db,
                chunk_size=500,
                chunk_overlap=100
            )

            assert result["success"] is True
            assert result["chunks_inserted"] == 2
            mock_service.chunk_text.assert_called_once_with(text_content, chunk_size=500, chunk_overlap=100)
            mock_service.insert_text_chunks.assert_called_once()

    def test_get_vectorstore_service_singleton(self):
        """Test that get_vectorstore_service returns singleton instance."""
        with patch('utils.vectorstore_service.VectorstoreService') as mock_service_class:
            mock_instance = Mock()
            mock_service_class.return_value = mock_instance

            # First call should create instance
            service1 = get_vectorstore_service()

            # Second call should return same instance
            service2 = get_vectorstore_service()

            assert service1 is service2
            mock_service_class.assert_called_once()  # Should only be called once


class TestHuggingFaceEmbeddings:
    """Test HuggingFace embeddings fallback."""

    def test_huggingface_embeddings_initialization(self):
        """Test HuggingFace embeddings initialization."""
        with patch('utils.vectorstore_service.SentenceTransformer') as mock_transformer:
            mock_model = Mock()
            mock_transformer.return_value = mock_model

            from utils.vectorstore_service import HuggingFaceEmbeddings
            embeddings = HuggingFaceEmbeddings()

            assert embeddings.model is mock_model
            mock_transformer.assert_called_once_with("all-MiniLM-L6-v2")

    def test_huggingface_embed_documents(self):
        """Test HuggingFace document embedding."""
        with patch('utils.vectorstore_service.SentenceTransformer') as mock_transformer:
            mock_model = Mock()
            mock_model.encode.return_value = [[0.1, 0.2], [0.3, 0.4]]
            mock_transformer.return_value = mock_model

            from utils.vectorstore_service import HuggingFaceEmbeddings
            embeddings = HuggingFaceEmbeddings()

            texts = ["Document 1", "Document 2"]
            result = embeddings.embed_documents(texts)

            assert result == [[0.1, 0.2], [0.3, 0.4]]
            mock_model.encode.assert_called_once_with(texts)

    def test_huggingface_embed_query(self):
        """Test HuggingFace query embedding."""
        with patch('utils.vectorstore_service.SentenceTransformer') as mock_transformer:
            mock_model = Mock()
            mock_model.encode.return_value = [[0.5, 0.6]]
            mock_transformer.return_value = mock_model

            from utils.vectorstore_service import HuggingFaceEmbeddings
            embeddings = HuggingFaceEmbeddings()

            query = "Test query"
            result = embeddings.embed_query(query)

            assert result == [0.5, 0.6]
            mock_model.encode.assert_called_once_with([query])


# Pytest configuration
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])