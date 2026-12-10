# IoT lab toolkit — START HERE

Open this folder in VS Code. Run commands in the integrated terminal from the toolkit root.

## Current prepared setup
- Original dashboard remains at http://10.30.97.140/
- New universal dashboard: http://10.30.97.140/exam-hub/
- GPIO control dashboard: run ./pi tunnel 8089, open http://127.0.0.1:8089
- No AWS deployment. Cloud writes only when you pass --cloud.
- Existing mode is running with live Pi API data, MariaDB and SQLite.

## 1. Check
    ./pi check
    ./hub status
    ./sensors pi
    ./sensors esp

## 2. Choose architecture
    ./hub switch existing
    ./hub switch esp
    ./hub switch bridge

Bridge retains the original Pi service while adding ESP32. Direct Pi modes require stopping the old GPIO owner first, with wiring verified:
    ./pi run 'sudo systemctl stop pidb-direct-gpio'
    ./hub switch pi
    # or ./hub switch both
    ./hub restore

## 3. Select only connected sensors
    ./sensors esp dht ir flame rain_ao gas ultrasonic led1 led2 servo --dry-run
    ./sensors pi dht ir flame rain_digital gas_digital ultrasonic led1 led2 servo --dry-run
Remove --dry-run to save selection. For a Pi change, ./hub deploy and switch mode again.
For an ESP change:
    ./arduino board list
    ./arduino compile --fqbn esp32:esp32:esp32 universal-hub/esp32_hub
    ./arduino upload -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 universal-hub/esp32_hub
    ./arduino monitor -p /dev/ttyUSB0 --config baudrate=115200
Confirm port and board before upload. Upload replaces firmware. Power off before wiring.

## 4. Read the right file
- [Full hub guide and pin table](universal-hub/README.md)
- [Pi GPIO diagram](references/pi-pinout.svg)
- [Exam cheat sheet](EXAM_CHEATSHEET.md)
- [ESP32 firmware](universal-hub/esp32_hub/esp32_hub.ino)
- [ESP32 sensor switches](universal-hub/esp32_hub/sensors.h)
- [Python server](universal-hub/hub.py)
- [New dashboard](universal-hub/index.html)
- Local-only Pi config: universal-hub/pi-sensors.local.json
- Local-only cloud config: universal-hub/cloud.local.json
- Local-only old dashboard working copy: live-dashboard/
- Local-only recovery index: LOCAL_INDEX.md

## 5. Cloud and database
Existing Adafruit and Blynk access verified read-only; ThingSpeak write key recovered.
Add --cloud to a mode command only when actual sensors are correctly connected.
Configure additional cloud feeds and datastreams in their respective dashboards first.
    ./pi run 'mariadb iot_exam -e "SELECT id,source,payload FROM hub_samples ORDER BY id DESC LIMIT 5;"'

## 6. Update dashboards
    ./hub apache
    ./dashboard-deploy --apply
First command updates new frontend; second deploys original frontend working copy with backup.

## Status and limits
Software, compilation, switch modes and database verified. Physical servo motion, actual ESP32 upload/wireless sensor readings, individual sensor wiring and live cloud writes still need hardware confirmation. Pi DHT currently not found; check BCM24/pin18, power and ground. No automatic cloud widget provisioning. Do not use unconnected sensors as real data.
