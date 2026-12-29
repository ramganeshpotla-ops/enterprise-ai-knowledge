
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.question import QuestionRequest, QuestionResponse
from app.services.rag_service import answer_question


router = APIRouter()


@router.post(
    "/ask",
    response_model=QuestionResponse
)
def ask_question(
    request: QuestionRequest,
    db: Session = Depends(get_db)
):

    try:
        result = answer_question(
            query=request.question,
            db=db,
            top_k=5
        )

        return QuestionResponse(**result)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

