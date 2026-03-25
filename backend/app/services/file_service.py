"""
File extraction service.
Handles text extraction from PDF and DOCX files.
"""
import logging
import os
from typing import Tuple
import uuid

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF file using pdfplumber."""
    try:
        import pdfplumber
        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n\n".join(text_parts)
    except ImportError:
        logger.warning("pdfplumber not available, trying PyMuPDF")
        return _extract_pdf_pymupdf(file_path)
    except Exception as e:
        logger.error(f"PDF extraction error: {e}")
        raise ValueError(f"Failed to extract text from PDF: {e}")


def _extract_pdf_pymupdf(file_path: str) -> str:
    """Fallback PDF extraction using PyMuPDF."""
    try:
        import fitz
        doc = fitz.open(file_path)
        text_parts = []
        for page in doc:
            text_parts.append(page.get_text())
        doc.close()
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.error(f"PyMuPDF extraction error: {e}")
        raise ValueError(f"Failed to extract text from PDF: {e}")


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from a DOCX file using python-docx."""
    try:
        from docx import Document
        doc = Document(file_path)
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text.strip())
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text.strip())
        return "\n\n".join(paragraphs)
    except Exception as e:
        logger.error(f"DOCX extraction error: {e}")
        raise ValueError(f"Failed to extract text from DOCX: {e}")


def extract_text(file_path: str, file_type: str) -> str:
    """
    Extract text from a file based on its type.
    Returns extracted text string.
    """
    file_type_lower = file_type.lower().strip(".")
    if file_type_lower == "pdf":
        return extract_text_from_pdf(file_path)
    elif file_type_lower in ("docx", "doc"):
        return extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


def save_uploaded_file(file_content: bytes, original_filename: str, upload_dir: str) -> Tuple[str, str]:
    """
    Save uploaded file to disk.
    Returns (saved_filename, file_path).
    """
    os.makedirs(upload_dir, exist_ok=True)

    # Get extension
    ext = original_filename.rsplit(".", 1)[-1].lower() if "." in original_filename else "bin"

    # Generate unique filename
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    file_path = os.path.join(upload_dir, unique_filename)

    with open(file_path, "wb") as f:
        f.write(file_content)

    return unique_filename, file_path
