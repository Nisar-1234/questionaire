"""
Enhanced subject-specific extraction schemas for QGenAI application.
Defines Pydantic schemas tailored for different academic subjects with detailed extraction capabilities.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Union, Any
from enum import Enum
from datetime import datetime

# Common enums
class DifficultyLevel(str, Enum):
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"

class BloomLevel(str, Enum):
    REMEMBER = "Remember"
    UNDERSTAND = "Understand"
    APPLY = "Apply"
    ANALYZE = "Analyze"
    EVALUATE = "Evaluate"
    CREATE = "Create"

class QuestionType(str, Enum):
    MCQ = "MCQ"
    SHORT_ANSWER = "Short Answer"
    LONG_ANSWER = "Long Answer"
    NUMERICAL = "Numerical"
    FILL_BLANKS = "Fill in Blanks"
    TRUE_FALSE = "True/False"
    DIAGRAM = "Diagram"
    EXPERIMENT = "Experiment"

# Base question schema
class BaseQuestionSchema(BaseModel):
    question: str = Field(..., description="The question text")
    question_type: QuestionType = Field(..., description="Type of question")
    correct_answer: str = Field(..., description="Correct answer")
    explanation: Optional[str] = Field(None, description="Detailed explanation")
    difficulty: DifficultyLevel = Field(DifficultyLevel.MEDIUM, description="Question difficulty")
    bloom_level: BloomLevel = Field(BloomLevel.REMEMBER, description="Bloom's taxonomy level")
    marks: int = Field(1, ge=1, le=10, description="Marks allocated")
    time_allocation: int = Field(60, ge=30, le=600, description="Time in seconds")
    hints: Optional[List[str]] = Field(None, description="Hints for solving")
    keywords: Optional[List[str]] = Field(None, description="Key terms/concepts")

# Mathematics-specific schemas
class MathematicsQuestionSchema(BaseQuestionSchema):
    """Schema for mathematics questions with formulas and calculations."""

    formulas_used: Optional[List[str]] = Field(None, description="Mathematical formulas used")
    calculation_steps: Optional[List[str]] = Field(None, description="Step-by-step calculation")
    units: Optional[str] = Field(None, description="Units of measurement")
    graph_required: bool = Field(False, description="Whether question requires graph/diagram")
    chapter: Optional[str] = Field(None, description="Chapter/topic")

    class Config:
        schema_extra = {
            "example": {
                "question": "Find the area of a circle with radius 7 cm",
                "question_type": "Numerical",
                "correct_answer": "154 cm²",
                "explanation": "Using formula A = πr², A = π × 7² = π × 49 = 154 cm²",
                "difficulty": "Medium",
                "bloom_level": "Apply",
                "marks": 3,
                "time_allocation": 180,
                "formulas_used": ["A = πr²"],
                "calculation_steps": ["Given r = 7 cm", "A = π × r²", "A = π × 7²", "A = 22/7 × 49", "A = 154 cm²"],
                "units": "cm²",
                "chapter": "Areas related to Circles"
            }
        }

# Physics-specific schemas
class PhysicsQuestionSchema(BaseQuestionSchema):
    """Schema for physics questions with formulas, units, and experiments."""

    formulas_used: Optional[List[str]] = Field(None, description="Physics formulas used")
    units: Optional[str] = Field(None, description="SI units")
    physical_quantities: Optional[List[str]] = Field(None, description="Physical quantities involved")
    laws_principles: Optional[List[str]] = Field(None, description="Physical laws/principles")
    experiment_related: bool = Field(False, description="Related to practical experiment")
    diagram_required: bool = Field(False, description="Requires diagram/circuit")
    numerical_values: Optional[Dict[str, Union[float, str]]] = Field(None, description="Given numerical data")

    class Config:
        schema_extra = {
            "example": {
                "question": "Calculate the force required to give a mass of 5 kg an acceleration of 2 m/s²",
                "question_type": "Numerical",
                "correct_answer": "10 N",
                "explanation": "Using Newton's second law: F = ma = 5 kg × 2 m/s² = 10 N",
                "difficulty": "Medium",
                "bloom_level": "Apply",
                "marks": 3,
                "formulas_used": ["F = ma"],
                "units": "Newton (N)",
                "physical_quantities": ["Force", "Mass", "Acceleration"],
                "laws_principles": ["Newton's Second Law"],
                "numerical_values": {"mass": 5, "acceleration": 2}
            }
        }

# Chemistry-specific schemas
class ChemistryQuestionSchema(BaseQuestionSchema):
    """Schema for chemistry questions with chemical equations and reactions."""

    chemical_equations: Optional[List[str]] = Field(None, description="Chemical equations involved")
    molecular_formulas: Optional[List[str]] = Field(None, description="Molecular formulas")
    reaction_type: Optional[str] = Field(None, description="Type of chemical reaction")
    compounds_involved: Optional[List[str]] = Field(None, description="Chemical compounds")
    periodic_elements: Optional[List[str]] = Field(None, description="Elements from periodic table")
    molecular_mass: Optional[float] = Field(None, description="Molecular mass if applicable")
    balancing_required: bool = Field(False, description="Requires equation balancing")

    class Config:
        schema_extra = {
            "example": {
                "question": "Balance the chemical equation: H₂ + O₂ → H₂O",
                "question_type": "Short Answer",
                "correct_answer": "2H₂ + O₂ → 2H₂O",
                "explanation": "To balance, we need 2 molecules of H₂ and 1 molecule of O₂ to form 2 molecules of H₂O",
                "difficulty": "Medium",
                "bloom_level": "Apply",
                "marks": 2,
                "chemical_equations": ["2H₂ + O₂ → 2H₂O"],
                "molecular_formulas": ["H₂", "O₂", "H₂O"],
                "reaction_type": "Combination reaction",
                "compounds_involved": ["Hydrogen", "Oxygen", "Water"],
                "balancing_required": True
            }
        }

# Biology-specific schemas
class BiologyQuestionSchema(BaseQuestionSchema):
    """Schema for biology questions with organisms, processes, and systems."""

    biological_processes: Optional[List[str]] = Field(None, description="Biological processes")
    organisms: Optional[List[str]] = Field(None, description="Organisms mentioned")
    body_systems: Optional[List[str]] = Field(None, description="Body systems involved")
    scientific_names: Optional[List[str]] = Field(None, description="Scientific names")
    classification_level: Optional[str] = Field(None, description="Taxonomic classification")
    diagram_labels: Optional[List[str]] = Field(None, description="Diagram parts to label")
    life_processes: Optional[List[str]] = Field(None, description="Life processes involved")

    class Config:
        schema_extra = {
            "example": {
                "question": "What is the function of mitochondria in a cell?",
                "question_type": "Short Answer",
                "correct_answer": "Mitochondria produce ATP (energy) for cellular activities",
                "explanation": "Mitochondria are called powerhouse of cell as they generate ATP through cellular respiration",
                "difficulty": "Easy",
                "bloom_level": "Remember",
                "marks": 2,
                "biological_processes": ["Cellular respiration", "ATP production"],
                "body_systems": ["Cellular system"],
                "life_processes": ["Respiration"]
            }
        }

# Combined extraction schema
class SubjectSpecificExtraction(BaseModel):
    """Combined schema for subject-specific question extraction."""

    document_id: str = Field(..., description="Source document ID")
    subject: str = Field(..., description="Academic subject")
    grade_level: Optional[str] = Field(None, description="Grade/class level")
    chapter: Optional[str] = Field(None, description="Chapter name")

    # Subject-specific questions
    mathematics_questions: Optional[List[MathematicsQuestionSchema]] = None
    physics_questions: Optional[List[PhysicsQuestionSchema]] = None
    chemistry_questions: Optional[List[ChemistryQuestionSchema]] = None
    biology_questions: Optional[List[BiologyQuestionSchema]] = None

    extraction_metadata: Dict[str, Any] = Field(default_factory=dict, description="Extraction metadata")
    created_at: datetime = Field(default_factory=datetime.now)

    @validator('subject')
    def validate_subject(cls, v):
        valid_subjects = ['Mathematics', 'Physics', 'Chemistry', 'Biology']
        if v not in valid_subjects:
            raise ValueError(f'Subject must be one of {valid_subjects}')
        return v

    def get_questions_for_subject(self) -> Optional[List[BaseQuestionSchema]]:
        """Get questions for the specified subject."""
        subject_mapping = {
            'Mathematics': self.mathematics_questions,
            'Physics': self.physics_questions,
            'Chemistry': self.chemistry_questions,
            'Biology': self.biology_questions
        }
        return subject_mapping.get(self.subject)

    def get_total_questions(self) -> int:
        """Get total number of questions across all subjects."""
        total = 0
        for questions in [
            self.mathematics_questions, self.physics_questions,
            self.chemistry_questions, self.biology_questions
        ]:
            if questions:
                total += len(questions)
        return total

# Question generation request with subject-specific options
class SubjectSpecificGenerationRequest(BaseModel):
    """Request schema for subject-specific question generation."""

    document_id: str = Field(..., description="Document ID to generate from")
    subject: str = Field(..., description="Subject name")
    grade_level: Optional[str] = Field(None, description="Grade/class level")
    chapter: Optional[str] = Field(None, description="Specific chapter")

    # Generation parameters
    num_questions: int = Field(10, ge=1, le=50, description="Number of questions to generate")
    question_types: List[QuestionType] = Field(default=[QuestionType.MCQ], description="Types of questions")
    difficulty_distribution: Dict[DifficultyLevel, int] = Field(
        default={DifficultyLevel.EASY: 3, DifficultyLevel.MEDIUM: 4, DifficultyLevel.HARD: 3},
        description="Distribution of difficulty levels"
    )
    bloom_distribution: Dict[BloomLevel, int] = Field(
        default={
            BloomLevel.REMEMBER: 2, BloomLevel.UNDERSTAND: 3, BloomLevel.APPLY: 3,
            BloomLevel.ANALYZE: 1, BloomLevel.EVALUATE: 1, BloomLevel.CREATE: 0
        },
        description="Distribution of Bloom's taxonomy levels"
    )

    # Subject-specific options
    include_formulas: bool = Field(True, description="Include mathematical/scientific formulas")
    include_diagrams: bool = Field(False, description="Include diagram-based questions")
    include_experiments: bool = Field(False, description="Include experiment-related questions")
    focus_topics: Optional[List[str]] = Field(None, description="Specific topics to focus on")

    class Config:
        schema_extra = {
            "example": {
                "document_id": "doc123",
                "subject": "Physics",
                "grade_level": "Class 12",
                "chapter": "Wave Optics",
                "num_questions": 10,
                "question_types": ["MCQ", "Numerical", "Short Answer"],
                "difficulty_distribution": {"Easy": 3, "Medium": 4, "Hard": 3},
                "include_formulas": True,
                "include_diagrams": True,
                "focus_topics": ["Interference", "Diffraction", "Polarization"]
            }
        }

# Subject-specific analysis schema
class SubjectAnalysisResult(BaseModel):
    """Schema for subject-specific content analysis results."""

    document_id: str = Field(..., description="Source document ID")
    subject: str = Field(..., description="Identified subject")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Subject identification confidence")

    # Content analysis
    identified_topics: List[str] = Field(default_factory=list, description="Topics found in document")
    complexity_level: str = Field(..., description="Overall complexity level")
    suggested_grade_levels: List[str] = Field(default_factory=list, description="Suggested grade levels")

    # Subject-specific analysis
    key_concepts: List[str] = Field(default_factory=list, description="Key concepts identified")
    formulas_found: Optional[List[str]] = Field(None, description="Mathematical/scientific formulas")
    diagrams_present: bool = Field(False, description="Whether diagrams are present")
    experiments_mentioned: bool = Field(False, description="Whether experiments are mentioned")

    # Question generation potential
    question_generation_potential: Dict[QuestionType, int] = Field(
        default_factory=dict,
        description="Estimated questions by type"
    )
    estimated_difficulty_distribution: Dict[DifficultyLevel, float] = Field(
        default_factory=dict,
        description="Estimated difficulty distribution"
    )

    analysis_timestamp: datetime = Field(default_factory=datetime.now)

class ExtractionConfiguration(BaseModel):
    """Configuration for subject-specific extraction."""

    subject: str = Field(..., description="Target subject")
    focus_on_formulas: bool = Field(True, description="Focus on extracting formulas")
    extract_diagrams: bool = Field(False, description="Extract diagram information")
    identify_experiments: bool = Field(False, description="Identify experimental procedures")
    complexity_analysis: bool = Field(True, description="Perform complexity analysis")

    # Question generation preferences
    preferred_question_types: List[QuestionType] = Field(
        default=[QuestionType.MCQ, QuestionType.SHORT_ANSWER],
        description="Preferred question types for this subject"
    )
    target_difficulty_levels: List[DifficultyLevel] = Field(
        default=[DifficultyLevel.EASY, DifficultyLevel.MEDIUM],
        description="Target difficulty levels"
    )

    # Advanced options
    use_subject_specific_prompts: bool = Field(True, description="Use subject-specific AI prompts")
    cross_reference_curriculum: bool = Field(True, description="Cross-reference with curriculum standards")

    class Config:
        schema_extra = {
            "example": {
                "subject": "Physics",
                "focus_on_formulas": True,
                "extract_diagrams": True,
                "identify_experiments": True,
                "preferred_question_types": ["MCQ", "Numerical", "Short Answer"],
                "target_difficulty_levels": ["Easy", "Medium", "Hard"],
                "use_subject_specific_prompts": True
            }
        }