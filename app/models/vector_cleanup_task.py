from sqlalchemy import String, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.models.document import Base
import uuid


class VectorCleanupTask(Base):
    __tablename__ = "vector_cleanup_tasks"

    id: Mapped[str] = mapped_column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    document_id: Mapped[str] = mapped_column(
        String,
        nullable=False,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="pending"
    )

    attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )