# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is the `questioner` repository containing the **QGenAI** implementation - a modern FastAPI-based educational question generation system. This repository is part of a larger ecosystem with related projects in the parent directory:

- `../quest/` - Legacy FastAPI-based question generator with Redis/RQ background processing
- `../new_quest_arch/` - Modern FastAPI application with LangChain Core integration

The current implementation in `qgenai/apps/src/` provides a clean, async-first architecture with SQLAlchemy, ChromaDB vectorstore integration, and comprehensive text processing capabilities.

## Related Systems Architecture

### Legacy System (`../quest/`)
- **FastAPI** backend with Redis Queue (RQ) for background processing
- **SQLAlchemy** with SQLite/PostgreSQL support
- **Multiple LLM adapters**: OpenAI, Anthropic, Mock adapter
- **Document processing**: PDF, DOCX, TXT with chunking and embedding
- **Export formats**: PDF, DOCX, Excel, ZIP
- **Curriculum alignment**: CBSE, ICSE, State boards with Bloom's taxonomy

### Modern System (`../new_quest_arch/`)
- **FastAPI** 0.116.1 with async background processing
- **LangChain Core** 0.3.76 with structured output using Pydantic v2
- **Multi-model AI**: OpenAI GPT-4 + Anthropic Claude 3.5 Sonnet with intelligent failover
- **Enhanced UI**: Swagger forms with preset configurations
- **Real-time processing**: Status polling and progress tracking
- **Production-ready**: Comprehensive logging, error handling, security

## Development Commands

### Current Implementation (QGenAI)
```bash
# Setup virtual environment
cd qgenai
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/macOS

# Install dependencies (install to qgenai directory - no requirements.txt found yet)
pip install fastapi[all] sqlalchemy[asyncio] aiosqlite pydantic-settings
pip install langchain langchain-openai langchain-anthropic chromadb
pip install pdfplumber PyPDF2 pytest pytest-asyncio

# Configure environment (.env file in qgenai/apps/src/)
# Required: DATABASE_URL, OPENAI_API_KEY and/or ANTHROPIC_API_KEY

# Start development server
cd apps/src
python main.py

# Server runs at: http://localhost:8000 (default FastAPI port)
# API docs at: http://localhost:8000/docs
```

### Testing Commands
```bash
# Current implementation
cd qgenai
pytest apps/tests/
pytest apps/tests/ --cov=apps/src/

# Run specific test files
pytest apps/tests/test_text_extraction.py
pytest tests/unit/test_config_db.py
```

### Related Systems (Legacy/Reference)
```bash
# Legacy system (../quest/)
cd ../quest && python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# Requires Redis: redis-server & rq worker
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Modern system (../new_quest_arch/)
cd ../new_quest_arch/qgenai
python -m venv qgenai_venv && source qgenai_venv/bin/activate
pip install -r requirements.txt
cd apps/src && python main.py  # Port 8001
```

## Current QGenAI Architecture

### Core Application Structure
```
qgenai/
├── apps/
│   ├── src/
│   │   ├── main.py                    # FastAPI application entry point
│   │   ├── controller/                # API route handlers
│   │   │   ├── common_controllers/    # File upload/management
│   │   │   └── question_controller/   # Text extraction, question generation
│   │   ├── services/                  # Business logic layer
│   │   │   ├── common_service/        # File handling services
│   │   │   └── question_service/      # Text processing, AI integration
│   │   ├── database_connection/       # SQLAlchemy models & session management
│   │   ├── schemas/                   # Pydantic models for API validation
│   │   └── utils/                     # Configuration, utilities
│   ├── tests/                         # Integration tests
│   └── vectorstore/chromadb/         # ChromaDB persistence directory
├── tests/unit/                        # Unit tests
└── .venv/                            # Virtual environment
```

### Document Processing Pipeline
1. **File Upload** → FastAPI multipart upload with validation (`files_controller.py`)
2. **Text Extraction** → Multi-method PDF processing (PyPDF2, pdfplumber, LangChain)
3. **Vectorstore Integration** → ChromaDB with OpenAI embeddings for retrieval
4. **Database Persistence** → Async SQLAlchemy with educational metadata structure

### Database Schema (SQLAlchemy Models)
- **FileMetadata**: Document storage with processing status and file information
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

### Key Components
- **Config Service**: Environment-based settings with Pydantic validation
- **Text Extraction Service**: Multi-method PDF processing with chunking
- **Vectorstore Integration**: ChromaDB + OpenAI embeddings for semantic search
- **File Service**: Upload handling with size limits and validation

## Configuration

### Environment Variables (.env in qgenai/apps/src/)
```env
# Database (required for non-test environments)
DATABASE_URL=sqlite+aiosqlite:///./qgenai.db

# AI Providers (optional - for question generation features)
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

### Directory Structure Created
```
qgenai/apps/vectorstore/chromadb/  # ChromaDB persistence
upload/artifacts/                  # File processing artifacts
```

## Educational Domain Knowledge

### Question Types Supported
- **Multiple Choice (MCQ)**: 4 options with explanations and distractors
- **Short Answer**: Brief responses with marking criteria
- **Long Answer**: Comprehensive responses with detailed rubrics
- **Numerical Problems**: Step-by-step mathematical solutions
- **Fill-in-the-Blanks**: Context-aware completion questions
- **True/False**: With reasoning explanations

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

## Production Considerations

### Performance Optimization
- **Async Processing**: All I/O operations use async/await patterns
- **Background Jobs**: Long-running tasks processed via queue systems
- **Caching**: Document embeddings and processed content cached
- **Database Connection Pooling**: Optimized for concurrent requests

### Security Best Practices
- **Input Validation**: All inputs validated via Pydantic models
- **File Upload Security**: Type checking, size limits, content validation
- **API Key Protection**: Environment-based configuration, no logging of secrets
- **SQL Injection Prevention**: SQLAlchemy ORM with parameterized queries

### Monitoring & Observability
- **Structured Logging**: JSON-formatted logs with correlation IDs
- **Health Checks**: System status endpoints with dependency validation
- **Error Tracking**: Comprehensive exception handling with context preservation
- **Performance Metrics**: Request timing, AI token usage, queue depth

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

### Key Development Patterns
- **Async/Await**: All database and I/O operations use async patterns
- **Dependency Injection**: FastAPI's dependency system for database sessions
- **Pydantic Validation**: All request/response models use Pydantic schemas
- **Service Layer**: Business logic separated from controllers
- **Configuration**: Environment-based config through `get_settings()`

### Testing Strategy
- **Unit Tests**: Focus on individual functions/methods (`tests/unit/`)
- **Integration Tests**: Test full request/response cycles (`apps/tests/`)
- **Async Testing**: Use `pytest-asyncio` for async test functions
- **Database Testing**: Test database operations with async sessions

### Migration Context
This implementation serves as a clean, modern alternative to the related systems in parent directories. It provides:
- Simplified async-first architecture without Redis dependency
- Direct ChromaDB integration for vector operations
- Streamlined educational content processing pipeline