# Personal Companion App

Eine selbst gehostete Web-App zur persönlichen Organisation, Zeiterfassung und Automatisierung. Entwickelt mit Python (FastAPI) und Docker.

## Features
- 📝 **Notizen & Spracheingabe**: Erfassen von Gedanken, die automatisch kategorisiert und weiterverarbeitet werden.
- ⏱️ **Zeiterfassung**: Einfaches Tracking der Arbeitszeit mit Start/Stop und Excel-Export.
- 📸 **Kamera & Upload**: Bilder direkt aufnehmen oder hochladen -> Versand an Google Drive (via n8n).
- 🔗 **n8n Integration**: Webhooks triggern Workflows für E-Mail-Versand, Kalender-Einträge und Datei-Ablage.

## Installation & Start

### Voraussetzungen
- Docker & Docker Compose installiert.
- (Optional) Eine n8n Instanz für die Automatisierungs-Workflows.

### Konfiguration
1. Kopiere die `.env.example` zu `.env`:
   ```bash
   cp .env.example .env
   ```
2. Trage deine n8n Webhook URLs in die `.env` Datei ein:
   - `N8N_WEBHOOK_NOTES`: Empfängt Notizen (Kategorie: Merkliste).
   - `N8N_WEBHOOK_CALENDAR`: Empfängt Termine (Kategorie: Termin).
   - `N8N_WEBHOOK_UPLOAD`: Empfängt Dateien (Bilder).

### Starten mit Docker
Im Hauptverzeichnis des Projekts:

```bash
docker-compose up -d --build
```

Die App ist nun unter `http://localhost:8000` (oder der IP deines Servers) erreichbar.

## Nutzung
- Öffne die App im Browser (am besten auf dem Smartphone).
- Füge die Seite zum Home-Screen hinzu ("Zum Startbildschirm zufügen"), um sie wie eine echte App zu nutzen (PWA-Feeling).

## Entwicklung
Der Ordner `app` wird im Container als Volume gemountet. Änderungen am Code werden dank `uvicorn --reload` sofort wirksam (in der `docker-compose.yml` Konfiguration).

## Deployment auf Linux Server (via SSH)

1. **Dateien übertragen**:
   Am einfachsten kopierst du den Ordner per `scp` (in der Windows PowerShell) auf deinen Server:
   ```powershell
   # Beispiel: Kopiere den aktuellen Ordner nach /home/user/companion-app auf dem Server
   scp -r . user@dein-server-ip:/home/user/companion-app
   ```

2. **Auf dem Server anmelden & Starten**:
   ```bash
   ssh user@dein-server-ip
   cd companion-app
   
   # Setup der Environment Variablen
   cp .env.example .env
   nano .env  # -> Hier deine n8n URLs eintragen! vor allem N8N_WEBHOOK_UPLOAD
   
   # Starten (Modernes Docker V2)
   docker compose up -d --build
   
   # Falls das nicht geht (ältere Version):
   # docker-compose up -d --build
   ```

3. **Zugriff**:
   Die App läuft nun auf Port 8000. Öffne `http://<server-ip>:8000` in deinem Browser.
   
   *Hinweis*: Wenn du HTTPS brauchst (z.B. für Kamera-Zugriff auf iOS ohne Localhost-Ausnahme), solltest du einen Reverse Proxy (wie Nginx Proxy Manager oder Traefik) davor schalten, der SSL terminiert.

## Fehlerbehebung (Troubleshooting)

**Problem: Seite ist nicht erreichbar**
1. **Container prüfen**: Läuft der Container überhaupt?
   ```bash
   docker compose ps
   ```
   Status sollte `Up` sein. Wenn `Exited`, ist er abgestürzt.

2. **Logs ansehen**: Warum ist er abgestürzt?
   ```bash
   docker compose logs app
   ```
   Häufige Fehler:
   - *Permission denied*: Der User im Container darf nicht in den `data` Ordner schreiben.
   - *Port conflict*: Port 8000 ist schon belegt.

3. **Firewall (UFW)**: Blockiert der Linux-Server den Port 8000?
   Prüfen: `sudo ufw status`.
   Freigeben: `sudo ufw allow 8000`.

4. **Datenbank-Rechte Fix**:
   Wenn du "Permission denied" Fehler siehst, hilft oft:
   ```bash
   # Rechte für den Daten-Ordner anpassen (auf dem Host)
   sudo chmod 777 data
   docker compose restart
   ```
   
5. **Verbindung Testen (Server-Intern)**:
   Prüfe, ob die App auf dem Server selbst antwortet:
   ```bash
   curl -v http://localhost:8000
   ```
   - Wenn hier HTML zurückkommt ("<html..."), läuft die App. Das Problem liegt dann an der Firewall oder der IP.
   - Kommt "Connection refused", läuft der Container nicht richtig auf dem Port.

6. **Firewall (UFW) prüfen**:
   ```bash
   sudo ufw status
   ```
   Wenn aktiv, Port freigeben:
   ```bash
   sudo ufw allow 8000/tcp
   ```
