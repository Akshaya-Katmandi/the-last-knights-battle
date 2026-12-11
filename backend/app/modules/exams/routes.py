
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.documents.models import SyllabusDocument, SyllabusSubject

from .discovery import discover_pyqs
from .verification import verify_papers
from .analysis import analyse_important_questions
from .paper_validation import validate_paper
from .pipeline import run_pyq_pipeline
from .models import QuestionPaper
from .extractions import PaperExtraction


router = APIRouter(
    prefix="/pyqs",
    tags=["PYQ Discovery"]
)


class PaperReview(BaseModel):
    approved: bool


@router.post("/discover/{document_id}")
def discover(
    document_id: int,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    try:
        return discover_pyqs(db, document_id, offset)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/{document_id}")
def get_papers(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(SyllabusDocument).filter(
        SyllabusDocument.id == document_id
    ).first()

    if not document:
        raise HTTPException(status_code=404, detail="Syllabus not found.")

    papers = db.query(QuestionPaper).filter(
        QuestionPaper.document_id == document_id
    ).order_by(QuestionPaper.id.desc()).all()

    return [
        {
            "id": paper.id,
            "subject": paper.subject_name,
            "title": paper.title,
            "source_url": paper.source_url,
            "source_domain": paper.source_domain,
            "verification_status": paper.verification_status
        }
        for paper in papers
    ]


@router.post("/verify/{document_id}")
def verify(
    document_id: int,
    db: Session = Depends(get_db)
):
    try:
        return verify_papers(db, document_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/extracted/{paper_id}")
def get_extracted_paper(
    paper_id: int,
    db: Session = Depends(get_db)
):
    extraction = db.query(PaperExtraction).filter(
        PaperExtraction.paper_id == paper_id
    ).first()

    if not extraction:
        raise HTTPException(
            status_code=404,
            detail="Paper extraction not found."
        )

    return {
        "paper_id": paper_id,
        "extraction_status": extraction.extraction_status,
        "relevance_status": extraction.relevance_status,
        "extracted_questions": extraction.extracted_questions,
        "extracted_text": extraction.extracted_text
    }


@router.get("/validate/{paper_id}")
def validate(
    paper_id: int,
    db: Session = Depends(get_db)
):
    try:
        return validate_paper(db, paper_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/review/{paper_id}")
def review_paper(
    paper_id: int,
    review: PaperReview,
    db: Session = Depends(get_db)
):
    paper = db.query(QuestionPaper).filter(
        QuestionPaper.id == paper_id
    ).first()

    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found.")

    extraction = db.query(PaperExtraction).filter(
        PaperExtraction.paper_id == paper_id
    ).first()

    if not extraction or extraction.extraction_status != "completed":
        raise HTTPException(
            status_code=400,
            detail="Paper must be successfully extracted before review."
        )

    validation = None

    if review.approved:
        try:
            validation = validate_paper(db, paper_id)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error))

        # Automatic validation is supporting evidence, not an approval gate.
        # The reviewer is responsible for confirming that this is a genuine
        # examination paper relevant to the uploaded syllabus.
        paper.verification_status = "verified"
        extraction.relevance_status = "approved"

    else:
        paper.verification_status = "rejected"
        extraction.relevance_status = "rejected"

    db.commit()

    return {
        "paper_id": paper_id,
        "verification_status": paper.verification_status,
        "automatic_validation": validation,
        "message": (
            "Paper approved by human review."
            if review.approved
            else "Paper rejected."
        )
    }


@router.get("/analysis/{document_id}")
def analyse(
    document_id: int,
    db: Session = Depends(get_db)
):
    return analyse_important_questions(db, document_id)


@router.post("/run/{document_id}")
def run_pipeline(
    document_id: int,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    try:
        return run_pyq_pipeline(db, document_id, offset)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/progress/{document_id}")
def get_pipeline_progress(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(SyllabusDocument).filter(
        SyllabusDocument.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Syllabus document not found."
        )

    subjects = db.query(SyllabusSubject).filter(
        SyllabusSubject.document_id == document_id
    ).count()

    papers = db.query(QuestionPaper).filter(
        QuestionPaper.document_id == document_id
    ).all()

    extractions = db.query(PaperExtraction).join(
        QuestionPaper,
        PaperExtraction.paper_id == QuestionPaper.id
    ).filter(
        QuestionPaper.document_id == document_id
    ).all()

    return {
        "document_id": document_id,
        "syllabus_subjects": subjects,
        "papers_discovered": len(papers),
        "papers_verified": sum(
            paper.verification_status == "verified"
            for paper in papers
        ),
        "papers_rejected": sum(
            paper.verification_status == "rejected"
            for paper in papers
        ),
        "papers_pending": sum(
            paper.verification_status == "unverified"
            for paper in papers
        ),
        "papers_extracted": sum(
            item.extraction_status == "completed"
            and item.relevance_status == "approved"
            for item in extractions
        ),
        "extraction_failures": sum(
            item.extraction_status == "failed"
            for item in extractions
        )
    }


@router.get("/results/{document_id}")
def get_final_results(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(SyllabusDocument).filter(
        SyllabusDocument.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Syllabus document not found."
        )

    analysis = analyse_important_questions(db, document_id)

    progress = get_pipeline_progress(document_id, db)

    return {
        "project": "The Last Knight's Battle",
        "document_id": document_id,
        "syllabus_metadata": document.academic_metadata,
        "progress": progress,
        "results": analysis,
        "message": (
            "Results use human-approved examination papers and "
            "questions matched to the uploaded syllabus."
        )
    }
