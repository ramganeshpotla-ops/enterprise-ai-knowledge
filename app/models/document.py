from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String

class Base(DeclarativeBase):
    pass
class Document(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable = False)
    filename: Mapped[str] = mapped_column(String, nullable = False)
    file_path: Mapped[str | None] = mapped_column(String, nullable=True)