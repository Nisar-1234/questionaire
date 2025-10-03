"""
Combined workflow endpoint that orchestrates upload + question generation in a single API call.
"""

from fastapi import APIRouter, BackgroundTasks, Form, File, UploadFile, HTTPException
from typing import Optional
import uuid
import asyncio
from datetime import datetime

# Import existing functionality
from main import (
    SubjectEnum, GradeLevelEnum, QuestionTypeEnum, DifficultyEnum, BloomLevelEnum,
    documents, generation_jobs, extract_text_from_pdf,
    get_timestamp, create_artifact_structure, save_pdf_to_artifacts, save_text_to_artifacts,
    generate_questions_background
)

router = APIRouter()

class CombinedWorkflowResponse:
    """Response model for combined workflow."""
    def __init__(self, job_id: str, document_id: str, status: str, message: str):
        self.job_id = job_id
        self.document_id = document_id
        self.status = status
        self.message = message
        self.workflow_steps = []
        self.created_at = datetime.now()

@router.post("/upload-and-generate")
async def upload_and_generate_questions(
    background_tasks: BackgroundTasks,

    # Upload parameters
    grade: GradeLevelEnum = Form(..., description="Grade level"),
    subject: SubjectEnum = Form(..., description="Subject area"),
    chapter: str = Form(..., description="Chapter name"),
    upload_chapter: UploadFile = File(..., description="PDF file to upload"),

    # Generation parameters
    no_of_questions: int = Form(5, description="Number of questions to generate", ge=1, le=20),
    question_type: QuestionTypeEnum = Form(QuestionTypeEnum.MCQ, description="Type of questions"),
    difficulty_level: DifficultyEnum = Form(DifficultyEnum.MEDIUM, description="Difficulty level"),
    blooms_taxonomy: BloomLevelEnum = Form(BloomLevelEnum.UNDERSTAND, description="Bloom's taxonomy level")
):
    """
    🚀 **Single-Click Workflow**: Upload PDF + Generate Questions

    This endpoint combines both upload and question generation into a single API call:

    **Step 1: Upload & Extract**
    - Uploads PDF file
    - Extracts text using scientific extraction
    - Stores document metadata

    **Step 2: Generate Questions**
    - Creates questions based on extracted content
    - Uses specified parameters for generation
    - Returns job ID for tracking progress

    **Parameters:**
    - All upload parameters (grade, subject, chapter, upload_chapter)
    - All generation parameters (no_of_questions, question_type, etc.)

    **Returns:**
    - Combined response with job_id for tracking
    - Document ID for reference
    - Workflow status and progress

    **Example Usage:**
    ```bash
    curl -X POST "http://localhost:8000/upload-and-generate" \\
         -F "grade=Grade 10" \\
         -F "subject=Chemistry" \\
         -F "chapter=Acids and Bases" \\
         -F "upload_chapter=@chemistry.pdf" \\
         -F "no_of_questions=10" \\
         -F "question_type=MCQ" \\
         -F "difficulty_level=Medium" \\
         -F "blooms_taxonomy=Understand"
    ```
    """

    try:
        print("🚀 Starting combined upload + generation workflow...")

        # =====================================
        # STEP 1: UPLOAD AND TEXT EXTRACTION
        # =====================================
        print("📤 Step 1: Processing file upload...")

        # Validate PDF file
        if not upload_chapter.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")

        if upload_chapter.size and upload_chapter.size > 10 * 1024 * 1024:  # 10MB limit
            raise HTTPException(status_code=400, detail="File size too large (max 10MB)")

        # Generate document ID and timestamp
        document_id = str(uuid.uuid4())
        timestamp = get_timestamp()

        # Create artifact structure
        artifact_base = create_artifact_structure(upload_chapter.filename, timestamp)

        # Save uploaded file
        temp_file_path = f"upload/{document_id}_{upload_chapter.filename}"
        content = await upload_chapter.read()
        with open(temp_file_path, "wb") as f:
            f.write(content)

        # Save PDF to artifacts
        artifact_pdf_path = save_pdf_to_artifacts(temp_file_path, artifact_base, upload_chapter.filename)

        print("🔬 Step 1.1: Extracting text with scientific processing...")

        # Extract text using scientific extraction
        extracted_text = extract_text_from_pdf(temp_file_path)

        # Save extracted text to artifacts
        artifact_text_path = save_text_to_artifacts(extracted_text, artifact_base, upload_chapter.filename)

        # Store document metadata
        documents[document_id] = {
            "document_id": document_id,
            "filename": upload_chapter.filename,
            "file_path": temp_file_path,
            "artifact_base": artifact_base,
            "artifact_pdf_path": artifact_pdf_path,
            "artifact_text_path": artifact_text_path,
            "timestamp": timestamp,
            "size": len(content),
            "extracted_text": extracted_text,
            "status": "processed",
            "uploaded_at": datetime.now(),
            "subject": subject.value,
            "grade_level": grade.value,
            "educational_board": "CBSE",
            "chapter_name": chapter,
            "document_type": "Textbook",
            "book_name": None,
            "author": None,
            "description": None
        }

        print(f"✅ Step 1 completed: Document {document_id} processed successfully")

        # =====================================
        # STEP 2: QUESTION GENERATION
        # =====================================
        print("🎯 Step 2: Starting question generation...")

        # Create generation request
        from main import GenerationRequest
        request = GenerationRequest(
            document_id=document_id,
            num_questions=no_of_questions,
            question_types=[question_type.value],
            difficulty=difficulty_level.value,
            bloom_levels=[blooms_taxonomy.value],
            subject=subject.value,
            grade_level=grade.value
        )

        # Create generation job
        job_id = str(uuid.uuid4())
        generation_jobs[job_id] = {
            "job_id": job_id,
            "document_id": document_id,
            "status": "processing",
            "progress": 0,
            "questions_generated": 0,
            "questions": [],
            "created_at": datetime.now(),
            "workflow_type": "combined",
            "upload_completed": True,
            "generation_started": True
        }

        # Start background generation
        background_tasks.add_task(generate_questions_background, job_id, document_id, request)

        print(f"✅ Step 2 initiated: Generation job {job_id} started")

        # =====================================
        # RETURN COMBINED RESPONSE
        # =====================================
        response = {
            "job_id": job_id,
            "document_id": document_id,
            "status": "processing",
            "message": "Upload completed, question generation in progress",
            "workflow_steps": [
                {
                    "step": 1,
                    "name": "Upload & Text Extraction",
                    "status": "completed",
                    "details": {
                        "filename": upload_chapter.filename,
                        "size": len(content),
                        "text_length": len(extracted_text),
                        "artifact_path": artifact_base
                    }
                },
                {
                    "step": 2,
                    "name": "Question Generation",
                    "status": "processing",
                    "details": {
                        "questions_requested": no_of_questions,
                        "question_type": question_type.value,
                        "difficulty": difficulty_level.value,
                        "taxonomy": blooms_taxonomy.value
                    }
                }
            ],
            "progress_url": f"/generate/{job_id}",
            "estimated_completion": "2-3 minutes",
            "created_at": datetime.now()
        }

        print("🎉 Combined workflow initiated successfully!")
        return response

    except Exception as e:
        print(f"❌ Combined workflow failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Workflow failed: {str(e)}")


@router.get("/workflow-status/{job_id}")
async def get_workflow_status(job_id: str):
    """
    Get detailed status of the combined workflow.

    Returns enhanced status information including:
    - Upload completion status
    - Text extraction results
    - Question generation progress
    - Detailed step-by-step progress
    """

    if job_id not in generation_jobs:
        raise HTTPException(status_code=404, detail="Workflow job not found")

    job = generation_jobs[job_id]
    document_id = job.get("document_id")

    # Get document details if available
    document_details = documents.get(document_id, {}) if document_id else {}

    # Enhanced status response
    response = {
        "job_id": job_id,
        "document_id": document_id,
        "status": job["status"],
        "progress": job["progress"],
        "questions_generated": job["questions_generated"],
        "created_at": job["created_at"],

        # Workflow-specific information
        "workflow_type": job.get("workflow_type", "standard"),
        "upload_completed": job.get("upload_completed", False),
        "generation_started": job.get("generation_started", False),

        # Document information
        "document_info": {
            "filename": document_details.get("filename"),
            "size": document_details.get("size"),
            "subject": document_details.get("subject"),
            "grade_level": document_details.get("grade_level"),
            "chapter_name": document_details.get("chapter_name")
        } if document_details else None,

        # Questions (if completed)
        "questions": job["questions"] if job["status"] == "completed" else [],

        # Error information (if failed)
        "error": job.get("error") if job["status"] == "failed" else None
    }

    return response