import fitz  # PyMuPDF
from typing import List, Dict, Any, Tuple
import re

def clean_extracted_text(text: str) -> str:
    """
    Cleans up common PDF extraction artifacts, normalize excessive newlines and whitespace.
    """
    if not text:
        return ""
    # Normalize multiple newlines and spaces
    cleaned = re.sub(r"[ \t]+", " ", text)
    cleaned = re.sub(r"\n\s*\n+", "\n\n", cleaned)
    return cleaned.strip()

def extract_pages_from_pdf(pdf_path: str) -> List[Dict[str, Any]]:
    """
    Extracts text from each PDF page individually, preserving page numbers (1-based).
    """
    document = fitz.open(pdf_path)
    pages = []

    for page_idx, page in enumerate(document, start=1):
        raw_text = page.get_text() or ""
        cleaned = clean_extracted_text(raw_text)
        if cleaned:
            pages.append({
                "page_number": page_idx,
                "text": cleaned
            })

    document.close()
    return pages

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Backward-compatible single string extractor.
    """
    pages = extract_pages_from_pdf(pdf_path)
    return "\n\n".join(p["text"] for p in pages)

def extract_pdf_details(pdf_path: str) -> Tuple[str, int]:
    """
    Returns full text and total page count.
    """
    document = fitz.open(pdf_path)
    page_count = len(document)
    document.close()
    pages = extract_pages_from_pdf(pdf_path)
    full_text = "\n\n".join(p["text"] for p in pages)
    return full_text, page_count
