# Google Drive auf dem Linux-Server verbinden (IP-Drive)

Du hast die Verbindung **`IP-Drive`** erfolgreich eingerichtet!
Hier ist die angepasste Anleitung, um **nur** auf den Unterordner `IP-Drive/IP-Upload` zuzugreifen.

## Schritt 1: Ordner auf dem Server erstellen
Wir erstellen einen Ordner, in dem die Dateien erscheinen sollen:
```bash
mkdir ~/ip-upload
```

## Schritt 2: Testen der Einschränkung
Prüfe kurz, ob der Pfad stimmt und du Dateien siehst:
```bash
rclone lsd "IP-Drive:IP-Drive/IP-Upload"
```
*(Falls hier ein Fehler kommt, existiert der Ordner vielleicht noch nicht oder heißt anders. Dann probier `rclone lsd IP-Drive:` um nachzusehen).*

## Schritt 3: Dauerhaft Einbinden (Mount) & Rechte setzen

Damit der Server (und unser Projekt) Zugriff auf den Unterordner hat, müssen wir zwei Dinge tun:
1. Das "FUSE" System erlauben (für `allow-other`).
2. Den Service erstellen.

Führe diesen **ganzen Block** auf einmal auf dem Server aus (einfach Kopieren und Einfügen):

```bash
# 1. Fuse-Opion 'user_allow_other' aktivieren (wichtig für Permission Denied Fehler!)
sudo sed -i 's/#user_allow_other/user_allow_other/g' /etc/fuse.conf

# 2. Service-Datei erstellen
sudo bash -c 'cat <<EOF > /etc/systemd/system/rclone-drive.service
[Unit]
Description=RClone Mount IP-Upload
After=network-online.target

[Service]
Type=notify
User=emi
ExecStart=/usr/bin/rclone mount "IP-Drive:IP-Upload" /home/emi/ip-upload --allow-other --vfs-cache-mode writes --dir-cache-time 10m
ExecStop=/bin/fusermount -u /home/emi/ip-upload
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF'

# 3. Aktivieren und Starten
sudo systemctl daemon-reload
sudo systemctl enable --now rclone-drive.service
```

**Ergebnis prüfen:**
```bash
ls -la ~/ip-upload
```
Jetzt solltest du deine Dateien sehen, ohne "Permission denied"!

## Schritt 4: Web-Oberfläche (Optional)
Wenn du die grafische Oberfläche startest, hat diese standardmäßig Zugriff auf *alles*, was in der Config steht. Wenn du das strikt trennen willst, müsstest du eine zweite Config anlegen oder einfach darauf vertrauen, dass du im Mount (siehe Schritt 3) eingeschränkt bist.

Starten der GUI (wie gehabt):
```bash
rclone rcd --rc-web-gui --rc-addr :5572 --rc-user admin --rc-pass deinpasswort
```
Browser: `http://192.168.178.30:5572`

---
### Zusatz: Verbindung im Projekt nutzen (Protokoll Export)
Damit deine App die Excel-Exporte direkt dort speichert, müssen wir den Pfad in der `docker-compose.yml` anpassen (Volume hinzufügen). Das machen wir im nächsten Schritt, wenn der Mount läuft!
