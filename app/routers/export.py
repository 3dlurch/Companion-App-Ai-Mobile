import pandas as pd
from io import BytesIO
from datetime import datetime
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select
from app.database import get_session
from app.models import TimeEntry

router = APIRouter(prefix="/api/export", tags=["export"])

@router.get("/excel")
def export_times_excel(type: str = "work", session: Session = Depends(get_session)):
    # Daten laden
    if type == "private":
        query = select(TimeEntry).where(TimeEntry.project_tag == "PRIVATE").order_by(TimeEntry.start_time.desc())
        sheet_title = "Private Projekte"
    else:
        # Default: Work (Alles außer PRIVATE)
        query = select(TimeEntry).where(
            (TimeEntry.project_tag != "PRIVATE") | (TimeEntry.project_tag == None)
        ).order_by(TimeEntry.start_time.desc())
        sheet_title = "Arbeitszeiten"

    entries = session.exec(query).all()
    
    # Timezone Conversion
    import pytz
    berlin = pytz.timezone('Europe/Berlin')
    
    # Convert to dict list
    data = []
    for e in entries:
        duration = ""
        
        # Convert Start
        # Database is naive UTC. 
        start_utc = e.start_time.replace(tzinfo=pytz.utc)
        start_berlin = start_utc.astimezone(berlin)
        # Remove tzinfo for Excel to treat as "Local" (User preference: 8:00 is 8:00)
        start_excel = start_berlin.replace(tzinfo=None)
        
        end_excel = None
        
        if e.end_time:
            end_utc = e.end_time.replace(tzinfo=pytz.utc)
            end_berlin = end_utc.astimezone(berlin)
            end_excel = end_berlin.replace(tzinfo=None)
            
            diff = e.end_time - e.start_time
            # Remove microseconds for cleaner look
            diff = diff - pd.Timedelta(microseconds=diff.microseconds)
            duration = str(diff)
        
        data.append({
            "ID": e.id,
            "Start": start_excel,
            "Ende": end_excel,
            "Dauer": duration,
            "Beschreibung": e.description,
            "Projekt": e.project_tag
        })
            
    df = pd.DataFrame(data)
    
    # Excel im Speicher erstellen
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_title)
    
    output.seek(0)
    
    now_berlin = datetime.now(pytz.utc).astimezone(berlin)
    filename = f"arbeitszeiten_{now_berlin.strftime('%Y-%m-%d_%H%M')}.xlsx"
    
    # SAVE TO DRIVE (Internal Docker Path)
    # Ensure directory exists (it should be a mount, but good practice)
    drive_path = "/app/drive_upload"
    import os
    if os.path.exists(drive_path):
        full_path = os.path.join(drive_path, filename)
        try:
            with open(full_path, "wb") as f:
                f.write(output.getvalue())
            print(f"Saved Excel to {full_path}")
        except Exception as e:
            print(f"Error saving to drive: {e}")
    else:
        print(f"Drive path {drive_path} not found. Skipping save.")

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
