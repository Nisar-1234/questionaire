"""
Download questions controller for QGenAI application.
Provides Excel download functionality for generated questions.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import pandas as pd
import os
from datetime import datetime

from database_connection.database_connection import get_db_session

router = APIRouter()

class DownloadRequest(BaseModel):
    document_id: str
    format: str = "excel"  # excel, csv
    question_types: Optional[List[str]] = None
    difficulty_levels: Optional[List[str]] = None
    bloom_levels: Optional[List[str]] = None

class DownloadStatus(BaseModel):
    download_id: str
    status: str
    file_path: Optional[str] = None
    created_at: datetime

@router.post("/download/prepare", response_model=DownloadStatus, tags=["Download"])
async def prepare_download(
    request: DownloadRequest,
    db_session=Depends(get_db_session)
):
    """Prepare questions download in specified format."""
    try:
        # Generate unique download ID
        download_id = f"download_{request.document_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Create download directory if not exists
        download_dir = "upload/downloads"
        os.makedirs(download_dir, exist_ok=True)

        # Mock questions data - in real implementation, fetch from database
        questions_data = [
            {
                "Question Type": "MCQ",
                "Question": "What is the powerhouse of the cell?",
                "Option A": "Nucleus",
                "Option B": "Mitochondria",
                "Option C": "Ribosome",
                "Option D": "Golgi body",
                "Correct Answer": "B",
                "Explanation": "Mitochondria produces ATP energy for cellular activities",
                "Difficulty": "Easy",
                "Bloom Level": "Remember",
                "Marks": 1,
                "Chapter": "Cell Structure",
                "Topic": "Organelles"
            },
            {
                "Question Type": "Short Answer",
                "Question": "Explain the process of photosynthesis",
                "Option A": "",
                "Option B": "",
                "Option C": "",
                "Option D": "",
                "Correct Answer": "Photosynthesis is the process by which plants make food using sunlight, carbon dioxide and water",
                "Explanation": "Complete process involves light and dark reactions",
                "Difficulty": "Medium",
                "Bloom Level": "Understand",
                "Marks": 3,
                "Chapter": "Life Processes",
                "Topic": "Photosynthesis"
            },
            {
                "Question Type": "Numerical",
                "Question": "Calculate the molecular mass of H2O",
                "Option A": "",
                "Option B": "",
                "Option C": "",
                "Option D": "",
                "Correct Answer": "18 g/mol",
                "Explanation": "H = 1×2 + O = 16×1 = 18 g/mol",
                "Difficulty": "Easy",
                "Bloom Level": "Apply",
                "Marks": 2,
                "Chapter": "Atoms and Molecules",
                "Topic": "Molecular Mass"
            }
        ]

        # Filter questions based on request criteria
        filtered_questions = questions_data
        if request.question_types:
            filtered_questions = [q for q in filtered_questions if q["Question Type"] in request.question_types]
        if request.difficulty_levels:
            filtered_questions = [q for q in filtered_questions if q["Difficulty"] in request.difficulty_levels]
        if request.bloom_levels:
            filtered_questions = [q for q in filtered_questions if q["Bloom Level"] in request.bloom_levels]

        # Create DataFrame
        df = pd.DataFrame(filtered_questions)

        # Generate file based on format
        if request.format.lower() == "excel":
            file_path = os.path.join(download_dir, f"{download_id}.xlsx")

            # Create Excel with multiple sheets
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # All questions sheet
                df.to_excel(writer, sheet_name='All Questions', index=False)

                # Separate sheets by question type
                question_types = df['Question Type'].unique()
                for q_type in question_types:
                    type_df = df[df['Question Type'] == q_type]
                    sheet_name = q_type.replace(' ', '_')[:31]  # Excel sheet name limit
                    type_df.to_excel(writer, sheet_name=sheet_name, index=False)

                # Summary sheet
                summary_data = {
                    'Question Type': df['Question Type'].value_counts().index.tolist(),
                    'Count': df['Question Type'].value_counts().values.tolist(),
                    'Difficulty Distribution': [''] * len(df['Question Type'].value_counts()),
                    'Bloom Level Distribution': [''] * len(df['Question Type'].value_counts())
                }
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)

        elif request.format.lower() == "csv":
            file_path = os.path.join(download_dir, f"{download_id}.csv")
            df.to_csv(file_path, index=False)
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported format: {request.format}")

        return DownloadStatus(
            download_id=download_id,
            status="ready",
            file_path=file_path,
            created_at=datetime.now()
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to prepare download: {str(e)}")

@router.get("/download/{download_id}", tags=["Download"])
async def download_file(download_id: str):
    """Download prepared questions file."""
    try:
        download_dir = "upload/downloads"

        # Look for Excel file first, then CSV
        excel_path = os.path.join(download_dir, f"{download_id}.xlsx")
        csv_path = os.path.join(download_dir, f"{download_id}.csv")

        if os.path.exists(excel_path):
            return FileResponse(
                path=excel_path,
                media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                filename=f"questions_{download_id}.xlsx"
            )
        elif os.path.exists(csv_path):
            return FileResponse(
                path=csv_path,
                media_type='text/csv',
                filename=f"questions_{download_id}.csv"
            )
        else:
            raise HTTPException(status_code=404, detail="Download file not found")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download file: {str(e)}")

@router.get("/download/template/{subject}", tags=["Download"])
async def download_question_template(subject: str):
    """Download question template for specific subject."""
    try:
        template_dir = "question_template"
        template_file = f"{subject.lower()}_question_template.csv"
        template_path = os.path.join(template_dir, template_file)

        if not os.path.exists(template_path):
            raise HTTPException(status_code=404, detail=f"Template not found for subject: {subject}")

        return FileResponse(
            path=template_path,
            media_type='text/csv',
            filename=f"{subject}_question_template.csv"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download template: {str(e)}")

@router.get("/download/paper-template", tags=["Download"])
async def download_paper_template():
    """Download sample paper template."""
    try:
        template_path = "paper_template/sample_paper_template.csv"

        if not os.path.exists(template_path):
            raise HTTPException(status_code=404, detail="Paper template not found")

        return FileResponse(
            path=template_path,
            media_type='text/csv',
            filename="sample_paper_template.csv"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download paper template: {str(e)}")

@router.delete("/download/{download_id}", tags=["Download"])
async def cleanup_download(download_id: str):
    """Clean up downloaded files."""
    try:
        download_dir = "upload/downloads"

        excel_path = os.path.join(download_dir, f"{download_id}.xlsx")
        csv_path = os.path.join(download_dir, f"{download_id}.csv")

        deleted_files = []
        if os.path.exists(excel_path):
            os.remove(excel_path)
            deleted_files.append(excel_path)

        if os.path.exists(csv_path):
            os.remove(csv_path)
            deleted_files.append(csv_path)

        if not deleted_files:
            raise HTTPException(status_code=404, detail="Download files not found")

        return {
            "message": "Download files cleaned up successfully",
            "deleted_files": deleted_files
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cleanup download: {str(e)}")

@router.get("/download/status/{download_id}", response_model=DownloadStatus, tags=["Download"])
async def get_download_status(download_id: str):
    """Get download preparation status."""
    try:
        download_dir = "upload/downloads"

        excel_path = os.path.join(download_dir, f"{download_id}.xlsx")
        csv_path = os.path.join(download_dir, f"{download_id}.csv")

        if os.path.exists(excel_path):
            file_stats = os.stat(excel_path)
            return DownloadStatus(
                download_id=download_id,
                status="ready",
                file_path=excel_path,
                created_at=datetime.fromtimestamp(file_stats.st_ctime)
            )
        elif os.path.exists(csv_path):
            file_stats = os.stat(csv_path)
            return DownloadStatus(
                download_id=download_id,
                status="ready",
                file_path=csv_path,
                created_at=datetime.fromtimestamp(file_stats.st_ctime)
            )
        else:
            return DownloadStatus(
                download_id=download_id,
                status="not_found",
                created_at=datetime.now()
            )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get download status: {str(e)}")