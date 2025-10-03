# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is the **QGenAI** implementation - a modern FastAPI-based educational question generation system. This repository is part of a larger ecosystem with related projects in the parent directory:

- `../quest/` - Legacy FastAPI-based question generator with Redis/RQ background processing
- `../new_quest_arch/` - Modern FastAPI application with LangChain Core integration

The current implementation in `qgenai/apps/src/` provides a clean, async-first architecture with SQLAlchemy, ChromaDB vectorstore integration, and comprehensive text processing capabilities.

## Development Commands

### Environment Setup
```bash
# Setup virtual environment
cd qgenai
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Configure environment (.env file in qgenai/apps/src/)
# Required: DATABASE_URL, OPENAI_API_KEY and/or ANTHROPIC_API_KEY
```

### Running the Application
```bash
# Start development server
cd apps/src
python run.py

# Alternative methods
cd apps/src
python main.py
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Server runs at: http://localhost:8000
# API docs at: http://localhost:8000/docs
```

### Testing Commands
```bash
# Comprehensive API tests
cd apps/src
python test_apis.py

# Quick verification tests
cd apps/src
python quick_test.py

# Run pytest (integration tests)
pytest apps/tests/
pytest apps/tests/ --cov=apps/src/

# Run specific test files
pytest apps/tests/test_text_extraction.py
pytest tests/unit/test_config_db.py
```

## Architecture Overview

### Core Application Structure
```
qgenai/
├── apps/
│   ├── src/
│   │   ├── main.py                    # FastAPI application entry point
│   │   ├── run.py                     # Development server launcher
│   │   ├── controller/                # API route handlers
│   │   │   ├── common_controllers/    # File upload/management
│   │   │   └── question_controller/   # Text extraction, question generation
│   │   ├── services/                  # Business logic layer
│   │   │   ├── common_service/        # File handling services
│   │   │   └── question_service/      # Text processing, AI integration
│   │   ├── database_connection/       # SQLAlchemy models & session management
│   │   ├── schemas/                   # Pydantic models for API validation
│   │   ├── utils/                     # Configuration, utilities
│   │   ├── test_apis.py              # Comprehensive API testing
│   │   └── quick_test.py             # Quick system verification
│   ├── tests/                         # Integration tests
│   └── vectorstore/chromadb/         # ChromaDB persistence directory
└── tests/unit/                        # Unit tests
```

### Two Application Variants

The codebase contains two main implementations:

1. **Simplified Application (main.py)**: A single-file FastAPI application with in-memory storage, basic PDF processing, and AI question generation. Uses simple form-based APIs with dropdown selections.

2. **Full-Featured Application (services/controllers)**: A modular architecture with:
   - Async SQLAlchemy database integration
   - ChromaDB vectorstore for semantic search
   - Comprehensive status tracking and logging
   - Multi-service architecture with dependency injection
   - Advanced text extraction with multiple PDF processing methods

### Database Schema (SQLAlchemy Models)
- **FileMetadata**: Document storage with processing status
- **Grade/Subject/Book/Chapter**: Educational curriculum hierarchy
- **TextExtractionJobs**: Processing status tracking with metadata
- Async session management with connection pooling

### Service Layer Architecture
```
FastAPI Controllers → Service Layer → Database/Vectorstore
     ↓
Pydantic Schemas (Validation) → SQLAlchemy Models (Persistence)
     ↓
ChromaDB (Vector Search) ← LangChain (Text Processing)
```

## Configuration

### Environment Variables (.env in qgenai/apps/src/)
```env
# Database (required for non-test environments)
DATABASE_URL=sqlite+aiosqlite:///./qgenai.db

# AI Providers (at least one required for question generation)
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Storage configuration
CHROMA_PERSIST_DIR=./chroma_db
ARTIFACTS_DIR=./upload/artifacts

# File handling
FILE_MAX_SIZE_BYTES=52428800  # 50MB default

# Environment setting (development/test/production)
ENVIRONMENT=development
```

### Key Configuration Classes
- **Settings** (`utils/config_service.py`): Pydantic-based config with validation
  - Validates ENVIRONMENT values: development, test, production
  - Requires DATABASE_URL except in test environment
  - Cached singleton pattern with `@lru_cache()`

## Educational Domain Knowledge

### Question Types Supported
- **Multiple Choice (MCQ)**: 4 options with explanations
- **Short Answer**: Brief responses with marking criteria
- **Long Answer**: Comprehensive responses with detailed rubrics
- **True/False**: With reasoning explanations
- **Fill-in-the-Blanks**: Context-aware completion questions
- **Numerical**: Step-by-step mathematical solutions

### Bloom's Taxonomy Integration
- **Remember**: Recall factual information
- **Understand**: Explain concepts and principles
- **Apply**: Use knowledge in new situations
- **Analyze**: Break down and examine components
- **Evaluate**: Make judgments and assessments
- **Create**: Synthesize and generate new content

### Curriculum Standards
- **CBSE**: Central Board of Secondary Education (India)
- **ICSE**: Indian Certificate of Secondary Education
- **State Boards**: Regional educational standards
- **Grade Levels**: Classes 1-12 with age-appropriate content
- **Subject Specialization**: Physics, Mathematics, Chemistry, Biology, English, Science, Social Studies

## Key Development Patterns

### Async/Await Architecture
- All database and I/O operations use async patterns
- FastAPI's dependency system for database sessions
- Background task processing for long-running operations

### Dual Implementation Strategy
- **Simplified**: Single-file implementation for demos and quick testing
- **Full-Featured**: Modular architecture for production use
- Both implementations share common educational domain models

### Text Processing Pipeline
1. **File Upload** → FastAPI multipart upload with validation
2. **Text Extraction** → Multi-method PDF processing (PyPDF2, pdfplumber, LangChain)
3. **Vectorstore Integration** → ChromaDB with OpenAI embeddings for retrieval
4. **Question Generation** → AI-powered with OpenAI GPT-4 and Anthropic Claude
5. **Database Persistence** → Async SQLAlchemy with educational metadata structure

### AI Integration
- **Multi-provider Support**: OpenAI GPT-3.5/4 and Anthropic Claude
- **Intelligent Fallback**: Graceful degradation to mock questions when AI unavailable
- **Structured Output**: JSON-formatted questions with metadata
- **Educational Context**: Prompts optimized for curriculum-aligned content

## Testing Strategy

### Test Files Organization
- **Unit Tests**: `tests/unit/` - Focus on individual functions/methods
- **Integration Tests**: `apps/tests/` - Test full request/response cycles
- **API Tests**: `apps/src/test_apis.py` - Comprehensive API testing without server
- **Quick Tests**: `apps/src/quick_test.py` - Fast system verification

### Testing Approach
- **Async Testing**: Use `pytest-asyncio` for async test functions
- **Database Testing**: Test database operations with async sessions
- **Service Testing**: Direct service layer testing without HTTP overhead
- **Mock AI**: Fallback testing when AI services unavailable

## Working with This Codebase

### Adding New Features
1. **API Endpoints**: Add controllers in `apps/src/controller/`
   - Common features: `common_controllers/`
   - Question processing: `question_controller/`
2. **Business Logic**: Implement services in `apps/src/services/`
3. **Data Models**:
   - Pydantic schemas in `apps/src/schemas/`
   - SQLAlchemy models in `apps/src/database_connection/database_connection.py`
4. **Testing**: Add tests in `apps/tests/` (integration) or `tests/unit/` (unit tests)

### File Artifacts Organization
```
artifacts/{pdf_name}_{timestamp}/
├── pdf_uploaded/           # Original uploaded PDFs
├── extracted_text/         # Processed text files
└── questions_generated/    # Generated question JSON files
```

### Database Operations
- Use `get_db_session()` for async database sessions
- Call `create_dev_tables()` for development database setup
- All models use SQLAlchemy async patterns with proper session management

### Configuration Management
- Environment-based config through `get_settings()`
- Automatic validation of required settings
- Graceful handling of missing API keys with fallback functionality