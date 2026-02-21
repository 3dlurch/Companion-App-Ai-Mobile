from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field

class Note(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    content: str
    category: str  # z.B. "Merkliste", "Termin", "Idee"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    processed: bool = Field(default=False)  # Wurde es schon an n8n gesendet?

class TimeEntry(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    description: Optional[str] = None
    project_tag: Optional[str] = None

class Setting(SQLModel, table=True):
    key: str = Field(primary_key=True)
    value: str
    description: Optional[str] = None
