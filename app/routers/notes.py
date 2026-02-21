import os
import requests
from notion_client import Client
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlmodel import Session, select
from app.database import get_session
from app.models import Note
from app.schemas import NoteCreate, NoteRead

router = APIRouter(prefix="/api/notes", tags=["notes"])

from app.database import engine
from app.models import Setting

def get_setting_value(session: Session, key: str, default: str = None) -> str:
    setting = session.get(Setting, key)
    return setting.value if setting else default

def create_notion_page(note: Note, notion_token: str, target_id: str, title_prop: str = "Name"):
    """
    Erstellt eine neue Seite in Notion.
    """
    if not notion_token or not target_id:
        print("Notion configuration missing. Skipping Notion upload.")
        return

    # Helper to clean ID using Regex to find 32-char hex string
    import re
    def extract_uuid(id_str):
        if not id_str: return None
        
        # Remove dashes first to normalize
        clean_input = id_str.replace("-", "")
        
        # Search for 32 hex characters
        match = re.search(r'[a-fA-F0-9]{32}', clean_input)
        if match:
            return match.group(0)
            
        return id_str # Fallback

    target_id = extract_uuid(target_id)

    try:
        notion = Client(auth=notion_token)
        
        # Determine parent type: Try to retrieve as Database first, then Page
        # Priority: Check if it's a Page first (common for "Notebooks" as Pages)
        parent = {}
        actual_title_key = title_prop # Default to "Name" for Databases
        
        try:
            # Try to retrieve as Page first
            notion.pages.retrieve(target_id)
            parent = {"page_id": target_id}
            actual_title_key = "title" # Pages ALWAYS use "title"
        except:
            try:
                # Fallback: Try Database
                notion.databases.retrieve(target_id)
                parent = {"database_id": target_id}
            except Exception as e:
                print(f"Target ID {target_id} not accessible as Page or Database: {e}")
                return

        properties = {
            actual_title_key: {
                "title": [
                    {"text": {"content": f"Notiz vom {note.created_at.strftime('%d.%m.%Y %H:%M')}"}}
                ]
            }
        }
        
        new_page = {
            "parent": parent,
            "properties": properties,
            "children": [
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [
                            {"type": "text", "text": {"content": note.content}}
                        ]
                    }
                }
            ]
        }
        notion.pages.create(**new_page)
        print(f"Successfully created Notion page for note {note.id}")
    except Exception as e:
        print(f"Error creating Notion page: {e}")

def process_note_background(note: Note):
    """
    Verarbeitet die Notiz im Hintergrund basierend auf der Kategorie.
    Lädt Konfiguration aus der Datenbank (Settings).
    """
    category = note.category.lower() # "idee" oder "mitteilung" (ehemals merken?)
    
    with Session(engine) as session:
        # 1. Idee -> Notion (Ideen Notebook)
        if category == "idee":
            token = os.getenv("NOTION_API_KEY_IDEEN")
            target_id = os.getenv("NOTION_PAGE_IDEEN")
            if not token or not target_id:
                 print("Missing NOTION_API_KEY_IDEEN or NOTION_PAGE_IDEEN in .env")
            else:
                 create_notion_page(note, token, target_id)

        # 2. Mitteilung -> Notion (Mitteilungen Notebook)
        elif category == "mitteilung" or category == "mitteilungen":
            token = os.getenv("NOTION_API_KEY_MITTEILUNGEN")
            target_id = os.getenv("NOTION_PAGE_MITTEILUNGEN")
            if not token or not target_id:
                 print("Missing NOTION_API_KEY_MITTEILUNGEN or NOTION_PAGE_MITTEILUNGEN in .env")
            else:
                 create_notion_page(note, token, target_id)

        # 3. Merken -> n8n (Legacy / Alternative)
        elif category == "merken":
             # Wir nutzen den allgemeinen Webhook für "Notes" oder einen spezifischen, falls vorhanden.
            webhook_url = get_setting_value(session, "n8n_webhook_notes", os.getenv("N8N_WEBHOOK_NOTES"))
                
            if webhook_url:
                try:
                    payload = {
                        "id": note.id,
                        "content": note.content,
                        "category": note.category,
                        "created_at": note.created_at.isoformat()
                    }
                    requests.post(webhook_url, json=payload, timeout=5)
                    print(f"Triggered n8n webhook for {category}")
                except Exception as e:
                    print(f"Error triggering n8n: {e}")
            else:
                print(f"No webhook URL defined for category {category}")
        
        # Fallback
        else:
            print(f"No handler for category {category}")

@router.post("/", response_model=NoteRead)
def create_note(
    note_in: NoteCreate, 
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    note = Note.model_validate(note_in)
    session.add(note)
    session.commit()
    session.refresh(note)
    
    # Hintergrund-Verarbeitung starten
    background_tasks.add_task(process_note_background, note)
    
    return note

@router.get("/", response_model=list[NoteRead])
def read_notes(session: Session = Depends(get_session)):
    notes = session.exec(select(Note).order_by(Note.created_at.desc())).all()
    return notes
