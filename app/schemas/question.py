
from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
        description="Question about the uploaded documents"
    )


class QuestionResponse(BaseModel):
    answer: str
