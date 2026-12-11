
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SyllabusDocument(Base):
    __tablename__ = "syllabus_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    academic_metadata: Mapped[dict] = mapped_column(JSON, nullable=False)
    extracted_characters: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class SyllabusSubject(Base):
    __tablename__ = "syllabus_subjects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("syllabus_documents.id"),
        nullable=False,
        index=True,
    )
    subject_name: Mapped[str] = mapped_column(String(255), nullable=False)
    year: Mapped[str] = mapped_column(String(20), nullable=False)
    semester: Mapped[str] = mapped_column(String(20), nullable=False)


class SyllabusUnit(Base):
    __tablename__ = "syllabus_units"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("syllabus_subjects.id"),
        nullable=False,
        index=True,
    )
    unit_number: Mapped[str] = mapped_column(String(20), nullable=False)
    unit_title: Mapped[str] = mapped_column(String(500), nullable=False)
    lecture_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    topics: Mapped[str] = mapped_column(Text, nullable=False, default="")
