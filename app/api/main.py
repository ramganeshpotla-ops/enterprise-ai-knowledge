from fastapi import FastAPI
from app.api.routes import (
    health,
    documents as documents_router,
    questions as questions_router
)


app = FastAPI(title="Enterprise AI Knowledge Assistant")

app.include_router(health.router)
app.include_router(documents_router.router)
app.include_router(questions_router.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Enterprise AI Knowledge Assistant"
    }







