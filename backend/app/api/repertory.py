"""Rubric search, repertorization, remedy details and dataset info."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import AppSettings, DbSession
from app.api.schemas import (
    DatasetOut,
    MateriaMedicaSectionOut,
    RemedyDetailOut,
    RemedyOut,
    RemedyResultOut,
    RepertorizeRequest,
    RepertorizeResponse,
    RubricOut,
    RubricSearchOut,
    SymptomPartOut,
)
from app.models import DatasetInfo, Remedy
from app.scoring.engine import SelectedRubric, max_possible
from app.services.phrases import load_vocabulary
from app.services.repertorize import UnknownRubricError, run_repertorization
from app.services.search import search_remedies, search_sentence

router = APIRouter(tags=["repertory"])


@router.get("/rubrics/search", response_model=RubricSearchOut)
def search(
    q: Annotated[str, Query(max_length=500)],
    db: DbSession,
    settings: AppSettings,
) -> RubricSearchOut:
    """Find rubrics for each symptom in q (keywords or a sentence, English or Roman Urdu)."""
    parts = search_sentence(
        db,
        q,
        load_vocabulary(settings.vocabulary_path),
        settings.search_limit,
        settings.max_symptom_parts,
    )
    return RubricSearchOut(
        parts=[
            SymptomPartOut(
                text=p.text,
                words=p.words,
                unknown_words=p.unknown_words,
                all_words_matched=p.all_words_matched,
                rubrics=[RubricOut(**vars(hit)) for hit in p.rubrics],
            )
            for p in parts
        ]
    )


@router.post("/repertorize", response_model=RepertorizeResponse)
def repertorize(
    body: RepertorizeRequest, db: DbSession, settings: AppSettings
) -> RepertorizeResponse:
    """Score the selected rubrics and return the top remedies."""
    selected = [SelectedRubric(r.rubric_id, r.weight) for r in body.rubrics]
    try:
        results = run_repertorization(db, selected, settings.star_thresholds, settings.top_n)
    except UnknownRubricError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    return RepertorizeResponse(
        results=[RemedyResultOut(rank=i, **vars(r)) for i, r in enumerate(results, start=1)],
        selected_count=len(selected),
        max_possible=max_possible(selected),
    )


@router.get("/remedies/search", response_model=list[RemedyOut])
def remedy_search(
    q: Annotated[str, Query(max_length=200)],
    db: DbSession,
    settings: AppSettings,
) -> list[RemedyOut]:
    """Find remedies by name or abbreviation (declared before /remedies/{remedy_id})."""
    return [RemedyOut(**vars(hit)) for hit in search_remedies(db, q, settings.search_limit)]


@router.get("/remedies/{remedy_id}", response_model=RemedyDetailOut)
def remedy_detail(remedy_id: int, db: DbSession) -> RemedyDetailOut:
    """Return a remedy with its materia medica sections."""
    remedy = db.scalars(
        select(Remedy).where(Remedy.id == remedy_id).options(selectinload(Remedy.sections))
    ).first()
    if remedy is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Remedy not found.")
    return RemedyDetailOut(
        id=remedy.id,
        abbrev=remedy.abbrev,
        name=remedy.name,
        sections=[MateriaMedicaSectionOut(heading=s.heading, body=s.body) for s in remedy.sections],
    )


@router.get("/dataset", response_model=DatasetOut | None)
def dataset(db: DbSession) -> DatasetOut | None:
    """Return info about the loaded dataset (null if none loaded)."""
    info = db.scalars(select(DatasetInfo)).first()
    if info is None:
        return None
    return DatasetOut(name=info.name, is_sample=info.is_sample, loaded_at=info.loaded_at)
