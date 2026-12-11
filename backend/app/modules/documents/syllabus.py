
import pymupdf


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from all pages of a PDF syllabus.
    """
    extracted_text = ""

    with pymupdf.open(file_path) as pdf:
        for page in pdf:
            extracted_text += page.get_text() + "\n"

    return extracted_text.strip()