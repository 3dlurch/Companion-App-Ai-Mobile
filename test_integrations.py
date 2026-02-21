import os
import sys
import subprocess
from notion_client import Client

def test_docker():
    print("\n--- TEST DOCKER ---")
    try:
        # 1. Auflisten aller Container
        res = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True)
        print("Laufende Container:")
        print(res.stdout)
        
        # 2. Prüfen des konfigurierten Namens
        # Da wir im Container sind, können wir nicht direkt auf die Settings-DB zugreifen ohne SQLModel Code.
        # Aber wir können versuchen, bekannte Namen zu "inspecten".
        for name in ["caddy", "vaultwarden-caddy", "caddy_1"]:
            print(f"Prüfe Container '{name}'...")
            insp = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", name], capture_output=True, text=True)
            if insp.returncode == 0:
                print(f"  -> GEFUNDEN! Status: {insp.stdout.strip()}")
            else:
                print(f"  -> Nicht gefunden (Code {insp.returncode}). Fehler: {insp.stderr.strip()}")

    except Exception as e:
        print(f"Docker Test Fehler: {e}")

def test_notion():
    print("\n--- TEST NOTION ---")
    # Laden der Keys
    token_ideen = os.getenv("NOTION_API_KEY_IDEEN")
    page_ideen = os.getenv("NOTION_PAGE_IDEEN")
    
    print(f"ENV NOTION_API_KEY_IDEEN: {'Vorhanden' if token_ideen else 'FEHLT'}")
    print(f"ENV NOTION_PAGE_IDEEN:    {'Vorhanden' if page_ideen else 'FEHLT'}")
    
    if token_ideen and page_ideen:
        try:
            client = Client(auth=token_ideen)
            # Versuche, die Datenbank/Seite abzurufen
            print(f"Versuche Zugriff auf ID: {page_ideen}")
            # Prüfen ob Database oder Page
            try:
                obj = client.databases.retrieve(page_ideen)
                print("  -> Erfolg! Es ist eine DATENBANK.")
                print(f"  -> Titel: {obj.get('title', 'Unbekannt')}")
            except Exception as e_db:
                print(f"  -> Kein Datenbank-Zugriff ({e_db}). Versuche Page...")
                try:
                    obj = client.pages.retrieve(page_ideen)
                    print("  -> Erfolg! Es ist eine PAGE.")
                except Exception as e_page:
                    print(f"  -> Auch kein Page-Zugriff: {e_page}")
        except Exception as e:
            print(f"Notion Client Fehler: {e}")

if __name__ == "__main__":
    test_docker()
    test_notion()
