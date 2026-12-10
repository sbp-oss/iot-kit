# IoT lab — fast commands
## Acer first
cd ~/Projects/iot-lab-toolkit
ip -br addr
nmcli device status
ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
groups
~/Applications/ArduinoIDE.AppImage
# Select actual ESP32 board, port, upload; serial monitor 115200.
# No port: check USB data cable; lsusb; dmesg | tail -30. Close other serial monitors.

## Find and check Pi
# On Pi terminal:
hostname -I; hostname; uptime; systemctl status ssh
# If SSH disabled on your own Pi:
sudo systemctl enable --now ssh
# On Acer: replace with actual Pi IP:
printf '%s\n' 'bitsiot@REPLACE_WITH_PI_IP' > .pi-target
./pi check
./pi status
./pi ssh
# If campus Wi-Fi blocks peer traffic, use approved common hotspot/network or Pi console.
# Host key mismatch: verify fingerprint from Pi console first.
# Optional ./pi key: sets up SSH key, requires your Pi password.

## Send and run code from Acer
./pi send myscript.py
./pi run 'python3 myscript.py'
./pi sync templates/pi_dashboard
./pi run 'python3 pi_dashboard/dashboard.py --port 8088'
# Keep server running; another terminal:
./pi tunnel 8088
# Open http://127.0.0.1:8088
# Raw: scp -r project bitsiot@PI_IP:~/iot-exam/
# ssh bitsiot@PI_IP; cd ~/iot-exam/project; python3 script.py

## Dashboard
python3 templates/pi_dashboard/dashboard.py --port 8088
# Simulated readings clearly labeled. On Pi with drivers and verified wiring:
# Stop any existing GPIO owner before taking over the pins.
# sudo systemctl stop pidb-direct-gpio
# python3 dashboard.py --mode gpio --port 8088
# Older integrated wiring: --dht 22 --led1 5 --led2 6
# Restore previous service after finishing if stopped.
# ESP telemetry: receiver (Pi or Acer), same approved network:
# read -rsp "Ingest key: " IOT_INGEST_KEY; export IOT_INGEST_KEY; echo
# python3 dashboard.py --mode esp --bind 0.0.0.0 --port 8088
# ESP sketch: actual receiver IP:8088/api/telemetry and matching key.
# 0.0.0.0 exposes dashboard read access; only on approved network.

## Existing Pi software (on Pi)
systemctl --failed
systemctl status ssh apache2 mariadb pidb-direct-gpio pidb-gateway
sudo journalctl -u pidb-direct-gpio -n 40 --no-pager
ss -lntp
curl http://127.0.0.1/api/data.php
pidb status
pidb watch
# After verifying wiring: pidb led1 on; pidb led1 off
# On Acer: ./pi tunnel 80 8080 (old Apache dashboard)

## Python
.venv/bin/python -m pip list
# Pi: python3 -m venv --system-site-packages .venv
# .venv/bin/python -m pip install -r requirements.txt
# Never copy Acer's x86 venv to Pi's ARM architecture.
# Raspberry Pi OS: sudo apt install python3-venv python3-gpiozero python3-lgpio
# Only install missing packages if needed/allowed; DHT: venv pip install adafruit-circuitpython-dht
python3 -m py_compile script.py

## Historical pin maps (Pi BCM, ESP GPIO)
| Device | Latest direct Pi | Older integrated Pi | ESP32 |
|---|---:|---:|---:|
| IR digital | 17 (physical 11) | 17 | 27 |
| Flame digital | 27 (physical 13) | 27 | 26 |
| DHT22 DATA | 24 (physical 18) | 22 | 4 |
| Red LED | 22 (physical 15) | 5 | 18 |
| Blue LED | 23 (physical 16) | 6 | 19 |

Power down before rewiring, common ground, LED series resistors (330 ohm), Pi GPIO 3.3V only. Verify polarity and actual pins.

## Database and cloud
# SQLite: Python sqlite3 module, no separate service required.
# MariaDB on Pi: sudo mariadb; SHOW DATABASES; USE database_name; SHOW TABLES;
# SELECT * FROM table_name ORDER BY id DESC LIMIT 10;
# Apache: sudo apache2ctl configtest; sudo systemctl reload apache2
# Cloud examples: python3 templates/cloud_examples.py --help
# Adafruit IO MQTT and ThingSpeak HTTP use env vars; wait 30s between ThingSpeak updates.
# Existing cloud/Blynk sketch and integrated app in local recovery.
# Don't recreate AWS resources unless assignment requires it; old AWS may be terminated.

## Troubleshooting
Timeout: check power, IP, network and SSH; refused: host responds but service isn't listening.
Permission denied: verify user/password/key; don't disable SSH host checks.
Port in use: ss -lntp; choose another port or stop your conflicting process.
No data: inspect serial output, sensor wiring, polarity, DHT interval >=2s.
Blank dashboard: curl receiver locally; check URL/port/tunnel and logs.
Cloud failure: check Wi-Fi, outbound network, feed/channel, HTTP status, rate limit, credentials.
Demonstrate real sensor changes, physical LED operation, history and cloud updates separately.

## Fast CLI Arduino workflow (on the prepared Acer)
./arduino board list
./arduino core list
./arduino compile --fqbn esp32:esp32:esp32 templates/esp32_standalone
# Only after confirming actual board and port:
# ./arduino upload -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 templates/esp32_standalone
# ./arduino monitor -p /dev/ttyUSB0 --config baudrate=115200
# Replace /dev/ttyUSB0 with actual device. For esp32_http, copy secrets.example.h
# to secrets.h and edit it first. Upload changes the firmware; no upload was done.

## Universal hub (new)
See universal-hub/README.md for complete multi-sensor commands, cloud mapping and database access.
./hub status; ./hub stop; ./hub deploy
./hub existing # current Pi sensors and Apache API
./hub esp # ESP32 sensor hub and Pi server
./hub pi # direct Pi GPIO (stop prior GPIO service first)
./hub both # combined sources
# Add --cloud to send fresh readings to configured cloud services.
# Open http://PI_IP/exam-hub/ (read-only Apache view).
# code live-dashboard; ./dashboard-deploy --apply (old frontend).

## Fast sensor selection and mode switching
./sensors pi; ./sensors esp
./hub switch existing # existing Pi
./hub switch esp # ESP32
./hub switch bridge # original Pi + ESP32
./hub switch pi # direct GPIO only after stopping old owner
./hub switch both # direct GPIO + ESP32
./hub restore
# Servo signal Pi BCM13/pin33 or ESP GPIO25; separate 5V power, common ground.
# Gas DO Pi BCM25/pin22, ESP GPIO21. ESP PIR moved to GPIO39.
# Start at START_HERE.md for commands and actual file links.
