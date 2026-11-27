 
from io import BytesIO
import re
from pypdf import PdfReader
 
 
def extract_pdf_pages(file_content):
 
    reader = PdfReader(BytesIO(file_content))
 
    if reader.is_encrypted:
        raise ValueError(
            "Encrypted PDFs are not supported"
        )
 
    pages = []
 
    for index, page in enumerate(reader.pages):
 
        text = page.extract_text() or ""
 
        if text.strip():
 
            pages.append({
                "page_number": index + 1,
                "text": text
            })
 
    return pages
 
 
def split_clauses(text, max_chars=3000):
 
    # Split document using clause headings
    sections = re.split(
        r"(?im)(?=^\s*Clause\s+\d+(?:\.\d+)*\b)",
        text
    )
 
    chunks = []
 
    for section in sections:
 
        remaining = section.strip()
 
        while len(remaining) > max_chars:
 
            end = remaining.rfind(
                "\n", 0, max_chars
            )
 
            if end < max_chars // 2:
 
                end = remaining.rfind(
                    " ", 0, max_chars
                )
 
            if end < max_chars // 2:
                end = max_chars
 
            chunks.append(
                remaining[:end].strip()
            )
 
            remaining = remaining[end:].strip()
 
        if remaining:
            chunks.append(remaining)
 
    return chunks
 