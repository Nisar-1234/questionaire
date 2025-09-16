"""
Enhanced database integration for QGenAI application.
Integrates the existing database models with the new enhanced schema.
"""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database_connection.database_connection import _get_session_maker
from database_models.enhanced_models import Base as EnhancedBase
from database_models.sample_data import initialize_enhanced_database

async def create_enhanced_tables() -> None:
    """
    Create enhanced database tables.

    This function creates all tables defined in the enhanced models
    alongside the existing tables.
    """
    from database_connection.database_connection import _get_engine

    engine = _get_engine()
    async with engine.begin() as conn:
        # Create enhanced tables
        await conn.run_sync(EnhancedBase.metadata.create_all)
        print("✅ Enhanced database tables created successfully!")

async def initialize_enhanced_data() -> None:
    """
    Initialize enhanced database with sample data.

    Creates sample educational structure if not already present.
    """
    session_maker = _get_session_maker()
    async with session_maker() as session:
        try:
            # Import enhanced models
            from database_models.enhanced_models import Board

            # Check if enhanced data exists
            result = await session.execute(select(Board))
            existing_boards = result.scalars().all()

            if not existing_boards:
                print("🔄 Initializing enhanced database with sample data...")
                # Use the sync session for sample data creation
                from sqlalchemy.orm import sessionmaker
                from database_connection.database_connection import _get_engine

                # Create sync session for sample data initialization
                engine = _get_engine()
                # Get sync engine from async engine
                sync_engine = engine.sync_engine
                SyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)

                with SyncSessionLocal() as sync_session:
                    initialize_enhanced_database(sync_session)

                print("✅ Enhanced database initialized with sample data!")
            else:
                print("ℹ️ Enhanced database already contains data")

        except Exception as e:
            print(f"❌ Error initializing enhanced database: {e}")
            await session.rollback()
            raise

async def get_enhanced_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Enhanced database dependency for FastAPI.

    Provides database session with both existing and enhanced models.

    Yields:
        AsyncSession: Database session instance
    """
    session_maker = _get_session_maker()
    async with session_maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

class DatabaseService:
    """
    Enhanced database service providing unified access to both
    existing and enhanced database models.
    """

    def __init__(self):
        self.session_maker = _get_session_maker()

    async def get_boards(self):
        """Get all educational boards."""
        from database_models.enhanced_models import Board

        async with self.session_maker() as session:
            result = await session.execute(
                select(Board).where(Board.is_active == True)
            )
            return result.scalars().all()

    async def get_grades_by_board(self, board_id: int):
        """Get all grades for a specific board."""
        from database_models.enhanced_models import Grade

        async with self.session_maker() as session:
            result = await session.execute(
                select(Grade).where(Grade.board_id == board_id, Grade.is_active == True)
            )
            return result.scalars().all()

    async def get_subjects_by_grade(self, grade_id: int):
        """Get all subjects for a specific grade."""
        from database_models.enhanced_models import Subject

        async with self.session_maker() as session:
            result = await session.execute(
                select(Subject).where(Subject.grade_id == grade_id, Subject.is_active == True)
            )
            return result.scalars().all()

    async def get_books_by_subject(self, subject_id: int):
        """Get all books for a specific subject."""
        from database_models.enhanced_models import Book

        async with self.session_maker() as session:
            result = await session.execute(
                select(Book).where(Book.subject_id == subject_id, Book.is_active == True)
            )
            return result.scalars().all()

    async def get_chapters_by_book(self, book_id: int):
        """Get all chapters for a specific book."""
        from database_models.enhanced_models import Chapter

        async with self.session_maker() as session:
            result = await session.execute(
                select(Chapter).where(Chapter.book_id == book_id, Chapter.is_active == True)
            )
            return result.scalars().all()

    async def get_topics_by_chapter(self, chapter_id: int):
        """Get all topics for a specific chapter."""
        from database_models.enhanced_models import Topic

        async with self.session_maker() as session:
            result = await session.execute(
                select(Topic).where(Topic.chapter_id == chapter_id, Topic.is_active == True)
            )
            return result.scalars().all()

    async def create_document(self, document_data: dict):
        """Create a new document record."""
        from database_models.enhanced_models import Document

        async with self.session_maker() as session:
            document = Document(**document_data)
            session.add(document)
            await session.commit()
            await session.refresh(document)
            return document

    async def create_question(self, question_data: dict):
        """Create a new question record."""
        from database_models.enhanced_models import Question

        async with self.session_maker() as session:
            question = Question(**question_data)
            session.add(question)
            await session.commit()
            await session.refresh(question)
            return question

    async def get_questions_by_document(self, document_id: int, limit: int = 20, offset: int = 0):
        """Get questions generated from a specific document."""
        from database_models.enhanced_models import Question

        async with self.session_maker() as session:
            result = await session.execute(
                select(Question)
                .where(Question.document_id == document_id, Question.is_active == True)
                .limit(limit)
                .offset(offset)
            )
            return result.scalars().all()

    async def create_generation_job(self, job_data: dict):
        """Create a new question generation job."""
        from database_models.enhanced_models import QuestionGenerationJob

        async with self.session_maker() as session:
            job = QuestionGenerationJob(**job_data)
            session.add(job)
            await session.commit()
            await session.refresh(job)
            return job

    async def update_generation_job(self, job_id: str, updates: dict):
        """Update a question generation job."""
        from database_models.enhanced_models import QuestionGenerationJob

        async with self.session_maker() as session:
            result = await session.execute(
                select(QuestionGenerationJob).where(QuestionGenerationJob.job_id == job_id)
            )
            job = result.scalar_one_or_none()

            if job:
                for key, value in updates.items():
                    setattr(job, key, value)
                await session.commit()
                await session.refresh(job)
                return job
            return None

    async def get_system_config(self, key: str):
        """Get system configuration value."""
        from database_models.enhanced_models import SystemConfiguration

        async with self.session_maker() as session:
            result = await session.execute(
                select(SystemConfiguration).where(SystemConfiguration.key == key)
            )
            config = result.scalar_one_or_none()
            return config.value if config else None

    async def log_audit_event(self, audit_data: dict):
        """Log an audit event."""
        from database_models.enhanced_models import AuditLog

        async with self.session_maker() as session:
            log = AuditLog(**audit_data)
            session.add(log)
            await session.commit()

# Global database service instance
db_service = DatabaseService()

async def test_enhanced_database():
    """Test the enhanced database integration."""
    try:
        print("🔄 Testing enhanced database integration...")

        # Test database service
        boards = await db_service.get_boards()
        print(f"📋 Found {len(boards)} educational boards")

        if boards:
            board = boards[0]
            print(f"📋 Board: {board.name} ({board.code})")

            # Test grades
            grades = await db_service.get_grades_by_board(board.id)
            print(f"📚 Found {len(grades)} grades for {board.name}")

            if grades:
                grade = grades[0]
                print(f"📚 Grade: {grade.name}")

                # Test subjects
                subjects = await db_service.get_subjects_by_grade(grade.id)
                print(f"📖 Found {len(subjects)} subjects for {grade.name}")

                if subjects:
                    subject = subjects[0]
                    print(f"📖 Subject: {subject.name}")

                    # Test books
                    books = await db_service.get_books_by_subject(subject.id)
                    print(f"📕 Found {len(books)} books for {subject.name}")

        print("✅ Enhanced database integration test completed!")

    except Exception as e:
        print(f"❌ Enhanced database test failed: {e}")
        raise