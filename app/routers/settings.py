from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from typing import List, Dict, Any
from app.database import get_session
from app.models import Setting
from pydantic import BaseModel

router = APIRouter(prefix="/api/settings", tags=["settings"])

class SettingUpdate(BaseModel):
    key: str
    value: str
    description: str | None = None

class SettingsBulkUpdate(BaseModel):
    settings: List[SettingUpdate]

@router.get("/", response_model=List[Setting])
def get_settings(session: Session = Depends(get_session)):
    settings = session.exec(select(Setting)).all()
    return settings

@router.post("/", response_model=List[Setting])
def update_settings(bulk_update: SettingsBulkUpdate, session: Session = Depends(get_session)):
    updated_settings = []
    for s_in in bulk_update.settings:
        setting = session.get(Setting, s_in.key)
        if not setting:
            setting = Setting(key=s_in.key, value=s_in.value, description=s_in.description)
            session.add(setting)
        else:
            setting.value = s_in.value
            if s_in.description:
                setting.description = s_in.description
            session.add(setting)
        updated_settings.append(setting)
    
    session.commit()
    for s in updated_settings:
        session.refresh(s)
    return updated_settings

@router.get("/{key}", response_model=Setting)
def get_setting(key: str, session: Session = Depends(get_session)):
    setting = session.get(Setting, key)
    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")
    return setting
