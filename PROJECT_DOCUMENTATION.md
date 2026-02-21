# Companion App - Projektdokumentation

## 1. Projektübersicht

Die **Companion App** ist eine persönliche Assistenz-App (Progressive Web App - PWA), die entwickelt wurde, um die tägliche Produktivität zu steigern. Sie kombiniert eine leichtgewichtige, offline-fähige mobile Benutzeroberfläche mit einem leistungsstarken Python-Backend zur Verwaltung von Notizen, Zeiterfassung und Dateien.

**Kernphilosophie:**
- **Geschwindigkeit**: Gedanken sofort erfassen.
- **Datenschutz/Kontrolle**: Selbst gehostete Datenhoheit.
- **Integration**: Nahtlose Verbindung mit Notion, Google Drive und n8n-Automatisierungen.

### Hauptfunktionen
- **Intelligente Notizen**: Leitet Notizen basierend auf der Kategorie ("Idee", "Mitteilung", "Merken") automatisch an Notion-Seiten oder -Datenbanken weiter.
- **Zeiterfassung**: Start/Stopp mit einem Klick für Arbeits- und Privatprojekte, mit automatischer Überstundenberechnung und Excel-Exporten.
- **Dateiverwaltung**: Fotos oder Dateien hochladen, die über Rclone mit Google Drive synchronisiert werden.
- **PWA**: Installierbar auf Android/iOS, funktioniert wie eine native App.

---

## 2. Architektur & Technologie-Stack

### Systemdesign
Die Anwendung folgt einer Mikroservice-ähnlichen Architektur innerhalb eines Docker-Containers, die sich mit externen APIs und lokal gemounteten Volumes verbindet.

```mermaid
graph TD
    Client[Mobile/Desktop PWA] <-->|HTTP/JSON| API[FastAPI Backend]
    API <-->|SQL| DB[(SQLite Datenbank)]
    API -->|API| Notion[Notion API]
    API -->|Webhook| n8n[n8n Automatisierung]
    API -->|Datei schreiben| DataVol[Lokales Volume / Data]
    API -->|Datei schreiben| DriveVol[Rclone Mount / Google Drive]
```

### Technologie-Stack
- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Python 3.10+)
- **Server**: Uvicorn (ASGI)
- **Datenbank**: SQLite mit [SQLModel](https://sqlmodel.tiangolo.com/) (ORM)
- **Frontend**: Vanilla JavaScript, HTML5, CSS3 (Kein Build-Step erforderlich)
- **Templating**: Jinja2 (Server-seitiges Rendering für den initialen Start)
- **Deployment**: Docker & Docker Compose
- **Drive Sync**: Rclone (FUSE Mount)

---

## 3. Funktionsdokumentation

### A. Notizen & Notion-Integration
Logik-Ort: `app/routers/notes.py`

Die App unterscheidet intelligent zwischen Notion **Datenbanken** und **Seiten**, um API-Fehler zu vermeiden.
- **Kategorien**:
  - `Idee`: Wird an die konfigurierte Notion-Seite/Datenbank gesendet (`NOTION_PAGE_IDEEN`).
  - `Mitteilung`: Wird an `NOTION_PAGE_MITTEILUNGEN` gesendet.
  - `Merken`: Löst einen n8n-Webhook (`N8N_WEBHOOK_NOTES`) für benutzerdefinierte Verarbeitung aus.
- **Intelligente ID-Erkennung**: Das Backend bereinigt die Notion-ID (entfernt Bindestriche) und versucht zuerst, sie als Seite abzurufen (verwendet `title`-Eigenschaft), und fällt auf eine Datenbank zurück (verwendet `Name`-Eigenschaft), falls dies fehlschlägt.

### B. Zeiterfassung
Logik-Ort: `app/routers/time_tracking.py`

- **Modi**:
  - **Arbeit**: Standard-Tracking. Berechnet Überstunden gegen ein 8-Stunden-Ziel (Mo-Fr, ohne Feiertage).
  - **Privat**: Einträge mit dem Tag `PRIVATE` werden separat erfasst und von der Arbeitszeitbilanz ausgeschlossen.
  - **Spezielle Tags**: `VACATION` (Urlaub), `SICK` (Krank), `GLAZ` (Gleitzeitabbau) blockieren den gesamten Tag.
- **Statistiken**: Der Endpunkt `/api/time/stats/{year}/{month}` liefert eine komplexe tägliche Aufschlüsselung inklusive Überstunden, Feiertagen (RP, Deutschland) und kumulativem Saldo.

### C. Datei-Uploads & Sync
Logik-Ort: `app/routers/upload.py`

- **Prozess**:
  1. Datei wird über `POST /api/upload` hochgeladen.
  2. Lokal gespeichert unter `/app/drive_upload`.
  3. **Rclone Sync**: Dieses Verzeichnis ist auf einen Google Drive-Pfad auf dem Host-System gemountet. Rclone überwacht diesen Ordner und synchronisiert Änderungen in die Cloud.
  4. **n8n Trigger**: Sendet die Datei optional an einen n8n-Webhook (`N8N_WEBHOOK_UPLOAD`) zur weiteren Verarbeitung (z.B. KI-Analyse).

### D. Einstellungen
Logik-Ort: `app/routers/settings.py`

- Einstellungen (wie Caddy-Container-Name, Webhook-URLs) werden in einer einfachen Key-Value SQLite-Tabelle (`Setting`-Modell) gespeichert, was eine dynamische Konfiguration ohne Datenbank-Neustart ermöglicht.

---

## 4. API-Referenz

### Notizen (Notes)
- `GET /api/notes`: Ruft aktuelle Notizen aus der lokalen DB ab.
- `POST /api/notes`: Erstellt eine Notiz. Startet Hintergrund-Task für Notion/n8n-Sync.

### Zeit (Time)
- `POST /api/time/start`: Startet einen neuen Timer (Fehler, wenn bereits einer läuft).
- `POST /api/time/stop`: Stoppt den aktuellen Timer.
- `GET /api/time/stats/{year}/{month}`: Ruft monatliche Statistiken ab.
- `POST /api/time/manual`: Erstellt einen manuellen Eintrag (validiert überschneidende Zeiten).

### Export
- `GET /api/export/excel`: Generiert eine Excel-Datei.
  - Query-Parameter `type`: `work` (Standard) oder `private`.
  - Speichert eine Kopie unter `/app/drive_upload` (Auto-Sync zu Drive).

---

## 5. Deployment & Betrieb

### Voraussetzungen
- Docker & Docker Compose installiert.
- Rclone konfiguriert und gemountet (siehe `RCLONE_GUIDE.md`).

### Umgebungsvariablen (.env)
| Variable | Beschreibung |
| :--- | :--- |
| `NOTION_API_KEY_IDEEN` | Notion Integration Token für Ideen |
| `NOTION_PAGE_IDEEN` | Seiten- oder Datenbank-ID für Ideen |
| `NOTION_API_KEY_MITTEILUNGEN` | Notion Integration Token für Mitteilungen |
| `NOTION_PAGE_MITTEILUNGEN` | Seiten- oder Datenbank-ID für Mitteilungen |
| `N8N_WEBHOOK_NOTES` | Webhook URL für "Merken"-Notizen |
| `N8N_WEBHOOK_UPLOAD` | Webhook URL für Datei-Uploads |

### Deployment-Skript (`deploy_helper.ps1`)
Dieses PowerShell-Skript automatisiert den Update-Prozess:
1. Kopiert lokale Dateien per SCP auf den Server.
2. Verbindet sich per SSH mit dem Server.
3. Baut den Docker-Container neu und startet ihn (`docker compose up -d --build`).

### Verzeichnisstruktur
```text
/
├── app/                # Anwendungs-Quellcode
│   ├── routers/        # API Routen
│   ├── static/         # JS/CSS/Bilder
│   ├── templates/      # HTML Templates
│   ├── models.py       # Datenbank-Schemas
│   └── main.py         # App Einstiegspunkt
├── data/               # SQLite Datenbank (Volume)
├── drive_upload/       # Upload Sync Ordner (Volume)
├── Dockerfile          # Container Definition
└── docker-compose.yml  # Service Konfiguration
```
