"""
Database connection configuration for QGenAI application.

This module provides async SQLAlchemy setup with session management
and database utility functions.
"""

from typing import AsyncGenerator

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
)
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func

from utils.config_service import get_settings

# Global engine and session maker will be initialized lazily
engine: AsyncEngine = None
AsyncSessionLocal = None


def _get_engine() -> AsyncEngine:
    """Get or create the database engine."""
    global engine
    if engine is None:
        settings = get_settings()
        engine = create_async_engine(
            settings.DATABASE_URL or "sqlite+aiosqlite:///:memory:",
            future=True,
            echo=False,
            pool_pre_ping=True,
        )
    return engine


def _get_session_maker() -> async_sessionmaker:
    """Get or create the session maker."""
    global AsyncSessionLocal
    if AsyncSessionLocal is None:
        AsyncSessionLocal = async_sessionmaker(
            _get_engine(),
            expire_on_commit=False,
            class_=AsyncSession,
        )
    return AsyncSessionLocal


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency function to get database session.

    Yields:
        AsyncSession: Database session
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

# Create declarative base for models
Base = declarative_base()


# SQLAlchemy Models
class Grade(Base):
    """Grade model representing academic grades/classes."""

    __tablename__ = 'grades'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    code = Column(String(20), unique=True, nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    books = relationship("Book", back_populates="grade")

    def __repr__(self):
        return f"<Grade(id={self.id}, name='{self.name}', code='{self.code}')>"


class Subject(Base):
    """Subject model representing academic subjects."""

    __tablename__ = 'subjects'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True)
    code = Column(String(50), unique=True, nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    books = relationship("Book", back_populates="subject")

    def __repr__(self):
        return f"<Subject(id={self.id}, name='{self.name}', code='{self.code}')>"


class Book(Base):
    """Book model representing textbooks."""

    __tablename__ = 'books'

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    isbn = Column(String(13), unique=True, nullable=True)
    description = Column(Text, nullable=True)
    cover_image = Column(String(100), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Foreign Keys
    grade_id = Column(Integer, ForeignKey('grades.id'), nullable=False)
    subject_id = Column(Integer, ForeignKey('subjects.id'), nullable=False)
    # Note: board_id and publication_id are omitted as those tables are not provided
    # board_id = Column(BigInteger, ForeignKey('boards.id'), nullable=False)
    # publication_id = Column(BigInteger, ForeignKey('publications.id'), nullable=False)

    # Relationships
    grade = relationship("Grade", back_populates="books")
    subject = relationship("Subject", back_populates="books")
    chapters = relationship("Chapter", back_populates="book", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Book(id={self.id}, title='{self.title}', isbn='{self.isbn}')>"


class Chapter(Base):
    """Chapter model representing book chapters."""

    __tablename__ = 'chapters'

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    number = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Foreign Keys
    book_id = Column(Integer, ForeignKey('books.id'), nullable=False)

    # Relationships
    book = relationship("Book", back_populates="chapters")

    # Constraints
    __table_args__ = (
        CheckConstraint('number >= 0', name='chapters_number_check'),
    )

    def __repr__(self):
        return f"<Chapter(id={self.id}, title='{self.title}', number={self.number})>"


class FileMetadata(Base):
    """File metadata model for uploaded files."""

    __tablename__ = 'file_metadata'

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_name = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=False)
    file_type = Column(String(100), nullable=True)
    storage_path = Column(String(500), nullable=False)
    artifact_path = Column(String(500), nullable=False)

    # Educational context
    board = Column(String(50), nullable=True, default="CBSE")
    grade_name = Column(String(50), nullable=False)
    subject_name = Column(String(100), nullable=False)
    chapter_name = Column(String(255), nullable=False)

    # Foreign key relationships
    chapter_id = Column(Integer, ForeignKey('chapters.id'), nullable=True)

    # Status and metadata
    upload_status = Column(String(50), nullable=False, default="uploaded")
    processing_status = Column(String(50), nullable=False, default="pending")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    chapter = relationship("Chapter", backref="uploaded_files")

    def __repr__(self):
        return f"<FileMetadata(id={self.id}, file_name='{self.file_name}', size={self.file_size})>"


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Database dependency for FastAPI.

    Yields:
        AsyncSession: Database session instance

    Usage:
        @app.get("/")
        async def read_root(db: AsyncSession = Depends(get_db)):
            ...
    """
    session_maker = _get_session_maker()
    async with session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


async def create_dev_tables() -> None:
    """
    Create all database tables for development.

    This function creates all tables defined in models using the Base metadata.
    Should be called during application startup in development mode.
    """
    engine = _get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_dev_tables() -> None:
    """
    Drop all database tables for cleanup.

    This function drops all tables defined in models using the Base metadata.
    Useful for testing and development cleanup.
    """
    engine = _get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def dispose_engine() -> None:
    """
    Dispose of the database engine.

    Should be called during application shutdown to properly close
    all database connections.
    """
    engine = _get_engine()
    await engine.dispose()


# Test Functions for Dummy Data
async def insert_dummy_data() -> None:
    """
    Insert dummy data for testing purposes.

    This function creates sample grades, subjects, books, and chapters
    to test the database models and relationships.
    """
    session_maker = _get_session_maker()
    async with session_maker() as session:
        try:
            # Create sample grades
            grade_10 = Grade(
                name="Class 10",
                code="CL10",
                description="Secondary School Certificate",
                is_active=True
            )
            grade_12 = Grade(
                name="Class 12",
                code="CL12",
                description="Higher Secondary Certificate",
                is_active=True
            )

            session.add_all([grade_10, grade_12])
            await session.flush()  # Flush to get IDs

            # Create sample subjects
            physics = Subject(
                name="Physics",
                code="PHY",
                description="Natural science that studies matter and its motion",
                is_active=True
            )
            mathematics = Subject(
                name="Mathematics",
                code="MATH",
                description="Study of numbers, shapes, and patterns",
                is_active=True
            )
            chemistry = Subject(
                name="Chemistry",
                code="CHEM",
                description="Science of atoms and molecules",
                is_active=True
            )

            session.add_all([physics, mathematics, chemistry])
            await session.flush()  # Flush to get IDs

            # Create sample books
            physics_book = Book(
                title="Modern Physics for Class 12",
                isbn="9781234567890",
                description="Comprehensive physics textbook for higher secondary",
                grade_id=grade_12.id,
                subject_id=physics.id,
                is_active=True
            )

            math_book = Book(
                title="Advanced Mathematics Class 10",
                isbn="9781234567891",
                description="Mathematics textbook for secondary school",
                grade_id=grade_10.id,
                subject_id=mathematics.id,
                is_active=True
            )

            session.add_all([physics_book, math_book])
            await session.flush()  # Flush to get IDs

            # Create sample chapters
            chapters = [
                Chapter(
                    title="Wave Optics",
                    number=1,
                    description="Study of light as electromagnetic waves",
                    book_id=physics_book.id,
                    is_active=True
                ),
                Chapter(
                    title="Modern Physics",
                    number=2,
                    description="Quantum mechanics and relativity",
                    book_id=physics_book.id,
                    is_active=True
                ),
                Chapter(
                    title="Quadratic Equations",
                    number=1,
                    description="Solving second-degree polynomial equations",
                    book_id=math_book.id,
                    is_active=True
                ),
                Chapter(
                    title="Probability",
                    number=2,
                    description="Mathematical study of randomness",
                    book_id=math_book.id,
                    is_active=True
                )
            ]

            session.add_all(chapters)
            await session.commit()

            print("✅ Dummy data inserted successfully!")

        except Exception as e:
            await session.rollback()
            print(f"❌ Error inserting dummy data: {e}")
            raise


async def fetch_dummy_data() -> None:
    """
    Fetch and display dummy data to test the database models.

    This function retrieves the inserted data and demonstrates
    the relationships between models.
    """
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    session_maker = _get_session_maker()
    async with session_maker() as session:
        try:
            print("\n📚 Fetching Grades:")
            result = await session.execute(select(Grade).where(Grade.is_active))
            grades = result.scalars().all()
            for grade in grades:
                print(f"  - {grade}")

            print("\n📖 Fetching Subjects:")
            result = await session.execute(select(Subject).where(Subject.is_active))
            subjects = result.scalars().all()
            for subject in subjects:
                print(f"  - {subject}")

            print("\n📕 Fetching Books with Relationships:")
            result = await session.execute(
                select(Book)
                .options(
                    selectinload(Book.grade),
                    selectinload(Book.subject),
                    selectinload(Book.chapters)
                )
                .where(Book.is_active)
            )
            books = result.scalars().all()

            for book in books:
                print(f"  - {book}")
                print(f"    Grade: {book.grade.name}")
                print(f"    Subject: {book.subject.name}")
                print(f"    Chapters: {len(book.chapters)}")
                for chapter in book.chapters:
                    print(f"      * Chapter {chapter.number}: {chapter.title}")

            print("\n📄 Fetching Chapters:")
            result = await session.execute(
                select(Chapter)
                .options(selectinload(Chapter.book))
                .where(Chapter.is_active)
            )
            chapters = result.scalars().all()
            for chapter in chapters:
                print(f"  - {chapter} (Book: {chapter.book.title})")

            print("\n✅ Data fetched successfully!")

        except Exception as e:
            print(f"❌ Error fetching dummy data: {e}")
            raise


async def test_database_models() -> None:
    """
    Test the database models by creating tables, inserting dummy data,
    and fetching the data to verify relationships work correctly.
    """
    try:
        print("🔄 Creating database tables...")
        await create_dev_tables()
        print("✅ Tables created successfully!")

        print("\n🔄 Inserting dummy data...")
        await insert_dummy_data()

        print("\n🔄 Fetching dummy data...")
        await fetch_dummy_data()

        print("\n🎉 Database model test completed successfully!")

    except Exception as e:
        print(f"❌ Database model test failed: {e}")
        raise
    finally:
        await dispose_engine()