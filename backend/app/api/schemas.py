"""Pydantic request/response models (the OpenAPI contract)."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.scoring.engine import MAX_WEIGHT, MIN_WEIGHT

MAX_SELECTED_RUBRICS = 100


class RubricOut(BaseModel):
    id: int
    chapter: str
    path: str = Field(description="Full rubric path, e.g. 'HEAD > Pain > morning'")
    remedy_count: int


class SymptomPartOut(BaseModel):
    text: str = Field(description="This part of the typed sentence, as typed")
    words: list[str] = Field(description="Repertory words searched for, after the word list")
    unknown_words: list[str] = Field(description="Words found in no rubric (left out)")
    all_words_matched: bool = Field(description="False: no rubric has every word; closest shown")
    rubrics: list[RubricOut]


class RubricSearchOut(BaseModel):
    parts: list[SymptomPartOut] = Field(description="One entry per symptom in the sentence")


class RemedyOut(BaseModel):
    id: int
    abbrev: str = Field(description="Kent abbreviation, e.g. 'Bell.'")
    name: str


class SelectedRubricIn(BaseModel):
    rubric_id: int
    weight: int = Field(default=1, ge=MIN_WEIGHT, le=MAX_WEIGHT)


class RepertorizeRequest(BaseModel):
    rubrics: list[SelectedRubricIn] = Field(max_length=MAX_SELECTED_RUBRICS)

    @field_validator("rubrics")
    @classmethod
    def _no_duplicates(cls, value: list[SelectedRubricIn]) -> list[SelectedRubricIn]:
        ids = [r.rubric_id for r in value]
        if len(ids) != len(set(ids)):
            raise ValueError("each rubric may be selected only once")
        return value


class RemedyResultOut(BaseModel):
    rank: int
    remedy_id: int
    name: str
    score: int
    max_possible: int
    match_percent: float
    covered: int
    selected: int
    coverage: float
    stars: int = Field(ge=1, le=5)


class RepertorizeResponse(BaseModel):
    results: list[RemedyResultOut]
    selected_count: int
    max_possible: int


class MateriaMedicaSectionOut(BaseModel):
    heading: str
    body: str


class RemedyDetailOut(BaseModel):
    id: int
    abbrev: str
    name: str
    sections: list[MateriaMedicaSectionOut]


class DatasetOut(BaseModel):
    name: str
    is_sample: bool
    loaded_at: datetime
