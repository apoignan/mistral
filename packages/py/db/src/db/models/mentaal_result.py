from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class MentaalResult(SQLModel, table=True):
    __tablename__ = "mentaal_results"

    source_url: str = Field(primary_key=True)
    patient_url: str = Field(index=True)
    title: str
    content: str
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
