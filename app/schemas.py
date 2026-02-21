from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel

class NoteCreate(SQLModel):
    content: str
    category: str = "Idee"

class NoteRead(SQLModel):
    id: int
    content: str
    category: str
    created_at: datetime
    processed: bool

class TimeEntryCreate(SQLModel):
    description: Optional[str] = None
    project_tag: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

class TimeEntryRead(SQLModel):
    id: int
    start_time: datetime
    end_time: Optional[datetime]
    description: Optional[str]
    project_tag: Optional[str] = None
    duration_str: Optional[str] = None  # Berechnetes Feld für die Anzeige

class DayStats(SQLModel):
    date: str  # YYYY-MM-DD
    is_workday: bool
    is_holiday: bool
    holiday_name: Optional[str] = None
    target_hours: float
    actual_hours: float  # Nur Job
    private_hours: float # Nur Privat
    overtime: float
    balance: float # Kumulierter Saldo bis zu diesem Tag
    entries: list[TimeEntryRead]
    private_entries: list[TimeEntryRead]

class MonthlyStats(SQLModel):
    year: int
    month: int
    total_target_hours: float
    total_actual_hours: float
    total_private_hours: float
    total_overtime: float
    days: list[DayStats]


