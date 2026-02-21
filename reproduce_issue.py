from datetime import datetime, timezone
from sqlmodel import Field, Session, SQLModel, create_engine, select

# Define Model
class TimeEntry(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    start_time: datetime
    end_time: datetime | None = None
    description: str | None = None

# API Logic Mimic
def start_timer_logic(session: Session):
    # Uses naive utcnow as in the codebase
    entry = TimeEntry(start_time=datetime.utcnow())
    session.add(entry)
    session.commit()
    session.refresh(entry)
    return entry

def update_entry_logic(session: Session, entry_id: int, iso_string: str):
    # Mimics PUT with Pydantic-like parsing (which result in aware datetime)
    entry = session.get(TimeEntry, entry_id)
    # Pydantic parsing ISO string '2024-02-05T12:00:00Z' -> Aware UTC
    aware_dt = datetime.fromisoformat(iso_string.replace('Z', '+00:00'))
    entry.start_time = aware_dt
    session.add(entry)
    session.commit()
    return entry

def stats_logic(session: Session):
    # Mimics get_monthly_stats loop
    entries = session.exec(select(TimeEntry)).all()
    for entry in entries:
        if entry.end_time:
            # Codebase logic: diff_seconds = (entry.end_time - entry.start_time).total_seconds()
            # If start is Aware and end is Naive (or vice versa) -> Crash
            try:
                diff = (entry.end_time - entry.start_time).total_seconds()
                print(f"Diff: {diff}")
            except Exception as e:
                print(f"CRASH: {e}")
                raise e

def test_reproduction():
    engine = create_engine("sqlite:///:memory:")
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        # 1. Start Timer (Naive Start)
        entry = start_timer_logic(session)
        print(f"Created Entry: Start={entry.start_time!r} (Naive? {entry.start_time.tzinfo is None})")
        
        # 2. Stop Timer (Naive End)
        entry.end_time = datetime.utcnow()
        session.add(entry)
        session.commit()
        print(f"Stopped Entry: End={entry.end_time!r} (Naive? {entry.end_time.tzinfo is None})")
        
        # 3. Stats should work now
        print("First Stats Check...")
        stats_logic(session)
        print("Stats OK.")

        # 4. User edits Start Time via UI (sends ISO String -> Aware)
        # 2024-02-05T10:00:00Z
        iso = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
        print(f"Updating with ISO: {iso}")
        
        # Simulate Pydantic Model Create
        # Pydantic validates the string to datetime
        class TimeEntryCreate(SQLModel):
            description: str | None = None
            project_tag: str | None = None
            start_time: datetime | None = None
            end_time: datetime | None = None

        # Frontend sends JSON
        payload = {"start_time": iso, "description": "Edited Description"}
        entry_in = TimeEntryCreate.model_validate(payload)
        
        # Backend Logic
        update_entry_logic(session, entry.id, entry_in)
        
        session.refresh(entry)
        print(f"Updated Entry: Start={entry.start_time!r}")
        print(f"Updated Entry: Desc={entry.description!r}")

        # 5. Stats Check again -> SHOULD CRASH if mixed types (but we rely on to_naive_utc now)
        print("Second Stats Check...")
        stats_logic(session)

def to_naive_utc(dt: datetime | None) -> datetime | None:
    if dt is None: return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt

def update_entry_logic(session: Session, entry_id: int, entry_in: SQLModel):
    entry = session.get(TimeEntry, entry_id)
    
    # Simulate the router logic
    update_data = entry_in.model_dump(exclude_unset=True)
    print(f"DEBUG: update_data={update_data}")
    
    if "start_time" in update_data:
        entry.start_time = to_naive_utc(update_data["start_time"])
    if "description" in update_data:
        entry.description = update_data["description"]
        
    session.add(entry)
    session.commit()
    session.refresh(entry)
    return entry

if __name__ == "__main__":
    try:
        test_reproduction()
        print("Test Passed (No Crash) - Logic might be robust?")
    except TypeError as e:
        print("\n!!! REPRODUCTION SUCCESSFUL !!!")
        print(f"Caught expected TypeError: {e}")
    except Exception as e:
        print(f"Caught unexpected exception: {e}")
