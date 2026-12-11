
from sqlalchemy.orm import Session

from app.modules.documents.models import SyllabusDocument
from .models import QuestionPaper
from .extractions import PaperExtraction
from .relevance import check_question_relevance


def validate_paper(
    db: Session,
    paper_id: int,
):
    paper = (
        db.query(QuestionPaper)
        .filter(QuestionPaper.id == paper_id)
        .first()
    )

    if not paper:
        raise ValueError("Question paper not found.")

    document = (
        db.query(SyllabusDocument)
        .filter(
            SyllabusDocument.id == paper.document_id
        )
        .first()
    )

    if not document:
        raise ValueError("Associated syllabus document not found.")

    extraction = (
        db.query(PaperExtraction)
        .filter(
            PaperExtraction.paper_id == paper_id
        )
        .first()
    )

    if not extraction:
        raise ValueError(
            "No extraction record exists for this paper."
        )

    if extraction.extraction_status != "completed":
        return {
            "paper_id": paper.id,
            "status": "needs_review",
            "reason": "The paper has not been successfully extracted.",
            "questions_checked": 0,
            "in_syllabus": 0,
            "needs_review": 0,
            "out_of_syllabus": 0,
            "question_results": [],
        }

    questions = extraction.extracted_questions or []

    question_results = []

    counts = {
        "in_syllabus": 0,
        "needs_review": 0,
        "out_of_syllabus": 0,
    }

    for index, question in enumerate(questions, start=1):
        result = check_question_relevance(
            db=db,
            document_id=paper.document_id,
            subject_name=paper.subject_name,
            question=question,
        )

        status = result.get(
            "status",
            "needs_review",
        )

        if status not in counts:
            status = "needs_review"

        counts[status] += 1

        question_results.append({
            "question_number": index,
            "question": question,
            **result,
        })

    if questions and counts["in_syllabus"] == len(questions):
        overall_status = "eligible_for_review"

    elif counts["in_syllabus"] > 0 or counts["needs_review"] > 0:
        overall_status = "needs_review"

    else:
        overall_status = "out_of_syllabus"

    extraction.relevance_status = overall_status

    db.commit()

    return {
        "paper_id": paper.id,
        "paper_title": paper.title,
        "paper_subject": paper.subject_name,
        "status": overall_status,
        "questions_checked": len(questions),
        "in_syllabus": counts["in_syllabus"],
        "needs_review": counts["needs_review"],
        "out_of_syllabus": counts["out_of_syllabus"],
        "question_results": question_results,
        "message": (
            "Question-level syllabus relevance validation completed. "
            "Human review is still required before a paper is approved."
        ),
    }
