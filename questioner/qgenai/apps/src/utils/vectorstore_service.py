"""
Vectorstore service for QGenAI using LangChain + ChromaDB.

This module provides persistent vector storage capabilities for educational content
with comprehensive metadata support and chapter-based retrieval.
"""

import os
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from sentence_transformers import SentenceTransformer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException

from database_connection.database_connection import FileMetadata, Chapter, Book, Grade, Subject
from utils.config_service import get_settings


class HuggingFaceEmbeddings:
    """
    HuggingFace embeddings wrapper for fallback when OpenAI is not available.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """Initialize HuggingFace embeddings model."""
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of documents."""
        embeddings = self.model.encode(texts)
        return embeddings.tolist()

    def embed_query(self, text: str) -> List[float]:
        """Embed a single query text."""
        embedding = self.model.encode([text])
        return embedding[0].tolist()


class VectorstoreService:
    """
    Service for managing vectorstore operations with LangChain + ChromaDB.

    Provides functionality for:
    - Text chunking with intelligent splitting
    - Embedding generation (OpenAI or HuggingFace fallback)
    - ChromaDB insertion with educational metadata
    - Chapter-based retrieval with filtering
    """

    def __init__(self):
        """Initialize the vectorstore service."""
        self.settings = get_settings()

        # Setup ChromaDB persistence directory
        self.persist_directory = Path("vectorstore/chromadb")
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        # Initialize ChromaDB client
        self.chroma_client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # Initialize embeddings (try OpenAI first, fallback to HuggingFace)
        self.embeddings = self._initialize_embeddings()

        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""],
            length_function=len,
        )

        # Initialize vectorstore
        self.vectorstore = self._initialize_vectorstore()

    def _initialize_embeddings(self):
        """Initialize embedding model with fallback strategy."""
        try:
            # Try OpenAI embeddings first
            if hasattr(self.settings, 'OPENAI_API_KEY') and self.settings.OPENAI_API_KEY:
                return OpenAIEmbeddings(
                    api_key=self.settings.OPENAI_API_KEY,
                    model="text-embedding-3-small"
                )
            else:
                # Check if OPENAI_API_KEY is in environment
                openai_key = os.getenv('OPENAI_API_KEY')
                if openai_key:
                    return OpenAIEmbeddings(
                        api_key=openai_key,
                        model="text-embedding-3-small"
                    )
        except Exception as e:
            print(f"⚠️  OpenAI embeddings not available: {e}")

        # Fallback to HuggingFace embeddings
        print("🤗 Using HuggingFace embeddings as fallback")
        return HuggingFaceEmbeddings()

    def _initialize_vectorstore(self):
        """Initialize ChromaDB vectorstore."""
        collection_name = "qgenai_documents"

        return Chroma(
            collection_name=collection_name,
            embedding_function=self.embeddings,
            client=self.chroma_client,
            persist_directory=str(self.persist_directory),
        )

    def chunk_text(self, text: str, chunk_size: Optional[int] = None, chunk_overlap: Optional[int] = None) -> List[str]:
        """
        Split text into chunks for vectorization.

        Args:
            text: Text content to chunk
            chunk_size: Optional custom chunk size (default: 1000)
            chunk_overlap: Optional custom overlap size (default: 200)

        Returns:
            List of text chunks
        """
        if not text or not text.strip():
            return []

        # Use custom parameters if provided
        if chunk_size or chunk_overlap:
            custom_splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size or 1000,
                chunk_overlap=chunk_overlap or 200,
                separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""],
                length_function=len,
            )
            documents = custom_splitter.create_documents([text])
        else:
            documents = self.text_splitter.create_documents([text])

        return [doc.page_content for doc in documents]

    async def _get_educational_metadata(self, db: AsyncSession, file_metadata: FileMetadata) -> Dict[str, Any]:
        """
        Retrieve complete educational metadata for a file.

        Args:
            db: Database session
            file_metadata: File metadata object

        Returns:
            Dictionary containing complete educational context
        """
        metadata = {
            "file_id": file_metadata.id,
            "file_name": file_metadata.file_name,
            "original_name": file_metadata.original_name,
            "file_path": file_metadata.storage_path,
            "artifact_path": file_metadata.artifact_path,
            "board": file_metadata.board,
            "grade_name": file_metadata.grade_name,
            "subject_name": file_metadata.subject_name,
            "chapter_name": file_metadata.chapter_name,
            "chapter_id": file_metadata.chapter_id,
            "upload_date": file_metadata.created_at.isoformat() if file_metadata.created_at else None,
        }

        # Get additional IDs if chapter is linked
        if file_metadata.chapter_id:
            try:
                # Get chapter details
                chapter_result = await db.execute(
                    select(Chapter).where(Chapter.id == file_metadata.chapter_id)
                )
                chapter = chapter_result.scalars().first()

                if chapter:
                    metadata["chapter_number"] = chapter.number
                    metadata["chapter_title"] = chapter.title
                    metadata["book_id"] = chapter.book_id

                    # Get book details
                    book_result = await db.execute(
                        select(Book).where(Book.id == chapter.book_id)
                    )
                    book = book_result.scalars().first()

                    if book:
                        metadata["book_title"] = book.title
                        metadata["book_isbn"] = book.isbn
                        metadata["grade_id"] = book.grade_id
                        metadata["subject_id"] = book.subject_id

                        # Get grade and subject names
                        grade_result = await db.execute(
                            select(Grade).where(Grade.id == book.grade_id)
                        )
                        grade = grade_result.scalars().first()
                        if grade:
                            metadata["grade_code"] = grade.code

                        subject_result = await db.execute(
                            select(Subject).where(Subject.id == book.subject_id)
                        )
                        subject = subject_result.scalars().first()
                        if subject:
                            metadata["subject_code"] = subject.code

            except Exception as e:
                print(f"⚠️  Error retrieving educational metadata: {e}")

        return metadata

    async def insert_text_chunks(
        self,
        text_chunks: List[str],
        file_metadata: FileMetadata,
        db: AsyncSession,
        source_type: str = "pdf_extraction"
    ) -> Dict[str, Any]:
        """
        Insert text chunks into ChromaDB with educational metadata.

        Args:
            text_chunks: List of text chunks to insert
            file_metadata: File metadata object
            db: Database session
            source_type: Type of source (e.g., "pdf_extraction", "manual_upload")

        Returns:
            Dictionary with insertion results and statistics
        """
        if not text_chunks:
            raise ValueError("No text chunks provided for insertion")

        try:
            # Get complete educational metadata
            base_metadata = await self._get_educational_metadata(db, file_metadata)

            # Prepare documents with metadata
            documents = []
            metadatas = []
            ids = []

            for i, chunk in enumerate(text_chunks):
                if not chunk.strip():  # Skip empty chunks
                    continue

                # Create unique ID for this chunk
                chunk_id = f"{file_metadata.id}_{source_type}_{i}_{uuid.uuid4().hex[:8]}"

                # Create metadata for this chunk
                chunk_metadata = base_metadata.copy()
                chunk_metadata.update({
                    "chunk_index": i,
                    "chunk_id": chunk_id,
                    "source_type": source_type,
                    "chunk_length": len(chunk),
                    "insertion_date": datetime.now().isoformat(),
                })

                documents.append(chunk)
                metadatas.append(chunk_metadata)
                ids.append(chunk_id)

            # Insert into vectorstore
            self.vectorstore.add_texts(
                texts=documents,
                metadatas=metadatas,
                ids=ids
            )

            # Prepare result statistics
            result = {
                "success": True,
                "file_id": file_metadata.id,
                "chunks_inserted": len(documents),
                "total_chunks_processed": len(text_chunks),
                "skipped_empty_chunks": len(text_chunks) - len(documents),
                "collection_name": self.vectorstore._collection.name,
                "insertion_timestamp": datetime.now().isoformat(),
                "educational_context": {
                    "chapter_id": base_metadata.get("chapter_id"),
                    "grade_id": base_metadata.get("grade_id"),
                    "subject_id": base_metadata.get("subject_id"),
                    "book_id": base_metadata.get("book_id"),
                },
                "chunk_ids": ids
            }

            return result

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to insert text chunks into vectorstore: {str(e)}"
            )

    def retrieve_by_chapter_id(
        self,
        chapter_id: int,
        query: Optional[str] = None,
        k: int = 10,
        score_threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Retrieve embeddings and documents by chapter_id.

        Args:
            chapter_id: Chapter ID to filter by
            query: Optional query text for similarity search
            k: Number of results to return
            score_threshold: Minimum similarity score threshold

        Returns:
            List of documents with metadata and scores
        """
        try:
            # Create filter for chapter_id
            filter_criteria = {"chapter_id": chapter_id}

            if query and query.strip():
                # Perform similarity search with query
                results = self.vectorstore.similarity_search_with_score(
                    query=query,
                    k=k,
                    filter=filter_criteria
                )

                # Filter by score threshold
                filtered_results = [
                    (doc, score) for doc, score in results
                    if score >= score_threshold
                ]

                # Format results
                formatted_results = []
                for doc, score in filtered_results:
                    result = {
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "similarity_score": score,
                        "chunk_id": doc.metadata.get("chunk_id"),
                        "chunk_index": doc.metadata.get("chunk_index"),
                        "file_id": doc.metadata.get("file_id"),
                    }
                    formatted_results.append(result)

                return formatted_results

            else:
                # Get all documents for the chapter (no similarity ranking)
                results = self.vectorstore.get(
                    where=filter_criteria,
                    limit=k
                )

                # Format results
                formatted_results = []
                if results and 'documents' in results:
                    for i, content in enumerate(results['documents']):
                        metadata = results['metadatas'][i] if i < len(results['metadatas']) else {}
                        result = {
                            "content": content,
                            "metadata": metadata,
                            "similarity_score": None,  # No similarity scoring without query
                            "chunk_id": metadata.get("chunk_id"),
                            "chunk_index": metadata.get("chunk_index"),
                            "file_id": metadata.get("file_id"),
                        }
                        formatted_results.append(result)

                return formatted_results

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to retrieve documents for chapter {chapter_id}: {str(e)}"
            )

    def retrieve_by_educational_context(
        self,
        grade_id: Optional[int] = None,
        subject_id: Optional[int] = None,
        book_id: Optional[int] = None,
        query: Optional[str] = None,
        k: int = 10,
        score_threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Retrieve documents by educational context (grade, subject, book).

        Args:
            grade_id: Optional grade ID to filter by
            subject_id: Optional subject ID to filter by
            book_id: Optional book ID to filter by
            query: Optional query text for similarity search
            k: Number of results to return
            score_threshold: Minimum similarity score threshold

        Returns:
            List of documents with metadata and scores
        """
        try:
            # Build filter criteria
            filter_criteria = {}
            if grade_id is not None:
                filter_criteria["grade_id"] = grade_id
            if subject_id is not None:
                filter_criteria["subject_id"] = subject_id
            if book_id is not None:
                filter_criteria["book_id"] = book_id

            if not filter_criteria:
                raise ValueError("At least one educational context filter must be provided")

            if query and query.strip():
                # Perform similarity search with query
                results = self.vectorstore.similarity_search_with_score(
                    query=query,
                    k=k,
                    filter=filter_criteria
                )

                # Filter by score threshold
                filtered_results = [
                    (doc, score) for doc, score in results
                    if score >= score_threshold
                ]

                # Format results
                formatted_results = []
                for doc, score in filtered_results:
                    result = {
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "similarity_score": score,
                        "chunk_id": doc.metadata.get("chunk_id"),
                        "chunk_index": doc.metadata.get("chunk_index"),
                        "file_id": doc.metadata.get("file_id"),
                    }
                    formatted_results.append(result)

                return formatted_results

            else:
                # Get all documents matching the criteria
                results = self.vectorstore.get(
                    where=filter_criteria,
                    limit=k
                )

                # Format results
                formatted_results = []
                if results and 'documents' in results:
                    for i, content in enumerate(results['documents']):
                        metadata = results['metadatas'][i] if i < len(results['metadatas']) else {}
                        result = {
                            "content": content,
                            "metadata": metadata,
                            "similarity_score": None,
                            "chunk_id": metadata.get("chunk_id"),
                            "chunk_index": metadata.get("chunk_index"),
                            "file_id": metadata.get("file_id"),
                        }
                        formatted_results.append(result)

                return formatted_results

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to retrieve documents by educational context: {str(e)}"
            )

    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vectorstore collection.

        Returns:
            Dictionary with collection statistics
        """
        try:
            collection = self.vectorstore._collection
            count = collection.count()

            # Get sample of metadata to understand structure
            sample_results = self.vectorstore.get(limit=5)
            sample_metadata = sample_results.get('metadatas', []) if sample_results else []

            # Count unique educational contexts
            unique_chapters = set()
            unique_files = set()
            unique_grades = set()
            unique_subjects = set()

            for metadata in sample_metadata:
                if metadata.get('chapter_id'):
                    unique_chapters.add(metadata['chapter_id'])
                if metadata.get('file_id'):
                    unique_files.add(metadata['file_id'])
                if metadata.get('grade_id'):
                    unique_grades.add(metadata['grade_id'])
                if metadata.get('subject_id'):
                    unique_subjects.add(metadata['subject_id'])

            return {
                "collection_name": collection.name,
                "total_documents": count,
                "unique_chapters": len(unique_chapters),
                "unique_files": len(unique_files),
                "unique_grades": len(unique_grades),
                "unique_subjects": len(unique_subjects),
                "persist_directory": str(self.persist_directory),
                "embedding_model": type(self.embeddings).__name__,
                "last_updated": datetime.now().isoformat()
            }

        except Exception as e:
            return {
                "error": f"Failed to get collection stats: {str(e)}",
                "collection_name": "unknown",
                "total_documents": 0
            }

    def delete_by_file_id(self, file_id: int) -> Dict[str, Any]:
        """
        Delete all chunks associated with a specific file.

        Args:
            file_id: File ID to delete chunks for

        Returns:
            Dictionary with deletion results
        """
        try:
            # Get documents to delete
            results = self.vectorstore.get(
                where={"file_id": file_id}
            )

            if not results or not results.get('ids'):
                return {
                    "success": True,
                    "file_id": file_id,
                    "chunks_deleted": 0,
                    "message": "No chunks found for this file"
                }

            # Delete the documents
            chunk_ids = results['ids']
            self.vectorstore.delete(ids=chunk_ids)

            return {
                "success": True,
                "file_id": file_id,
                "chunks_deleted": len(chunk_ids),
                "deleted_chunk_ids": chunk_ids,
                "deletion_timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to delete chunks for file {file_id}: {str(e)}"
            )

    def delete_by_chapter_id(self, chapter_id: int) -> Dict[str, Any]:
        """
        Delete all chunks associated with a specific chapter.

        Args:
            chapter_id: Chapter ID to delete chunks for

        Returns:
            Dictionary with deletion results
        """
        try:
            # Get documents to delete
            results = self.vectorstore.get(
                where={"chapter_id": chapter_id}
            )

            if not results or not results.get('ids'):
                return {
                    "success": True,
                    "chapter_id": chapter_id,
                    "chunks_deleted": 0,
                    "message": "No chunks found for this chapter"
                }

            # Delete the documents
            chunk_ids = results['ids']
            self.vectorstore.delete(ids=chunk_ids)

            return {
                "success": True,
                "chapter_id": chapter_id,
                "chunks_deleted": len(chunk_ids),
                "deleted_chunk_ids": chunk_ids,
                "deletion_timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to delete chunks for chapter {chapter_id}: {str(e)}"
            )


# Global service instance
_vectorstore_service: Optional[VectorstoreService] = None


def get_vectorstore_service() -> VectorstoreService:
    """
    Get or create the global vectorstore service instance.

    Returns:
        VectorstoreService instance
    """
    global _vectorstore_service
    if _vectorstore_service is None:
        _vectorstore_service = VectorstoreService()
    return _vectorstore_service


# Convenience functions for common operations
async def process_pdf_to_vectorstore(
    text_content: str,
    file_metadata: FileMetadata,
    db: AsyncSession,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> Dict[str, Any]:
    """
    Convenience function to process PDF text and insert into vectorstore.

    Args:
        text_content: Extracted text content
        file_metadata: File metadata object
        db: Database session
        chunk_size: Text chunk size
        chunk_overlap: Chunk overlap size

    Returns:
        Dictionary with processing results
    """
    service = get_vectorstore_service()

    # Chunk the text
    chunks = service.chunk_text(
        text_content,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    # Insert into vectorstore
    result = await service.insert_text_chunks(
        text_chunks=chunks,
        file_metadata=file_metadata,
        db=db,
        source_type="pdf_extraction"
    )

    return result


async def search_educational_content(
    query: str,
    chapter_id: Optional[int] = None,
    grade_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    book_id: Optional[int] = None,
    k: int = 5,
    score_threshold: float = 0.0
) -> List[Dict[str, Any]]:
    """
    Convenience function to search educational content.

    Args:
        query: Search query
        chapter_id: Optional chapter ID filter
        grade_id: Optional grade ID filter
        subject_id: Optional subject ID filter
        book_id: Optional book ID filter
        k: Number of results
        score_threshold: Minimum similarity score

    Returns:
        List of search results
    """
    service = get_vectorstore_service()

    if chapter_id:
        return service.retrieve_by_chapter_id(
            chapter_id=chapter_id,
            query=query,
            k=k,
            score_threshold=score_threshold
        )
    else:
        return service.retrieve_by_educational_context(
            grade_id=grade_id,
            subject_id=subject_id,
            book_id=book_id,
            query=query,
            k=k,
            score_threshold=score_threshold
        )