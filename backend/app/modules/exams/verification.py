
import ipaddress
import re
import socket
import uuid
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

import pymupdf
from sqlalchemy.orm import Session

from .extractions import PaperExtraction
from .models import QuestionPaper


DOWNLOAD_DIR = Path("data/pyqs")
MAX_FILE_SIZE = 20 * 1024 * 1024
MAX_PAPERS_PER_RUN = 5
DOWNLOAD_TIMEOUT = 25

EXAM_MARKERS = (
    "question paper",
    "previous year question",
    "previous examination",
    "university examination",
    "semester examination",
    "end semester examination",
    "end examination",
    "time allowed",
    "maximum marks",
    "max marks",
    "answer any",
    "answer all questions",
    "qp code",
    "part-a",
    "part-b",
    "section-a",
    "section-b",
)

MANUAL_MARKERS = (
    "course objectives",
    "course outcomes",
    "list of experiments",
    "list of laboratory experiments",
    "laboratory manual",
    "lab manual",
    "lab record",
    "record book",
    "text books",
    "reference books",
    "lab safety",
    "laboratory safety",
    "experiment number",
    "experiment no",
    "procedure:",
    "observation table",
    "faculty signature",
)

NON_EXAM_TITLE_MARKERS = (
    "lab manual",
    "laboratory manual",
    "lab file",
    "lab record",
    "record book",
    "experiment list",
    "study material",
    "lecture notes",
    "class notes",
    "question bank",
    "syllabus",
    "course material",
    "textbook",
)

EXAM_TITLE_MARKERS = (
    "question paper",
    "previous year",
    "previous examination",
    "exam paper",
    "semester examination",
    "university examination",
    "end semester exam",
    "external examination",
)


class SafeRedirectHandler(HTTPRedirectHandler):
    """Validate redirect destinations before following them."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_public_url(newurl):
            raise ValueError(
                "Redirect target is not a public HTTP(S) host."
            )
        return super().redirect_request(
            req, fp, code, msg, headers, newurl
        )


def is_public_url(url: str) -> bool:
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False

    try:
        addresses = socket.getaddrinfo(
            parsed.hostname,
            None,
            type=socket.SOCK_STREAM,
        )

        return bool(addresses) and all(
            ipaddress.ip_address(item[4][0]).is_global
            for item in addresses
        )
    except (socket.gaierror, ValueError):
        return False


def download_pdf(url: str, destination: Path) -> None:
    if not is_public_url(url):
        raise ValueError(
            "URL is invalid or does not point to a public host."
        )

    request = Request(
        url,
        headers={
            "User-Agent": (
                "TheLastKnightsBattle/0.1 "
                "(academic research)"
            )
        },
    )

    opener = build_opener(SafeRedirectHandler())

    with opener.open(request, timeout=DOWNLOAD_TIMEOUT) as response:
        content_length = response.headers.get("Content-Length")

        if content_length:
            try:
                if int(content_length) > MAX_FILE_SIZE:
                    raise ValueError("PDF exceeds the 20 MB limit.")
            except ValueError as error:
                if "20 MB" in str(error):
                    raise

        content = response.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("PDF exceeds the 20 MB limit.")

    if not content.startswith(b"%PDF-"):
        raise ValueError("The source did not return a PDF file.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)


def extract_pdf_text(file_path: Path) -> str:
    pages = []

    with pymupdf.open(file_path) as pdf:
        for page in pdf:
            pages.append(page.get_text("text"))

    return "\n".join(pages).strip()


def classify_exam_document(
    title: str,
    source_url: str,
    extracted_text: str,
) -> tuple[bool, str]:
    """
    Distinguish examination papers from manuals and other PDFs.

    Regulation and institution are deliberately not used as rejection
    criteria. Eligibility is based on document type, not regulation.
    """

    title_and_url = f"{title} {source_url}".lower()
    text = (extracted_text or "").lower()

    exam_title_match = any(
        marker in title_and_url
        for marker in EXAM_TITLE_MARKERS
    )

    non_exam_title_match = any(
        marker in title_and_url
        for marker in NON_EXAM_TITLE_MARKERS
    )

    exam_hits = sum(
        marker in text for marker in EXAM_MARKERS
    )

    manual_hits = sum(
        marker in text for marker in MANUAL_MARKERS
    )

    # A document with multiple manual signals is not treated as an
    # examination paper merely because it embeds a sample question.
    if manual_hits >= 2 and exam_hits < 4:
        return (
            False,
            "Document appears to be a manual, record, or course material.",
        )

    # Obvious non-exam titles are rejected unless the PDF itself
    # contains strong examination evidence.
    if non_exam_title_match and exam_hits < 3:
        return (
            False,
            "Title or URL identifies non-examination study material.",
        )

    # A named exam paper must still contain examination evidence.
    if exam_title_match and exam_hits >= 1 and manual_hits < 2:
        return True, "Examination title and document content matched."

    # Generic PDF names may still be genuine papers, but their content
    # must contain several independent examination indicators.
    if exam_hits >= 3 and manual_hits < 2:
        return True, "Multiple examination indicators found in PDF text."

    return (
        False,
        "Insufficient evidence that this PDF is an examination paper.",
    )


def extract_questions(text: str) -> list[str]:
    """
    Extract top-level numbered questions from a document already
    classified as an examination paper.
    """

    if not text or not text.strip():
        return []

    pattern = re.compile(
        r"(?im)^\s*(?:(?:Q(?:uestion)?\s*[-.]?\s*)?"
        r"(?P<number>\d{1,2})\s*[.)]|"
        r"Q(?:uestion)?\s*(?P<qnumber>\d{1,2})\s*[:.)])\s+"
    )

    matches = list(pattern.finditer(text))
    questions = []

    ignored_content = (
        "course outcome",
        "course objective",
        "text books",
        "reference books",
        "list of experiments",
        "experiment number",
        "observation table",
        "faculty signature",
        "time table",
        "timetable",
        "attendance",
        "laboratory safety",
    )

    for index, match in enumerate(matches):
        start = match.start()
        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(text)
        )

        raw = text[start:end]
        cleaned = re.sub(r"\s+", " ", raw).strip(" \t\r\n-:")
        cleaned = re.sub(
            r"^(?:Q(?:uestion)?\s*[-.]?\s*)",
            "",
            cleaned,
            flags=re.I,
        )

        lowered = cleaned.lower()

        if len(cleaned) < 20:
            continue

        if any(marker in lowered for marker in ignored_content):
            continue

        # Avoid treating an entire multi-page section as one question.
        if len(cleaned) > 2500:
            continue

        if cleaned not in questions:
            questions.append(cleaned)

    return questions


def _save_rejected_extraction(
    db: Session,
    paper: QuestionPaper,
    file_path: Path,
    extracted_text: str,
    reason: str,
) -> None:
    """
    Preserve the classification result for auditability.
    Rejected documents cannot enter the question analysis.
    """

    paper.verification_status = "rejected"

    db.add(
        PaperExtraction(
            paper_id=paper.id,
            local_path=str(file_path),
            extracted_text=extracted_text[:100000],
            extracted_questions=[],
            extraction_status="rejected",
            relevance_status="rejected",
        )
    )


def verify_papers(db: Session, document_id: int):
    processed_ids = db.query(
        PaperExtraction.paper_id
    ).subquery()

    papers = (
        db.query(QuestionPaper)
        .filter(
            QuestionPaper.document_id == document_id,
            QuestionPaper.verification_status == "unverified",
            ~QuestionPaper.id.in_(processed_ids),
        )
        .order_by(QuestionPaper.id)
        .limit(MAX_PAPERS_PER_RUN)
        .all()
    )

    if not papers:
        return {
            "document_id": document_id,
            "papers_processed": 0,
            "papers_rejected_as_non_exam": 0,
            "papers_failed": 0,
            "message": "No unprocessed paper candidates remain.",
        }

    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    processed = []
    rejected = []
    failed = []

    for paper in papers:
        file_path = DOWNLOAD_DIR / f"{uuid.uuid4().hex}.pdf"

        try:
            download_pdf(paper.source_url, file_path)

            extracted_text = extract_pdf_text(file_path)

            if len(extracted_text.strip()) < 100:
                raise ValueError(
                    "PDF has insufficient extractable text. "
                    "OCR is not included in this MVP."
                )

            is_exam, classification_reason = classify_exam_document(
                paper.title,
                paper.source_url,
                extracted_text,
            )

            if not is_exam:
                _save_rejected_extraction(
                    db,
                    paper,
                    file_path,
                    extracted_text,
                    classification_reason,
                )

                rejected.append({
                    "paper_id": paper.id,
                    "title": paper.title,
                    "reason": classification_reason,
                })
                continue

            questions = extract_questions(extracted_text)

            if not questions:
                raise ValueError(
                    "Document looks like an examination paper, "
                    "but no numbered questions were detected."
                )

            db.add(
                PaperExtraction(
                    paper_id=paper.id,
                    local_path=str(file_path),
                    extracted_text=extracted_text,
                    extracted_questions=questions,
                    extraction_status="completed",
                    relevance_status="needs_review",
                )
            )

            processed.append({
                "paper_id": paper.id,
                "title": paper.title,
                "questions_extracted": len(questions),
                "classification": classification_reason,
                "extraction_status": "completed",
            })

        except Exception as error:
            file_path.unlink(missing_ok=True)

            db.add(
                PaperExtraction(
                    paper_id=paper.id,
                    local_path=None,
                    extracted_text="",
                    extracted_questions=[],
                    extraction_status="failed",
                    relevance_status="needs_review",
                )
            )

            failed.append({
                "paper_id": paper.id,
                "title": paper.title,
                "error": str(error),
            })

    db.commit()

    return {
        "document_id": document_id,
        "papers_processed": len(processed),
        "papers_rejected_as_non_exam": len(rejected),
        "papers_failed": len(failed),
        "processed": processed,
        "rejected": rejected,
        "failed": failed,
        "message": (
            "PDF classification and extraction batch completed. "
            "Only documents classified as examination papers are "
            "eligible for manual approval and final analysis."
        ),
    }
