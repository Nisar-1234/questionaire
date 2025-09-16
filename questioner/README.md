# QGenAI - Educational Question Generator

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A modern, AI-powered educational question generation system built with FastAPI. QGenAI automatically generates high-quality educational questions from PDF documents using advanced AI models, with support for multiple question types, difficulty levels, and Bloom's taxonomy.

## 🌟 Features

### 📁 **Enhanced Upload API**
- **PDF Processing**: Upload and extract text from PDF documents
- **Metadata Support**: Add educational context with dropdown options
- **Form-Based Interface**: User-friendly form fields instead of JSON
- **File Validation**: Comprehensive PDF validation and size limits

### ❓ **Advanced Question Generation**
- **Multiple Question Types**: MCQ, Short Answer, Long Answer, True/False, Fill in Blanks, Numerical
- **Bloom's Taxonomy**: Remember, Understand, Apply, Analyze, Evaluate, Create
- **Difficulty Levels**: Easy, Medium, Hard
- **Educational Context**: Subject-specific and grade-appropriate questions

### 🎯 **Educational Metadata**
- **Subjects**: 10+ subjects including Physics, Mathematics, Computer Science
- **Grade Levels**: Grade 1-12, Undergraduate, Graduate
- **Educational Boards**: CBSE, ICSE, State Board, Cambridge, IB
- **Document Types**: Textbook, Worksheet, Notes, Reference Material

### 🤖 **AI Integration**
- **Multi-Model Support**: OpenAI GPT & Anthropic Claude
- **Intelligent Fallback**: Automatic model switching
- **Background Processing**: Async question generation
- **Real-time Status**: Progress tracking and job monitoring

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- pip package manager
- Optional: OpenAI API Key and/or Anthropic API Key

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/Nisar-1234/questionaire.git
cd questionaire
```

2. **Set up virtual environment**
```bash
cd qgenai
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate
```

3. **Install dependencies**
```bash
pip install fastapi[all] sqlalchemy[asyncio] aiosqlite pydantic-settings
pip install langchain langchain-openai langchain-anthropic chromadb
pip install pdfplumber PyPDF2 pytest pytest-asyncio
```

4. **Configure environment**
```bash
cd apps/src
cp .env.example .env  # Create from template
```

Edit `.env` file:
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

# Environment setting
ENVIRONMENT=development
```

5. **Start the server**
```bash
python main.py
```

The server will start at: **http://localhost:8000**

## 📖 API Documentation

### Interactive Documentation
- **Swagger UI**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### Core Endpoints

#### 📁 Upload PDF with Metadata
```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@document.pdf" \
  -F "subject=Physics" \
  -F "grade_level=Grade 10" \
  -F "educational_board=CBSE" \
  -F "chapter_name=Light and Reflection" \
  -F "document_type=Textbook" \
  -F "book_name=NCERT Physics Class 10" \
  -F "author=NCERT" \
  -F "description=Chapter on optics and light phenomena"
```

**Response:**
```json
{
  "document_id": "abc123-def456-ghi789",
  "filename": "document.pdf",
  "size": 1024000,
  "status": "processed",
  "uploaded_at": "2025-09-17T00:15:30",
  "subject": "Physics",
  "grade_level": "Grade 10",
  "educational_board": "CBSE",
  "chapter_name": "Light and Reflection",
  "document_type": "Textbook",
  "book_name": "NCERT Physics Class 10",
  "author": "NCERT",
  "description": "Chapter on optics and light phenomena"
}
```

#### ❓ Generate Questions with Form Fields
```bash
curl -X POST "http://localhost:8000/generate" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "document_id=abc123-def456-ghi789&num_questions=10&question_type_1=MCQ&question_type_2=Short+Answer&difficulty=Medium&bloom_level_1=Understand&bloom_level_2=Apply&subject=Physics&grade_level=Grade+10"
```

**Response:**
```json
{
  "job_id": "job_xyz789",
  "document_id": "abc123-def456-ghi789",
  "status": "queued",
  "progress": 0,
  "questions_generated": 0,
  "created_at": "2025-09-17T00:15:45"
}
```

#### 📊 Check Generation Status
```bash
curl -X GET "http://localhost:8000/generate/job_xyz789"
```

## 🎛️ Available Options

### 📚 **Subjects**
General, Mathematics, Physics, Chemistry, Biology, English, History, Geography, Computer Science, Economics

### 🎓 **Grade Levels**
Grade 1, Grade 2, Grade 3, Grade 4, Grade 5, Grade 6, Grade 7, Grade 8, Grade 9, Grade 10, Grade 11, Grade 12, Undergraduate, Graduate

### 🏫 **Educational Boards**
CBSE, ICSE, State Board, International Baccalaureate, Cambridge, NCERT, Other

### ❓ **Question Types**
- **MCQ**: Multiple Choice Questions (4 options)
- **Short Answer**: Brief response questions (1-2 sentences)
- **Long Answer**: Detailed explanations (paragraph responses)
- **True/False**: Statement verification with reasoning
- **Fill in Blanks**: Complete the sentence/concept
- **Numerical**: Mathematical problems with calculations

### 🎯 **Difficulty Levels**
- **Easy**: Basic recall and understanding
- **Medium**: Application and analysis
- **Hard**: Evaluation and creation

### 🧠 **Bloom's Taxonomy Levels**
- **Remember**: Recall facts, terms, basic concepts
- **Understand**: Explain ideas or concepts
- **Apply**: Use information in new situations
- **Analyze**: Draw connections among ideas
- **Evaluate**: Justify a stand or decision
- **Create**: Produce new or original work

### 📄 **Document Types**
Textbook, Worksheet, Notes, Reference Material, Exam Paper, Study Guide, Other

## 🏗️ Architecture

### Project Structure
```
qgenai/
├── apps/
│   ├── src/
│   │   ├── main.py                    # FastAPI application entry point
│   │   ├── controller/                # API route handlers
│   │   ├── services/                  # Business logic layer
│   │   ├── database_connection/       # SQLAlchemy models & session management
│   │   ├── schemas/                   # Pydantic models for API validation
│   │   └── utils/                     # Configuration, utilities
│   ├── tests/                         # Integration tests
│   └── vectorstore/chromadb/         # ChromaDB persistence directory
├── tests/unit/                        # Unit tests
└── .venv/                            # Virtual environment
```

### Key Components

#### **Form-Based APIs**
- All endpoints use form fields with dropdown validation
- No JSON input required - user-friendly interface
- Comprehensive validation with helpful error messages

#### **Document Processing Pipeline**
1. **File Upload** → FastAPI multipart upload with validation
2. **Text Extraction** → Multi-method PDF processing (PyPDF2, pdfplumber)
3. **Metadata Storage** → Educational context preservation
4. **Background Processing** → Async question generation

#### **AI Integration**
- **Multi-Model Support**: OpenAI GPT-3.5/4 + Anthropic Claude
- **Intelligent Fallback**: Automatic model switching on failure
- **Structured Output**: Pydantic-validated question generation
- **Error Handling**: Graceful degradation to mock questions

#### **Storage & Artifacts**
- **Organized Structure**: PDF → Text → Questions workflow
- **Timestamped Artifacts**: Traceable processing history
- **JSON Output**: Structured question data for integration

## 🧪 Testing

### Run Tests
```bash
# All tests
pytest

# With coverage
pytest --cov=apps/src/

# Specific test files
pytest apps/tests/test_text_extraction.py
pytest tests/unit/test_config_db.py
```

### Test Coverage
- Unit tests for core functions
- Integration tests for API endpoints
- Mock tests for AI services
- Database connection testing

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DATABASE_URL` | Database connection string | `sqlite+aiosqlite:///./qgenai.db` | Yes (except test) |
| `OPENAI_API_KEY` | OpenAI API key for GPT models | None | Optional |
| `ANTHROPIC_API_KEY` | Anthropic API key for Claude | None | Optional |
| `CHROMA_PERSIST_DIR` | ChromaDB storage directory | `./chroma_db` | No |
| `ARTIFACTS_DIR` | File processing artifacts | `./upload/artifacts` | No |
| `FILE_MAX_SIZE_BYTES` | Maximum file upload size | `52428800` (50MB) | No |
| `ENVIRONMENT` | Environment setting | `development` | No |

### Production Configuration

For production deployment:

1. **Database**: Use PostgreSQL instead of SQLite
```env
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/qgenai
```

2. **Security**: Set strong secrets and enable HTTPS
3. **Monitoring**: Configure logging and health checks
4. **Scaling**: Use async workers and load balancing

## 🔒 Security Features

- **Input Validation**: Comprehensive Pydantic model validation
- **File Upload Security**: Type checking, size limits, content validation
- **API Key Protection**: Environment-based configuration, no logging of secrets
- **SQL Injection Prevention**: SQLAlchemy ORM with parameterized queries

## 📊 Monitoring & Observability

- **Health Checks**: System status endpoints with dependency validation
- **Structured Logging**: JSON-formatted logs with correlation IDs
- **Error Tracking**: Comprehensive exception handling with context
- **Performance Metrics**: Request timing, AI token usage, queue depth

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Add tests for new features
- Update documentation for API changes
- Use async/await patterns for I/O operations

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern, fast web framework
- [OpenAI](https://openai.com/) - GPT language models
- [Anthropic](https://anthropic.com/) - Claude language models
- [ChromaDB](https://www.trychroma.com/) - Vector database for embeddings
- [Pydantic](https://pydantic.dev/) - Data validation and settings

## 📞 Support

For support, issues, or feature requests:
- Create an issue on [GitHub](https://github.com/Nisar-1234/questionaire/issues)
- Check the [documentation](http://localhost:8000/docs) for API reference
- Review the health check endpoint for system status

---

**QGenAI - Transforming Education with AI-Powered Question Generation** 🚀