# Python 3.12 Slim als Basis-Image (klein & sicher)
FROM python:3.12-slim

# Arbeitsverzeichnis im Container setzen
WORKDIR /app

# Umgebungsvariablen für Python setzen
# PYTHONDONTWRITEBYTECODE: Verhindert .pyc Dateien
# PYTHONUNBUFFERED: Log-Ausgaben sofort anzeigen
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# System-Abhängigkeiten installieren
# System-Abhängigkeiten installieren
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Requirements kopieren und installieren
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Den Rest des Codes kopieren
COPY . .

# HINWEIS: Wir laufen hier als root, damit wir auf /var/run/docker.sock zugreifen können
# (Wenn mounted). In Produktion mit User-Namespace-Remap wäre das anders zu lösen,
# aber für diesen Home-Server Use-Case ist es die einfachste Lösung für "Docker-in-Docker"-Control.
# RUN adduser --disabled-password --gecos "" appuser && chown -R appuser:appuser /app
# USER appuser

# Port freigeben (Standard FastAPI Port)
EXPOSE 8000

# Start-Befehl
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
