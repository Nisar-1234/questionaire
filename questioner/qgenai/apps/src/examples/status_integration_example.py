"""
Example of integrating status tracking into existing services.

This module demonstrates how to integrate the running status service
into existing pipeline services like text extraction, vectorstore operations,
and question generation.
"""

import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

from schemas.status_schemas import PipelineStep, StepStatus
from services.common_service.running_status_service import (
    start_pipeline_tracking,
    update_step,
    log_info,
    log_warning,
    log_error,
    get_running_status_service
)


class ExamplePipelineService:
    """
    Example service demonstrating status tracking integration.

    This shows how to integrate status tracking into any service
    that processes educational content through the pipeline.
    """

    def __init__(self):
        """Initialize the example service."""
        self.status_service = get_running_status_service()

    async def process_file_with_tracking(
        self,
        file_path: str,
        educational_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Example of processing a file with complete status tracking.

        This demonstrates the full integration pattern:
        1. Start pipeline tracking
        2. Update steps with progress
        3. Log detailed information
        4. Handle errors with proper logging
        5. Update results and completion status

        Args:
            file_path: Path to the file to process
            educational_context: Educational context information

        Returns:
            Complete processing results with status tracking
        """
        # Generate unique artifact ID
        artifact_id = f"artifact_{uuid.uuid4().hex[:8]}"

        try:
            # 1. START PIPELINE TRACKING
            file_info = {
                "original_name": Path(file_path).name,
                "file_size": Path(file_path).stat().st_size if Path(file_path).exists() else 0,
                "file_type": "application/pdf",
                "file_path": file_path
            }

            pipeline_status = start_pipeline_tracking(
                artifact_id=artifact_id,
                file_info=file_info,
                educational_context=educational_context
            )

            log_info(
                artifact_id,
                f"Started processing pipeline for file: {Path(file_path).name}",
                details={"artifact_id": artifact_id, "file_info": file_info}
            )

            # 2. UPLOAD STEP
            await self._process_upload_step(artifact_id, file_path)

            # 3. PROCESS STEP (Text Extraction)
            extracted_text = await self._process_text_extraction_step(artifact_id, file_path)

            # 4. VECTORSTORE STEP
            vectorstore_results = await self._process_vectorstore_step(
                artifact_id, extracted_text, educational_context
            )

            # 5. GENERATE QUESTIONS STEP
            questions_results = await self._process_question_generation_step(
                artifact_id, educational_context
            )

            # 6. UPDATE FINAL RESULTS
            final_results = {
                "artifact_id": artifact_id,
                "file_processed": file_path,
                "text_length": len(extracted_text),
                "vectorstore_chunks": vectorstore_results.get("chunks_inserted", 0),
                "questions_generated": questions_results.get("questions_count", 0),
                "questions_file": questions_results.get("questions_file"),
                "processing_completed_at": datetime.now().isoformat()
            }

            self.status_service.update_pipeline_results(artifact_id, final_results)

            log_info(
                artifact_id,
                "Pipeline processing completed successfully",
                details=final_results
            )

            return final_results

        except Exception as e:
            # Handle errors with proper logging
            log_error(
                artifact_id,
                f"Pipeline processing failed: {str(e)}",
                details={"error_type": type(e).__name__, "file_path": file_path}
            )
            raise

    async def _process_upload_step(self, artifact_id: str, file_path: str) -> None:
        """Process the upload step with status tracking."""
        try:
            # Update step to in-progress
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.UPLOAD,
                status=StepStatus.IN_PROGRESS,
                message="Starting file upload validation",
                progress=0.0
            )

            log_info(artifact_id, "Starting upload validation", PipelineStep.UPLOAD)

            # Simulate upload validation
            import asyncio
            await asyncio.sleep(0.5)  # Simulate processing time

            # Progress update
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.UPLOAD,
                status=StepStatus.IN_PROGRESS,
                message="Validating file format and size",
                progress=50.0
            )

            # Check file exists
            if not Path(file_path).exists():
                raise FileNotFoundError(f"File not found: {file_path}")

            await asyncio.sleep(0.5)  # Simulate more processing

            # Complete upload step
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.UPLOAD,
                status=StepStatus.COMPLETED,
                message="File upload validation completed successfully",
                progress=100.0,
                metadata={
                    "file_validated": True,
                    "file_size": Path(file_path).stat().st_size,
                    "validation_time": "1.0s"
                }
            )

            log_info(
                artifact_id,
                f"Upload step completed for: {Path(file_path).name}",
                PipelineStep.UPLOAD,
                {"file_size": Path(file_path).stat().st_size}
            )

        except Exception as e:
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.UPLOAD,
                status=StepStatus.FAILED,
                error_message=str(e),
                metadata={"error_type": type(e).__name__}
            )
            raise

    async def _process_text_extraction_step(self, artifact_id: str, file_path: str) -> str:
        """Process the text extraction step with status tracking."""
        try:
            # Start text extraction
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.PROCESS,
                status=StepStatus.IN_PROGRESS,
                message="Starting text extraction from PDF",
                progress=0.0
            )

            log_info(artifact_id, "Starting text extraction", PipelineStep.PROCESS)

            # Simulate text extraction with progress updates
            import asyncio
            total_pages = 24  # Simulate 24 pages

            extracted_text = ""
            for page in range(1, total_pages + 1):
                # Simulate page processing
                await asyncio.sleep(0.1)

                # Extract text from page (simulated)
                page_text = f"This is simulated text content from page {page} of the document. " * 20
                extracted_text += page_text + "\n\n"

                # Update progress
                progress = (page / total_pages) * 100
                update_step(
                    artifact_id=artifact_id,
                    step=PipelineStep.PROCESS,
                    status=StepStatus.IN_PROGRESS,
                    message=f"Extracting text from page {page} of {total_pages}",
                    progress=progress,
                    metadata={
                        "current_page": page,
                        "total_pages": total_pages,
                        "extraction_method": "pdfplumber"
                    }
                )

                # Log every 5th page
                if page % 5 == 0:
                    log_info(
                        artifact_id,
                        f"Processed {page}/{total_pages} pages",
                        PipelineStep.PROCESS,
                        {"pages_completed": page, "text_length_so_far": len(extracted_text)}
                    )

            # Complete text extraction
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.PROCESS,
                status=StepStatus.COMPLETED,
                message=f"Text extraction completed - {len(extracted_text)} characters extracted",
                progress=100.0,
                metadata={
                    "total_pages": total_pages,
                    "text_length": len(extracted_text),
                    "extraction_method": "pdfplumber",
                    "processing_time": "2.4s"
                }
            )

            log_info(
                artifact_id,
                f"Text extraction completed: {len(extracted_text)} characters from {total_pages} pages",
                PipelineStep.PROCESS,
                {"text_length": len(extracted_text), "pages_processed": total_pages}
            )

            return extracted_text

        except Exception as e:
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.PROCESS,
                status=StepStatus.FAILED,
                error_message=str(e),
                metadata={"error_type": type(e).__name__}
            )
            raise

    async def _process_vectorstore_step(
        self,
        artifact_id: str,
        text_content: str,
        educational_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process the vectorstore step with status tracking."""
        try:
            # Start vectorstore processing
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.VECTORSTORE,
                status=StepStatus.IN_PROGRESS,
                message="Starting text chunking and embedding generation",
                progress=0.0
            )

            log_info(artifact_id, "Starting vectorstore processing", PipelineStep.VECTORSTORE)

            # Simulate text chunking
            import asyncio
            chunk_size = 1000
            chunks = [text_content[i:i+chunk_size] for i in range(0, len(text_content), chunk_size)]
            total_chunks = len(chunks)

            log_info(
                artifact_id,
                f"Text split into {total_chunks} chunks for embedding",
                PipelineStep.VECTORSTORE,
                {"total_chunks": total_chunks, "chunk_size": chunk_size}
            )

            # Process chunks with progress updates
            for i, chunk in enumerate(chunks, 1):
                # Simulate chunk processing
                await asyncio.sleep(0.2)

                progress = (i / total_chunks) * 100
                update_step(
                    artifact_id=artifact_id,
                    step=PipelineStep.VECTORSTORE,
                    status=StepStatus.IN_PROGRESS,
                    message=f"Processing chunk {i} of {total_chunks}",
                    progress=progress,
                    metadata={
                        "current_chunk": i,
                        "total_chunks": total_chunks,
                        "chunk_length": len(chunk),
                        "embedding_model": "text-embedding-3-small"
                    }
                )

                # Log every 3rd chunk
                if i % 3 == 0:
                    log_info(
                        artifact_id,
                        f"Generated embeddings for chunk {i}/{total_chunks}",
                        PipelineStep.VECTORSTORE,
                        {"chunks_completed": i, "chunk_length": len(chunk)}
                    )

            # Complete vectorstore processing
            vectorstore_results = {
                "chunks_inserted": total_chunks,
                "total_tokens": len(text_content.split()),
                "embedding_model": "text-embedding-3-small",
                "collection_name": "qgenai_documents"
            }

            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.VECTORSTORE,
                status=StepStatus.COMPLETED,
                message=f"Successfully inserted {total_chunks} chunks into ChromaDB",
                progress=100.0,
                metadata=vectorstore_results
            )

            log_info(
                artifact_id,
                f"Vectorstore processing completed: {total_chunks} chunks inserted",
                PipelineStep.VECTORSTORE,
                vectorstore_results
            )

            return vectorstore_results

        except Exception as e:
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.VECTORSTORE,
                status=StepStatus.FAILED,
                error_message=str(e),
                metadata={"error_type": type(e).__name__}
            )
            raise

    async def _process_question_generation_step(
        self,
        artifact_id: str,
        educational_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process the question generation step with status tracking."""
        try:
            # Start question generation
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.GENERATE_QUESTIONS,
                status=StepStatus.IN_PROGRESS,
                message="Starting AI-powered question generation",
                progress=0.0
            )

            log_info(artifact_id, "Starting question generation", PipelineStep.GENERATE_QUESTIONS)

            # Simulate question generation
            import asyncio
            num_questions = 10

            for i in range(1, num_questions + 1):
                # Simulate question generation
                await asyncio.sleep(0.3)

                progress = (i / num_questions) * 100
                update_step(
                    artifact_id=artifact_id,
                    step=PipelineStep.GENERATE_QUESTIONS,
                    status=StepStatus.IN_PROGRESS,
                    message=f"Generating question {i} of {num_questions}",
                    progress=progress,
                    metadata={
                        "current_question": i,
                        "total_questions": num_questions,
                        "ai_model": "gpt-4o-mini",
                        "taxonomy_level": "understand"
                    }
                )

                if i % 3 == 0:
                    log_info(
                        artifact_id,
                        f"Generated question {i}/{num_questions}",
                        PipelineStep.GENERATE_QUESTIONS,
                        {"questions_completed": i, "ai_model": "gpt-4o-mini"}
                    )

            # Simulate saving questions to file
            questions_file = f"upload/artifacts/{artifact_id}/questions.json"
            Path(questions_file).parent.mkdir(parents=True, exist_ok=True)

            # Complete question generation
            questions_results = {
                "questions_count": num_questions,
                "questions_file": questions_file,
                "ai_model": "gpt-4o-mini",
                "taxonomy_level": "understand",
                "question_type": "multiple_choice"
            }

            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.GENERATE_QUESTIONS,
                status=StepStatus.COMPLETED,
                message=f"Successfully generated {num_questions} questions",
                progress=100.0,
                metadata=questions_results
            )

            log_info(
                artifact_id,
                f"Question generation completed: {num_questions} questions saved to {questions_file}",
                PipelineStep.GENERATE_QUESTIONS,
                questions_results
            )

            return questions_results

        except Exception as e:
            update_step(
                artifact_id=artifact_id,
                step=PipelineStep.GENERATE_QUESTIONS,
                status=StepStatus.FAILED,
                error_message=str(e),
                metadata={"error_type": type(e).__name__}
            )
            raise


# Example usage function
async def example_usage():
    """
    Example of how to use the status tracking integration.
    """
    service = ExamplePipelineService()

    educational_context = {
        "grade_id": 12,
        "subject_id": 1,
        "chapter_id": 5,
        "grade_name": "Class 12",
        "subject_name": "Physics",
        "chapter_name": "Wave Optics",
        "board": "cbse"
    }

    try:
        results = await service.process_file_with_tracking(
            file_path="/path/to/physics_chapter.pdf",
            educational_context=educational_context
        )

        print("✅ Pipeline completed successfully!")
        print(f"Artifact ID: {results['artifact_id']}")
        print(f"Questions generated: {results['questions_generated']}")
        print(f"Questions file: {results['questions_file']}")

    except Exception as e:
        print(f"❌ Pipeline failed: {e}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())