"""
Simplified QGenAI FastAPI application.
Just the core functionality: Upload PDF, Extract Text, Generate Questions, Health Check.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Dict, Any, List
import os
import uuid
from datetime import datetime
import pdfplumber
import re
from dotenv import load_dotenv
import openai
import anthropic
import asyncio
import json
import shutil
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List
from enum import Enum

# Load environment variables
load_dotenv()

# Enums for dropdown options
class QuestionTypeEnum(str, Enum):
    MCQ = "MCQ"
    SHORT_ANSWER = "Short Answer"
    LONG_ANSWER = "Long Answer"
    TRUE_FALSE = "True/False"
    FILL_IN_BLANKS = "Fill in Blanks"
    NUMERICAL = "Numerical"

class DifficultyEnum(str, Enum):
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"

class BloomLevelEnum(str, Enum):
    REMEMBER = "Remember"
    UNDERSTAND = "Understand"
    APPLY = "Apply"
    ANALYZE = "Analyze"
    EVALUATE = "Evaluate"
    CREATE = "Create"

class SubjectEnum(str, Enum):
    GENERAL = "General"
    MATHEMATICS = "Mathematics"
    PHYSICS = "Physics"
    CHEMISTRY = "Chemistry"
    BIOLOGY = "Biology"
    ENGLISH = "English"
    HISTORY = "History"
    GEOGRAPHY = "Geography"
    COMPUTER_SCIENCE = "Computer Science"
    ECONOMICS = "Economics"

class GradeLevelEnum(str, Enum):
    GRADE_1 = "Grade 1"
    GRADE_2 = "Grade 2"
    GRADE_3 = "Grade 3"
    GRADE_4 = "Grade 4"
    GRADE_5 = "Grade 5"
    GRADE_6 = "Grade 6"
    GRADE_7 = "Grade 7"
    GRADE_8 = "Grade 8"
    GRADE_9 = "Grade 9"
    GRADE_10 = "Grade 10"
    GRADE_11 = "Grade 11"
    GRADE_12 = "Grade 12"
    UNDERGRADUATE = "Undergraduate"
    GRADUATE = "Graduate"

class EducationalBoardEnum(str, Enum):
    CBSE = "CBSE"
    ICSE = "ICSE"
    STATE_BOARD = "State Board"
    IB = "International Baccalaureate"
    CAMBRIDGE = "Cambridge"
    NCERT = "NCERT"
    OTHER = "Other"

class DocumentTypeEnum(str, Enum):
    TEXTBOOK = "Textbook"
    WORKSHEET = "Worksheet"
    NOTES = "Notes"
    REFERENCE = "Reference Material"
    EXAM_PAPER = "Exam Paper"
    STUDY_GUIDE = "Study Guide"
    OTHER = "Other"

# Simple in-memory storage for demo
documents = {}
generation_jobs = {}

def create_artifact_structure(pdf_name: str, timestamp: str) -> str:
    """Create artifact folder structure for a PDF processing session."""
    # Clean PDF name for folder naming
    clean_pdf_name = re.sub(r'[^\w\-_\.]', '_', pdf_name.replace('.pdf', ''))

    # Create main artifact folder name: pdfname_timestamp
    artifact_folder = f"{clean_pdf_name}_{timestamp}"

    # Create full directory structure
    base_path = Path("artifacts") / artifact_folder
    pdf_folder = base_path / "pdf_uploaded"
    text_folder = base_path / "extracted_text"
    questions_folder = base_path / "questions_generated"

    # Create all directories
    pdf_folder.mkdir(parents=True, exist_ok=True)
    text_folder.mkdir(parents=True, exist_ok=True)
    questions_folder.mkdir(parents=True, exist_ok=True)

    return str(base_path)

def get_timestamp() -> str:
    """Get current timestamp in format: YYYY_MM_DD_HH_MM_SS"""
    return datetime.now().strftime("%Y_%m_%d_%H_%M_%S")

def save_pdf_to_artifacts(file_path: str, artifact_base: str, filename: str) -> str:
    """Save uploaded PDF to artifacts folder."""
    artifact_pdf_path = Path(artifact_base) / "pdf_uploaded" / filename

    # Copy PDF to artifacts
    import shutil
    shutil.copy2(file_path, artifact_pdf_path)

    return str(artifact_pdf_path)

def save_text_to_artifacts(text: str, artifact_base: str, filename: str) -> str:
    """Save extracted text to artifacts folder."""
    text_filename = f"{Path(filename).stem}_extracted_text.txt"
    artifact_text_path = Path(artifact_base) / "extracted_text" / text_filename

    # Save extracted text
    with open(artifact_text_path, 'w', encoding='utf-8') as f:
        f.write(text)

    return str(artifact_text_path)

# Note: save_questions_to_artifacts function will be defined after QuestionResponse class

class DocumentResponse(BaseModel):
    document_id: str
    filename: str
    size: int
    status: str
    uploaded_at: datetime

    # Optional metadata fields
    subject: Optional[str] = None
    grade_level: Optional[str] = None
    educational_board: Optional[str] = None
    chapter_name: Optional[str] = None
    document_type: Optional[str] = None
    book_name: Optional[str] = None
    author: Optional[str] = None
    description: Optional[str] = None

class GenerationRequest(BaseModel):
    document_id: str
    num_questions: int = 10
    question_types: List[str] = ["MCQ", "Short Answer"]
    difficulty: str = "Medium"
    bloom_levels: Optional[List[str]] = ["Understand", "Apply"]
    subject: Optional[str] = "General"
    grade_level: Optional[str] = "Grade 10"

class QuestionResponse(BaseModel):
    question_id: str
    question: str
    question_type: str
    correct_answer: str
    explanation: str
    difficulty: str
    marks: int

def save_questions_to_artifacts(questions: List[QuestionResponse], artifact_base: str, filename: str, job_id: str) -> str:
    """Save generated questions to artifacts folder."""
    questions_filename = f"{Path(filename).stem}_questions_{job_id[:8]}.json"
    artifact_questions_path = Path(artifact_base) / "questions_generated" / questions_filename

    # Convert questions to JSON format
    questions_data = {
        "job_id": job_id,
        "pdf_filename": filename,
        "generated_at": datetime.now().isoformat(),
        "total_questions": len(questions),
        "questions": [q.model_dump() for q in questions]
    }

    # Save questions as JSON
    with open(artifact_questions_path, 'w', encoding='utf-8') as f:
        json.dump(questions_data, f, indent=2, ensure_ascii=False)

    return str(artifact_questions_path)

class GenerationJobResponse(BaseModel):
    job_id: str
    document_id: str
    status: str
    progress: int
    questions_generated: int
    questions: List[QuestionResponse] = []
    created_at: datetime

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # Startup
    os.makedirs("upload", exist_ok=True)
    os.makedirs("artifacts", exist_ok=True)
    yield
    # Shutdown

# Create simplified FastAPI application
app = FastAPI(
    title="QGenAI - Simplified",
    version="1.0.0",
    description="Simplified AI-Powered Educational Question Generator - PDF Upload, Text Extraction, Question Generation",
    lifespan=lifespan,
)

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "QGenAI - Simplified Educational Question Generator",
        "version": "1.0.0",
        "docs": "/docs",
        "core_apis": {
            "upload_pdf": "POST /upload",
            "generate_questions": "POST /generate",
            "get_questions": "GET /generate/{job_id}",
            "health_check": "GET /health"
        },
        "workflow": [
            "1. Upload PDF: POST /upload",
            "2. Generate Questions: POST /generate with document_id",
            "3. Get Results: GET /generate/{job_id}",
            "4. Check Health: GET /health"
        ]
    }

@app.post("/upload", response_model=DocumentResponse)
async def upload_pdf(
    grade: GradeLevelEnum = Form(..., description="Grade level"),
    subject: SubjectEnum = Form(..., description="Subject area"),
    chapter: str = Form(..., description="Chapter name"),
    upload_chapter: UploadFile = File(..., description="PDF file to upload")
):
    """
    Upload PDF and extract text automatically.

    **Required Fields:**
    - **grade**: Grade level (dropdown: Grade 1-12, Undergraduate, Graduate)
    - **subject**: Subject area (dropdown: General, Mathematics, Physics, etc.)
    - **chapter**: Chapter name (text input)
    - **upload_chapter**: PDF file to upload (max 10MB)

    **Returns:** Document ID and metadata for question generation.

    **Example Usage:**
    ```bash
    curl -X POST "http://localhost:8000/upload" \\
         -F "grade=Grade 10" \\
         -F "subject=Physics" \\
         -F "chapter=Light and Reflection" \\
         -F "upload_chapter=@document.pdf"
    ```
    """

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

    # Save uploaded file to both upload and artifacts
    temp_file_path = f"upload/{document_id}_{upload_chapter.filename}"
    content = await upload_chapter.read()
    with open(temp_file_path, "wb") as f:
        f.write(content)

    # Save PDF to artifacts
    artifact_pdf_path = save_pdf_to_artifacts(temp_file_path, artifact_base, upload_chapter.filename)

    # Extract text from PDF using pdfplumber
    try:
        extracted_text = extract_text_from_pdf(temp_file_path)
        if not extracted_text.strip():
            extracted_text = "No text could be extracted from this PDF. The file might be image-based or corrupted."
    except Exception as e:
        extracted_text = f"Error extracting text from PDF: {str(e)}"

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
        # Required metadata
        "subject": subject.value,
        "grade_level": grade.value,
        "educational_board": "CBSE",  # Default board
        "chapter_name": chapter,
        "document_type": "Textbook",  # Default type
        "book_name": None,
        "author": None,
        "description": None
    }

    return DocumentResponse(
        document_id=document_id,
        filename=upload_chapter.filename,
        size=len(content),
        status="processed",
        uploaded_at=datetime.now(),
        subject=subject.value,
        grade_level=grade.value,
        educational_board="CBSE",
        chapter_name=chapter,
        document_type="Textbook",
        book_name=None,
        author=None,
        description=None
    )

def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF using scientific multi-method extraction with equation support."""
    try:
        # Try to import and use scientific extraction service first
        try:
            from services.scientific_pdf_extraction_service import get_scientific_extraction_service

            scientific_service = get_scientific_extraction_service()
            result = scientific_service.extract_text_from_pdf(file_path)

            if result["success"]:
                print(f"🔬 Scientific extraction: {result['method_used']} (quality: {result['quality_score']:.2f})")
                print(f"🧪 Chemical formulas: {len(result.get('chemical_formulas', []))}")
                print(f"🔢 Math expressions: {len(result.get('mathematical_expressions', []))}")
                print(f"⚛️  Physics equations: {len(result.get('physics_equations', []))}")
                return result["text"]
            else:
                print(f"⚠️  Scientific extraction failed: {result.get('error', 'Unknown error')}")
                # Fall back to enhanced method
                return extract_text_from_pdf_enhanced_fallback(file_path)

        except ImportError as e:
            print(f"⚠️  Scientific extraction not available: {str(e)}")
            return extract_text_from_pdf_enhanced_fallback(file_path)

    except Exception as e:
        print(f"❌ Scientific extraction methods failed: {str(e)}")
        return extract_text_from_pdf_simple(file_path)

def extract_text_from_pdf_enhanced_fallback(file_path: str) -> str:
    """Enhanced fallback extraction method."""
    try:
        from services.enhanced_text_extraction_service import get_enhanced_extraction_service

        enhanced_service = get_enhanced_extraction_service()
        result = enhanced_service.extract_text_from_pdf(file_path)

        if result["success"]:
            print(f"📊 Enhanced extraction: {result['method_used']} (quality: {result['quality_score']:.2f})")
            return result["text"]
        else:
            print(f"⚠️  Enhanced extraction failed, falling back to simple method: {result.get('error', 'Unknown error')}")
            return extract_text_from_pdf_simple(file_path)

    except ImportError:
        print("⚠️  Enhanced extraction not available, using simple method")
        return extract_text_from_pdf_simple(file_path)

def extract_text_from_pdf_simple(file_path: str) -> str:
    """Extract text from PDF using simple pdfplumber method (fallback)."""
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"

        # Clean up the text
        text = clean_extracted_text(text)
        return text
    except Exception as e:
        raise Exception(f"Failed to extract text from PDF: {str(e)}")

def clean_extracted_text(text: str) -> str:
    """Clean and normalize extracted text."""
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,;:!?()-]', '', text)
    # Strip and return
    return text.strip()

def get_marks_for_question_type(question_type: str) -> int:
    """Get appropriate marks for a question type."""
    marks_map = {
        "MCQ": 1,
        "True/False": 1,
        "Fill in Blanks": 1,
        "Short Answer": 2,
        "Numerical": 2,
        "Long Answer": 5
    }
    return marks_map.get(question_type, 2)

def get_ai_client():
    """Get available AI client (OpenAI or Anthropic)."""
    openai_key = os.getenv("OPENAI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")

    if openai_key and openai_key != "your_openai_api_key_here":
        return openai.OpenAI(api_key=openai_key), "openai"
    elif anthropic_key and anthropic_key != "your_anthropic_api_key_here":
        return anthropic.Anthropic(api_key=anthropic_key), "anthropic"
    else:
        return None, "none"

def generate_ai_questions(text: str, request: GenerationRequest) -> List[QuestionResponse]:
    """Generate questions using AI."""
    client, client_type = get_ai_client()

    if client_type == "none":
        # Fallback to mock questions if no API keys
        return generate_mock_questions(text, request)

    # Create enhanced prompt for AI
    # Calculate distribution of question types
    question_distribution = {}
    for i in range(request.num_questions):
        q_type = request.question_types[i % len(request.question_types)]
        question_distribution[q_type] = question_distribution.get(q_type, 0) + 1

    distribution_text = ", ".join([f"{count} {q_type}" for q_type, count in question_distribution.items()])

    prompt = f"""
Based on the following text, generate EXACTLY {request.num_questions} educational questions.

Text:
{text[:3000]}...

STRICT Requirements:
- Generate EXACTLY this distribution: {distribution_text}
- Question types requested: {', '.join(request.question_types)}
- Difficulty level: {request.difficulty}
- Bloom's Taxonomy levels: {', '.join(request.bloom_levels)}
- Subject area: {request.subject}
- Grade level: {request.grade_level}
- Each question should be relevant to the content and appropriate for the specified grade level
- Questions should target the specified Bloom's taxonomy levels
- Provide correct answers and explanations
- Format as JSON array with fields: question, question_type, correct_answer, explanation, difficulty, marks, bloom_level

CRITICAL: You MUST generate the exact number and types specified above. Do not skip any question types.

Bloom's Taxonomy Guidelines:
- Remember: Recall facts, basic concepts, answers
- Understand: Explain ideas or concepts
- Apply: Use information in new situations
- Analyze: Draw connections among ideas
- Evaluate: Justify a stand or decision
- Create: Produce new or original work

Question Type Guidelines:
- MCQ: Multiple choice with EXACTLY 4 options (A, B, C, D). Include all options in the question text or options field.
- Short Answer: Brief response questions (1-2 sentences)
- Long Answer: Detailed explanations (paragraph responses)
- True/False: Statement verification with reasoning
- Fill in Blanks: Complete the sentence/concept
- Numerical: Mathematical problems with calculations

CRITICAL MCQ FORMAT Requirements:
For MCQ questions, you MUST include exactly 4 options in one of these formats:

Option 1 - Include options in question text:
"What is photosynthesis? A) Process of respiration B) Process of converting light to energy C) Process of cell division D) Process of digestion"

Option 2 - Include options as separate field:
{{
  "question": "What is photosynthesis?",
  "options": [
    "A) Process of respiration",
    "B) Process of converting light to energy",
    "C) Process of cell division",
    "D) Process of digestion"
  ]
}}

Example format:
[
  {{
    "question": "What is the main topic discussed? A) Chemistry concepts B) Physics principles C) Biology processes D) Mathematics formulas",
    "question_type": "MCQ",
    "options": ["A) Chemistry concepts", "B) Physics principles", "C) Biology processes", "D) Mathematics formulas"],
    "correct_answer": "C) Biology processes",
    "explanation": "This is evident from the content which focuses on biological processes",
    "difficulty": "{request.difficulty}",
    "bloom_level": "Understand",
    "marks": 1
  }}
]

SPECIFIC INSTRUCTIONS FOR EACH QUESTION TYPE:

1. MCQ Questions:
   - MUST include exactly 4 options (A, B, C, D)
   - Example: "What is acid? A) Sweet substance B) Sour substance C) Bitter substance D) Neutral substance"
   - Correct answer should be one of the options (e.g., "B) Sour substance")

2. Short Answer Questions:
   - Should require 1-2 sentence answers
   - Example: "Explain what happens when acid reacts with metals."

3. Long Answer Questions:
   - Should require detailed explanations (paragraph)
   - Example: "Describe the complete process of neutralization with examples."

4. True/False Questions:
   - Must be clear statements that are definitively true or false
   - Example: "True or False: Acids turn blue litmus paper red."

5. Fill in Blanks Questions:
   - Use underscores for blanks: _______
   - Example: "Acids have a _______ taste and turn blue litmus to _______."

6. Numerical Questions:
   - Include calculations or numerical problems
   - Example: "If the pH of a solution is 3, what is the hydrogen ion concentration?"

Generate exactly {request.num_questions} questions with the distribution: {distribution_text}

Output in this JSON format:
[
  {{
    "question": "Question text here",
    "question_type": "MCQ",
    "correct_answer": "Answer here",
    "explanation": "Explanation here",
    "difficulty": "{request.difficulty}",
    "bloom_level": "Understand",
    "marks": 1
  }}
]
"""

    try:
        if client_type == "openai":
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert educational question generator. Generate high-quality questions based on the provided text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            ai_response = response.choices[0].message.content

        elif client_type == "anthropic":
            message = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=2000,
                temperature=0.7,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            ai_response = message.content[0].text

        # Parse AI response as JSON
        try:
            questions_data = json.loads(ai_response)
            questions = []

            for i, q_data in enumerate(questions_data[:request.num_questions]):
                # Determine question type using round-robin distribution for variety
                q_type = q_data.get("question_type", request.question_types[i % len(request.question_types)])

                # Handle MCQ options formatting
                question_text = q_data.get("question", f"Generated question {i+1}")
                if q_type == "MCQ":
                    # Check if options are provided separately
                    options = q_data.get("options", [])
                    if options and len(options) >= 4:
                        # If options are separate, ensure question includes them
                        if not any(opt in question_text for opt in ["A)", "B)", "C)", "D)"]):
                            question_text += f" {' '.join(options[:4])}"
                    elif not any(opt in question_text for opt in ["A)", "B)", "C)", "D)"]):
                        # If no options found anywhere, add placeholder options
                        question_text += " A) Option 1 B) Option 2 C) Option 3 D) Option 4"

                question = QuestionResponse(
                    question_id=f"ai_q_{uuid.uuid4().hex[:8]}",
                    question=question_text,
                    question_type=q_type,
                    correct_answer=q_data.get("correct_answer", "Answer not provided"),
                    explanation=q_data.get("explanation", "Explanation not provided"),
                    difficulty=q_data.get("difficulty", request.difficulty),
                    marks=q_data.get("marks", get_marks_for_question_type(q_type))
                )
                questions.append(question)

            return questions

        except json.JSONDecodeError:
            # If JSON parsing fails, extract questions from text
            return parse_questions_from_text(ai_response, request)

    except Exception as e:
        print(f"AI generation failed: {str(e)}")
        return generate_mock_questions(text, request)

def parse_questions_from_text(text: str, request: GenerationRequest) -> List[QuestionResponse]:
    """Parse questions from AI text response if JSON parsing fails."""
    questions = []
    lines = text.split('\n')
    current_question = None

    for line in lines:
        line = line.strip()
        if line.startswith('Q:') or line.startswith('Question:') or (line and line[0].isdigit() and '.' in line[:5]):
            if current_question:
                questions.append(current_question)

            question_text = re.sub(r'^(Q:|Question:|\d+\.)', '', line).strip()
            current_question = QuestionResponse(
                question_id=f"parsed_q_{uuid.uuid4().hex[:8]}",
                question=question_text,
                question_type=request.question_types[len(questions) % len(request.question_types)],
                correct_answer="Answer extracted from AI response",
                explanation="Explanation extracted from AI response",
                difficulty=request.difficulty,
                marks=2 if "Short" in request.question_types[len(questions) % len(request.question_types)] else 1
            )

        elif line.startswith('A:') or line.startswith('Answer:'):
            if current_question:
                current_question.correct_answer = re.sub(r'^(A:|Answer:)', '', line).strip()

    if current_question:
        questions.append(current_question)

    # Fill up to required number if not enough parsed
    while len(questions) < request.num_questions:
        questions.append(QuestionResponse(
            question_id=f"filler_q_{len(questions)+1}",
            question=f"Additional question {len(questions)+1} based on the content",
            question_type=request.question_types[len(questions) % len(request.question_types)],
            correct_answer="Please refer to the document content",
            explanation="This question is based on the provided text",
            difficulty=request.difficulty,
            marks=2 if "Short" in request.question_types[len(questions) % len(request.question_types)] else 1
        ))

    return questions[:request.num_questions]

def generate_mock_questions(text: str, request: GenerationRequest) -> List[QuestionResponse]:
    """Generate mock questions when AI is not available."""
    questions = []

    # Extract some key terms from the text for more relevant mock questions
    words = text.split()[:100]  # First 100 words
    key_terms = [word for word in words if len(word) > 4 and word.isalpha()]

    for i in range(request.num_questions):
        key_term = key_terms[i % len(key_terms)] if key_terms else "content"
        q_type = request.question_types[i % len(request.question_types)]

        # Generate question based on type
        if q_type == "MCQ":
            question_text = f"What is the main characteristic of {key_term} discussed in the document? A) It is fundamental to the topic B) It is mentioned briefly C) It is not important D) It is complex to understand"
            correct_answer = "A) It is fundamental to the topic"
        elif q_type == "True/False":
            question_text = f"True or False: {key_term} is discussed in the document."
            correct_answer = "True"
        elif q_type == "Fill in Blanks":
            question_text = f"The document discusses _______ in detail."
            correct_answer = key_term
        elif q_type == "Short Answer":
            question_text = f"Briefly explain what {key_term} refers to in the document."
            correct_answer = f"Based on the document, {key_term} is discussed in the context provided."
        elif q_type == "Long Answer":
            question_text = f"Provide a detailed explanation of {key_term} as presented in the document."
            correct_answer = f"Based on the document, {key_term} is discussed comprehensively in the context provided. This requires detailed analysis of the content."
        else:  # Numerical or other
            question_text = f"What can you tell about {key_term} mentioned in the document?"
            correct_answer = f"Based on the document, {key_term} is discussed in the context provided."

        question = QuestionResponse(
            question_id=f"mock_q_{uuid.uuid4().hex[:8]}",
            question=question_text,
            question_type=q_type,
            correct_answer=correct_answer,
            explanation=f"This question relates to {key_term} which appears in the extracted text.",
            difficulty=request.difficulty,
            marks=get_marks_for_question_type(q_type)
        )
        questions.append(question)

    return questions

async def generate_questions_background(job_id: str, document_id: str, request: GenerationRequest):
    """Background task to generate questions using AI."""

    # Update job status
    generation_jobs[job_id]["status"] = "processing"
    generation_jobs[job_id]["progress"] = 10

    # Get document text
    if document_id not in documents:
        generation_jobs[job_id]["status"] = "failed"
        generation_jobs[job_id]["error"] = "Document not found"
        return

    extracted_text = documents[document_id]["extracted_text"]

    # Check if we have actual text content
    if not extracted_text or len(extracted_text.strip()) < 50:
        generation_jobs[job_id]["status"] = "failed"
        generation_jobs[job_id]["error"] = "Insufficient text content extracted from PDF"
        return

    generation_jobs[job_id]["progress"] = 30

    try:
        # Generate questions using AI
        ai_questions = generate_ai_questions(extracted_text, request)

        generation_jobs[job_id]["progress"] = 90

        # Save questions to artifacts
        document_data = documents[document_id]
        artifact_questions_path = save_questions_to_artifacts(
            ai_questions,
            document_data["artifact_base"],
            document_data["filename"],
            job_id
        )

        # Update final job status
        generation_jobs[job_id].update({
            "status": "completed",
            "progress": 100,
            "questions_generated": len(ai_questions),
            "questions": ai_questions,
            "artifact_questions_path": artifact_questions_path
        })

    except Exception as e:
        generation_jobs[job_id]["status"] = "failed"
        generation_jobs[job_id]["error"] = f"Question generation failed: {str(e)}"

@app.post("/generate", response_model=GenerationJobResponse)
async def generate_questions(
    background_tasks: BackgroundTasks,
    file_id: str = Form(..., description="File ID from upload"),
    no_of_questions: int = Form(5, description="Number of questions to generate", ge=1, le=20),
    question_type: QuestionTypeEnum = Form(QuestionTypeEnum.MCQ, description="Type of questions to generate"),
    difficulty_level: DifficultyEnum = Form(DifficultyEnum.MEDIUM, description="Difficulty level"),
    blooms_taxonomy: BloomLevelEnum = Form(BloomLevelEnum.UNDERSTAND, description="Bloom's taxonomy level")
):
    """
    Generate questions from uploaded PDF.
    Returns job_id to track progress and get results.

    **Required Fields:**
    - **file_id**: File ID from upload (required)
    - **no_of_questions**: Number of questions (1-20, default: 5)
    - **question_type**: Type of questions (dropdown: MCQ, Short Answer, Long Answer, True/False, Fill in Blanks, Numerical)
    - **difficulty_level**: Difficulty level (dropdown: Easy/Medium/Hard)
    - **blooms_taxonomy**: Bloom's taxonomy level (dropdown: Remember/Understand/Apply/Analyze/Evaluate/Create)

    **Available Question Types:**
    - MCQ: Multiple Choice Questions
    - Short Answer: Brief response questions
    - Long Answer: Detailed explanations
    - True/False: Statement verification
    - Fill in Blanks: Complete the sentence
    - Numerical: Mathematical problems

    **Bloom's Taxonomy Levels:**
    - Remember: Recall facts and basic concepts
    - Understand: Explain ideas or concepts
    - Apply: Use information in new situations
    - Analyze: Draw connections among ideas
    - Evaluate: Justify decisions
    - Create: Produce new or original work
    """

    # Validate document exists
    if file_id not in documents:
        raise HTTPException(status_code=404, detail="File not found")

    # Get document data for subject and grade
    doc_data = documents[file_id]

    # Create request object for processing
    request = GenerationRequest(
        document_id=file_id,
        num_questions=no_of_questions,
        question_types=[question_type.value],
        difficulty=difficulty_level.value,
        bloom_levels=[blooms_taxonomy.value],
        subject=doc_data["subject"],
        grade_level=doc_data["grade_level"]
    )

    # Create generation job
    job_id = str(uuid.uuid4())
    generation_jobs[job_id] = {
        "job_id": job_id,
        "document_id": request.document_id,
        "status": "queued",
        "progress": 0,
        "questions_generated": 0,
        "questions": [],
        "created_at": datetime.now()
    }

    # Start background generation
    background_tasks.add_task(generate_questions_background, job_id, file_id, request)

    return GenerationJobResponse(**generation_jobs[job_id])

@app.get("/generate/{job_id}", response_model=GenerationJobResponse)
async def get_generation_status(job_id: str):
    """
    Get question generation status and results.
    """

    if job_id not in generation_jobs:
        raise HTTPException(status_code=404, detail="Generation job not found")

    return GenerationJobResponse(**generation_jobs[job_id])

@app.get("/health")
async def health_check():
    """Enhanced health check with AI capabilities."""

    upload_dir_exists = os.path.exists("upload")
    artifacts_dir_exists = os.path.exists("artifacts")

    # Check AI availability
    client, client_type = get_ai_client()
    ai_status = "available" if client_type != "none" else "unavailable"

    openai_key = os.getenv("OPENAI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")

    ai_providers = {
        "openai": "configured" if (openai_key and openai_key != "your_openai_api_key_here") else "not_configured",
        "anthropic": "configured" if (anthropic_key and anthropic_key != "your_anthropic_api_key_here") else "not_configured",
        "active_provider": client_type
    }

    # Count artifacts
    artifact_sessions = 0
    if artifacts_dir_exists:
        try:
            artifact_sessions = len([d for d in os.listdir("artifacts") if os.path.isdir(os.path.join("artifacts", d))])
        except:
            artifact_sessions = 0

    return {
        "status": "healthy" if (upload_dir_exists and artifacts_dir_exists) else "degraded",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "components": {
            "upload_directory": "ok" if upload_dir_exists else "missing",
            "artifacts_directory": "ok" if artifacts_dir_exists else "missing",
            "pdf_extraction": "enabled",
            "ai_question_generation": ai_status,
            "ai_providers": ai_providers,
            "documents_stored": len(documents),
            "artifact_sessions": artifact_sessions,
            "active_jobs": len([j for j in generation_jobs.values() if j["status"] in ["queued", "processing"]])
        }
    }

# Include the combined workflow endpoint
try:
    from combined_workflow_endpoint import router as workflow_router
    app.include_router(workflow_router, prefix="/api/v1", tags=["Combined Workflow"])
    print("✅ Combined workflow endpoint loaded")
except ImportError as e:
    print(f"⚠️  Combined workflow endpoint not available: {e}")

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Simplified QGenAI...")
    print("📝 API Documentation: http://localhost:8000/docs")
    print("🔗 Health check: http://localhost:8000/health")
    print("🎯 Combined workflow: http://localhost:8000/api/v1/upload-and-generate")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")