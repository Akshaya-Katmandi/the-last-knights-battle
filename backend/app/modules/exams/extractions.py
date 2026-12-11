
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, Text, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class PaperExtraction(Base):
    __tablename__ = "paper_extractions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    paper_id: Mapped[int] = mapped_column(
        ForeignKey("question_papers.id"),
        unique=True,
        nullable=False,
        index=True,
    )

    local_path: Mapped[str | None] = mapped_column(String(500))
    extracted_text: Mapped[str] = mapped_column(Text, default="")
    extracted_questions: Mapped[list] = mapped_column(JSON, default=list)

    extraction_status: Mapped[str] = mapped_column(
        String(30), default="pending"
    )

    relevance_status: Mapped[str] = mapped_column(
        String(30), default="needs_review"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
