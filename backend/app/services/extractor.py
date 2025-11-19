import asyncio
import pdfplumber
from pdf2image import convert_from_path
import pytesseract


async def extract_text_from_pdf(path: str) -> str:
    # Try text layer first
    text = await asyncio.to_thread(_extract_with_pdfplumber, path)
    if text and len(text.strip()) > 20:
        return text

    # Fallback to OCR
    ocr_text = await asyncio.to_thread(_extract_with_ocr, path)
    return ocr_text


def _extract_with_pdfplumber(path: str) -> str:
    chunks = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            if t:
                chunks.append(t)
    return "\n".join(chunks)


def _extract_with_ocr(path: str) -> str:
    images = convert_from_path(path)
    result = []
    for img in images:
        result.append(pytesseract.image_to_string(img))
    return "\n".join(result)
