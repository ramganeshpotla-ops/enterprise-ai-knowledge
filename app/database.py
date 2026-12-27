from sqlalchemy import create_engine
from app.models.document import Base
from sqlalchemy.orm import sessionmaker
from app.models.document_chunk import DocumentChunk
from app.models.vector_cleanup_task import VectorCleanupTask

DATABASE_URL = "sqlite:///./enterprise_ai.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

Base.metadata.create_all(bind=engine)

SessionLocal = sessionmaker(
    bind = engine,
    autocommit = False,
    autoflush = False
    )
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

