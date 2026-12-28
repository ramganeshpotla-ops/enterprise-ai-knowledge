
from fastapi import APIRouter, HTTPException

from app.schemas.question import QuestionRequest, QuestionResponse
from app.services.rag_service import answer_question


router = APIRouter()


@router.post(
    "/ask",
    response_model=QuestionResponse
)
def ask_question(request: QuestionRequest):

    try:
        answer = answer_question(
            query=request.question,
            top_k=5
        )

        return QuestionResponse(answer=answer)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
