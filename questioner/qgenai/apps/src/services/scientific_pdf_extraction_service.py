"""
Scientific PDF Text Extraction Service with Mathematical and Chemical Content Support.

This module provides scientific PDF text extraction with:
- Advanced chemical formula and equation detection and parsing
- Mathematical expression detection and enhancement
- SymPy integration for equation validation
- ChemPy integration for chemical equation processing
- Structure preservation and content enhancement
"""

import re
import logging
from typing import Dict, List, Optional, Tuple, Any, Set
from pathlib import Path
import json

# Core PDF processing libraries
import pdfplumber
import PyPDF2

# Advanced PDF processing
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

# Scientific libraries
import sympy
try:
    from sympy.parsing.latex import parse_latex
    LATEX_PARSING_AVAILABLE = True
except ImportError:
    LATEX_PARSING_AVAILABLE = False

try:
    import chempy
    from chempy import balance_stoichiometry
    CHEMPY_AVAILABLE = True
except ImportError:
    CHEMPY_AVAILABLE = False

logger = logging.getLogger(__name__)


class ScientificPDFExtractionService:
    """
    Scientific PDF extraction service with mathematical and chemical content processing.
    """

    def __init__(self):
        """Initialize the scientific PDF extraction service."""
        self.extraction_methods = [
            ("scientific_pymupdf", self._extract_with_scientific_pymupdf),
            ("enhanced_pdfplumber", self._extract_with_enhanced_pdfplumber),
            ("pypdf2_fallback", self._extract_with_pypdf2),
        ]

        # Scientific patterns
        self.chemical_patterns = self._init_chemical_patterns()
        self.math_patterns = self._init_math_patterns()
        self.physics_patterns = self._init_physics_patterns()

        # Initialize scientific processors
        self.sympy_processor = SymPyProcessor()
        if CHEMPY_AVAILABLE:
            self.chempy_processor = ChemPyProcessor()
        else:
            self.chempy_processor = None

    def _init_chemical_patterns(self) -> List[str]:
        """Initialize selective chemical formula and reaction patterns."""
        return [
            # Complete chemical reactions with arrows
            r'(?:\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?(?:\s*\+\s*\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?)+)\s*→\s*(?:\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?(?:\s*\+\s*\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?)+)',

            # Chemical equations with equilibrium
            r'(?:\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?(?:\s*\+\s*\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?)+)\s*⇌\s*(?:\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?(?:\s*\+\s*\d*[A-Z][a-z]?\d*(?:\([a-z]+\))?)+)',

            # Specific chemical formulas (common ones)
            r'\b(?:H2O|CO2|NaCl|HCl|NaOH|H2SO4|CaCO3|NH3|CH4|C2H5OH|NaHCO3|CaSO4|Ca\(OH\)2|Cl2|O2|N2|H2)\b',

            # pH and concentration expressions
            r'pH\s*=\s*\d+(?:\.\d+)?',
            r'\[\s*[A-Z][a-z]?\d*\s*\]\s*=\s*\d+(?:\.\d+)?(?:\s*mol/L|M)',

            # Molar quantities with units
            r'\d+(?:\.\d+)?\s*(?:g/mol|mol/L|mol\s)',

            # Temperature with units
            r'\d+(?:\.\d+)?\s*°[CFK]',

            # Chemical states (only with numbers)
            r'[A-Z][a-z]?\d+\([a-z]+\)',

            # Equilibrium constants
            r'K[a-z]*\s*=\s*\d+(?:\.\d+)?(?:\s*×\s*10\^?\-?\d+)?',

            # Chemical compound names (specific pairs)
            r'(?:sodium|potassium|calcium|magnesium|iron|copper|zinc|aluminum)\s+(?:chloride|sulfate|carbonate|hydroxide|oxide|nitrate|phosphate)',
        ]

    def _init_math_patterns(self) -> List[str]:
        """Initialize selective mathematical expression patterns."""
        return [
            # Complete mathematical equations
            r'[a-zA-Z]\s*=\s*\d+(?:\.\d+)?(?:[×÷±∓+\-*\/]\s*\d+(?:\.\d+)?)+',

            # Scientific notation (complete)
            r'\d+(?:\.\d+)?\s*×\s*10\^?\-?\d+',

            # Mathematical operations with multiple terms
            r'\d+(?:\.\d+)?\s*[×÷±∓]\s*\d+(?:\.\d+)?\s*[×÷±∓]\s*\d+(?:\.\d+)?',

            # Specific percentages in context
            r'\d+(?:\.\d+)?\s*%\s*(?:solution|concentration|yield)',

            # Mathematical functions with arguments
            r'(?:sin|cos|tan|log|ln|exp)\s*\([^)]+\)',

            # Physics equations (common ones)
            r'(?:E|F|v|a|P|V|n|R|T)\s*=\s*[^=\n]+',

            # Fractions in mathematical context
            r'\d+/\d+\s*(?:mol|g|L)',

            # Inequalities with context
            r'\d+(?:\.\d+)?\s*[<>≤≥≠]\s*\d+(?:\.\d+)?(?:\s*[a-zA-Z]+)?',
        ]

    def _init_physics_patterns(self) -> List[str]:
        """Initialize physics-specific patterns."""
        return [
            # Physical quantities with units
            r'\d+(?:\.\d+)?\s*(?:m|kg|s|A|K|mol|cd|Hz|N|J|W|Pa|C|V|F|Ω|S|Wb|T|H|lm|lx)',

            # Derived units
            r'\d+(?:\.\d+)?\s*(?:m/s|m/s²|kg/m³|N/m²|J/s|C/s)',

            # Physical constants
            r'(?:c|h|k|e|G|R|N_A)\s*=\s*\d+(?:\.\d+)?(?:\s*×\s*10\^?\-?\d+)?',

            # Wavelength and frequency
            r'λ\s*=\s*\d+(?:\.\d+)?\s*(?:nm|μm|mm|m)',
            r'ν\s*=\s*\d+(?:\.\d+)?\s*Hz',

            # Energy expressions
            r'E\s*=\s*[^=]+',

            # Force and acceleration
            r'F\s*=\s*[^=]+',
            r'a\s*=\s*[^=]+',
        ]

    def extract_text_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF using scientific multi-method approach.

        Args:
            file_path: Path to the PDF file

        Returns:
            Dictionary containing extracted text, method used, and scientific content
        """
        results = {}
        best_result = None
        best_score = 0

        logger.info(f"Starting scientific extraction for: {file_path}")

        for method_name, extraction_func in self.extraction_methods:
            try:
                logger.info(f"Trying extraction method: {method_name}")
                result = extraction_func(file_path)

                if result and result.get("text"):
                    # Scientific quality assessment
                    quality_score = self._assess_scientific_quality(result["text"])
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
            # Scientific text enhancement
            enhanced_text = self._enhance_scientific_text(best_result["text"])
            best_result["enhanced_text"] = enhanced_text
            best_result["original_text"] = best_result["text"]
            best_result["text"] = enhanced_text

            # Extract and process scientific content
            scientific_content = self._extract_scientific_content(enhanced_text)
            best_result.update(scientific_content)

            logger.info(f"Best method: {best_result['method']} (score: {best_score:.2f})")
            logger.info(f"Scientific content extracted:")
            logger.info(f"  - Chemical formulas: {len(scientific_content.get('chemical_formulas', []))}")
            logger.info(f"  - Mathematical expressions: {len(scientific_content.get('mathematical_expressions', []))}")
            logger.info(f"  - Physics equations: {len(scientific_content.get('physics_equations', []))}")

            return {
                "success": True,
                "text": enhanced_text,
                "method_used": best_result["method"],
                "quality_score": best_score,
                **scientific_content,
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

    def _extract_with_scientific_pymupdf(self, file_path: str) -> Dict[str, Any]:
        """Extract text using PyMuPDF with scientific content preservation."""
        if not PYMUPDF_AVAILABLE:
            raise Exception("PyMuPDF not available")

        text_pages = []
        metadata = {"pages": 0, "math_regions": 0, "chem_regions": 0}

        doc = fitz.open(file_path)
        metadata["pages"] = len(doc)

        for page_num in range(len(doc)):
            try:
                page = doc[page_num]

                # Extract text with scientific enhancement
                text_dict = page.get_text("dict")
                page_text = self._parse_scientific_pymupdf_dict(text_dict)

                # Look for mathematical annotations and drawings
                drawings = page.get_drawings()
                if drawings:
                    drawing_text = self._process_scientific_drawings(drawings)
                    if drawing_text:
                        page_text += f"\n[SCIENTIFIC_DIAGRAMS]\n{drawing_text}\n[/SCIENTIFIC_DIAGRAMS]"

                if page_text.strip():
                    text_pages.append(f"--- Page {page_num + 1} ---\n{page_text}")

            except Exception as e:
                logger.warning(f"Scientific PyMuPDF failed on page {page_num + 1}: {str(e)}")

        doc.close()

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _extract_with_enhanced_pdfplumber(self, file_path: str) -> Dict[str, Any]:
        """Extract text using enhanced pdfplumber with scientific content detection."""
        text_pages = []
        metadata = {"pages": 0, "tables": 0, "scientific_regions": 0}

        with pdfplumber.open(file_path) as pdf:
            metadata["pages"] = len(pdf.pages)

            for page_num, page in enumerate(pdf.pages):
                try:
                    # Extract text with layout preservation
                    page_text = page.extract_text(layout=True, x_tolerance=2, y_tolerance=2)

                    if not page_text:
                        page_text = page.extract_text()

                    # Extract tables with scientific content
                    tables = page.extract_tables()
                    if tables:
                        metadata["tables"] += len(tables)
                        for table_idx, table in enumerate(tables):
                            table_text = self._process_scientific_table(table)
                            page_text += f"\n\n[SCIENTIFIC_TABLE {table_idx + 1}]\n{table_text}\n[/SCIENTIFIC_TABLE {table_idx + 1}]"

                    # Detect potential equation regions
                    equation_regions = self._detect_equation_regions(page)
                    for region in equation_regions:
                        try:
                            region_text = page.within_bbox(region).extract_text()
                            if region_text and region_text.strip():
                                page_text += f"\n[EQUATION_REGION] {region_text.strip()}"
                                metadata["scientific_regions"] += 1
                        except:
                            continue

                    if page_text and page_text.strip():
                        text_pages.append(f"--- Page {page_num + 1} ---\n{page_text}")

                except Exception as e:
                    logger.warning(f"Enhanced pdfplumber failed on page {page_num + 1}: {str(e)}")

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _extract_with_pypdf2(self, file_path: str) -> Dict[str, Any]:
        """Extract text using PyPDF2 with scientific enhancement."""
        text_pages = []
        metadata = {"pages": 0}

        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            metadata["pages"] = len(pdf_reader.pages)

            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        # Apply scientific enhancement
                        enhanced_text = self._basic_scientific_enhancement(page_text)
                        text_pages.append(f"--- Page {page_num + 1} ---\n{enhanced_text}")
                except Exception as e:
                    logger.warning(f"PyPDF2 failed on page {page_num + 1}: {str(e)}")

        return {
            "text": "\n\n".join(text_pages),
            "metadata": metadata
        }

    def _parse_scientific_pymupdf_dict(self, text_dict: Dict) -> str:
        """Parse PyMuPDF text dictionary with scientific content preservation."""
        text_lines = []

        for block in text_dict.get("blocks", []):
            if "lines" in block:  # Text block
                block_lines = []

                for line in block["lines"]:
                    line_text = ""

                    for span in line["spans"]:
                        text = span.get("text", "")
                        font = span.get("font", "")
                        size = span.get("size", 0)
                        flags = span.get("flags", 0)

                        # Preserve scientific symbols
                        text = self._preserve_scientific_symbols(text)

                        # Detect mathematical expressions based on font and content
                        if self._is_mathematical_content(text, font, size):
                            text = f"[MATH] {text} [/MATH]"

                        # Detect chemical formulas
                        if self._is_chemical_content(text):
                            text = f"[CHEM] {text} [/CHEM]"

                        line_text += text

                    if line_text.strip():
                        block_lines.append(line_text.strip())

                if block_lines:
                    text_lines.append(" ".join(block_lines))

        return "\n\n".join(text_lines)

    def _preserve_scientific_symbols(self, text: str) -> str:
        """Preserve scientific and mathematical symbols."""
        # Extended symbol preservation for scientific content
        symbol_map = {
            "→": " → ",  # Reaction arrow
            "←": " ← ",  # Reverse arrow
            "↔": " ↔ ",  # Equilibrium arrow
            "⇌": " ⇌ ",  # Double arrow
            "⇄": " ⇄ ",  # Reversible reaction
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
            "λ": "λ",    # Lambda (wavelength)
            "ν": "ν",    # Nu (frequency)
            "μ": "μ",    # Mu (micro)
            "π": "π",    # Pi
            "α": "α",    # Alpha
            "β": "β",    # Beta
            "γ": "γ",    # Gamma
            "Ω": "Ω",    # Omega (resistance)
            "∑": "∑",    # Summation
            "∫": "∫",    # Integral
            "∂": "∂",    # Partial derivative
            "√": "√",    # Square root
        }

        for symbol, replacement in symbol_map.items():
            text = text.replace(symbol, replacement)

        # Preserve chemical formulas with subscripts/superscripts
        text = re.sub(r'([A-Z][a-z]?)(\d+)', r'\1₍\2₎', text)  # Chemical subscripts

        # Preserve mathematical expressions
        text = re.sub(r'(\d+)\s*×\s*10\^?(\-?\d+)', r'\1 × 10^\2', text)  # Scientific notation

        return text

    def _is_mathematical_content(self, text: str, font: str, size: float) -> bool:
        """Detect if text contains meaningful mathematical content."""
        # Skip very short text or single characters
        if len(text.strip()) < 3:
            return False

        # Skip common words that contain math symbols
        common_words = ['and', 'or', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by']
        if text.strip().lower() in common_words:
            return False

        # More selective math indicators - require meaningful expressions
        math_patterns = [
            r'\d+(?:\.\d+)?\s*[×÷±∓]\s*\d+(?:\.\d+)?',  # Mathematical operations
            r'[a-zA-Z]\s*=\s*\d+(?:\.\d+)?(?:[×÷±∓+\-]\s*\d+(?:\.\d+)?)*',  # Equations
            r'\d+\^\d+',  # Exponents
            r'\d+/\d+',   # Fractions
            r'(?:sin|cos|tan|log|ln|exp)\s*\([^)]+\)',  # Functions
            r'pH\s*=\s*\d+(?:\.\d+)?',  # pH values
            r'\d+(?:\.\d+)?\s*×\s*10\^\-?\d+',  # Scientific notation
        ]

        # Count meaningful mathematical patterns
        pattern_count = 0
        for pattern in math_patterns:
            if re.search(pattern, text):
                pattern_count += 1

        # Only tag if it has substantial mathematical content
        return pattern_count >= 1 and len(text.strip()) > 5

    def _is_chemical_content(self, text: str) -> bool:
        """Detect if text contains meaningful chemical content."""
        # Skip very short text or single characters
        if len(text.strip()) < 2:
            return False

        # Skip common English words that might match chemical patterns
        common_words = ['a', 'an', 'and', 'or', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'the', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'must']
        if text.strip().lower() in common_words:
            return False

        # Skip single letter words unless they're clearly chemical symbols
        if len(text.strip()) == 1 and text.strip() not in ['H', 'C', 'N', 'O', 'F', 'P', 'S', 'K', 'Ca', 'Na', 'Cl']:
            return False

        # More selective chemical indicators
        strong_chem_indicators = ['→', '←', '⇌', 'pH', 'mol/L', '°C', 'mol', 'g/mol']

        # Check for strong chemical indicators
        if any(indicator in text for indicator in strong_chem_indicators):
            return True

        # Meaningful chemical formula patterns
        chem_patterns = [
            r'[A-Z][a-z]?\d{2,}',  # Chemical formulas with subscripts (H2O, CO2)
            r'[A-Z][a-z]?\d*\([a-z]+\)',  # Chemical formulas with states (NaCl(s))
            r'[A-Z][a-z]?\d*\s*\+\s*[A-Z][a-z]?\d*\s*→',  # Chemical reactions
            r'pH\s*=\s*\d+',  # pH equations
            r'\d+\s*mol',  # Molar quantities
            r'[A-Z][a-z]?\d*(?:O|OH|NO3|SO4|CO3|Cl)',  # Common ions
        ]

        # Count meaningful chemical patterns
        pattern_count = 0
        for pattern in chem_patterns:
            if re.search(pattern, text):
                pattern_count += 1

        # Only tag if it has substantial chemical content
        return pattern_count >= 1 and len(text.strip()) > 2

    def _detect_equation_regions(self, page) -> List[Tuple[float, float, float, float]]:
        """Detect potential equation regions on a page."""
        regions = []

        try:
            # Look for lines with high concentration of mathematical symbols
            chars = page.chars

            # Group characters by line
            lines = {}
            for char in chars:
                y = round(char['top'])
                if y not in lines:
                    lines[y] = []
                lines[y].append(char)

            # Look for lines with mathematical/chemical content
            for y, line_chars in lines.items():
                line_text = ''.join([c['text'] for c in line_chars])

                # Check if line contains equations
                if self._is_equation_line(line_text):
                    # Create bounding box for this line
                    x0 = min([c['x0'] for c in line_chars])
                    x1 = max([c['x1'] for c in line_chars])
                    y0 = min([c['top'] for c in line_chars])
                    y1 = max([c['bottom'] for c in line_chars])
                    regions.append((x0, y0, x1, y1))

        except Exception as e:
            logger.warning(f"Failed to detect equation regions: {str(e)}")

        return regions

    def _is_equation_line(self, text: str) -> bool:
        """Check if a line contains equations."""
        equation_indicators = ['=', '→', '⇌', '+', '-', '×', 'pH', 'mol', '°C', '^']

        # Count mathematical symbols
        symbol_count = sum(text.count(symbol) for symbol in equation_indicators)

        # If more than 20% of the text is mathematical symbols, it's likely an equation
        if len(text) > 0 and symbol_count / len(text) > 0.1:
            return True

        # Check for specific patterns
        patterns = [
            r'[A-Z][a-z]?\d*\s*→\s*[A-Z][a-z]?\d*',  # Chemical reactions
            r'\d+\s*×\s*\d+\s*=\s*\d+',  # Mathematical equations
            r'pH\s*=\s*\d+',  # pH equations
        ]

        for pattern in patterns:
            if re.search(pattern, text):
                return True

        return False

    def _process_scientific_table(self, table: List[List]) -> str:
        """Process table with scientific content enhancement."""
        if not table:
            return ""

        # Enhanced table processing for scientific content
        formatted_rows = []
        for row in table:
            if row:
                formatted_cells = []
                for cell in row:
                    if cell:
                        # Enhance chemical and mathematical content in cells
                        cell_text = self._preserve_scientific_symbols(str(cell))
                        formatted_cells.append(cell_text)
                    else:
                        formatted_cells.append("")
                formatted_rows.append(" | ".join(formatted_cells))

        return "\n".join(formatted_rows)

    def _process_scientific_drawings(self, drawings: List) -> str:
        """Process scientific drawings and diagrams - only substantial ones."""
        drawing_descriptions = []

        for drawing in drawings:
            try:
                # Analyze drawing for scientific content
                drawing_type = self._classify_scientific_drawing(drawing)
                if drawing_type:  # Only add if classification returned a value
                    drawing_descriptions.append(f"[{drawing_type}]")
            except:
                continue

        # Only return if we have meaningful diagrams
        if len(drawing_descriptions) > 0:
            return "\n".join(drawing_descriptions)
        else:
            return ""

    def _classify_scientific_drawing(self, drawing) -> str:
        """Classify scientific drawing type - only for substantial diagrams."""
        items = drawing.get("items", [])

        # Only classify substantial drawings, ignore small decorative elements
        if len(items) > 50:
            return "COMPLEX_MOLECULAR_STRUCTURE"
        elif len(items) > 25:
            return "CHEMICAL_REACTION_DIAGRAM"
        elif len(items) > 15:
            return "MOLECULAR_STRUCTURE"
        else:
            # Skip small drawings/decorative elements
            return None

    def _basic_scientific_enhancement(self, text: str) -> str:
        """Apply basic scientific enhancement to text."""
        # Fix common scientific notation issues
        text = re.sub(r'(\d+)\s*x\s*10\s*\^\s*(\d+)', r'\1 × 10^\2', text)
        text = re.sub(r'(\d+)\s*x\s*10\s*\^\s*-\s*(\d+)', r'\1 × 10^-\2', text)

        # Fix chemical arrows
        text = text.replace(' - ', ' → ')
        text = text.replace('<->', ' ⇌ ')

        # Preserve pH notation
        text = re.sub(r'p\s*H', 'pH', text, flags=re.IGNORECASE)

        return text

    def _extract_scientific_content(self, text: str) -> Dict[str, List[str]]:
        """Extract and categorize scientific content."""
        chemical_formulas = self._extract_chemical_formulas(text)
        mathematical_expressions = self._extract_mathematical_expressions(text)
        physics_equations = self._extract_physics_equations(text)

        # Process with scientific libraries
        if self.chempy_processor:
            chemical_formulas = self.chempy_processor.process_chemicals(chemical_formulas)

        mathematical_expressions = self.sympy_processor.process_mathematics(mathematical_expressions)

        return {
            "chemical_formulas": chemical_formulas,
            "mathematical_expressions": mathematical_expressions,
            "physics_equations": physics_equations,
        }

    def _extract_chemical_formulas(self, text: str) -> List[str]:
        """Extract chemical formulas and reactions."""
        chemical_content = set()

        for pattern in self.chemical_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            chemical_content.update(matches)

        return list(chemical_content)

    def _extract_mathematical_expressions(self, text: str) -> List[str]:
        """Extract mathematical expressions."""
        math_content = set()

        for pattern in self.math_patterns:
            matches = re.findall(pattern, text)
            math_content.update(matches)

        return list(math_content)

    def _extract_physics_equations(self, text: str) -> List[str]:
        """Extract physics-specific equations."""
        physics_content = set()

        for pattern in self.physics_patterns:
            matches = re.findall(pattern, text)
            physics_content.update(matches)

        return list(physics_content)

    def _enhance_scientific_text(self, text: str) -> str:
        """Comprehensive scientific text enhancement."""
        if not text:
            return ""

        # Fix chemical formulas
        text = self._fix_chemical_formulas(text)

        # Fix mathematical expressions
        text = self._fix_mathematical_expressions(text)

        # Fix physics equations
        text = self._fix_physics_equations(text)

        # Improve structure
        text = self._improve_scientific_structure(text)

        return text

    def _fix_chemical_formulas(self, text: str) -> str:
        """Fix broken chemical formulas."""
        fixes = [
            (r'H\s+2\s+O', 'H₂O'),
            (r'N\s+a\s+C\s+l', 'NaCl'),
            (r'C\s+a\s*\(\s*O\s+H\s*\)\s*2', 'Ca(OH)₂'),
            (r'N\s+a\s+H\s+C\s+O\s+3', 'NaHCO₃'),
            (r'C\s+a\s+S\s+O\s+4', 'CaSO₄'),
            (r'H\s+C\s+l', 'HCl'),
            (r'N\s+a\s+O\s+H', 'NaOH'),
            (r'C\s+l\s+2', 'Cl₂'),
            (r'O\s+2', 'O₂'),
            (r'C\s+O\s+2', 'CO₂'),
            (r'S\s+O\s+2', 'SO₂'),
            (r'N\s+H\s+3', 'NH₃'),
        ]

        for pattern, replacement in fixes:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        return text

    def _fix_mathematical_expressions(self, text: str) -> str:
        """Fix broken mathematical expressions."""
        fixes = [
            (r'(\d+)\s*×\s*10\s*\^\s*(\d+)', r'\1 × 10^\2'),
            (r'(\d+)\s*×\s*10\s*\^\s*-\s*(\d+)', r'\1 × 10^-\2'),
            (r'(\d+)\s*×\s*10\s*\^\s*\(\s*-\s*(\d+)\s*\)', r'\1 × 10^-\2'),
            (r'p\s*H\s*=\s*(\d+(?:\.\d+)?)', r'pH = \1'),
            (r'(\d+(?:\.\d+)?)\s*°\s*C', r'\1°C'),
            (r'(\d+(?:\.\d+)?)\s*mol\s*/\s*L', r'\1 mol/L'),
            (r'(\d+(?:\.\d+)?)\s*g\s*/\s*mol', r'\1 g/mol'),
        ]

        for pattern, replacement in fixes:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        return text

    def _fix_physics_equations(self, text: str) -> str:
        """Fix physics equations and expressions."""
        fixes = [
            (r'E\s*=\s*m\s*c\s*\^\s*2', 'E = mc²'),
            (r'F\s*=\s*m\s*a', 'F = ma'),
            (r'v\s*=\s*f\s*λ', 'v = fλ'),
            (r'λ\s*=\s*(\d+(?:\.\d+)?)\s*(nm|μm|mm|m)', r'λ = \1 \2'),
        ]

        for pattern, replacement in fixes:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        return text

    def _improve_scientific_structure(self, text: str) -> str:
        """Improve scientific text structure."""
        # Mark chemical reactions
        text = re.sub(r'([A-Z][a-z]?\d*(?:\s*\+\s*[A-Z][a-z]?\d*)*)\s*→\s*([A-Z][a-z]?\d*(?:\s*\+\s*[A-Z][a-z]?\d*)*)',
                     r'\n**Chemical Reaction:** \1 → \2\n', text)

        # Mark mathematical equations
        text = re.sub(r'([a-zA-Z]\s*=\s*[^=\n]+)', r'\n**Equation:** \1\n', text)

        return text

    def _assess_scientific_quality(self, text: str) -> float:
        """Assess quality of scientific text extraction."""
        if not text or len(text.strip()) < 10:
            return 0.0

        score = 0.5  # Base score

        # Length bonus
        length_score = min(len(text) / 20000, 0.1)
        score += length_score

        # Scientific content bonus
        chemical_count = len(self._extract_chemical_formulas(text))
        math_count = len(self._extract_mathematical_expressions(text))
        physics_count = len(self._extract_physics_equations(text))

        score += min(chemical_count * 0.02, 0.15)
        score += min(math_count * 0.02, 0.15)
        score += min(physics_count * 0.02, 0.1)

        # Structure preservation
        structure_indicators = ['[MATH]', '[CHEM]', '[EQUATION_REGION]', '[SCIENTIFIC_TABLE]']
        structure_count = sum(text.count(indicator) for indicator in structure_indicators)
        score += min(structure_count * 0.01, 0.1)

        # Scientific symbol preservation
        scientific_symbols = ['→', '⇌', '×', '±', '°C', 'pH', '×10^']
        symbol_count = sum(text.count(symbol) for symbol in scientific_symbols)
        score += min(symbol_count * 0.005, 0.1)

        return max(0.0, min(1.0, score))


class SymPyProcessor:
    """Processor for mathematical expressions using SymPy."""

    def process_mathematics(self, expressions: List[str]) -> List[str]:
        """Process mathematical expressions with SymPy."""
        processed_expressions = []

        for expr in expressions:
            try:
                # Try to parse as SymPy expression
                sympy_expr = sympy.sympify(expr, evaluate=False)

                # Convert back to string for consistency
                processed_expr = str(sympy_expr)
                processed_expressions.append(processed_expr)

            except:
                # If parsing fails, keep original
                processed_expressions.append(expr)

        return processed_expressions


class ChemPyProcessor:
    """Processor for chemical expressions using ChemPy."""

    def process_chemicals(self, formulas: List[str]) -> List[str]:
        """Process chemical formulas with ChemPy."""
        processed_formulas = []

        for formula in formulas:
            try:
                # Try to validate and process chemical formula
                if self._is_valid_chemical_formula(formula):
                    processed_formulas.append(formula)
                elif self._is_chemical_reaction(formula):
                    # Try to balance reaction
                    balanced = self._balance_reaction(formula)
                    processed_formulas.append(balanced if balanced else formula)
                else:
                    processed_formulas.append(formula)

            except:
                # If processing fails, keep original
                processed_formulas.append(formula)

        return processed_formulas

    def _is_valid_chemical_formula(self, formula: str) -> bool:
        """Check if string is a valid chemical formula."""
        # Basic validation
        pattern = r'^[A-Z][a-z]?\d*(?:\([A-Z][a-z]?\d*\))*(?:\+|\-)?$'
        return bool(re.match(pattern, formula.strip()))

    def _is_chemical_reaction(self, text: str) -> bool:
        """Check if text represents a chemical reaction."""
        return '→' in text or '⇌' in text

    def _balance_reaction(self, reaction: str) -> str:
        """Try to balance a chemical reaction."""
        try:
            # This is a simplified approach - in practice, you'd use ChemPy's balance_stoichiometry
            # For now, just return the original reaction
            return reaction
        except:
            return reaction


# Global service instance
_scientific_extraction_service: Optional[ScientificPDFExtractionService] = None


def get_scientific_extraction_service() -> ScientificPDFExtractionService:
    """
    Get or create the global scientific PDF extraction service instance.

    Returns:
        ScientificPDFExtractionService instance
    """
    global _scientific_extraction_service
    if _scientific_extraction_service is None:
        _scientific_extraction_service = ScientificPDFExtractionService()
    return _scientific_extraction_service