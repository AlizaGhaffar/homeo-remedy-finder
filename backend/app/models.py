"""ORM models: Kent repertory, Boericke materia medica, dataset info."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Remedy(Base):
    __tablename__ = "remedies"

    id: Mapped[int] = mapped_column(primary_key=True)
    abbrev: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(255))

    sections: Mapped[list["MateriaMedicaSection"]] = relationship(
        order_by="MateriaMedicaSection.position", cascade="all, delete-orphan"
    )


class Rubric(Base):
    __tablename__ = "rubrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    chapter: Mapped[str] = mapped_column(String(100), index=True)
    path: Mapped[str] = mapped_column(Text, unique=True)
    search_text: Mapped[str] = mapped_column(Text)


class RubricRemedy(Base):
    __tablename__ = "rubric_remedies"
    __table_args__ = (CheckConstraint("grade BETWEEN 1 AND 3", name="ck_grade_range"),)

    rubric_id: Mapped[int] = mapped_column(
        ForeignKey("rubrics.id", ondelete="CASCADE"), primary_key=True
    )
    remedy_id: Mapped[int] = mapped_column(
        ForeignKey("remedies.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    grade: Mapped[int] = mapped_column(Integer)


class MateriaMedicaSection(Base):
    __tablename__ = "materia_medica_sections"

    id: Mapped[int] = mapped_column(primary_key=True)
    remedy_id: Mapped[int] = mapped_column(
        ForeignKey("remedies.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer)
    heading: Mapped[str] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text)


class DatasetInfo(Base):
    """Single-row record describing the currently loaded dataset."""

    __tablename__ = "dataset_info"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    is_sample: Mapped[bool]
    loaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
