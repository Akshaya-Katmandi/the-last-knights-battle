
import re


def extract_academic_metadata(text: str) -> dict:
    metadata = {
        "institution": None,
        "branch": None,
        "course": None,
        "academic_year": None,
        "regulation": None,
    }

    if not text or not text.strip():
        return metadata

    first_pages = "\n".join(text.splitlines()[:300])

    # Institution
    institution_match = re.search(
        r"([A-Z][A-Za-z\s.&'-]*?"
        r"(?:Institute of Technology|University))",
        first_pages,
        re.IGNORECASE,
    )
    if institution_match:
        metadata["institution"] = institution_match.group(1).strip()

    # Branch
    branch_patterns = [
        (r"Computer Science and Engineering", "Computer Science and Engineering"),
        (r"Electronics and Communication Engineering", "Electronics and Communication Engineering"),
        (r"Electrical and Electronics Engineering", "Electrical and Electronics Engineering"),
        (r"Mechanical Engineering", "Mechanical Engineering"),
        (r"Civil Engineering", "Civil Engineering"),
    ]

    for pattern, branch_name in branch_patterns:
        if re.search(pattern, first_pages, re.IGNORECASE):
            metadata["branch"] = branch_name
            break

    # Course
    if re.search(r"\bB\s*\.?\s*Tech\b", first_pages, re.IGNORECASE):
        metadata["course"] = "B.Tech"

    # Academic year
    year_match = re.search(
        r"\b(20\d{2})\s*[-–]\s*(20\d{2})\b",
        first_pages,
    )
    if year_match:
        metadata["academic_year"] = (
            f"{year_match.group(1)}-{year_match.group(2)}"
        )

    # Regulation: accept R25, R-25, R 25 and Regulation 25.
    regulation_patterns = [
        r"\bR\s*[-–]?\s*(\d{2})\b",
        r"\bRegulation\s*[:\-]?\s*R?\s*(\d{2})\b",
    ]

    for pattern in regulation_patterns:
        regulation_match = re.search(
            pattern, first_pages, re.IGNORECASE
        )
        if regulation_match:
            metadata["regulation"] = f"R{regulation_match.group(1)}"
            break

    return metadata
