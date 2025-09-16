"""
Excel export service for QGenAI application.
Provides comprehensive Excel export functionality for questions, reports, and templates.
"""

import os
import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.worksheet import Worksheet

class ExcelExportService:
    """Service for exporting data to Excel format with advanced formatting."""

    def __init__(self):
        self.downloads_dir = "upload/downloads"
        os.makedirs(self.downloads_dir, exist_ok=True)

    def create_questions_export(
        self,
        questions: List[Dict[str, Any]],
        document_name: str,
        export_options: Dict[str, Any] = None
    ) -> str:
        """
        Create Excel export for questions with multiple sheets and formatting.

        Args:
            questions: List of question dictionaries
            document_name: Name of the source document
            export_options: Export configuration options

        Returns:
            str: Path to the created Excel file
        """
        if not export_options:
            export_options = {}

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"questions_{document_name}_{timestamp}.xlsx"
        filepath = os.path.join(self.downloads_dir, filename)

        # Create workbook
        wb = Workbook()

        # Remove default sheet
        if "Sheet" in wb.sheetnames:
            wb.remove(wb["Sheet"])

        # Create questions dataframe
        df = pd.DataFrame(questions)

        # Create main questions sheet
        self._create_questions_sheet(wb, df, "All Questions")

        # Create sheets by question type
        if export_options.get("separate_by_type", True):
            question_types = df['Question Type'].unique() if 'Question Type' in df.columns else []
            for q_type in question_types:
                type_df = df[df['Question Type'] == q_type]
                sheet_name = self._safe_sheet_name(f"{q_type} Questions")
                self._create_questions_sheet(wb, type_df, sheet_name)

        # Create summary sheet
        if export_options.get("include_summary", True):
            self._create_summary_sheet(wb, df, document_name)

        # Create answer key sheet
        if export_options.get("include_answer_key", True):
            self._create_answer_key_sheet(wb, df)

        # Create difficulty analysis sheet
        if export_options.get("include_analysis", True):
            self._create_analysis_sheet(wb, df)

        # Save workbook
        wb.save(filepath)
        return filepath

    def create_paper_template_export(
        self,
        questions: List[Dict[str, Any]],
        paper_config: Dict[str, Any]
    ) -> str:
        """
        Create formatted question paper in Excel format.

        Args:
            questions: List of question dictionaries
            paper_config: Paper configuration (board, subject, time, etc.)

        Returns:
            str: Path to the created Excel file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"question_paper_{timestamp}.xlsx"
        filepath = os.path.join(self.downloads_dir, filename)

        wb = Workbook()
        ws = wb.active
        ws.title = "Question Paper"

        # Paper header
        self._add_paper_header(ws, paper_config)

        # Group questions by section
        sections = self._group_questions_by_section(questions)

        current_row = 8  # Start after header

        for section_name, section_questions in sections.items():
            current_row = self._add_section_to_paper(ws, section_name, section_questions, current_row)

        # Format the worksheet
        self._format_paper_worksheet(ws)

        wb.save(filepath)
        return filepath

    def create_report_export(
        self,
        report_data: Dict[str, Any],
        report_type: str = "generation_report"
    ) -> str:
        """
        Create comprehensive report in Excel format.

        Args:
            report_data: Report data dictionary
            report_type: Type of report to generate

        Returns:
            str: Path to the created Excel file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{report_type}_{timestamp}.xlsx"
        filepath = os.path.join(self.downloads_dir, filename)

        wb = Workbook()

        if report_type == "generation_report":
            self._create_generation_report(wb, report_data)
        elif report_type == "usage_report":
            self._create_usage_report(wb, report_data)
        elif report_type == "quality_report":
            self._create_quality_report(wb, report_data)

        wb.save(filepath)
        return filepath

    def _create_questions_sheet(self, wb: Workbook, df: pd.DataFrame, sheet_name: str):
        """Create a formatted questions sheet."""
        ws = wb.create_sheet(title=sheet_name)

        if df.empty:
            ws['A1'] = "No questions available"
            return

        # Add data
        for r in dataframe_to_rows(df, index=False, header=True):
            ws.append(r)

        # Format header row
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")

        for col in range(1, len(df.columns) + 1):
            cell = ws.cell(row=1, column=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

        # Add borders
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for row in ws.iter_rows(min_row=1, max_row=len(df) + 1, min_col=1, max_col=len(df.columns)):
            for cell in row:
                cell.border = thin_border

    def _create_summary_sheet(self, wb: Workbook, df: pd.DataFrame, document_name: str):
        """Create summary statistics sheet."""
        ws = wb.create_sheet(title="Summary")

        # Title
        ws['A1'] = f"Question Generation Summary - {document_name}"
        ws['A1'].font = Font(size=16, bold=True)
        ws.merge_cells('A1:D1')

        # Generation info
        ws['A3'] = "Generation Date:"
        ws['B3'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ws['A4'] = "Total Questions:"
        ws['B4'] = len(df)

        # Statistics tables
        row = 6

        # Question type distribution
        if 'Question Type' in df.columns:
            ws[f'A{row}'] = "Question Type Distribution"
            ws[f'A{row}'].font = Font(bold=True)
            type_counts = df['Question Type'].value_counts()

            row += 1
            ws[f'A{row}'] = "Type"
            ws[f'B{row}'] = "Count"
            ws[f'C{row}'] = "Percentage"

            for i, (q_type, count) in enumerate(type_counts.items()):
                row += 1
                ws[f'A{row}'] = q_type
                ws[f'B{row}'] = count
                ws[f'C{row}'] = f"{count/len(df)*100:.1f}%"

        # Difficulty distribution
        row += 3
        if 'Difficulty' in df.columns:
            ws[f'A{row}'] = "Difficulty Distribution"
            ws[f'A{row}'].font = Font(bold=True)
            diff_counts = df['Difficulty'].value_counts()

            row += 1
            ws[f'A{row}'] = "Level"
            ws[f'B{row}'] = "Count"
            ws[f'C{row}'] = "Percentage"

            for i, (level, count) in enumerate(diff_counts.items()):
                row += 1
                ws[f'A{row}'] = level
                ws[f'B{row}'] = count
                ws[f'C{row}'] = f"{count/len(df)*100:.1f}%"

        # Format summary sheet
        for col in ['A', 'B', 'C', 'D']:
            ws.column_dimensions[col].width = 20

    def _create_answer_key_sheet(self, wb: Workbook, df: pd.DataFrame):
        """Create answer key sheet."""
        ws = wb.create_sheet(title="Answer Key")

        # Title
        ws['A1'] = "Answer Key"
        ws['A1'].font = Font(size=16, bold=True)

        # Headers
        ws['A3'] = "Q.No"
        ws['B3'] = "Question Type"
        ws['C3'] = "Correct Answer"
        ws['D3'] = "Explanation"

        # Format headers
        for col in ['A3', 'B3', 'C3', 'D3']:
            ws[col].font = Font(bold=True)
            ws[col].fill = PatternFill(start_color="E0E0E0", end_color="E0E0E0", fill_type="solid")

        # Add answer data
        for i, row in df.iterrows():
            excel_row = i + 4
            ws[f'A{excel_row}'] = i + 1
            ws[f'B{excel_row}'] = row.get('Question Type', '')
            ws[f'C{excel_row}'] = row.get('Correct Answer', '')
            ws[f'D{excel_row}'] = row.get('Explanation', '')

        # Auto-adjust columns
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 30
        ws.column_dimensions['D'].width = 50

    def _create_analysis_sheet(self, wb: Workbook, df: pd.DataFrame):
        """Create detailed analysis sheet."""
        ws = wb.create_sheet(title="Analysis")

        # Title
        ws['A1'] = "Question Analysis"
        ws['A1'].font = Font(size=16, bold=True)

        row = 3

        # Bloom's taxonomy distribution
        if 'Bloom Level' in df.columns:
            ws[f'A{row}'] = "Bloom's Taxonomy Distribution"
            ws[f'A{row}'].font = Font(bold=True)
            bloom_counts = df['Bloom Level'].value_counts()

            row += 2
            for level, count in bloom_counts.items():
                ws[f'A{row}'] = level
                ws[f'B{row}'] = count
                ws[f'C{row}'] = f"{count/len(df)*100:.1f}%"
                row += 1

        # Marks distribution
        row += 2
        if 'Marks' in df.columns:
            ws[f'A{row}'] = "Marks Distribution"
            ws[f'A{row}'].font = Font(bold=True)
            marks_counts = df['Marks'].value_counts().sort_index()

            row += 2
            total_marks = 0
            for marks, count in marks_counts.items():
                ws[f'A{row}'] = f"{marks} marks"
                ws[f'B{row}'] = count
                ws[f'C{row}'] = marks * count
                total_marks += marks * count
                row += 1

            ws[f'A{row}'] = "Total Marks"
            ws[f'A{row}'].font = Font(bold=True)
            ws[f'C{row}'] = total_marks
            ws[f'C{row}'].font = Font(bold=True)

    def _add_paper_header(self, ws: Worksheet, paper_config: Dict[str, Any]):
        """Add formatted header to question paper."""
        # Title
        ws.merge_cells('A1:F1')
        ws['A1'] = paper_config.get('title', 'QUESTION PAPER')
        ws['A1'].font = Font(size=18, bold=True)
        ws['A1'].alignment = Alignment(horizontal='center')

        # Subject and details
        ws.merge_cells('A2:F2')
        ws['A2'] = f"SUBJECT: {paper_config.get('subject', 'SCIENCE')}"
        ws['A2'].font = Font(size=12, bold=True)
        ws['A2'].alignment = Alignment(horizontal='center')

        # Time and marks
        ws['A3'] = f"TIME: {paper_config.get('time', '3 Hours')}"
        ws['F3'] = f"MAXIMUM MARKS: {paper_config.get('max_marks', '80')}"
        ws['A3'].font = Font(bold=True)
        ws['F3'].font = Font(bold=True)

        # Instructions
        ws['A5'] = "GENERAL INSTRUCTIONS:"
        ws['A5'].font = Font(bold=True)

        instructions = paper_config.get('instructions', [
            "1. All questions are compulsory",
            "2. Read questions carefully before answering",
            "3. Show your work for numerical problems"
        ])

        for i, instruction in enumerate(instructions):
            ws[f'A{6+i}'] = instruction

    def _group_questions_by_section(self, questions: List[Dict[str, Any]]) -> Dict[str, List]:
        """Group questions by section/difficulty."""
        sections = {
            "Section A (Easy - 1 Mark)": [],
            "Section B (Medium - 2-3 Marks)": [],
            "Section C (Hard - 4-5 Marks)": []
        }

        for question in questions:
            marks = question.get('Marks', 1)
            difficulty = question.get('Difficulty', 'Easy')

            if marks == 1 or difficulty == 'Easy':
                sections["Section A (Easy - 1 Mark)"].append(question)
            elif marks <= 3 or difficulty == 'Medium':
                sections["Section B (Medium - 2-3 Marks)"].append(question)
            else:
                sections["Section C (Hard - 4-5 Marks)"].append(question)

        return {k: v for k, v in sections.items() if v}  # Remove empty sections

    def _add_section_to_paper(
        self,
        ws: Worksheet,
        section_name: str,
        questions: List[Dict[str, Any]],
        start_row: int
    ) -> int:
        """Add a section of questions to the paper."""
        # Section header
        ws.merge_cells(f'A{start_row}:F{start_row}')
        ws[f'A{start_row}'] = section_name
        ws[f'A{start_row}'].font = Font(size=14, bold=True)
        ws[f'A{start_row}'].fill = PatternFill(start_color="D0D0D0", end_color="D0D0D0", fill_type="solid")

        current_row = start_row + 2

        # Add questions
        for i, question in enumerate(questions):
            q_num = i + 1
            ws[f'A{current_row}'] = f"{q_num}."
            ws[f'B{current_row}'] = question.get('Question', '')

            # Add options for MCQ
            if question.get('Question Type') == 'MCQ':
                current_row += 1
                options = [
                    question.get('Option A', ''),
                    question.get('Option B', ''),
                    question.get('Option C', ''),
                    question.get('Option D', '')
                ]
                for j, option in enumerate(options):
                    if option:
                        ws[f'B{current_row}'] = f"({chr(65+j)}) {option}"
                        current_row += 1
            else:
                current_row += 1

            # Add marks
            ws[f'F{current_row-1}'] = f"[{question.get('Marks', 1)} marks]"
            current_row += 2

        return current_row + 1

    def _format_paper_worksheet(self, ws: Worksheet):
        """Apply formatting to the question paper worksheet."""
        # Set column widths
        ws.column_dimensions['A'].width = 5
        ws.column_dimensions['B'].width = 60
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 15
        ws.column_dimensions['F'].width = 12

        # Set row height for better readability
        for row in range(1, ws.max_row + 1):
            ws.row_dimensions[row].height = 20

    def _create_generation_report(self, wb: Workbook, report_data: Dict[str, Any]):
        """Create question generation report."""
        ws = wb.active
        ws.title = "Generation Report"

        # Implementation for generation report
        ws['A1'] = "Question Generation Report"
        ws['A1'].font = Font(size=16, bold=True)

        # Add report data
        row = 3
        for key, value in report_data.items():
            ws[f'A{row}'] = key
            ws[f'B{row}'] = str(value)
            row += 1

    def _create_usage_report(self, wb: Workbook, report_data: Dict[str, Any]):
        """Create usage statistics report."""
        ws = wb.active
        ws.title = "Usage Report"

        ws['A1'] = "Usage Statistics Report"
        ws['A1'].font = Font(size=16, bold=True)

        # Implementation for usage report
        # Add usage statistics, charts, etc.

    def _create_quality_report(self, wb: Workbook, report_data: Dict[str, Any]):
        """Create quality assessment report."""
        ws = wb.active
        ws.title = "Quality Report"

        ws['A1'] = "Question Quality Report"
        ws['A1'].font = Font(size=16, bold=True)

        # Implementation for quality report
        # Add quality metrics, confidence scores, etc.

    def _safe_sheet_name(self, name: str) -> str:
        """Create a safe Excel sheet name."""
        # Remove invalid characters and limit length
        invalid_chars = ['[', ']', ':', '*', '?', '/', '\\']
        for char in invalid_chars:
            name = name.replace(char, '_')

        return name[:31]  # Excel sheet name limit

    def cleanup_old_exports(self, days_old: int = 7):
        """Clean up old export files."""
        import time

        if not os.path.exists(self.downloads_dir):
            return

        current_time = time.time()
        cutoff_time = current_time - (days_old * 24 * 60 * 60)

        for filename in os.listdir(self.downloads_dir):
            filepath = os.path.join(self.downloads_dir, filename)
            if os.path.isfile(filepath):
                file_time = os.path.getmtime(filepath)
                if file_time < cutoff_time:
                    try:
                        os.remove(filepath)
                        print(f"Cleaned up old export: {filename}")
                    except Exception as e:
                        print(f"Failed to cleanup {filename}: {e}")


# Global service instance
excel_export_service = ExcelExportService()