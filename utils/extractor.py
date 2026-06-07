import os
from pathlib import Path


def extract_text_from_pdf(filepath: str) -> str:
    import fitz
    text = ""
    try:
        doc = fitz.open(filepath)
        for page in doc:
            text += page.get_text()
        doc.close()
    except Exception as e:
        text = f"[PDF extraction error: {e}]"
    return text.strip()


def extract_text_from_docx(filepath: str) -> str:
    from docx import Document
    text = ""
    try:
        doc = Document(filepath)
        for para in doc.paragraphs:
            text += para.text + "\n"
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
    except Exception as e:
        text = f"[DOCX extraction error: {e}]"
    return text.strip()


def extract_text_from_image(filepath: str) -> str:
    try:
        import easyocr
        reader = easyocr.Reader(["en"], gpu=False, verbose=False)
        results = reader.readtext(filepath, detail=0)
        return "\n".join(results).strip()
    except Exception as e:
        return f"[Image OCR error: {e}]"


def extract_text(filepath: str, filename: str) -> tuple[str, str]:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(filepath), "PDF"
    elif ext in (".doc", ".docx"):
        return extract_text_from_docx(filepath), "DOCX"
    elif ext in (".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".gif"):
        return extract_text_from_image(filepath), "Image/Scanned"
    else:
        return "[Unsupported file type]", "Unknown"