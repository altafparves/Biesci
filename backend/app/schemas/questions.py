from typing import Optional
from pydantic import field_validator
from app.schemas.domain import CamelModel


def _validate_non_blank(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    stripped = value.strip()
    if not stripped:
        raise ValueError("Value must not be blank")
    return stripped


class PatchQuestionRequest(CamelModel):
    text: Optional[str] = None
    number_label: Optional[str] = None

    @field_validator("text", "number_label")
    @classmethod
    def check_non_blank(cls, value: Optional[str]) -> Optional[str]:
        return _validate_non_blank(value)


class PatchQuestionTagsRequest(CamelModel):
    course: Optional[str] = None
    topic: Optional[str] = None
    year: Optional[str] = None
    lecturer: Optional[str] = None
    type: Optional[str] = None

    @field_validator("course", "topic", "year", "lecturer", "type")
    @classmethod
    def check_non_blank(cls, value: Optional[str]) -> Optional[str]:
        return _validate_non_blank(value)

