"""
Advanced PDF Text Extraction Service with OCR and Mathematical Content Support.

This module provides comprehensive PDF text extraction with:
- OCR support for image-based PDFs
- Advanced chemical formula and equation preservation
- Multi-method extraction with intelligent selection
- Structure preservation and content enhancement
"""

import re
import logging
from typing import Dict, List, Optional, Tuple, Any, Set
from pathlib import Path
import tempfile
import base64
from io import BytesIO

# Core PDF processing libraries
import pdfplumber
import PyPDF2

# Advanced PDF processing
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

# OCR support
try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# Image processing
try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

# Mathematical content detection
try:
    import sympy
    SYMPY_AVAILABLE = True
except ImportError:
    SYMPY_AVAILABLE = False

logger = logging.getLogger(__name__)


class AdvancedPDFExtractionService:
    """
    Advanced PDF extraction service with OCR, mathematical content,
    and comprehensive text processing capabilities.
    """

    def __init__(self):
        """Initialize the advanced PDF extraction service."""
        self.extraction_methods = [
            ("advanced_pymupdf", self._extract_with_advanced_pymupdf),
            ("enhanced_pdfplumber", self._extract_with_enhanced_pdfplumber),
            ("pypdf2_fallback", self._extract_with_pypdf2),
        ]

        if OCR_AVAILABLE:
            self.extraction_methods.insert(0, ("ocr_hybrid", self._extract_with_ocr_hybrid))

        # Chemical and mathematical patterns
        self.chemical_patterns = self._init_chemical_patterns()
        self.math_patterns = self._init_math_patterns()

    def _init_chemical_patterns(self) -> List[str]:
        """Initialize chemical formula and reaction patterns."""
        return [
            r'[A-Z][a-z]?(?:\([A-Z][a-z]?\))?\d*(?:\+|\-)?',  # Chemical formulas
            r'\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?(?:\s*\+\s*\d*[A-Z][a-z]?\d*)*\s*→\s*\d*[A-Z][a-z]?\d*(?:\s*\+\s*\d*[A-Z][a-z]?\d*)*',  # Reactions
            r'pH\s*=?\s*\d+(?:\.\d+)?',  # pH values
            r'\d+(?:\.\d+)?\s*mol(?:/L|ar)?',  # Molar concentrations
            r'\d+(?:\.\d+)?\s*°C',  # Temperature
            r'[A-Z][a-z]?\d*\([a-z]+\)',  # Chemical states
            r'\[.*?\]',  # Concentration brackets
            r'K[a-z]*\s*=\s*\d+(?:\.\d+)?(?:\s*×\s*10\^?\-?\d+)?',  # Equilibrium constants
        ]

    def _init_math_patterns(self) -> List[str]:
        """Initialize mathematical expression patterns."""
        return [
            r'\d+(?:\.\d+)?\s*[×÷±∓]\s*\d+(?:\.\d+)?',  # Mathematical operations
            r'\d+(?:\.\d+)?\s*×\s*10\^?\-?\d+',  # Scientific notation
            r'[a-zA-Z]\s*=\s*\d+(?:\.\d+)?',  # Variable assignments
            r'\d+(?:\.\d+)?\s*%',  # Percentages
            r'√\d+',  # Square roots
            r'\d+\^\d+',  # Exponents
            r'\(\d+(?:\.\d+)?\)',  # Numbers in parentheses
        ]

    def extract_text_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF using advanced multi-method approach.

        Args:
            file_path: Path to the PDF file

        Returns:
            Dictionary containing extracted text, method used, and quality metrics
        """
        results = {}
        best_result = None
        best_score = 0

        logger.info(f"Starting advanced extraction for: {file_path}")

        for method_name, extraction_func in self.extraction_methods:
            try:
                logger.info(f"Trying extraction method: {method_name}")
                result = extraction_func(file_path)

                if result and result.get("text"):
                    # Enhanced quality assessment
                    quality_score = self._assess_advanced_text_quality(result["text"])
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
            # Advanced text cleaning and enhancement
            enhanced_text = self._enhance_extracted_text(best_result["text"])
            best_result["enhanced_text"] = enhanced_text
            best_result["original_text"] = best_result["text"]
            best_result["text"] = enhanced_text

            # Extract mathematical and chemical content
            chem_content = self._extract_chemical_content(enhanced_text)
            math_content = self._extract_mathematical_content(enhanced_text)

            best_result["chemical_formulas"] = chem_content
            best_result["mathematical_expressions"] = math_content

            logger.info(f"Best method: {best_result['method']} (score: {best_score:.2f})")
            logger.info(f"Extracted {len(chem_content)} chemical formulas, {len(math_content)} math expressions")

            return {
                "success": True,
                "text": enhanced_text,
                "method_used": best_result["method"],
                "quality_score": best_score,
                "chemical_formulas": chem_content,
                "mathematical_expressions": math_content,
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

    def _extract_with_ocr_hybrid(self, file_path: str) -> Dict[str, Any]:
        """Extract text using OCR hybrid approach for image-heavy PDFs."""
        if not OCR_AVAILABLE or not PYMUPDF_AVAILABLE:
            raise Exception("OCR or PyMuPDF not available")

        text_pages = []
        metadata = {"pages": 0, "ocr_pages": 0, "images_processed": 0}

        doc = fitz.open(file_path)
        metadata["pages"] = len(doc)

        for page_num in range(len(doc)):
            try:
                page = doc[page_num]

                # Try text extraction first
                page_text = page.get_text()

                # If text is minimal, use OCR
                if len(page_text.strip()) < 100:
                    metadata["ocr_pages"] += 1

                    # Convert page to image
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
                    img_data = pix.tobytes("png")

                    # OCR the image
                    image = Image.open(BytesIO(img_data))

                    # Preprocess image for better OCR
                    if CV2_AVAILABLE:
                        image = self._preprocess_image_for_ocr(image)

                    # Custom OCR config for scientific content
                    custom_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz()[]{}+-=→←↔°%.,;: '
                    ocr_text = pytesseract.image_to_string(image, config=custom_config)

                    if ocr_text.strip():
                        page_text = ocr_text
                        metadata["images_processed"] += 1

                # Process images separately for chemical diagrams
                image_list = page.get_images()
                for img_index in image_list:
                    try:
                        # Extract and OCR individual images
                        xref = img_index[0]
                        base_image = doc.extract_image(xref)
                        image_bytes = base_image["image"]

                        image = Image.open(BytesIO(image_bytes))

                        # OCR image with chemistry-specific config
                        chem_config = r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz()[]{}+-=→←↔°%.,;: '
                        img_text = pytesseract.image_to_string(image, config=chem_config)

                        if img_text.strip() and len(img_text.strip()) > 5:
                            page_text += f"\n[IMAGE_TEXT] {img_text.strip()}"

                    except Exception as img_e:
                        logger.warning(f"Failed to OCR image on page {page_num + 1}: {str(img_e)}")

                if page_text.strip():
                    text_pages.append(f"--- Page {page_num + 1} ---\n{page_text}")

            except Exception as e:
                logger.warning(f"OCR hybrid failed on page {page_num + 1}: {str(e)}")

        doc.close()

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _extract_with_advanced_pymupdf(self, file_path: str) -> Dict[str, Any]:
        """Extract text using advanced PyMuPDF with mathematical content preservation."""
        if not PYMUPDF_AVAILABLE:
            raise Exception("PyMuPDF not available")

        text_pages = []
        metadata = {"pages": 0, "images": 0, "drawings": 0, "math_regions": 0}

        doc = fitz.open(file_path)
        metadata["pages"] = len(doc)

        for page_num in range(len(doc)):
            try:
                page = doc[page_num]

                # Extract text with multiple methods
                text_methods = [
                    ("dict", page.get_text("dict")),
                    ("blocks", page.get_text("blocks")),
                    ("words", page.get_text("words")),
                ]

                page_text = ""
                best_text = ""
                best_score = 0

                for method_name, content in text_methods:
                    if method_name == "dict":
                        extracted = self._parse_advanced_pymupdf_dict(content)
                    elif method_name == "blocks":
                        extracted = self._parse_pymupdf_blocks(content)
                    else:  # words
                        extracted = self._parse_pymupdf_words(content)

                    score = self._assess_content_quality(extracted)
                    if score > best_score:
                        best_score = score
                        best_text = extracted

                page_text = best_text

                # Extract and process drawings (potential equations/diagrams)
                drawings = page.get_drawings()
                if drawings:
                    metadata["drawings"] += len(drawings)
                    # Convert drawings to text representations where possible
                    drawing_text = self._process_drawings_to_text(drawings)
                    if drawing_text:
                        page_text += f"\n[DIAGRAMS]\n{drawing_text}\n[/DIAGRAMS]"

                # Count images and extract if needed
                images = page.get_images()
                metadata["images"] += len(images)

                if page_text.strip():
                    text_pages.append(f"--- Page {page_num + 1} ---\n{page_text}")

            except Exception as e:
                logger.warning(f"Advanced PyMuPDF failed on page {page_num + 1}: {str(e)}")

        doc.close()

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _extract_with_enhanced_pdfplumber(self, file_path: str) -> Dict[str, Any]:
        """Extract text using enhanced pdfplumber with table and layout preservation."""
        text_pages = []
        metadata = {"pages": 0, "tables": 0, "figures": 0}

        with pdfplumber.open(file_path) as pdf:
            metadata["pages"] = len(pdf.pages)

            for page_num, page in enumerate(pdf.pages):
                try:
                    # Extract text with multiple strategies
                    strategies = [
                        {"layout": True, "x_tolerance": 1, "y_tolerance": 1},
                        {"layout": True, "x_tolerance": 3, "y_tolerance": 3},
                        {"layout": False},
                    ]

                    page_text = ""
                    best_text = ""
                    best_score = 0

                    for strategy in strategies:
                        try:
                            extracted = page.extract_text(**strategy)
                            if extracted:
                                score = self._assess_content_quality(extracted)
                                if score > best_score:
                                    best_score = score
                                    best_text = extracted
                        except:
                            continue

                    page_text = best_text if best_text else ""

                    # Extract tables with enhanced processing
                    tables = page.extract_tables()
                    if tables:
                        metadata["tables"] += len(tables)
                        for table_idx, table in enumerate(tables):
                            table_text = self._process_table_advanced(table)
                            page_text += f"\n\n[TABLE {table_idx + 1}]\n{table_text}\n[/TABLE {table_idx + 1}]"

                    # Extract text from specific regions (potential formula areas)
                    formula_regions = self._detect_formula_regions(page)
                    for region in formula_regions:
                        try:
                            region_text = page.within_bbox(region).extract_text()
                            if region_text and region_text.strip():
                                page_text += f"\n[FORMULA_REGION] {region_text.strip()}"
                        except:
                            continue

                    if page_text.strip():
                        text_pages.append(f"--- Page {page_num + 1} ---\n{page_text}")

                except Exception as e:
                    logger.warning(f"Enhanced pdfplumber failed on page {page_num + 1}: {str(e)}")

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _extract_with_pypdf2(self, file_path: str) -> Dict[str, Any]:
        """Extract text using PyPDF2 as fallback."""
        text_pages = []
        metadata = {"pages": 0}

        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            metadata["pages"] = len(pdf_reader.pages)

            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        # Apply basic enhancement
                        enhanced_text = self._basic_text_enhancement(page_text)
                        text_pages.append(f"--- Page {page_num + 1} ---\n{enhanced_text}")
                except Exception as e:
                    logger.warning(f"PyPDF2 failed on page {page_num + 1}: {str(e)}")

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _parse_advanced_pymupdf_dict(self, text_dict: Dict) -> str:
        """Parse PyMuPDF text dictionary with advanced formatting preservation."""
        text_lines = []
        current_paragraph = []

        for block in text_dict.get("blocks", []):
            if "lines" in block:  # Text block
                block_lines = []

                for line in block["lines"]:
                    line_text = ""
                    line_fonts = []

                    for span in line["spans"]:
                        text = span.get("text", "")
                        font = span.get("font", "")
                        size = span.get("size", 0)
                        flags = span.get("flags", 0)

                        # Preserve mathematical symbols and chemical formulas
                        text = self._preserve_advanced_symbols(text)

                        # Detect subscripts and superscripts based on font size
                        if size > 0:
                            line_fonts.append(size)

                        # Handle special formatting (bold, italic, etc.)
                        if flags & 2**4:  # Bold
                            text = f"**{text}**"
                        if flags & 2**1:  # Italic
                            text = f"*{text}*"

                        line_text += text

                    # Detect if this is a formula line based on content
                    if self._is_formula_line(line_text):
                        line_text = f"[FORMULA] {line_text} [/FORMULA]"

                    if line_text.strip():
                        block_lines.append(line_text.strip())

                if block_lines:
                    # Check if this is a new paragraph or continuation
                    block_text = " ".join(block_lines)
                    if self._is_new_paragraph(block_text):
                        if current_paragraph:
                            text_lines.append(" ".join(current_paragraph))
                            current_paragraph = []
                        current_paragraph = [block_text]
                    else:
                        current_paragraph.append(block_text)

        # Add final paragraph
        if current_paragraph:
            text_lines.append(" ".join(current_paragraph))

        return "\n\n".join(text_lines)

    def _parse_pymupdf_blocks(self, blocks: List) -> str:
        """Parse PyMuPDF blocks format."""
        text_lines = []
        for block in blocks:
            if len(block) >= 5:  # Text block
                block_text = block[4].strip()
                if block_text:
                    enhanced_text = self._preserve_advanced_symbols(block_text)
                    text_lines.append(enhanced_text)
        return "\n\n".join(text_lines)

    def _parse_pymupdf_words(self, words: List) -> str:
        """Parse PyMuPDF words format and reconstruct text."""
        if not words:
            return ""

        # Group words by lines based on y-coordinates
        lines = {}
        for word in words:
            if len(word) >= 5:
                x0, y0, x1, y1, text, block_no, line_no, word_no = word[:8]
                line_key = f"{block_no}_{line_no}"
                if line_key not in lines:
                    lines[line_key] = []
                lines[line_key].append((x0, text))

        # Sort and join words within each line
        text_lines = []
        for line_key in sorted(lines.keys()):
            # Sort words by x-coordinate
            words_in_line = sorted(lines[line_key], key=lambda x: x[0])
            line_text = " ".join([word[1] for word in words_in_line])
            if line_text.strip():
                enhanced_text = self._preserve_advanced_symbols(line_text)
                text_lines.append(enhanced_text)

        return "\n".join(text_lines)

    def _preserve_advanced_symbols(self, text: str) -> str:
        """Preserve advanced mathematical and chemical symbols."""
        # Extended symbol preservation
        symbol_map = {
            "→": " → ",  # Reaction arrow
            "←": " ← ",  # Reverse arrow
            "↔": " ↔ ",  # Equilibrium arrow
            "⇌": " ⇌ ",  # Double arrow
            "±": " ± ",  # Plus-minus
            "∓": " ∓ ",  # Minus-plus
            "×": " × ",  # Multiplication
            "÷": " ÷ ",  # Division
            "≥": " ≥ ",  # Greater than or equal
            "≤": " ≤ ",  # Less than or equal
            "≠": " ≠ ",  # Not equal
            "≈": " ≈ ",  # Approximately equal
            "∝": " ∝ ",  # Proportional to
            "∞": " ∞ ",  # Infinity
            "°C": "°C",  # Celsius
            "°F": "°F",  # Fahrenheit
            "°K": "°K",  # Kelvin
            "pH": "pH",  # pH notation
            "Δ": "Δ",    # Delta
            "λ": "λ",    # Lambda
            "μ": "μ",    # Mu
            "π": "π",    # Pi
            "α": "α",    # Alpha
            "β": "β",    # Beta
            "γ": "γ",    # Gamma
            "Ω": "Ω",    # Omega
        }

        for symbol, replacement in symbol_map.items():
            text = text.replace(symbol, replacement)

        # Preserve chemical formulas with improved regex
        # Handle subscripts and superscripts
        text = re.sub(r'([A-Z][a-z]?)(\d+)', r'\1₍\2₎', text)  # Subscripts
        text = re.sub(r'(\d+)([A-Z][a-z]?)', r'⁽\1⁾\2', text)  # Superscripts for charges

        # Preserve mathematical expressions
        text = re.sub(r'(\d+)\s*×\s*10\^(\d+)', r'\1 × 10^\2', text)  # Scientific notation
        text = re.sub(r'(\d+)\s*×\s*10\^?-(\d+)', r'\1 × 10^-\2', text)  # Negative exponents

        return text

    def _is_formula_line(self, text: str) -> bool:
        """Detect if a line contains chemical formulas or equations."""
        # Check for chemical reaction patterns
        if "→" in text or "←" in text or "⇌" in text:
            return True

        # Check for chemical formula patterns
        chem_pattern = r'[A-Z][a-z]?\d*(?:\([a-z]+\))?(?:\s*[+\-]\s*)*'
        if re.search(f'({chem_pattern}){{2,}}', text):
            return True

        # Check for mathematical expressions
        math_indicators = ['=', '×', '÷', '±', '∓', '^', 'mol', 'pH', '%']
        if any(indicator in text for indicator in math_indicators):
            return True

        return False

    def _is_new_paragraph(self, text: str) -> bool:
        """Determine if text should start a new paragraph."""
        # Check for paragraph indicators
        paragraph_indicators = [
            r'^[A-Z].*\.$',  # Starts with capital, ends with period
            r'^\d+\.',       # Numbered list
            r'^[A-Z][A-Z\s]+$',  # All caps title
            r'^Activity\s+\d+',   # Activity sections
            r'^Do You Know',      # Information boxes
        ]

        for pattern in paragraph_indicators:
            if re.match(pattern, text.strip()):
                return True

        return False

    def _detect_formula_regions(self, page) -> List[Tuple[float, float, float, float]]:
        """Detect potential formula regions on a page."""
        regions = []

        try:
            # Look for specific layout patterns that might contain formulas
            chars = page.chars

            # Group characters by line
            lines = {}
            for char in chars:
                y = round(char['top'])
                if y not in lines:
                    lines[y] = []
                lines[y].append(char)

            # Look for lines with mathematical symbols
            for y, line_chars in lines.items():
                line_text = ''.join([c['text'] for c in line_chars])
                if self._is_formula_line(line_text):
                    # Create bounding box for this line
                    x0 = min([c['x0'] for c in line_chars])
                    x1 = max([c['x1'] for c in line_chars])
                    y0 = min([c['top'] for c in line_chars])
                    y1 = max([c['bottom'] for c in line_chars])
                    regions.append((x0, y0, x1, y1))

        except Exception as e:
            logger.warning(f"Failed to detect formula regions: {str(e)}")

        return regions

    def _process_table_advanced(self, table: List[List]) -> str:
        """Process table with advanced formatting."""
        if not table:
            return ""

        # Determine column widths
        max_cols = max(len(row) for row in table if row)
        col_widths = [0] * max_cols

        # Calculate widths
        for row in table:
            if row:
                for i, cell in enumerate(row):
                    if cell and i < max_cols:
                        col_widths[i] = max(col_widths[i], len(str(cell)))

        # Format table
        formatted_rows = []
        for row in table:
            if row:
                formatted_cells = []
                for i in range(max_cols):
                    cell = row[i] if i < len(row) and row[i] else ""
                    # Preserve chemical formulas in cells
                    cell = self._preserve_advanced_symbols(str(cell))
                    formatted_cells.append(cell.ljust(col_widths[i]))
                formatted_rows.append(" | ".join(formatted_cells))

        return "\n".join(formatted_rows)

    def _process_drawings_to_text(self, drawings: List) -> str:
        """Convert drawing objects to text representations where possible."""
        drawing_descriptions = []

        for drawing in drawings:
            try:
                # Analyze drawing properties
                items = drawing.get("items", [])
                if items:
                    # Check if this might be a chemical structure or equation
                    drawing_type = self._classify_drawing(items)
                    drawing_descriptions.append(f"[{drawing_type}]")
            except:
                continue

        return "\n".join(drawing_descriptions)

    def _classify_drawing(self, items: List) -> str:
        """Classify drawing type based on items."""
        # Simple heuristic classification
        if len(items) > 10:
            return "COMPLEX_DIAGRAM"
        elif len(items) > 5:
            return "CHEMICAL_STRUCTURE"
        else:
            return "SIMPLE_DIAGRAM"

    def _preprocess_image_for_ocr(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR results."""
        if not CV2_AVAILABLE:
            return image

        # Convert PIL to OpenCV
        img_array = np.array(image)
        if len(img_array.shape) == 3:
            img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        # Apply preprocessing
        # 1. Convert to grayscale
        gray = cv2.cvtColor(img_array, cv2.COLOR_BGR2GRAY)

        # 2. Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray)

        # 3. Apply threshold to get binary image
        _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # 4. Morphological operations to clean up
        kernel = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

        # Convert back to PIL
        return Image.fromarray(cleaned)

    def _extract_chemical_content(self, text: str) -> List[str]:
        """Extract chemical formulas and reactions from text."""
        chemical_content = set()

        for pattern in self.chemical_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            chemical_content.update(matches)

        return list(chemical_content)

    def _extract_mathematical_content(self, text: str) -> List[str]:
        """Extract mathematical expressions from text."""
        math_content = set()

        for pattern in self.math_patterns:
            matches = re.findall(pattern, text)
            math_content.update(matches)

        return list(math_content)

    def _assess_advanced_text_quality(self, text: str) -> float:
        """Advanced quality assessment including chemical and mathematical content."""
        if not text or len(text.strip()) < 10:
            return 0.0

        score = 0.5  # Base score

        # Length bonus
        length_score = min(len(text) / 15000, 0.15)
        score += length_score

        # Chemical content preservation
        chem_content = self._extract_chemical_content(text)
        if chem_content:
            score += min(len(chem_content) * 0.02, 0.2)

        # Mathematical content preservation
        math_content = self._extract_mathematical_content(text)
        if math_content:
            score += min(len(math_content) * 0.02, 0.15)

        # Structure preservation (headers, sections)
        structure_indicators = ['---', '##', '###', '[TABLE]', '[FORMULA]']
        structure_count = sum(text.count(indicator) for indicator in structure_indicators)
        score += min(structure_count * 0.01, 0.1)

        # Coherence check
        sentences = text.split('.')
        meaningful_sentences = sum(1 for s in sentences if len(s.strip()) > 10 and ' ' in s)
        if len(sentences) > 0:
            coherence_ratio = meaningful_sentences / len(sentences)
            score += coherence_ratio * 0.1

        return max(0.0, min(1.0, score))

    def _assess_content_quality(self, text: str) -> float:
        """Quick content quality assessment."""
        if not text:
            return 0.0

        # Basic metrics
        words = text.split()
        if not words:
            return 0.0

        # Check for meaningful content
        meaningful_words = sum(1 for word in words if len(word) > 2 and word.isalpha())
        quality = meaningful_words / len(words) if words else 0

        # Bonus for chemical/mathematical content
        if any(pattern in text for pattern in ['=', '→', 'pH', 'mol', '°C']):
            quality += 0.2

        return min(1.0, quality)

    def _basic_text_enhancement(self, text: str) -> str:
        """Apply basic text enhancement."""
        # Fix common spacing issues
        text = re.sub(r'\s+', ' ', text)

        # Preserve some chemical symbols
        text = text.replace(' - ', ' → ')

        return text.strip()

    def _enhance_extracted_text(self, text: str) -> str:
        """Comprehensive text enhancement and cleaning."""
        if not text:
            return ""

        # 1. Fix broken chemical formulas
        text = self._fix_chemical_formulas(text)

        # 2. Fix mathematical expressions
        text = self._fix_mathematical_expressions(text)

        # 3. Improve structure
        text = self._improve_text_structure(text)

        # 4. Clean artifacts
        text = self._clean_extraction_artifacts(text)

        return text

    def _fix_chemical_formulas(self, text: str) -> str:
        """Fix broken chemical formulas."""
        # Fix common formula breaks
        fixes = [
            (r'H\s+2\s+O', 'H₂O'),
            (r'N\s+a\s+C\s+l', 'NaCl'),
            (r'C\s+a\s*\(\s*O\s+H\s*\)\s*2', 'Ca(OH)₂'),
            (r'N\s+a\s+H\s+C\s+O\s+3', 'NaHCO₃'),
            (r'C\s+a\s+S\s+O\s+4', 'CaSO₄'),
            (r'H\s+C\s+l', 'HCl'),
            (r'N\s+a\s+O\s+H', 'NaOH'),
        ]

        for pattern, replacement in fixes:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        return text

    def _fix_mathematical_expressions(self, text: str) -> str:
        """Fix broken mathematical expressions."""
        # Fix common math expression breaks
        fixes = [
            (r'(\d+)\s*×\s*10\s*\^\s*(\d+)', r'\1 × 10^\2'),
            (r'(\d+)\s*×\s*10\s*\^\s*-\s*(\d+)', r'\1 × 10^-\2'),
            (r'p\s*H\s*=\s*(\d+)', r'pH = \1'),
            (r'(\d+)\s*°\s*C', r'\1°C'),
            (r'(\d+)\s*mol\s*/\s*L', r'\1 mol/L'),
        ]

        for pattern, replacement in fixes:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        return text

    def _improve_text_structure(self, text: str) -> str:
        """Improve overall text structure."""
        # Fix paragraph breaks
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)

        # Improve section headers
        text = re.sub(r'--- Page \d+ ---', '\n\n--- Page Break ---\n\n', text)

        # Fix list items
        text = re.sub(r'\n(\d+)\.\s*([A-Z])', r'\n\n\1. \2', text)

        return text

    def _clean_extraction_artifacts(self, text: str) -> str:
        """Clean common extraction artifacts."""
        # Remove excessive spaces
        text = re.sub(r' {3,}', '  ', text)

        # Remove broken words
        text = re.sub(r'\b[a-zA-Z]\s+[a-zA-Z]\s+[a-zA-Z]\b', lambda m: m.group().replace(' ', ''), text)

        # Remove line artifacts
        lines = text.split('\n')
        clean_lines = []
        for line in lines:
            line = line.strip()
            # Skip lines that are mostly artifacts
            if len(line) > 0 and not re.match(r'^[^\w\s]{3,}$', line):
                clean_lines.append(line)

        return '\n'.join(clean_lines)


# Global service instance
_advanced_extraction_service: Optional[AdvancedPDFExtractionService] = None


def get_advanced_extraction_service() -> AdvancedPDFExtractionService:
    """
    Get or create the global advanced PDF extraction service instance.

    Returns:
        AdvancedPDFExtractionService instance
    """
    global _advanced_extraction_service
    if _advanced_extraction_service is None:
        _advanced_extraction_service = AdvancedPDFExtractionService()
    return _advanced_extraction_service