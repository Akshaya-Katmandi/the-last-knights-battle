
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class QuestionPaper(Base):
    __tablename__ = "question_papers"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "source_url",
            name="uq_document_paper_source",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    document_id: Mapped[int] = mapped_column(
        ForeignKey("syllabus_documents.id"),
        nullable=False,
        index=True,
    )

    subject_name: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)

    source_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="public_web"
    )

    source_domain: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    verification_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="unverified"
    )

    search_query: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
