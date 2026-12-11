
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, urlunparse

from ddgs import DDGS
from sqlalchemy.orm import Session

from app.modules.documents.models import (
    SyllabusDocument,
    SyllabusSubject,
    SyllabusUnit,
)
from .models import QuestionPaper


MAX_SUBJECTS_PER_RUN = 5
MAX_WORKERS = 5
MAX_RESULTS_PER_QUERY = 4
SEARCH_TIMEOUT = 8


EXCLUDED_TITLE_TERMS = (
    "lab manual",
    "manual",
    "question bank",
    "syllabus",
    "course content",
    "study material",
    "lecture notes",
    "record book",
    "practical record",
)

PAPER_TITLE_TERMS = (
    "question paper",
    "previous year",
    "previous question",
    "old question paper",
    "university examination",
    "semester examination",
    "end semester",
    "model question paper",
    "mid examination",
    "regular examination",
    "supplementary examination",
)


def normalize_regulation(value):
    if not value:
        return None

    match = re.search(r"\bR\s*[-]?\s*(\d{2,4})\b", value, re.I)

    return f"R{match.group(1)}" if match else None


def extract_regulation_from_pdf(file_path):
    try:
        import pymupdf

        with pymupdf.open(file_path) as pdf:
            text = "\n".join(
                page.get_text() for page in list(pdf)[:10]
            )

    except Exception:
        return None

    patterns = [
        r"\bRegulation\s*[:\-]?\s*(R\s*[-]?\s*\d{2,4})\b",
        r"\b(R\s*[-]?\s*\d{2,4})\s*Regulations?\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.I)

        if match:
            return normalize_regulation(match.group(1))

    return None


def get_search_context(document):
    metadata = document.academic_metadata or {}

    regulation = normalize_regulation(
        metadata.get("regulation")
    )

    if not regulation:
        regulation = extract_regulation_from_pdf(
            document.file_path
        )

    return {
        "regulation": regulation,
        "course": metadata.get("course") or "",
        "branch": metadata.get("branch") or "",
    }


def parse_topics(value):
    if not value:
        return []

    if isinstance(value, list):
        return [
            str(item).strip()
            for item in value
            if item
        ]

    if isinstance(value, dict):
        return [
            str(item).strip()
            for item in value.values()
            if item
        ]

    if isinstance(value, str):
        try:
            parsed = json.loads(value)

            if isinstance(parsed, list):
                return [
                    str(item).strip()
                    for item in parsed
                    if item
                ]

        except (json.JSONDecodeError, TypeError):
            pass

        return [
            item.strip()
            for item in re.split(r"[\n;]+", value)
            if item.strip()
        ]

    return []


def build_search_queries(
    subject,
    topics,
    course,
    branch,
    regulation,
):
    context = " ".join(
        item for item in (course, branch) if item
    )

    topic_terms = " ".join(topics[:3])

    queries = [
        f'"{subject}" {context} previous question paper PDF',
    ]

    if topic_terms:
        queries.append(
            f'"{subject}" "{topic_terms}" question paper PDF'
        )
    else:
        queries.append(
            f'"{subject}" {context} university exam paper PDF'
        )

    if regulation:
        queries[0] += f' "{regulation}"'

    return [
        re.sub(r"\s+", " ", query).strip()
        for query in queries
    ]


def canonicalize_url(url):
    try:
        parsed = urlparse(url.strip())

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
        ):
            return None

        return urlunparse(
            parsed._replace(fragment="")
        )

    except (ValueError, AttributeError):
        return None


def is_likely_question_paper(title, url, subject):
    title_lower = (title or "").lower()
    url_lower = (url or "").lower()

    # Reject manuals, question banks and study materials.
    if any(
        term in title_lower
        for term in EXCLUDED_TITLE_TERMS
    ):
        return False

    if any(
        term in url_lower
        for term in EXCLUDED_TITLE_TERMS
    ):
        return False

    subject_words = {
        word.lower()
        for word in re.findall(
            r"[a-zA-Z0-9]+",
            subject,
        )
        if len(word) > 2
    }

    title_words = {
        word.lower()
        for word in re.findall(
            r"[a-zA-Z0-9]+",
            title_lower,
        )
    }

    subject_match = bool(
        subject_words & title_words
    )

    paper_match = (
        any(
            term in title_lower
            for term in PAPER_TITLE_TERMS
        )
        or url_lower.endswith(".pdf")
        or ".pdf?" in url_lower
        or "download.php" in url_lower
    )

    return subject_match and paper_match


def search_subject(
    subject,
    topics,
    course,
    branch,
    regulation,
):
    candidates = {}
    errors = []

    queries = build_search_queries(
        subject,
        topics,
        course,
        branch,
        regulation,
    )

    try:
        with DDGS(timeout=SEARCH_TIMEOUT) as search_engine:

            for query in queries:
                try:
                    results = search_engine.text(
                        query,
                        max_results=MAX_RESULTS_PER_QUERY,
                    )

                    for result in results or []:
                        url = canonicalize_url(
                            result.get("href", "")
                        )

                        title = (
                            result.get("title") or ""
                        ).strip()

                        if not url:
                            continue

                        if not is_likely_question_paper(
                            title,
                            url,
                            subject,
                        ):
                            continue

                        domain = (
                            urlparse(url).hostname or ""
                        ).lower()

                        candidates.setdefault(
                            url,
                            {
                                "subject_name": subject,
                                "title": title or "Untitled source",
                                "url": url,
                                "domain": domain,
                                "query": query,
                            },
                        )

                except Exception as error:
                    errors.append({
                        "query": query,
                        "error": str(error)[:250],
                    })

    except Exception as error:
        errors.append({
            "query": "search initialization",
            "error": str(error)[:250],
        })

    return list(candidates.values()), errors


def discover_pyqs(
    db: Session,
    document_id: int,
    offset: int = 0,
):
    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    document = (
        db.query(SyllabusDocument)
        .filter(
            SyllabusDocument.id == document_id
        )
        .first()
    )

    if not document:
        raise ValueError("Syllabus document not found.")

    context = get_search_context(document)

    subject_query = (
        db.query(SyllabusSubject)
        .filter(
            SyllabusSubject.document_id == document_id
        )
        .order_by(SyllabusSubject.id)
    )

    total_subjects = subject_query.count()

    subjects = (
        subject_query
        .offset(offset)
        .limit(MAX_SUBJECTS_PER_RUN)
        .all()
    )

    if not subjects:
        return {
            "document_id": document_id,
            "subjects_searched": 0,
            "candidates_found": 0,
            "candidates_saved": 0,
            "next_offset": None,
            "remaining_subjects": 0,
            "message": "No more subjects to search.",
        }

    subject_jobs = []

    for subject in subjects:
        units = (
            db.query(SyllabusUnit)
            .filter(
                SyllabusUnit.subject_id == subject.id
            )
            .all()
        )

        topics = []

        for unit in units:
            topics.extend(
                parse_topics(unit.topics)
            )

        topics = list(
            dict.fromkeys(topics)
        )[:6]

        subject_jobs.append((
            subject.subject_name,
            topics,
            context["course"],
            context["branch"],
            context["regulation"],
        ))

    candidates = []
    errors = []

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as executor:

        futures = [
            executor.submit(search_subject, *job)
            for job in subject_jobs
        ]

        for future in as_completed(futures):
            try:
                found, search_errors = future.result()

                candidates.extend(found)
                errors.extend(search_errors)

            except Exception as error:
                errors.append({
                    "query": "subject search",
                    "error": str(error)[:250],
                })

    existing_urls = {
        url
        for (url,) in (
            db.query(QuestionPaper.source_url)
            .filter(
                QuestionPaper.document_id == document_id
            )
            .all()
        )
    }

    saved = 0

    for candidate in candidates:
        if candidate["url"] in existing_urls:
            continue

        db.add(
            QuestionPaper(
                document_id=document_id,
                subject_name=candidate["subject_name"],
                title=candidate["title"][:500],
                source_url=candidate["url"],
                source_type="public_web",
                source_domain=candidate["domain"][:255],
                verification_status="unverified",
                search_query=candidate["query"],
            )
        )

        existing_urls.add(candidate["url"])
        saved += 1

    db.commit()

    next_offset = offset + len(subjects)

    return {
        "document_id": document_id,
        "regulation": context["regulation"],
        "regulation_search_mode": (
            "optional_regulation_assisted"
            if context["regulation"]
            else "subject_and_topic_search"
        ),
        "institution_filter": False,
        "subjects_searched": len(subjects),
        "search_queries_per_subject": 2,
        "candidates_found": len(candidates),
        "candidates_saved": saved,
        "next_offset": (
            next_offset
            if next_offset < total_subjects
            else None
        ),
        "remaining_subjects": max(
            0,
            total_subjects - next_offset,
        ),
        "search_errors": errors[:10],
        "message": (
            "Targeted subject and syllabus-topic "
            "discovery completed."
        ),
    }
