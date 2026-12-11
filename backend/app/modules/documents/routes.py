
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from .syllabus import extract_text_from_pdf
from .metadata import extract_academic_metadata
from .subjects import extract_subjects
from .models import SyllabusDocument, SyllabusSubject, SyllabusUnit


router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = Path("data/uploads")
MAX_FILE_SIZE = 15 * 1024 * 1024


@router.post("/syllabus")
async def upload_syllabus(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF.")

    content = await file.read()

    if not content or not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Invalid PDF file.")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="PDF exceeds 15 MB.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    file_path = UPLOAD_DIR / f"{uuid4()}.pdf"
    file_path.write_bytes(content)

    try:
        extracted_text = extract_text_from_pdf(str(file_path))

        if not extracted_text.strip():
            raise ValueError("No readable text found in PDF.")

        metadata = extract_academic_metadata(extracted_text)
        subjects = extract_subjects(extracted_text)

        document = SyllabusDocument(
            filename=file.filename,
            file_path=str(file_path),
            academic_metadata=metadata,
            extracted_characters=len(extracted_text),
        )

        db.add(document)
        db.flush()

        subject_count = 0
        unit_count = 0

        for subject_data in subjects:
            subject = SyllabusSubject(
                document_id=document.id,
                subject_name=subject_data["subject_name"],
                year=subject_data["year"],
                semester=subject_data["semester"],
            )

            db.add(subject)
            db.flush()
            subject_count += 1

            for unit_data in subject_data["units"]:
                unit = SyllabusUnit(
                    subject_id=subject.id,
                    unit_number=unit_data["unit_number"],
                    unit_title=unit_data["unit_title"],
                    lecture_count=unit_data["lecture_count"],
                    topics=unit_data["topics"],
                )
                db.add(unit)
                unit_count += 1

        db.commit()

        return {
            "message": "Syllabus uploaded and saved successfully",
            "document_id": document.id,
            "filename": file.filename,
            "academic_metadata": metadata,
            "subjects_saved": subject_count,
            "units_saved": unit_count,
        }

    except Exception as error:
        db.rollback()
        file_path.unlink(missing_ok=True)

        if isinstance(error, HTTPException):
            raise error

        raise HTTPException(
            status_code=400,
            detail=f"Syllabus processing failed: {str(error)}",
        )
