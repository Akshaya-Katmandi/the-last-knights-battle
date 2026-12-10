
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from .schemas import AcademicProfileCreate
from .models import AcademicProfile

router = APIRouter(
    prefix="/academics",
    tags=["Academics"]
)


@router.post("/profile")
def create_academic_profile(
    profile: AcademicProfileCreate,
    db: Session = Depends(get_db)
):
    new_profile = AcademicProfile(**profile.model_dump())

    db.add(new_profile)
    db.commit()
    db.refresh(new_profile)

    return {
        "message": "Academic profile saved successfully",
        "profile": {
            "id": new_profile.id,
            "institution": new_profile.institution,
            "regulation": new_profile.regulation,
            "course": new_profile.course,
            "branch": new_profile.branch,
            "semester": new_profile.semester
        },
        "verification_status": "not_verified"
    }
