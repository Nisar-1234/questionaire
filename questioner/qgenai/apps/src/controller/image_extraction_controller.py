"""
Image extraction controller for QGenAI application.
Provides functionality to extract images from documents and perform OCR.
"""

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import base64
from datetime import datetime
import os
import uuid

from database_connection.database_connection import get_db_session

router = APIRouter()

class ImageExtractionRequest(BaseModel):
    document_id: str
    extract_text: bool = True
    extract_diagrams: bool = True
    extract_tables: bool = False
    page_numbers: Optional[List[int]] = None
    image_quality: str = Field(default="medium", pattern="^(low|medium|high)$")

class ExtractedImage(BaseModel):
    image_id: str
    page_number: int
    image_type: str  # diagram, table, photo, chart
    bbox: Dict[str, float]  # bounding box coordinates
    extracted_text: Optional[str] = None
    confidence_score: float
    image_path: str
    thumbnail_path: Optional[str] = None

class ImageExtractionResponse(BaseModel):
    extraction_id: str
    document_id: str
    total_images: int
    extracted_images: List[ExtractedImage]
    processing_time: float
    status: str
    created_at: datetime

class OCRRequest(BaseModel):
    image_data: str  # base64 encoded image
    language: str = "eng"
    ocr_engine: str = Field(default="tesseract", pattern="^(tesseract|easyocr|paddle)$")

class OCRResponse(BaseModel):
    extracted_text: str
    confidence_score: float
    word_boxes: List[Dict[str, Any]]
    processing_time: float

class ImageAnalysisRequest(BaseModel):
    image_id: str
    analysis_type: str  # content, educational_context, question_potential

class ImageAnalysisResponse(BaseModel):
    image_id: str
    analysis_type: str
    content_description: str
    educational_relevance: float
    suggested_question_types: List[str]
    key_concepts: List[str]
    difficulty_assessment: str

@router.post("/image-extraction/extract", response_model=ImageExtractionResponse, tags=["Image Extraction"])
async def extract_images_from_document(
    request: ImageExtractionRequest,
    db_session=Depends(get_db_session)
):
    """Extract images from uploaded document."""
    try:
        extraction_id = f"extraction_{uuid.uuid4().hex[:8]}"

        # Create extraction directory
        extraction_dir = f"upload/extractions/{extraction_id}"
        os.makedirs(extraction_dir, exist_ok=True)

        # Mock image extraction results
        mock_images = [
            ExtractedImage(
                image_id=f"img_{uuid.uuid4().hex[:8]}",
                page_number=1,
                image_type="diagram",
                bbox={"x": 100, "y": 200, "width": 300, "height": 250},
                extracted_text="Cell Structure Diagram: Shows nucleus, mitochondria, and other organelles",
                confidence_score=0.92,
                image_path=f"{extraction_dir}/cell_diagram_p1.png",
                thumbnail_path=f"{extraction_dir}/thumb_cell_diagram_p1.png"
            ),
            ExtractedImage(
                image_id=f"img_{uuid.uuid4().hex[:8]}",
                page_number=2,
                image_type="table",
                bbox={"x": 50, "y": 150, "width": 400, "height": 200},
                extracted_text="Comparison Table: Prokaryotic vs Eukaryotic Cells",
                confidence_score=0.88,
                image_path=f"{extraction_dir}/comparison_table_p2.png",
                thumbnail_path=f"{extraction_dir}/thumb_comparison_table_p2.png"
            ),
            ExtractedImage(
                image_id=f"img_{uuid.uuid4().hex[:8]}",
                page_number=3,
                image_type="chart",
                bbox={"x": 80, "y": 100, "width": 350, "height": 300},
                extracted_text="Process Flow Chart: Photosynthesis Steps",
                confidence_score=0.95,
                image_path=f"{extraction_dir}/photosynthesis_chart_p3.png",
                thumbnail_path=f"{extraction_dir}/thumb_photosynthesis_chart_p3.png"
            )
        ]

        # Filter by page numbers if specified
        if request.page_numbers:
            mock_images = [img for img in mock_images if img.page_number in request.page_numbers]

        # Filter by extraction types
        if not request.extract_diagrams:
            mock_images = [img for img in mock_images if img.image_type != "diagram"]
        if not request.extract_tables:
            mock_images = [img for img in mock_images if img.image_type != "table"]

        return ImageExtractionResponse(
            extraction_id=extraction_id,
            document_id=request.document_id,
            total_images=len(mock_images),
            extracted_images=mock_images,
            processing_time=2.5,
            status="completed",
            created_at=datetime.now()
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image extraction failed: {str(e)}")

@router.post("/image-extraction/ocr", response_model=OCRResponse, tags=["Image Extraction"])
async def perform_ocr_on_image(file: UploadFile = File(...), language: str = Form("eng")):
    """Perform OCR on uploaded image file."""
    try:
        # Validate file type
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="File must be an image")

        # Save uploaded file temporarily
        temp_dir = "upload/temp"
        os.makedirs(temp_dir, exist_ok=True)

        temp_path = f"{temp_dir}/{uuid.uuid4().hex}.{file.filename.split('.')[-1]}"

        with open(temp_path, "wb") as temp_file:
            content = await file.read()
            temp_file.write(content)

        # Mock OCR results
        mock_text = """
        Chapter 5: Cell Structure and Function

        5.1 Introduction to Cells
        Cells are the basic unit of life. All living organisms are composed of one or more cells.

        5.2 Cell Organelles
        - Nucleus: Controls cell activities
        - Mitochondria: Powerhouse of the cell
        - Ribosomes: Protein synthesis
        - Endoplasmic Reticulum: Transportation system
        """

        mock_word_boxes = [
            {"text": "Chapter", "confidence": 0.99, "bbox": [10, 20, 80, 35]},
            {"text": "5:", "confidence": 0.98, "bbox": [85, 20, 95, 35]},
            {"text": "Cell", "confidence": 0.99, "bbox": [100, 20, 130, 35]},
            {"text": "Structure", "confidence": 0.97, "bbox": [135, 20, 200, 35]},
            {"text": "and", "confidence": 0.99, "bbox": [205, 20, 225, 35]},
            {"text": "Function", "confidence": 0.98, "bbox": [230, 20, 285, 35]}
        ]

        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)

        return OCRResponse(
            extracted_text=mock_text.strip(),
            confidence_score=0.94,
            word_boxes=mock_word_boxes,
            processing_time=1.8
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {str(e)}")

@router.post("/image-extraction/analyze", response_model=ImageAnalysisResponse, tags=["Image Extraction"])
async def analyze_extracted_image(
    request: ImageAnalysisRequest,
    db_session=Depends(get_db_session)
):
    """Analyze extracted image for educational content and question potential."""
    try:
        # Mock analysis results based on image type
        if "diagram" in request.image_id:
            analysis = ImageAnalysisResponse(
                image_id=request.image_id,
                analysis_type=request.analysis_type,
                content_description="A detailed cell structure diagram showing various organelles including nucleus, mitochondria, endoplasmic reticulum, and ribosomes. The diagram uses clear labels and color coding to distinguish different cellular components.",
                educational_relevance=0.95,
                suggested_question_types=["MCQ", "Fill in Blanks", "Short Answer", "Labeling"],
                key_concepts=["cell structure", "organelles", "nucleus", "mitochondria", "cell membrane"],
                difficulty_assessment="Medium"
            )
        elif "table" in request.image_id:
            analysis = ImageAnalysisResponse(
                image_id=request.image_id,
                analysis_type=request.analysis_type,
                content_description="A comparison table contrasting prokaryotic and eukaryotic cells, highlighting key differences in structure, genetic material organization, and cellular complexity.",
                educational_relevance=0.88,
                suggested_question_types=["MCQ", "True/False", "Comparative Analysis", "Short Answer"],
                key_concepts=["prokaryotic", "eukaryotic", "cell comparison", "genetic material", "cellular organization"],
                difficulty_assessment="Medium"
            )
        else:
            analysis = ImageAnalysisResponse(
                image_id=request.image_id,
                analysis_type=request.analysis_type,
                content_description="An educational chart or process diagram with scientific content suitable for question generation.",
                educational_relevance=0.80,
                suggested_question_types=["MCQ", "Short Answer", "Process Description"],
                key_concepts=["scientific process", "educational content"],
                difficulty_assessment="Easy"
            )

        return analysis

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {str(e)}")

@router.get("/image-extraction/{extraction_id}/images", tags=["Image Extraction"])
async def get_extracted_images(
    extraction_id: str,
    db_session=Depends(get_db_session)
):
    """Get list of images from a specific extraction job."""
    try:
        # Mock extracted images list
        mock_images = [
            {
                "image_id": f"img_{uuid.uuid4().hex[:8]}",
                "page_number": 1,
                "image_type": "diagram",
                "extracted_text": "Cell Structure Diagram",
                "confidence_score": 0.92
            },
            {
                "image_id": f"img_{uuid.uuid4().hex[:8]}",
                "page_number": 2,
                "image_type": "table",
                "extracted_text": "Comparison Table",
                "confidence_score": 0.88
            }
        ]

        return {
            "extraction_id": extraction_id,
            "total_images": len(mock_images),
            "images": mock_images
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get extracted images: {str(e)}")

@router.get("/image-extraction/image/{image_id}/download", tags=["Image Extraction"])
async def download_extracted_image(image_id: str, thumbnail: bool = Query(False, description="Download thumbnail version")):
    """Download extracted image file."""
    try:
        # In real implementation, retrieve image path from database
        mock_image_path = f"upload/extractions/mock/{image_id}.png"

        # For demo purposes, return error since files don't exist
        raise HTTPException(
            status_code=404,
            detail="Image file not found. This is a mock implementation."
        )

        # Uncomment for real implementation:
        # if not os.path.exists(mock_image_path):
        #     raise HTTPException(status_code=404, detail="Image file not found")
        #
        # return FileResponse(
        #     path=mock_image_path,
        #     media_type="image/png",
        #     filename=f"{image_id}.png"
        # )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download image: {str(e)}")

@router.delete("/image-extraction/{extraction_id}", tags=["Image Extraction"])
async def cleanup_extraction(
    extraction_id: str,
    db_session=Depends(get_db_session)
):
    """Clean up extraction files and database records."""
    try:
        extraction_dir = f"upload/extractions/{extraction_id}"

        # In real implementation, remove directory and database records
        # if os.path.exists(extraction_dir):
        #     shutil.rmtree(extraction_dir)

        return {
            "message": f"Extraction {extraction_id} cleaned up successfully",
            "extraction_id": extraction_id,
            "deleted_at": datetime.now()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cleanup extraction: {str(e)}")

@router.get("/image-extraction/formats", tags=["Image Extraction"])
async def get_supported_formats():
    """Get list of supported image formats and OCR languages."""
    return {
        "supported_image_formats": ["PNG", "JPEG", "JPG", "TIFF", "BMP", "GIF"],
        "supported_ocr_languages": [
            {"code": "eng", "name": "English"},
            {"code": "hin", "name": "Hindi"},
            {"code": "ben", "name": "Bengali"},
            {"code": "tel", "name": "Telugu"},
            {"code": "tam", "name": "Tamil"},
            {"code": "guj", "name": "Gujarati"},
            {"code": "kan", "name": "Kannada"},
            {"code": "mal", "name": "Malayalam"},
            {"code": "ori", "name": "Oriya"},
            {"code": "pan", "name": "Punjabi"}
        ],
        "ocr_engines": [
            {"name": "tesseract", "description": "Google Tesseract OCR"},
            {"name": "easyocr", "description": "EasyOCR with neural networks"},
            {"name": "paddle", "description": "PaddleOCR multilingual"}
        ],
        "image_quality_options": ["low", "medium", "high"]
    }