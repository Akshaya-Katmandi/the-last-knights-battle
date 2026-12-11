
from sqlalchemy.orm import Session

from app.modules.documents.models import SyllabusDocument, SyllabusSubject

from .discovery import discover_pyqs
from .verification import verify_papers
from .paper_validation import validate_paper
from .models import QuestionPaper
from .extractions import PaperExtraction
from .analysis import analyse_important_questions


def run_pyq_pipeline(db: Session, document_id: int, offset: int = 0):
    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    document = db.query(SyllabusDocument).filter(
        SyllabusDocument.id == document_id
    ).first()

    if not document:
        raise ValueError("Syllabus document not found.")

    total_subjects = db.query(SyllabusSubject).filter(
        SyllabusSubject.document_id == document_id
    ).count()

    if total_subjects == 0:
        raise ValueError("No syllabus subjects found.")

    if offset >= total_subjects:
        raise ValueError(
            f"Offset must be less than total subject count ({total_subjects})."
        )

    discovery = discover_pyqs(db, document_id, offset)
    extraction = verify_papers(db, document_id)

    papers = db.query(QuestionPaper).filter(
        QuestionPaper.document_id == document_id,
        QuestionPaper.verification_status == "unverified"
    ).all()

    validations = []

    for paper in papers:
        record = db.query(PaperExtraction).filter(
            PaperExtraction.paper_id == paper.id
        ).first()

        if not record or record.extraction_status != "completed":
            continue

        try:
            validations.append(validate_paper(db, paper.id))
        except ValueError as error:
            validations.append({
                "paper_id": paper.id,
                "error": str(error)
            })

    db.commit()

    analysis = analyse_important_questions(db, document_id)

    all_papers = db.query(QuestionPaper).filter(
        QuestionPaper.document_id == document_id
    ).all()

    all_extractions = db.query(PaperExtraction).join(
        QuestionPaper,
        PaperExtraction.paper_id == QuestionPaper.id
    ).filter(
        QuestionPaper.document_id == document_id
    ).all()

    verified_count = sum(
        paper.verification_status == "verified"
        for paper in all_papers
    )

    rejected_count = sum(
        paper.verification_status == "rejected"
        for paper in all_papers
    )

    pending_count = sum(
        paper.verification_status == "unverified"
        for paper in all_papers
    )

    approved_extractions = sum(
        item.extraction_status == "completed"
        and item.relevance_status == "approved"
        for item in all_extractions
    )

    failed_extractions = sum(
        item.extraction_status == "failed"
        for item in all_extractions
    )

    completed_extractions = sum(
        item.extraction_status == "completed"
        for item in all_extractions
    )

    next_offset = discovery.get("next_offset")
    subjects_processed = discovery.get("subjects_searched", 0)

    return {
        "document_id": document_id,
        "batch": {
            "starting_offset": offset,
            "subjects_processed": subjects_processed,
            "next_offset": next_offset,
            "discovery": discovery,
            "extraction": extraction
        },
        "progress": {
            "total_subjects": total_subjects,
            "subjects_processed_so_far": min(
                offset + subjects_processed,
                total_subjects
            ),
            "papers_discovered": len(all_papers),
            "papers_verified": verified_count,
            "papers_rejected": rejected_count,
            "papers_pending_review": pending_count,
            "papers_extracted": approved_extractions,
            "completed_extractions_total": completed_extractions,
            "failed_extractions": failed_extractions
        },
        "paper_validations": validations,
        "analysis": analysis,
        "has_more_subjects": next_offset is not None,
        "message": (
            "Batch completed. Only human-approved papers and approved "
            "extractions contribute to important-question analysis."
        )
    }
