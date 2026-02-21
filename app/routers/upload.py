import os
import requests
from fastapi import APIRouter, File, UploadFile, HTTPException

router = APIRouter(prefix="/api/upload", tags=["upload"])

@router.post("/")
async def upload_file(file: UploadFile = File(...)):
    """
    Speichert die Datei lokal und leitet sie optional an n8n weiter.
    """
    try:
        # 1. Lokal Speichern (Direkt ins Google Drive Mount)
        # Pfad muss mit Volume in docker-compose.yml übereinstimmen
        upload_dir = "/app/drive_upload"
        os.makedirs(upload_dir, exist_ok=True)
        
        file_location = os.path.join(upload_dir, file.filename)
        
        # Cursor zurücksetzen, falls er schon gelesen wurde (hier redundant, aber sicher)
        await file.seek(0)
        
        # Asynchron speichern
        # FastAPI's UploadFile is a SpooledTemporaryFile
        content = await file.read()
        
        with open(file_location, "wb") as f:
            f.write(content)
            
        print(f"Datei gespeichert: {file_location}")

        # 2. An n8n senden (Optional)
        n8n_webhook = os.getenv("N8N_WEBHOOK_UPLOAD")
        n8n_response = "skipped"
        
        if n8n_webhook:
            # Zeiger wieder an Anfang für Request
            # Wir haben 'content' schon im Speicher, nutzen wir das direkt
            files = {
                'file': (file.filename, content, file.content_type)
            }
            data = {'source': 'companion_app'}
            
            try:
                response = requests.post(n8n_webhook, files=files, data=data, timeout=30)
                n8n_response = response.json() if response.status_code == 200 else f"Error {response.status_code}"
            except Exception as e:
                n8n_response = f"Webhook Fail: {str(e)}"
        
        return {
            "filename": file.filename, 
            "saved_path": file_location, 
            "status": "success", 
            "n8n": n8n_response
        }
            
    except Exception as e:
        print(f"Upload Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
