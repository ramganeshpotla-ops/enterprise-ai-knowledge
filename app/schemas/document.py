
from pydantic import BaseModel, Field


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, pattern=r".*\S.*")
    filename: str = Field(min_length=1, pattern=r".*\S.*")


class DocumentResponse(BaseModel):
    id: str
    title: str
    filename: str
    file_path: str | None = None
    extracted_text: str | None = None



