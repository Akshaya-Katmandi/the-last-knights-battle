

from pydantic import BaseModel, Field, ConfigDict


class AcademicProfileCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    institution: str | None = Field(default=None, min_length=1)
    regulation: str | None = Field(default=None, min_length=1)
    course: str | None = Field(default=None, min_length=1)
    branch: str | None = Field(default=None, min_length=1)
    semester: int | None = Field(default=None, gt=0)
