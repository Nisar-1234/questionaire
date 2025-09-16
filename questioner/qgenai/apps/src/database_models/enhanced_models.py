"""
Enhanced database models for QGenAI application.
Includes comprehensive educational curriculum structure with grades, subjects, books, and chapters.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, JSON, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum as PyEnum

Base = declarative_base()

class DifficultyLevel(PyEnum):
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"

class BloomLevel(PyEnum):
    REMEMBER = "Remember"
    UNDERSTAND = "Understand"
    APPLY = "Apply"
    ANALYZE = "Analyze"
    EVALUATE = "Evaluate"
    CREATE = "Create"

class QuestionType(PyEnum):
    MCQ = "MCQ"
    SHORT_ANSWER = "Short Answer"
    LONG_ANSWER = "Long Answer"
    NUMERICAL = "Numerical"
    FILL_BLANKS = "Fill in Blanks"
    TRUE_FALSE = "True/False"
    ESSAY = "Essay"

class Board(Base):
    """Educational boards (CBSE, ICSE, State boards, etc.)"""
    __tablename__ = "boards"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    code = Column(String(20), unique=True, nullable=False)
    description = Column(Text)
    country = Column(String(50), default="India")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    grades = relationship("Grade", back_populates="board", cascade="all, delete-orphan")

class Grade(Base):
    """Grade/Class levels (1-12, etc.)"""
    __tablename__ = "grades"

    id = Column(Integer, primary_key=True, index=True)
    level = Column(Integer, nullable=False)  # 1, 2, 3... 12
    name = Column(String(50), nullable=False)  # "Class 1", "Grade 10", etc.
    board_id = Column(Integer, ForeignKey("boards.id"), nullable=False)
    age_range = Column(String(20))  # "6-7 years"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    board = relationship("Board", back_populates="grades")
    subjects = relationship("Subject", back_populates="grade", cascade="all, delete-orphan")

class Subject(Base):
    """Subjects for each grade"""
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(20), nullable=False)
    grade_id = Column(Integer, ForeignKey("grades.id"), nullable=False)
    description = Column(Text)
    is_core = Column(Boolean, default=True)  # Core subject vs optional
    max_marks = Column(Integer, default=100)
    exam_duration = Column(Integer, default=180)  # minutes
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    grade = relationship("Grade", back_populates="subjects")
    books = relationship("Book", back_populates="subject", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="subject")

class Book(Base):
    """Textbooks for each subject"""
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    publisher = Column(String(100))
    isbn = Column(String(20))
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    publication_year = Column(Integer)
    edition = Column(String(50))
    is_prescribed = Column(Boolean, default=True)  # Officially prescribed textbook
    description = Column(Text)
    total_chapters = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    subject = relationship("Subject", back_populates="books")
    chapters = relationship("Chapter", back_populates="book", cascade="all, delete-orphan")

class Chapter(Base):
    """Chapters within books"""
    __tablename__ = "chapters"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    chapter_number = Column(Integer, nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    description = Column(Text)
    learning_objectives = Column(JSON)  # List of learning objectives
    key_concepts = Column(JSON)  # List of key concepts
    difficulty_level = Column(Enum(DifficultyLevel), default=DifficultyLevel.MEDIUM)
    estimated_teaching_hours = Column(Integer, default=5)
    page_start = Column(Integer)
    page_end = Column(Integer)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    book = relationship("Book", back_populates="chapters")
    topics = relationship("Topic", back_populates="chapter", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="chapter")

class Topic(Base):
    """Subtopics within chapters"""
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    chapter_id = Column(Integer, ForeignKey("chapters.id"), nullable=False)
    description = Column(Text)
    order_sequence = Column(Integer, default=1)
    estimated_time = Column(Integer, default=30)  # minutes
    key_points = Column(JSON)  # List of key points
    examples = Column(JSON)  # List of examples
    formulas = Column(JSON)  # Mathematical formulas if applicable
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    chapter = relationship("Chapter", back_populates="topics")
    questions = relationship("Question", back_populates="topic")

class Document(Base):
    """Uploaded documents for question generation"""
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    file_type = Column(String(50), nullable=False)
    mime_type = Column(String(100))
    file_hash = Column(String(64), unique=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"))
    chapter_id = Column(Integer, ForeignKey("chapters.id"))
    upload_status = Column(String(50), default="uploaded")
    processing_status = Column(String(50), default="pending")
    error_message = Column(Text)
    metadata = Column(JSON)  # Document metadata
    extracted_text = Column(Text)
    total_pages = Column(Integer)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    subject = relationship("Subject")
    chapter = relationship("Chapter")
    questions = relationship("Question", back_populates="document")
    generation_jobs = relationship("QuestionGenerationJob", back_populates="document")

class Question(Base):
    """Generated questions"""
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    question_text = Column(Text, nullable=False)
    question_type = Column(Enum(QuestionType), nullable=False)
    correct_answer = Column(Text, nullable=False)
    options = Column(JSON)  # For MCQ options
    explanation = Column(Text)
    marks = Column(Integer, default=1)
    difficulty_level = Column(Enum(DifficultyLevel), default=DifficultyLevel.MEDIUM)
    bloom_level = Column(Enum(BloomLevel), default=BloomLevel.REMEMBER)
    time_allocation = Column(Integer, default=60)  # seconds

    # Relationships
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"))
    chapter_id = Column(Integer, ForeignKey("chapters.id"))
    topic_id = Column(Integer, ForeignKey("topics.id"))

    # Additional metadata
    ai_confidence = Column(Float, default=0.8)  # AI confidence score
    source_content = Column(Text)  # Source text from document
    keywords = Column(JSON)  # List of keywords
    learning_outcome = Column(Text)
    hints = Column(JSON)  # List of hints for solving
    related_questions = Column(JSON)  # IDs of related questions

    # Status and tracking
    is_verified = Column(Boolean, default=False)
    is_favorite = Column(Boolean, default=False)
    usage_count = Column(Integer, default=0)
    rating = Column(Float)  # User rating
    feedback = Column(Text)  # User feedback
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    document = relationship("Document", back_populates="questions")
    subject = relationship("Subject", back_populates="questions")
    chapter = relationship("Chapter", back_populates="questions")
    topic = relationship("Topic", back_populates="questions")

class QuestionGenerationJob(Base):
    """Background job tracking for question generation"""
    __tablename__ = "question_generation_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(100), unique=True, nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)

    # Job parameters
    num_questions = Column(Integer, default=10)
    question_types = Column(JSON)  # List of question types to generate
    difficulty_distribution = Column(JSON)  # Distribution of difficulty levels
    bloom_distribution = Column(JSON)  # Distribution of Bloom levels

    # Job status
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    progress = Column(Integer, default=0)  # 0-100 percentage
    current_step = Column(String(100))
    error_message = Column(Text)

    # Results
    questions_generated = Column(Integer, default=0)
    questions_failed = Column(Integer, default=0)
    processing_time = Column(Float)  # seconds
    ai_model_used = Column(String(50))

    # Metadata
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    document = relationship("Document", back_populates="generation_jobs")

class UserSession(Base):
    """User session tracking"""
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, nullable=False)
    user_ip = Column(String(45))  # IPv6 compatible
    user_agent = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

class SystemConfiguration(Base):
    """System configuration settings"""
    __tablename__ = "system_configurations"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    data_type = Column(String(20), default="string")  # string, integer, boolean, json
    description = Column(Text)
    category = Column(String(50), default="general")
    is_sensitive = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AuditLog(Base):
    """Audit log for system activities"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100))
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50))  # document, question, etc.
    resource_id = Column(Integer)
    details = Column(JSON)
    user_ip = Column(String(45))
    created_at = Column(DateTime, default=datetime.utcnow)

# Create indexes for better performance
def create_indexes():
    """Create database indexes for better query performance."""
    from sqlalchemy import Index

    # Create composite indexes
    Index('idx_grade_board', Grade.board_id, Grade.level)
    Index('idx_subject_grade', Subject.grade_id, Subject.code)
    Index('idx_book_subject', Book.subject_id, Book.is_prescribed)
    Index('idx_chapter_book', Chapter.book_id, Chapter.chapter_number)
    Index('idx_topic_chapter', Topic.chapter_id, Topic.order_sequence)
    Index('idx_question_document', Question.document_id, Question.is_active)
    Index('idx_question_subject_chapter', Question.subject_id, Question.chapter_id)
    Index('idx_question_difficulty_bloom', Question.difficulty_level, Question.bloom_level)
    Index('idx_document_status', Document.processing_status, Document.is_active)
    Index('idx_job_status', QuestionGenerationJob.status, QuestionGenerationJob.created_at)
    Index('idx_audit_log_action', AuditLog.action, AuditLog.created_at)