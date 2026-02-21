# deploy_helper.ps1
# Nutzung: .\deploy_helper.ps1
# (Stelle sicher, dass du vorher 'scp' und 'ssh' nutzen kannst)

$ServerIP = Read-Host "Bitte Server-IP eingeben"
$User = Read-Host "Bitte Username eingeben (z.B. root oder dein User)"
$RemotePath = "~/companion-app"

Write-Host "1. Stoppe Container auf dem Server..." -ForegroundColor Yellow
ssh $User@$ServerIP "cd $RemotePath && docker compose down"

Write-Host "2. Kopiere App-Dateien (Upload)..." -ForegroundColor Yellow
# Wir kopieren nur den app-Ordner und requirements, um Bandbreite zu sparen. Und .env für Secrets!
scp -r app requirements.txt Dockerfile docker-compose.yml "$User@$ServerIP`:$RemotePath/"

Write-Host "3. Baue und Starte Container neu..." -ForegroundColor Yellow
ssh $User@$ServerIP "cd $RemotePath && docker build -t companion-app-app . && docker compose up -d"

Write-Host "4. Warte auf Startup..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

Write-Host "5. Hole Logs (letzte 20 Zeilen)..." -ForegroundColor Cyan
ssh $User@$ServerIP "cd $RemotePath && docker compose logs app --tail=20"

Write-Host "Deployment Fertig!" -ForegroundColor Green
