from fastapi import FastAPI

from app.core.database import Base, engine

# Import every model module before create_all so SQLAlchemy registers all tables.
from app.modules.academics import models as academics_models  # noqa: F401
from app.modules.documents import models as document_models  # noqa: F401
from app.modules.exams import models as exam_models  # noqa: F401
from app.modules.exams import extractions as extraction_models  # noqa: F401

from app.modules.academics.routes import router as academics_router
from app.modules.documents.routes import router as documents_router
from app.modules.exams.routes import router as pyqs_router


app = FastAPI(
    title="The Last Knight's Battle",
    description="AI-powered exam preparation system",
    version="0.1.0",
)


@app.on_event("startup")
def initialize_database() -> None:
    if engine is not None:
        Base.metadata.create_all(bind=engine)


app.include_router(academics_router)
app.include_router(documents_router)
app.include_router(pyqs_router)


@app.get("/", tags=["Health"])
def home():
    return {
        "project": "The Last Knight's Battle",
        "status": "running",
    }
