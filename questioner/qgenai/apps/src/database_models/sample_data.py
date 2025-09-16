"""
Sample data initialization for QGenAI enhanced database schema.
Creates sample educational structure with boards, grades, subjects, books, and chapters.
"""

from sqlalchemy.orm import Session
from database_models.enhanced_models import (
    Board, Grade, Subject, Book, Chapter, Topic,
    DifficultyLevel, SystemConfiguration
)

def create_sample_data(db_session: Session):
    """Create sample educational data structure."""

    # Create Boards
    cbse = Board(
        name="Central Board of Secondary Education",
        code="CBSE",
        description="National board of education in India",
        country="India"
    )

    icse = Board(
        name="Indian Certificate of Secondary Education",
        code="ICSE",
        description="Private board of school education in India",
        country="India"
    )

    state_board = Board(
        name="State Board",
        code="STATE",
        description="Various state education boards in India",
        country="India"
    )

    db_session.add_all([cbse, icse, state_board])
    db_session.commit()

    # Create Grades for CBSE
    grades_cbse = []
    for level in range(1, 13):  # Classes 1-12
        grade = Grade(
            level=level,
            name=f"Class {level}",
            board_id=cbse.id,
            age_range=f"{level+5}-{level+6} years"
        )
        grades_cbse.append(grade)

    db_session.add_all(grades_cbse)
    db_session.commit()

    # Get specific grades for subject creation
    class_9 = next(g for g in grades_cbse if g.level == 9)
    class_10 = next(g for g in grades_cbse if g.level == 10)
    class_11 = next(g for g in grades_cbse if g.level == 11)
    class_12 = next(g for g in grades_cbse if g.level == 12)

    # Create Subjects for Class 10
    subjects_10 = [
        Subject(
            name="Mathematics",
            code="MATH",
            grade_id=class_10.id,
            description="Standard Mathematics covering algebra, geometry, trigonometry",
            is_core=True,
            max_marks=80,
            exam_duration=180
        ),
        Subject(
            name="Science",
            code="SCI",
            grade_id=class_10.id,
            description="Combined science including Physics, Chemistry, Biology",
            is_core=True,
            max_marks=80,
            exam_duration=180
        ),
        Subject(
            name="Social Science",
            code="SST",
            grade_id=class_10.id,
            description="History, Geography, Political Science, Economics",
            is_core=True,
            max_marks=80,
            exam_duration=180
        ),
        Subject(
            name="English",
            code="ENG",
            grade_id=class_10.id,
            description="English language and literature",
            is_core=True,
            max_marks=80,
            exam_duration=180
        ),
        Subject(
            name="Hindi",
            code="HIN",
            grade_id=class_10.id,
            description="Hindi language and literature",
            is_core=True,
            max_marks=80,
            exam_duration=180
        )
    ]

    # Create Subjects for Class 11 (Science Stream)
    subjects_11 = [
        Subject(
            name="Physics",
            code="PHY",
            grade_id=class_11.id,
            description="Classical mechanics, thermodynamics, waves, electricity",
            is_core=True,
            max_marks=70,
            exam_duration=180
        ),
        Subject(
            name="Chemistry",
            code="CHEM",
            grade_id=class_11.id,
            description="Organic, inorganic and physical chemistry",
            is_core=True,
            max_marks=70,
            exam_duration=180
        ),
        Subject(
            name="Biology",
            code="BIO",
            grade_id=class_11.id,
            description="Cell biology, genetics, ecology, human physiology",
            is_core=True,
            max_marks=70,
            exam_duration=180
        ),
        Subject(
            name="Mathematics",
            code="MATH",
            grade_id=class_11.id,
            description="Advanced mathematics including calculus, statistics",
            is_core=True,
            max_marks=80,
            exam_duration=180
        ),
        Subject(
            name="English",
            code="ENG",
            grade_id=class_11.id,
            description="English core for science stream",
            is_core=True,
            max_marks=80,
            exam_duration=180
        )
    ]

    db_session.add_all(subjects_10 + subjects_11)
    db_session.commit()

    # Create Books for Class 10 Science
    science_10 = next(s for s in subjects_10 if s.code == "SCI")
    science_books = [
        Book(
            title="Science Textbook for Class X",
            publisher="NCERT",
            isbn="978-81-7450-XXX-X",
            subject_id=science_10.id,
            publication_year=2023,
            edition="Latest Edition",
            is_prescribed=True,
            description="Official NCERT textbook for Class 10 Science",
            total_chapters=16
        )
    ]

    # Create Books for Class 11 Biology
    biology_11 = next(s for s in subjects_11 if s.code == "BIO")
    biology_books = [
        Book(
            title="Biology Textbook for Class XI",
            publisher="NCERT",
            isbn="978-81-7450-YYY-Y",
            subject_id=biology_11.id,
            publication_year=2023,
            edition="Latest Edition",
            is_prescribed=True,
            description="Official NCERT textbook for Class 11 Biology",
            total_chapters=22
        )
    ]

    db_session.add_all(science_books + biology_books)
    db_session.commit()

    # Create Chapters for Class 10 Science
    science_book = science_books[0]
    science_chapters = [
        Chapter(
            title="Light - Reflection and Refraction",
            chapter_number=10,
            book_id=science_book.id,
            description="Study of light behavior, mirrors, and lenses",
            learning_objectives=["Understand reflection", "Learn refraction laws", "Study lens applications"],
            key_concepts=["reflection", "refraction", "mirrors", "lenses", "focal length"],
            difficulty_level=DifficultyLevel.MEDIUM,
            estimated_teaching_hours=12,
            page_start=168,
            page_end=204
        ),
        Chapter(
            title="The Human Eye and the Colourful World",
            chapter_number=11,
            book_id=science_book.id,
            description="Structure and functioning of human eye, vision defects",
            learning_objectives=["Understand eye structure", "Learn about vision defects", "Study atmospheric phenomena"],
            key_concepts=["human eye", "myopia", "hypermetropia", "dispersion", "scattering"],
            difficulty_level=DifficultyLevel.MEDIUM,
            estimated_teaching_hours=10,
            page_start=205,
            page_end=235
        ),
        Chapter(
            title="Electricity",
            chapter_number=12,
            book_id=science_book.id,
            description="Electric current, potential difference, resistance",
            learning_objectives=["Understand electric current", "Learn Ohm's law", "Study electrical power"],
            key_concepts=["current", "voltage", "resistance", "power", "energy"],
            difficulty_level=DifficultyLevel.HARD,
            estimated_teaching_hours=15,
            page_start=236,
            page_end=280
        )
    ]

    # Create Chapters for Class 11 Biology
    biology_book = biology_books[0]
    biology_chapters = [
        Chapter(
            title="The Living World",
            chapter_number=1,
            book_id=biology_book.id,
            description="Introduction to biology and characteristics of living organisms",
            learning_objectives=["Define life", "Understand biodiversity", "Learn classification basics"],
            key_concepts=["living organisms", "biodiversity", "taxonomy", "systematics"],
            difficulty_level=DifficultyLevel.EASY,
            estimated_teaching_hours=8,
            page_start=1,
            page_end=15
        ),
        Chapter(
            title="Biological Classification",
            chapter_number=2,
            book_id=biology_book.id,
            description="Systems of classification of organisms",
            learning_objectives=["Understand taxonomic hierarchy", "Learn about kingdoms", "Study nomenclature"],
            key_concepts=["taxonomy", "binomial nomenclature", "five kingdoms", "classification"],
            difficulty_level=DifficultyLevel.MEDIUM,
            estimated_teaching_hours=10,
            page_start=16,
            page_end=35
        ),
        Chapter(
            title="Plant Kingdom",
            chapter_number=3,
            book_id=biology_book.id,
            description="Classification and characteristics of plant kingdom",
            learning_objectives=["Study plant groups", "Understand alternation of generation", "Learn plant evolution"],
            key_concepts=["algae", "bryophytes", "pteridophytes", "gymnosperms", "angiosperms"],
            difficulty_level=DifficultyLevel.HARD,
            estimated_teaching_hours=12,
            page_start=36,
            page_end=65
        )
    ]

    db_session.add_all(science_chapters + biology_chapters)
    db_session.commit()

    # Create Topics for some chapters
    light_chapter = science_chapters[0]  # Light chapter
    light_topics = [
        Topic(
            title="Reflection of Light",
            chapter_id=light_chapter.id,
            description="Laws of reflection, types of mirrors",
            order_sequence=1,
            estimated_time=45,
            key_points=["Angle of incidence = Angle of reflection", "Virtual vs real images"],
            examples=["Plane mirror", "Concave mirror", "Convex mirror"],
            formulas=["Mirror formula: 1/f = 1/v + 1/u"]
        ),
        Topic(
            title="Refraction of Light",
            chapter_id=light_chapter.id,
            description="Laws of refraction, refractive index",
            order_sequence=2,
            estimated_time=45,
            key_points=["Snell's law", "Critical angle", "Total internal reflection"],
            examples=["Glass slab", "Prism", "Water droplet"],
            formulas=["n = sin i / sin r", "n1 sin θ1 = n2 sin θ2"]
        ),
        Topic(
            title="Lenses",
            chapter_id=light_chapter.id,
            description="Types of lenses and their applications",
            order_sequence=3,
            estimated_time=60,
            key_points=["Convex vs concave lenses", "Image formation", "Lens formula"],
            examples=["Reading glasses", "Camera lens", "Microscope"],
            formulas=["1/f = 1/v - 1/u", "Power P = 1/f"]
        )
    ]

    db_session.add_all(light_topics)
    db_session.commit()

    # Create System Configurations
    configurations = [
        SystemConfiguration(
            key="ai_model_default",
            value="gpt-4",
            data_type="string",
            description="Default AI model for question generation",
            category="ai"
        ),
        SystemConfiguration(
            key="max_questions_per_job",
            value="50",
            data_type="integer",
            description="Maximum questions that can be generated in a single job",
            category="limits"
        ),
        SystemConfiguration(
            key="supported_file_types",
            value='["pdf", "docx", "txt"]',
            data_type="json",
            description="List of supported file types for upload",
            category="upload"
        ),
        SystemConfiguration(
            key="max_file_size_mb",
            value="10",
            data_type="integer",
            description="Maximum file size for upload in megabytes",
            category="upload"
        ),
        SystemConfiguration(
            key="enable_analytics",
            value="true",
            data_type="boolean",
            description="Enable system analytics and logging",
            category="system"
        )
    ]

    db_session.add_all(configurations)
    db_session.commit()

def initialize_enhanced_database(db_session: Session):
    """Initialize the enhanced database with sample data."""
    try:
        # Check if data already exists
        existing_boards = db_session.query(Board).count()
        if existing_boards > 0:
            print("Sample data already exists, skipping initialization")
            return

        print("Creating sample educational data...")
        create_sample_data(db_session)
        print("Sample data created successfully!")

    except Exception as e:
        print(f"Error creating sample data: {e}")
        db_session.rollback()
        raise