"""
Enhanced text extraction service with multi-method PDF processing.

This module provides comprehensive text extraction capabilities using
multiple PDF libraries with fallback hierarchy for better content preservation.
"""

import re
import logging
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import tempfile

# PDF processing libraries
import pdfplumber
import PyPDF2
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

# Document processing
try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

logger = logging.getLogger(__name__)


class EnhancedTextExtractionService:
    """
    Enhanced text extraction service with multiple methods and fallback hierarchy.

    Processing order:
    1. pdfplumber (best for layout-preserved text)
    2. PyPDF2 (good for standard PDFs)
    3. PyMuPDF (best for complex layouts and equations)
    4. Text cleaning and normalization
    """

    def __init__(self):
        """Initialize the enhanced text extraction service."""
        self.extraction_methods = [
            ("pdfplumber", self._extract_with_pdfplumber),
            ("PyPDF2", self._extract_with_pypdf2),
        ]

        if PYMUPDF_AVAILABLE:
            self.extraction_methods.append(("PyMuPDF", self._extract_with_pymupdf))

    def extract_text_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF using multiple methods with quality assessment.

        Args:
            file_path: Path to the PDF file

        Returns:
            Dictionary containing extracted text, method used, and quality metrics
        """
        results = {}
        best_result = None
        best_score = 0

        logger.info(f"Starting multi-method extraction for: {file_path}")

        for method_name, extraction_func in self.extraction_methods:
            try:
                logger.info(f"Trying extraction method: {method_name}")
                result = extraction_func(file_path)

                if result and result.get("text"):
                    # Assess quality of extraction
                    quality_score = self._assess_text_quality(result["text"])
                    result["quality_score"] = quality_score
                    result["method"] = method_name

                    results[method_name] = result

                    logger.info(f"{method_name} - Quality score: {quality_score:.2f}")

                    if quality_score > best_score:
                        best_score = quality_score
                        best_result = result

            except Exception as e:
                logger.warning(f"Method {method_name} failed: {str(e)}")
                results[method_name] = {"error": str(e)}

        if best_result:
            # Clean and normalize the best result
            cleaned_text = self._clean_and_normalize_text(best_result["text"])
            best_result["cleaned_text"] = cleaned_text
            best_result["original_text"] = best_result["text"]
            best_result["text"] = cleaned_text

            logger.info(f"Best method: {best_result['method']} (score: {best_score:.2f})")

            return {
                "success": True,
                "text": cleaned_text,
                "method_used": best_result["method"],
                "quality_score": best_score,
                "all_results": results,
                "metadata": best_result.get("metadata", {})
            }
        else:
            logger.error("All extraction methods failed")
            return {
                "success": False,
                "text": "",
                "method_used": "none",
                "quality_score": 0,
                "all_results": results,
                "error": "All extraction methods failed"
            }

    def _extract_with_pdfplumber(self, file_path: str) -> Dict[str, Any]:
        """Extract text using pdfplumber (best for layout preservation)."""
        text_pages = []
        metadata = {"pages": 0, "tables": 0, "figures": 0}

        with pdfplumber.open(file_path) as pdf:
            metadata["pages"] = len(pdf.pages)

            for page_num, page in enumerate(pdf.pages):
                try:
                    # Extract text with layout preservation
                    page_text = page.extract_text(layout=True, x_tolerance=2, y_tolerance=2)

                    if page_text:
                        # Preserve structure better
                        page_text = self._preserve_structure(page_text)
                        text_pages.append(f"--- Page {page_num + 1} ---\n{page_text}")

                    # Count tables
                    tables = page.extract_tables()
                    if tables:
                        metadata["tables"] += len(tables)
                        # Add table content as text
                        for table in tables:
                            table_text = self._table_to_text(table)
                            text_pages.append(f"\n[TABLE]\n{table_text}\n[/TABLE]\n")

                except Exception as e:
                    logger.warning(f"pdfplumber failed on page {page_num + 1}: {str(e)}")

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _extract_with_pypdf2(self, file_path: str) -> Dict[str, Any]:
        """Extract text using PyPDF2 (good for standard PDFs)."""
        text_pages = []
        metadata = {"pages": 0}

        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            metadata["pages"] = len(pdf_reader.pages)

            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text_pages.append(f"--- Page {page_num + 1} ---\n{page_text}")
                except Exception as e:
                    logger.warning(f"PyPDF2 failed on page {page_num + 1}: {str(e)}")

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _extract_with_pymupdf(self, file_path: str) -> Dict[str, Any]:
        """Extract text using PyMuPDF (best for complex layouts and equations)."""
        text_pages = []
        metadata = {"pages": 0, "images": 0, "drawings": 0}

        doc = fitz.open(file_path)
        metadata["pages"] = len(doc)

        for page_num in range(len(doc)):
            try:
                page = doc[page_num]

                # Extract text with formatting preservation
                text_dict = page.get_text("dict")
                page_text = self._parse_pymupdf_dict(text_dict)

                if page_text:
                    text_pages.append(f"--- Page {page_num + 1} ---\n{page_text}")

                # Count images and drawings
                image_list = page.get_images()
                drawing_list = page.get_drawings()
                metadata["images"] += len(image_list)
                metadata["drawings"] += len(drawing_list)

            except Exception as e:
                logger.warning(f"PyMuPDF failed on page {page_num + 1}: {str(e)}")

        doc.close()

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _parse_pymupdf_dict(self, text_dict: Dict) -> str:
        """Parse PyMuPDF text dictionary to preserve formatting and equations."""
        text_lines = []

        for block in text_dict.get("blocks", []):
            if "lines" in block:  # Text block
                block_lines = []
                for line in block["lines"]:
                    line_text = ""
                    for span in line["spans"]:
                        text = span.get("text", "")
                        # Preserve mathematical symbols and subscripts/superscripts
                        text = self._preserve_math_symbols(text)
                        line_text += text

                    if line_text.strip():
                        block_lines.append(line_text.strip())

                if block_lines:
                    text_lines.append(" ".join(block_lines))

        return "\n".join(text_lines)

    def _preserve_math_symbols(self, text: str) -> str:
        """Preserve mathematical symbols and chemical formulas."""
        # Common chemical and mathematical symbol mappings
        symbol_map = {
            "→": " → ",  # Reaction arrow
            "⇌": " ⇌ ",  # Equilibrium arrow
            "±": " ± ",  # Plus-minus
            "×": " × ",  # Multiplication
            "÷": " ÷ ",  # Division
            "≥": " ≥ ",  # Greater than or equal
            "≤": " ≤ ",  # Less than or equal
            "≠": " ≠ ",  # Not equal
            "°C": "°C",  # Celsius
            "pH": "pH",  # pH notation
        }

        for symbol, replacement in symbol_map.items():
            text = text.replace(symbol, replacement)

        # Preserve chemical formulas (like H2O, NaCl, etc.)
        text = re.sub(r'([A-Z][a-z]?)(\d+)', r'\1_\2', text)  # H2O -> H_2O

        return text

    def _preserve_structure(self, text: str) -> str:
        """Preserve document structure and formatting."""
        # Preserve headers and sections
        lines = text.split('\n')
        structured_lines = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Detect headers (all caps, numbers, etc.)
            if self._is_likely_header(line):
                structured_lines.append(f"\n## {line}\n")
            elif self._is_likely_subheader(line):
                structured_lines.append(f"\n### {line}\n")
            else:
                structured_lines.append(line)

        return "\n".join(structured_lines)

    def _is_likely_header(self, line: str) -> bool:
        """Check if a line is likely a header."""
        # Check for chapter/section patterns
        patterns = [
            r'^CHAPTER\s+\d+',
            r'^\d+\.\d+\s+[A-Z][^a-z]*$',
            r'^[A-Z\s]+$',  # All caps
        ]

        for pattern in patterns:
            if re.match(pattern, line):
                return True

        return False

    def _is_likely_subheader(self, line: str) -> bool:
        """Check if a line is likely a subheader."""
        patterns = [
            r'^\d+\.\d+\.\d+\s+',
            r'^Activity\s+\d+',
            r'^Do You Know\?',
            r'^QUESTIONS',
        ]

        for pattern in patterns:
            if re.match(pattern, line):
                return True

        return False

    def _table_to_text(self, table: List[List]) -> str:
        """Convert table data to readable text format."""
        if not table:
            return ""

        text_rows = []
        for row in table:
            if row:
                # Filter out None values and convert to strings
                row_text = [str(cell) if cell is not None else "" for cell in row]
                text_rows.append(" | ".join(row_text))

        return "\n".join(text_rows)

    def _assess_text_quality(self, text: str) -> float:
        """
        Assess the quality of extracted text.

        Returns:
            Quality score from 0.0 to 1.0
        """
        if not text or len(text.strip()) < 10:
            return 0.0

        score = 0.5  # Base score

        # Length bonus (more text usually means better extraction)
        length_score = min(len(text) / 10000, 0.2)  # Up to 0.2 bonus
        score += length_score

        # Check for repeated characters (sign of poor OCR)
        repeated_char_penalty = self._count_repeated_chars(text) * 0.1
        score -= repeated_char_penalty

        # Check for meaningful words
        words = text.split()
        meaningful_words = sum(1 for word in words if len(word) > 3 and word.isalpha())
        if len(words) > 0:
            meaningful_ratio = meaningful_words / len(words)
            score += meaningful_ratio * 0.2

        # Check for chemical/mathematical content preservation
        chem_math_score = self._assess_chem_math_content(text)
        score += chem_math_score * 0.1

        return max(0.0, min(1.0, score))

    def _count_repeated_chars(self, text: str) -> float:
        """Count the ratio of excessively repeated characters."""
        # Look for patterns like "AAAAAA" or "111111"
        repeated_patterns = re.findall(r'(.)\1{4,}', text)
        if not text:
            return 0.0
        return len(repeated_patterns) / len(text)

    def _assess_chem_math_content(self, text: str) -> float:
        """Assess preservation of chemical and mathematical content."""
        # Look for chemical formulas, equations, mathematical expressions
        chem_patterns = [
            r'[A-Z][a-z]?\d+',  # Chemical formulas like H2O, NaCl
            r'pH\s*=\s*\d+',    # pH values
            r'\d+\s*°C',        # Temperature
            r'mol/L',           # Concentration units
            r'[A-Za-z]+\s*→\s*[A-Za-z]+',  # Chemical reactions
        ]

        score = 0.0
        for pattern in chem_patterns:
            matches = re.findall(pattern, text)
            if matches:
                score += 0.2

        return min(1.0, score)

    def _clean_and_normalize_text(self, text: str) -> str:
        """Clean and normalize extracted text."""
        if not text:
            return ""

        # Remove excessive repeated characters (but preserve intentional ones)
        text = re.sub(r'(.)\1{5,}', r'\1\1', text)  # Reduce 6+ repeats to 2

        # Fix spacing issues
        text = re.sub(r'\s+', ' ', text)  # Multiple spaces to single space
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)  # Multiple newlines to double

        # Preserve section breaks
        text = re.sub(r'--- Page \d+ ---', '\n\n--- Page Break ---\n\n', text)

        # Clean up common OCR artifacts
        text = re.sub(r'[^\w\s.,;:!?()\[\]{}\'\"°→⇌±×÷≥≤≠-]', ' ', text)

        # Restore chemical formulas
        text = re.sub(r'([A-Z][a-z]?)_(\d+)', r'\1\2', text)  # H_2O -> H2O

        # Remove lines that are mostly garbage
        lines = text.split('\n')
        clean_lines = []
        for line in lines:
            line = line.strip()
            if line and self._is_meaningful_line(line):
                clean_lines.append(line)

        return '\n'.join(clean_lines)

    def _is_meaningful_line(self, line: str) -> bool:
        """Check if a line contains meaningful content."""
        if len(line) < 3:
            return False

        # Check if line is mostly alphabetic or contains meaningful content
        word_chars = sum(1 for c in line if c.isalnum() or c.isspace())
        if len(line) > 0 and word_chars / len(line) < 0.5:
            return False

        # Check for excessive repetition within the line
        if re.search(r'(.{2,})\1{3,}', line):
            return False

        return True

    def extract_text_from_docx(self, file_path: str) -> Dict[str, Any]:
        """Extract text from DOCX files."""
        if not DOCX_AVAILABLE:
            return {
                "success": False,
                "text": "",
                "error": "python-docx not available"
            }

        try:
            doc = Document(file_path)
            paragraphs = []

            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text.strip())

            text = '\n\n'.join(paragraphs)
            cleaned_text = self._clean_and_normalize_text(text)

            return {
                "success": True,
                "text": cleaned_text,
                "method_used": "python-docx",
                "quality_score": self._assess_text_quality(cleaned_text),
                "metadata": {"paragraphs": len(paragraphs)}
            }

        except Exception as e:
            return {
                "success": False,
                "text": "",
                "error": str(e)
            }

    def extract_text_from_file(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from various file formats.

        Args:
            file_path: Path to the file

        Returns:
            Dictionary containing extracted text and metadata
        """
        file_path = Path(file_path)

        if not file_path.exists():
            return {
                "success": False,
                "text": "",
                "error": f"File not found: {file_path}"
            }

        extension = file_path.suffix.lower()

        if extension == '.pdf':
            return self.extract_text_from_pdf(str(file_path))
        elif extension in ['.docx', '.doc']:
            return self.extract_text_from_docx(str(file_path))
        elif extension == '.txt':
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
                cleaned_text = self._clean_and_normalize_text(text)
                return {
                    "success": True,
                    "text": cleaned_text,
                    "method_used": "direct_read",
                    "quality_score": self._assess_text_quality(cleaned_text)
                }
            except Exception as e:
                return {
                    "success": False,
                    "text": "",
                    "error": str(e)
                }
        else:
            return {
                "success": False,
                "text": "",
                "error": f"Unsupported file format: {extension}"
            }


# Global service instance
_enhanced_extraction_service: Optional[EnhancedTextExtractionService] = None


def get_enhanced_extraction_service() -> EnhancedTextExtractionService:
    """
    Get or create the global enhanced text extraction service instance.

    Returns:
        EnhancedTextExtractionService instance
    """
    global _enhanced_extraction_service
    if _enhanced_extraction_service is None:
        _enhanced_extraction_service = EnhancedTextExtractionService()
    return _enhanced_extraction_service