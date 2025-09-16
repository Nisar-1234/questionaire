# QGenAI - AI-Powered Educational Question Generator

An advanced FastAPI-based system for generating educational questions from PDF documents using AI models, with comprehensive status tracking and vectorstore integration.

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Git (optional)

### 1. Setup Project Environment

```bash
# Navigate to project directory
cd qgenai

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate
```

### 2. Install Dependencies

**Option A: Using requirements.txt (Recommended)**
```bash
# Install all dependencies from requirements file
pip install -r requirements.txt

# Alternative: Install minimal dependencies only
pip install -r requirements-min.txt

# For development (includes testing and code quality tools)
pip install -r requirements-dev.txt
```

**Option B: Manual installation**
```bash
# Install core dependencies
pip install fastapi[all] uvicorn
pip install sqlalchemy[asyncio] aiosqlite
pip install pydantic-settings

# Install AI and text processing libraries
pip install langchain langchain-openai langchain-anthropic
pip install chromadb sentence-transformers
pip install pdfplumber PyPDF2

# Install testing dependencies
pip install pytest pytest-asyncio
```

### 3. Configure Environment

Create `.env` file in `apps/src/` directory:

```bash
# Create the .env file
echo 'DATABASE_URL=sqlite+aiosqlite:///./question_generator.db
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
CHROMA_PERSIST_DIR=./chroma_db
ARTIFACTS_DIR=./upload/artifacts
FILE_MAX_SIZE_BYTES=52428800
ENVIRONMENT=development' > apps/src/.env
```

**Important**: Replace the API keys with your actual keys:
- Get OpenAI API key from: https://platform.openai.com/account/api-keys
- Get Anthropic API key from: https://console.anthropic.com/

### 4. Run the Application

```bash
# Method 1: Using the run script
cd apps/src
python run.py

# Method 2: Direct uvicorn command
cd apps/src
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Method 3: Direct python execution
cd apps/src
python main.py
```

### 5. Access the Application

- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health
- **Status API**: http://localhost:8000/api/v1/status/active

---

## 📚 API Endpoints

### Core Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/docs` | GET | Interactive API documentation |
| `/api/v1/health` | GET | Health check endpoint |
| `/api/v1/files/upload` | POST | Upload and validate PDF files |
| `/api/v1/text-extraction/extract` | POST | Extract text from uploaded PDFs |
| `/api/v1/questions/generate` | POST | Generate educational questions |
| `/api/v1/status/{artifact_id}` | GET | Get pipeline status |
| `/api/v1/questions/types` | GET | Get available question types |

### Example API Usage

#### 1. Health Check
```bash
curl -X GET "http://localhost:8000/api/v1/health"
```

#### 2. Generate Questions
```bash
curl -X POST "http://localhost:8000/api/v1/questions/generate" \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -d "chapter_id=1&taxonomy_level=understand&num_questions=5&question_type=multiple_choice"
```

#### 3. Check Pipeline Status
```bash
curl -X GET "http://localhost:8000/api/v1/status/artifact_123"
```

#### 4. Get Question Types
```bash
curl -X GET "http://localhost:8000/api/v1/questions/types"
```

---

## 🧪 Testing

### Run All Tests
```bash
# Navigate to src directory
cd apps/src

# Run comprehensive API tests
python test_apis.py

# Run quick verification tests
python quick_test.py

# Run pytest (if test files exist)
pytest apps/tests/ -v

# Run with coverage
pytest apps/tests/ --cov=apps/src/
```

### Test Specific Components
```bash
# Test individual services
python -c "
import asyncio
from services.common_service.file_service import FileService
from services.question_service.text_extraction_service import TextExtractionService

async def test():
    file_service = FileService()
    result = await file_service.validate_file('test.pdf', 'application/pdf', 1024)
    print('File service working:', result)

asyncio.run(test())
"
```

---

## 📁 Project Structure

```
qgenai/
├── README.md                          # This file
├── requirements.txt                   # Production dependencies
├── requirements-min.txt              # Minimal dependencies
├── requirements-dev.txt              # Development dependencies
├── apps/
│   ├── src/
│   │   ├── main.py                    # FastAPI application entry point
│   │   ├── run.py                     # Application runner script
│   │   ├── .env                       # Environment configuration
│   │   ├── controller/                # API route handlers
│   │   │   ├── common_controllers/    # File upload, status tracking
│   │   │   └── question_controller/   # Text extraction, question generation
│   │   ├── services/                  # Business logic layer
│   │   │   ├── common_service/        # File handling, status tracking
│   │   │   └── question_service/      # Text processing, AI integration
│   │   ├── database_connection/       # SQLAlchemy models & session management
│   │   ├── schemas/                   # Pydantic models for API validation
│   │   ├── utils/                     # Configuration, prompts, utilities
│   │   ├── examples/                  # Integration examples
│   │   ├── test_apis.py              # Comprehensive API tests
│   │   ├── quick_test.py             # Quick verification tests
│   │   └── response.md               # Test results report
│   ├── tests/                        # Integration tests
│   └── vectorstore/chromadb/         # ChromaDB persistence directory
├── upload/artifacts/                 # File upload storage
└── .venv/                           # Virtual environment
```

---

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DATABASE_URL` | SQLite database URL | `sqlite+aiosqlite:///./question_generator.db` | Yes |
| `OPENAI_API_KEY` | OpenAI API key | None | Optional* |
| `ANTHROPIC_API_KEY` | Anthropic API key | None | Optional* |
| `CHROMA_PERSIST_DIR` | ChromaDB storage directory | `./chroma_db` | No |
| `ARTIFACTS_DIR` | File upload directory | `./upload/artifacts` | No |
| `FILE_MAX_SIZE_BYTES` | Maximum file size (50MB default) | `52428800` | No |
| `ENVIRONMENT` | Application environment | `development` | No |

*At least one AI API key is required for question generation features.

### Storage Structure

Files are organized in the following structure:
```
upload/artifacts/
├── {board}/                   # CBSE, ICSE, etc.
│   ├── {grade}/              # Class 9, Class 10, etc.
│   │   ├── {subject}/        # Physics, Chemistry, etc.
│   │   │   └── {chapter}/    # Chapter-specific content
│   │   │       ├── questions.json
│   │   │       └── log.txt
```

---

## 🎯 Features

### Core Features
- ✅ **PDF Text Extraction** - Multi-method extraction (PyPDF2, pdfplumber)
- ✅ **AI Question Generation** - OpenAI GPT-4 + Anthropic Claude integration
- ✅ **Vectorstore Integration** - ChromaDB with OpenAI embeddings
- ✅ **Status Tracking** - Real-time pipeline monitoring with logging
- ✅ **Multiple Question Types** - MCQ, Short Answer, Long Answer, etc.
- ✅ **Bloom's Taxonomy** - Remember, Understand, Apply, Analyze, Evaluate, Create
- ✅ **Async Architecture** - FastAPI with SQLAlchemy async operations

### Educational Features
- 📚 **Curriculum Support** - CBSE, ICSE, State boards
- 🎓 **Grade Levels** - Classes 1-12 with age-appropriate content
- 📖 **Subject Specialization** - Physics, Chemistry, Mathematics, Biology, etc.
- 🧠 **Cognitive Levels** - Complete Bloom's taxonomy integration
- 📝 **Export Formats** - Structured JSON with metadata

---

## 🔍 Troubleshooting

### Common Issues

#### 1. Port Already in Use
```bash
# Error: [Errno 10048] error while attempting to bind on address
# Solution: Use a different port
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

#### 2. Missing API Keys
```bash
# Error: No AI models available for question generation
# Solution: Add API keys to .env file
echo 'OPENAI_API_KEY=your_key_here' >> apps/src/.env
```

#### 3. Database Issues
```bash
# Error: DATABASE_URL is required
# Solution: Ensure .env file exists in apps/src/ directory
ls apps/src/.env
```

#### 4. Import Errors
```bash
# Error: ModuleNotFoundError
# Solution: Ensure you're in the correct directory and virtual environment is activated
cd apps/src
python -c "import main; print('✅ Imports working')"
```

### Logs and Debugging

```bash
# Check application logs
tail -f upload/artifacts/{artifact_id}/log.txt

# Enable debug mode
export DEBUG=True  # Linux/macOS
set DEBUG=True     # Windows

# Test database connection
python -c "
import asyncio
from database_connection.database_connection import create_dev_tables
asyncio.run(create_dev_tables())
print('✅ Database connection working')
"
```

---

## 🛠️ Development

### Adding New Features

1. **Controllers** - Add new endpoints in `apps/src/controller/`
2. **Services** - Implement business logic in `apps/src/services/`
3. **Schemas** - Define data models in `apps/src/schemas/`
4. **Tests** - Add tests in `apps/tests/`

### Code Quality

```bash
# Format code (if tools installed)
black apps/src/
isort apps/src/

# Run linting
flake8 apps/src/

# Type checking
mypy apps/src/
```

---

## 📊 Performance

### System Requirements
- **RAM**: Minimum 4GB, Recommended 8GB+
- **Storage**: 1GB for application, additional space for uploads
- **CPU**: Any modern processor (AI operations may benefit from GPU)

### Optimization Tips
- Use SSD storage for better database performance
- Ensure adequate RAM for vector operations
- Consider Redis for production caching (optional)

---

## 🤝 Support

### Getting Help
1. Check the `/docs` endpoint for API documentation
2. Review log files in `upload/artifacts/{artifact_id}/log.txt`
3. Run `python quick_test.py` to verify system health
4. Check environment variables in `.env` file

### Common Commands Summary

```bash
# Complete setup from scratch
git clone <repository>  # if using git
cd qgenai
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Configure and run
echo 'DATABASE_URL=sqlite+aiosqlite:///./question_generator.db' > apps/src/.env
echo 'OPENAI_API_KEY=your_key' >> apps/src/.env
cd apps/src
python run.py

# Access application
# Open browser: http://localhost:8000/docs
```

---

**Generated on**: $(date)

For more information, visit the API documentation at http://localhost:8000/docs when the application is running.