from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.models import TimeEntry
from app.schemas import TimeEntryCreate, TimeEntryRead

router = APIRouter(prefix="/api/time", tags=["time"])

@router.post("/start", response_model=TimeEntryRead)
def start_timer(
    entry_in: TimeEntryCreate,
    session: Session = Depends(get_session)
):
    # Check if there is already a running timer
    active_entry = session.exec(
        select(TimeEntry).where(TimeEntry.end_time == None)
    ).first()
    
    if active_entry:
        raise HTTPException(status_code=400, detail="Timer läuft bereits!")
    
    # entry = TimeEntry.model_validate(entry_in) -> This fails if entry_in.start_time is None
    # We do not want to use the input start_time anyway for a "Start Timer" action.
    
    entry = TimeEntry(
        description=entry_in.description,
        project_tag=entry_in.project_tag,
        start_time=datetime.utcnow()
    )
    
    session.add(entry)
    session.commit()
    session.refresh(entry)
    return entry

@router.post("/stop", response_model=TimeEntryRead)
def stop_timer(session: Session = Depends(get_session)):
    active_entry = session.exec(
        select(TimeEntry).where(TimeEntry.end_time == None)
    ).first()
    
    if not active_entry:
        raise HTTPException(status_code=404, detail="Kein aktiver Timer gefunden.")
    
    active_entry.end_time = datetime.utcnow()
    session.add(active_entry)
    session.commit()
    session.refresh(active_entry)
    return active_entry

@router.get("/current", response_model=TimeEntryRead | None)
def get_current_timer(session: Session = Depends(get_session)):
    active_entry = session.exec(
        select(TimeEntry).where(TimeEntry.end_time == None)
    ).first()
    return active_entry

@router.get("/recent", response_model=list[TimeEntryRead])
def get_recent_entries(limit: int = 5, session: Session = Depends(get_session)):
    entries = session.exec(
        select(TimeEntry).order_by(TimeEntry.start_time.desc()).limit(limit)
    ).all()
    return entries

import holidays
from calendar import monthrange
from datetime import date, timedelta
from app.schemas import MonthlyStats, DayStats

@router.get("/stats/{year}/{month}", response_model=MonthlyStats)
def get_monthly_stats(year: int, month: int, session: Session = Depends(get_session)):
    # --- 0. PRE-CALCULATION: Initial Balance (History before this month) ---
    month_start = datetime(year, month, 1)
    # Ensure compatible naive/aware comparison
    # database stores naive UTC usually (if using default factory), but let's be safe
    # If using sqlite, it's naive string.
    
    first_entry = session.exec(select(TimeEntry).order_by(TimeEntry.start_time)).first()
    initial_balance = 0.0
    
    if first_entry:
        first_date = first_entry.start_time.date()
        # Only calculate if history exists before this month
        if first_date < month_start.date():
            # 1. Total Actuals before this month
            pre_month_entries = session.exec(
                select(TimeEntry).where(TimeEntry.start_time < month_start)
            ).all()
            
            pre_actual = 0.0
            for e in pre_month_entries:
                if e.project_tag == "PRIVATE": continue
                if e.project_tag == "GLAZ": continue
                if e.end_time:
                    s = e.start_time.replace(tzinfo=None)
                    en = e.end_time.replace(tzinfo=None)
                    pre_actual += (en - s).total_seconds() / 3600
            
            # 2. Total Targets before this month
            pre_target = 0.0
            iter_date = first_date
            end_date_pre = month_start.date() - timedelta(days=1)
            
            # Holiday Cache
            holidays_cache = {}
            
            while iter_date <= end_date_pre:
                y = iter_date.year
                if y not in holidays_cache:
                    holidays_cache[y] = holidays.DE(subdiv='RP', years=y)
                
                # Monday=0, Sunday=6
                if iter_date.weekday() < 5 and iter_date not in holidays_cache[y]:
                    pre_target += 8.0
                iter_date += timedelta(days=1)
                
            initial_balance = pre_actual - pre_target

    # --- 1. Current Month Stats (Detailed Daily) ---
    de_holidays = holidays.DE(subdiv='RP', years=year)
    num_days = monthrange(year, month)[1]
    
    # Calculate end of month
    month_end = datetime(year, month, num_days, 23, 59, 59)
    
    month_entries = session.exec(
        select(TimeEntry).where(
            TimeEntry.start_time >= month_start,
            TimeEntry.start_time <= month_end
        )
    ).all()
    
    stats_days = []
    month_target = 0.0
    month_actual = 0.0
    month_private = 0.0
    
    # Running Balance starting with Initial
    current_balance = initial_balance
    
    for day in range(1, num_days + 1):
        current_date = date(year, month, day)
        current_date_str = current_date.isoformat()
        
        is_weekend = current_date.weekday() >= 5
        holiday_name = de_holidays.get(current_date)
        is_holiday = holiday_name is not None
        
        target = 8.0 if not is_weekend and not is_holiday else 0.0
        
        actual = 0.0
        private = 0.0
        day_entries_work = []
        day_entries_private = []
        
        for entry in month_entries:
            if entry.start_time.date() == current_date:
                is_private_proj = entry.project_tag == "PRIVATE"
                is_glaz = entry.project_tag == "GLAZ"
                
                # Duration Calc
                d_str = None
                if entry.end_time:
                    start_n = entry.start_time.replace(tzinfo=None)
                    end_n = entry.end_time.replace(tzinfo=None)
                    diff_seconds = (end_n - start_n).total_seconds()
                    
                    hours = int(diff_seconds // 3600)
                    minutes = int((diff_seconds % 3600) // 60)
                    d_str = f"{hours:02d}:{minutes:02d}h"
                    
                    diff_h = diff_seconds / 3600
                    if is_private_proj:
                        private += diff_h
                    elif not is_glaz:
                        actual += diff_h
                
                entry_read = TimeEntryRead(
                    id=entry.id,
                    start_time=entry.start_time,
                    end_time=entry.end_time,
                    description=entry.description,
                    project_tag=entry.project_tag,
                    duration_str=d_str
                )
                
                if is_private_proj:
                    day_entries_private.append(entry_read)
                else:
                    day_entries_work.append(entry_read)
        
        # Overtime for this day
        daily_overtime = actual - target
        
        # Update Running Balance (Cumulative)
        # Decision: Should future days show balance? 
        # Yes, usually simplified to just running calc.
        current_balance += daily_overtime
        
        month_target += target
        month_actual += actual
        month_private += private
        
        stats_days.append(DayStats(
            date=current_date_str,
            is_workday=not is_weekend and not is_holiday,
            is_holiday=is_holiday,
            holiday_name=holiday_name,
            target_hours=round(target, 2),
            actual_hours=round(actual, 2),
            private_hours=round(private, 2),
            overtime=round(daily_overtime, 2),
            balance=round(current_balance, 2), # NEW FIELD
            entries=day_entries_work,
            private_entries=day_entries_private
        ))

    return MonthlyStats(
        year=year,
        month=month,
        total_target_hours=round(month_target, 2),
        total_actual_hours=round(month_actual, 2),
        total_private_hours=round(month_private, 2),
        total_overtime=round(current_balance, 2), # End of month balance
        days=stats_days
    )

@router.delete("/{entry_id}")
def delete_entry(entry_id: int, session: Session = Depends(get_session)):
    entry = session.get(TimeEntry, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    session.delete(entry)
    session.commit()
    return {"status": "deleted"}

def to_naive_utc(dt: datetime | None) -> datetime | None:
    """Helper to enforce naive UTC datetime for sqlite consistency."""
    if dt is None:
        return None
    # If aware, convert to UTC then strip tzinfo
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt

@router.post("/manual", response_model=TimeEntryRead)
def create_manual_entry(
    entry_in: TimeEntryCreate, 
    session: Session = Depends(get_session)
):
    # Enforce Timezone Consistency
    s_time = to_naive_utc(entry_in.start_time) or datetime.utcnow()
    e_time = to_naive_utc(entry_in.end_time)
    
    # --- LEAVE VADLIATION LOGIC ---
    # Check existing entries for this day
    # We define "Day" by start_time date
    check_date = s_time.date()
    
    day_start = datetime(check_date.year, check_date.month, check_date.day)
    day_end = datetime(check_date.year, check_date.month, check_date.day, 23, 59, 59)
    
    existing_entries = session.exec(
        select(TimeEntry).where(
            TimeEntry.start_time >= day_start,
            TimeEntry.start_time <= day_end
        )
    ).all()
    
    new_is_leave = entry_in.project_tag in ["VACATION", "SICK", "GLAZ"]
    
    if new_is_leave and len(existing_entries) > 0:
        raise HTTPException(status_code=400, detail="Urlaub/Krank/GLAZ nur möglich, wenn der Tag leer ist.")
        
    for e in existing_entries:
        if e.project_tag in ["VACATION", "SICK", "GLAZ"]:
             raise HTTPException(status_code=400, detail="Tag ist bereits durch Abwesenheit blockiert.")

    # Business Rule: Text is ONLY for private work.
    if entry_in.description and entry_in.description != "Arbeitszeit" and not new_is_leave:
        entry_in.project_tag = "PRIVATE"
    elif not entry_in.description:
        if entry_in.project_tag == "PRIVATE":
             entry_in.description = "Privat Projekt"
        elif new_is_leave:
             # Auto-Description for Leave
             descriptions = {"VACATION": "Urlaub", "SICK": "Krank", "GLAZ": "Überstundenfrei"}
             entry_in.description = descriptions.get(entry_in.project_tag, "Abwesend")
        else:
             entry_in.description = "Arbeitszeit"

    entry = TimeEntry(
        start_time=s_time,
        end_time=e_time,
        description=entry_in.description,
        project_tag=entry_in.project_tag
    )
    
    session.add(entry)
    session.commit()
    session.refresh(entry)
    return entry

@router.put("/{entry_id}", response_model=TimeEntryRead)
def update_entry(
    entry_id: int,
    entry_in: TimeEntryCreate, 
    # Not using body params explicitly via Depends anymore to keep it simple with Pydantic
    # But wait, original code mixed Depends and Body?
    # Original signature:
    # def update_entry(entry_id: int, entry_in: TimeEntryCreate, start_time: datetime = None...
    # That was messy. Let's stick to using entry_in (the body). 
    # BUT wait, the frontend sends JSON body.
    # The original code had confusing arguments (entry_in AND individual fields).
    # Since I'm replacing the block, I should clean this up.
    # I will rely on entry_in for data.
    session: Session = Depends(get_session)
):
    entry = session.get(TimeEntry, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    # Update from Payload if set
    # Update from Payload if set - Robust Pydantic Pattern
    update_data = entry_in.model_dump(exclude_unset=True)
    print(f"DEBUG UPDATE: ID={entry_id} Payload={update_data}")
    
    if "start_time" in update_data:
        entry.start_time = to_naive_utc(update_data["start_time"])
        
    if "end_time" in update_data:
        entry.end_time = to_naive_utc(update_data["end_time"])
        
    if "description" in update_data:
        entry.description = update_data["description"]
        
    if "project_tag" in update_data:
        entry.project_tag = update_data["project_tag"]
    
    # Logic for Tags/Desc consistency (User Rules)
    # We re-evaluate logic based on final state of entry
    if entry.description and entry.description != "Arbeitszeit" and entry.description != "Privat Projekt":
         entry.project_tag = "PRIVATE"
    elif entry.project_tag == "PRIVATE" and entry.description == "Arbeitszeit":
         # If explicitly tagged Private but description is Work -> Fix description
         entry.description = "Privat Projekt"
    elif entry.project_tag != "PRIVATE" and entry.description == "Privat Projekt":
         # If explicitly tagged Work but description is Private -> Fix description
         entry.description = "Arbeitszeit"
            
    # Default Descriptions if empty
    if not entry.description:
         entry.description = "Arbeitszeit" if (entry.project_tag != "PRIVATE") else "Privat Projekt"

    if not entry.description:
         entry.description = "Arbeitszeit" if (entry.project_tag != "PRIVATE") else "Privat Projekt"

    session.add(entry)
    session.commit()
    session.refresh(entry)
    return entry

