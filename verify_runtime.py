import os
import sys
import subprocess
from notion_client import Client
import re
from sqlmodel import Session, select
from app.database import engine
from app.models import Setting

print("=== RUNTIME VERIFICATION ===")

# 1. DOCKER / CADDY
print("\n[1] Checking Caddy...")
with Session(engine) as session:
    s = session.get(Setting, "caddy_container_name")
    c_name = s.value if s else "caddy"
print(f"Target Container Name from DB: '{c_name}'")

try:
    # Versuche Docker Command
    cmd = ["docker", "inspect", "-f", "{{.State.Running}}", c_name]
    print(f"Running: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(f"Return Code: {res.returncode}")
    print(f"Stdout: {res.stdout.strip()}")
    print(f"Stderr: {res.stderr.strip()}")
except Exception as e:
    print(f"Docker Exec Failed: {e}")

# 2. NOTION
print("\n[2] Checking Notion...")
token = os.getenv("NOTION_API_KEY_IDEEN")
page_id_raw = os.getenv("NOTION_PAGE_IDEEN")

print(f"Token present: {'Yes' if token else 'No'} (Len: {len(token) if token else 0})")
print(f"Page ID Raw: {page_id_raw}")

def extract_uuid(id_str):
    if not id_str: return None
    clean_input = id_str.replace("-", "")
    match = re.search(r'[a-fA-F0-9]{32}', clean_input)
    if match: return match.group(0)
    return id_str

real_id = extract_uuid(page_id_raw)
print(f"Extracted ID: {real_id}")

if token and real_id:
    client = Client(auth=token)
    try:
        print("Attempting Notion API Request (retrieve database)...")
        db = client.databases.retrieve(real_id)
        print("Success! It is a DATABASE.")
        # print(db) 
    except Exception as e:
        print(f"Database Retrieve Failed: {e}")
        try:
            print("Attempting retrieve page...")
            pg = client.pages.retrieve(real_id)
            print("Success! It is a PAGE.")
        except Exception as e2:
            print(f"Page Retrieve Failed: {e2}")
else:
    print("Skipping Notion check due to missing Token or ID")

print("\n=== END ===")
