"""
Question generation prompts for different question types and taxonomy levels.

This module contains prompt templates for generating educational questions
using AI models with specific instructions for different question types
and Bloom's taxonomy levels.
"""

from typing import Dict, List
from schemas.question_schemas import TaxonomyLevel, QuestionType


# Base prompt template
BASE_PROMPT = """You are an expert educational content creator specializing in generating high-quality questions for students.

Context Information:
{context}

Subject: {subject}
Grade Level: {grade}
Chapter: {chapter}

Your task is to generate {num_questions} {question_type} questions at the {taxonomy_level} level of Bloom's taxonomy.

Requirements:
1. Questions must be directly related to the provided context
2. Questions should be appropriate for the specified grade level
3. Each question must align with the {taxonomy_level} cognitive level
4. Provide clear, accurate answers
5. For multiple choice questions, include 4 options with only one correct answer
6. Include brief explanations for answers where appropriate

"""

# Taxonomy level specific instructions
TAXONOMY_INSTRUCTIONS = {
    TaxonomyLevel.REMEMBER: """
Focus on recall of facts, terms, basic concepts, and answers.
Use question words like: What, Who, When, Where, List, Name, Define, Identify
Example: "What is the definition of photosynthesis?"
""",

    TaxonomyLevel.UNDERSTAND: """
Focus on demonstrating understanding by organizing, comparing, translating, interpreting, giving descriptions, and stating main ideas.
Use question words like: Explain, Describe, Compare, Contrast, Summarize, Interpret
Example: "Explain how photosynthesis converts sunlight into energy."
""",

    TaxonomyLevel.APPLY: """
Focus on using information in new situations by applying acquired knowledge, facts, techniques and rules.
Use question words like: Apply, Calculate, Solve, Use, Demonstrate, Show
Example: "Calculate the rate of photosynthesis given specific light conditions."
""",

    TaxonomyLevel.ANALYZE: """
Focus on examining and breaking information into parts by identifying motives or causes, making inferences, and finding evidence to support generalizations.
Use question words like: Analyze, Examine, Compare, Contrast, Investigate, Categorize
Example: "Analyze the factors that affect the rate of photosynthesis."
""",

    TaxonomyLevel.EVALUATE: """
Focus on presenting and defending opinions by making judgments about information, validity of ideas, or quality of work based on criteria.
Use question words like: Evaluate, Judge, Criticize, Assess, Justify, Argue
Example: "Evaluate the effectiveness of different methods to increase crop photosynthesis."
""",

    TaxonomyLevel.CREATE: """
Focus on compiling information together in a different way by combining elements in a new pattern or proposing alternative solutions.
Use question words like: Create, Design, Develop, Compose, Plan, Construct
Example: "Design an experiment to test factors affecting photosynthesis rate."
"""
}

# Question type specific instructions
QUESTION_TYPE_INSTRUCTIONS = {
    QuestionType.MULTIPLE_CHOICE: """
Generate multiple choice questions with exactly 4 options (A, B, C, D).
- Only one option should be correct
- Distractors should be plausible but clearly incorrect
- Avoid "all of the above" or "none of the above" options
- Include brief explanation for the correct answer

Format:
Question: [Question text]
A) [Option 1]
B) [Option 2]
C) [Option 3]
D) [Option 4]
Correct Answer: [Letter]
Explanation: [Brief explanation]
""",

    QuestionType.SHORT_ANSWER: """
Generate short answer questions that can be answered in 2-3 sentences.
- Questions should have clear, specific answers
- Avoid questions that are too broad or subjective
- Include expected answer length guidance
- Provide sample answer

Format:
Question: [Question text]
Expected Answer: [2-3 sentence sample answer]
Key Points: [Main points that should be covered]
""",

    QuestionType.LONG_ANSWER: """
Generate comprehensive questions requiring detailed explanations.
- Questions should encourage critical thinking and detailed analysis
- Include multiple sub-components when appropriate
- Provide detailed marking criteria

Format:
Question: [Question text]
Marking Criteria:
- Point 1: [Expected content and marks]
- Point 2: [Expected content and marks]
- Point 3: [Expected content and marks]
Total Marks: [X marks]
""",

    QuestionType.TRUE_FALSE: """
Generate true/false questions with justification requirements.
- Statements should be clearly true or false, not ambiguous
- Include "Justify your answer" requirement
- Provide explanation for the correct answer

Format:
Statement: [True/False statement]
Answer: True/False
Justification: [Explanation of why the statement is true or false]
""",

    QuestionType.FILL_IN_BLANK: """
Generate fill-in-the-blank questions with meaningful gaps.
- Blanks should test key concepts, not trivial details
- Provide context clues where appropriate
- Include alternative acceptable answers if applicable

Format:
Question: [Text with ______ blanks]
Answer(s): [Correct word/phrase(s)]
Context: [Additional information if needed]
""",

    QuestionType.NUMERICAL: """
Generate numerical problems with step-by-step solutions.
- Include all necessary data and constants
- Problems should have clear, calculable answers
- Provide complete solution steps

Format:
Problem: [Problem statement with given data]
Solution:
Step 1: [First calculation step]
Step 2: [Second calculation step]
...
Final Answer: [Numerical result with units]
"""
}

def get_question_generation_prompt(
    context: str,
    subject: str = "General",
    grade: str = "Grade 10",
    chapter: str = "Unknown Chapter",
    taxonomy_level: TaxonomyLevel = TaxonomyLevel.UNDERSTAND,
    question_type: QuestionType = QuestionType.MULTIPLE_CHOICE,
    num_questions: int = 5
) -> str:
    """
    Generate a complete prompt for question generation.

    Args:
        context: The text content to generate questions from
        subject: Subject name (e.g., "Physics", "Mathematics")
        grade: Grade level (e.g., "Grade 10", "Class 12")
        chapter: Chapter name or title
        taxonomy_level: Bloom's taxonomy level for questions
        question_type: Type of questions to generate
        num_questions: Number of questions to generate

    Returns:
        Complete prompt string for AI model
    """
    # Build the complete prompt
    prompt = BASE_PROMPT.format(
        context=context,
        subject=subject,
        grade=grade,
        chapter=chapter,
        taxonomy_level=taxonomy_level.value,
        question_type=question_type.value.replace("_", " "),
        num_questions=num_questions
    )

    # Add taxonomy level instructions
    prompt += "\nTaxonomy Level Guidelines:\n"
    prompt += TAXONOMY_INSTRUCTIONS[taxonomy_level]

    # Add question type instructions
    prompt += "\nQuestion Type Instructions:\n"
    prompt += QUESTION_TYPE_INSTRUCTIONS[question_type]

    # Add final formatting instructions
    prompt += f"""

Please generate exactly {num_questions} questions following the above guidelines.
Number each question clearly (1, 2, 3, etc.).
Ensure all questions are unique and cover different aspects of the content.
Maintain consistent difficulty level appropriate for {grade} students.

Output the questions in valid JSON format with the following structure:
{{
    "questions": [
        {{
            "id": 1,
            "type": "{question_type.value}",
            "question": "Question text here",
            "taxonomy_level": "{taxonomy_level.value}",
            "difficulty": "medium",
            "options": ["A", "B", "C", "D"], // Only for multiple choice
            "correct_answer": "Answer here",
            "explanation": "Explanation here",
            "marks": 2
        }}
    ],
    "metadata": {{
        "subject": "{subject}",
        "grade": "{grade}",
        "chapter": "{chapter}",
        "taxonomy_level": "{taxonomy_level.value}",
        "question_type": "{question_type.value}",
        "total_questions": {num_questions}
    }}
}}
"""

    return prompt


def get_mcq_specific_prompt(context: str, num_questions: int = 5) -> str:
    """Get a specific prompt optimized for MCQ generation."""
    return get_question_generation_prompt(
        context=context,
        question_type=QuestionType.MULTIPLE_CHOICE,
        taxonomy_level=TaxonomyLevel.UNDERSTAND,
        num_questions=num_questions
    )


def get_descriptive_specific_prompt(context: str, num_questions: int = 3) -> str:
    """Get a specific prompt optimized for descriptive question generation."""
    return get_question_generation_prompt(
        context=context,
        question_type=QuestionType.LONG_ANSWER,
        taxonomy_level=TaxonomyLevel.ANALYZE,
        num_questions=num_questions
    )