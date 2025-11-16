# utils/document_extractor.py
import fitz  # PyMuPDF

def extract_text_from_document(file_path: str):
    """
    Return a list of pages: [{ 'page_number': int, 'text': str }, ...]
    """
    doc = fitz.open(file_path)
    pages = []

    for i, page in enumerate(doc):
        text = page.get_text("text")
        text = (text or "").strip()
        if not text:
            continue

        pages.append(
            {
                "page_number": i + 1,
                "text": text,
            }
        )

    return pages
