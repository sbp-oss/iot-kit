# Universal sensor hub — exam quick start
## Where things are
Acer toolkit: ~/Projects/iot-lab-toolkit
Pi: bitsiot@10.30.97.140 (raishinpi, Pi 4, Python 3.9, Bullseye).
Old dashboard: http://10.30.97.140/ (Apache2 + PHP + iot_db).
New dashboard: http://10.30.97.140/exam-hub/ (Apache read-only view of port 8089).
Pinout: ../references/pi-pinout.svg (zoomable 40-pin diagram derived from supplied reference).
Old frontend working copy: ../live-dashboard; deploy only HTML/CSS/JS using ../dashboard-deploy --apply.
The old live dashboard is untouched. New iot_exam database is isolated.
## Fast mode switch (recommended)
Run from the toolkit root:
- ./hub switch existing — existing Pi GPIO service, no ESP required.
- ./hub switch esp — ESP32 readings, Pi server.
- ./hub switch bridge — existing Pi GPIO service plus ESP32, no need to stop original GPIO service.
- ./hub switch pi / both — direct Pi GPIO, with or without ESP32. Stop competing GPIO service first.
- Append --cloud only for a deliberate cloud upload test with real sensors.
- ./hub status / ./hub stop / ./hub restore
Switching software is quick; physical rewiring requires both boards powered off.
## Sensor selection
./sensors pi or ./sensors esp lists enabled sensors. Supplying names sets the exact enabled set, disabling others.
Examples (only enable the modules physically connected):
    ./sensors esp dht ir flame rain_ao gas ultrasonic led1 led2 servo
    ./sensors pi dht ir flame rain_digital gas_digital ultrasonic led1 led2 servo
    ./sensors pi gas_raw rain_raw
The last example needs a physically connected MCP3008; dry-run with --dry-run. For ESP32, compile/upload after changing selection; for Pi, deploy and switch modes.
## Servo
SG90 signal: ESP32 GPIO25 (preserves old firmware), Pi BCM13 / physical pin 33. Use adequate regulated 5V external power, common ground, never power motor from GPIO. Start with unobstructed horn; test small movement. The firmware does not move on boot. Open a tunnel with ./pi tunnel 8089 and browse http://127.0.0.1:8089 for servo buttons when enabled. Apache /exam-hub/ remains read-only. The displayed angle is commanded, not position feedback. Pi uses gpiozero AngularServo; ESP sends commands through authenticated telemetry response. Bench motion not verified.
## Commands on Acer (run from toolkit root)
./pi check
./pi status
./hub status
./hub stop             # stops managed background hub only; Ctrl+C stops foreground
./hub deploy           # sync updated config and code; private .env transferred separately
./hub existing         # use existing Pi GPIO service; no rewiring
./hub existing --cloud # deliberate actual cloud uploads from fresh real data
./hub esp              # ESP32 sends samples to Pi over HTTP; old service can remain running
./hub esp --cloud
./hub pi               # own Pi GPIO; first stop competing GPIO service
./hub both             # own Pi GPIO + accept ESP32 readings
./hub both --cloud
./hub mock             # local simulated dashboard; cannot publish cloud
./hub apache           # update new Apache dashboard frontend from universal-hub/index.html
./pi tunnel 8089       # local dashboard and Pi output controls (second terminal)
# If new hub port already occupied: ./hub stop or Ctrl+C in its original terminal.
# Use ./hub switch for managed background mode; other mode commands are foreground.
# No startup service is installed. Reboot does not automatically restart the new hub.
## ESP32 sensor hub, Pi server (usual fog architecture)
1. ./hub stop (if managed preview is running), ./hub deploy, ./hub esp
2. Edit universal-hub/esp32_hub/sensors.h, change USE_* 0 to 1 only for actual connected sensors.
3. Private secrets.h exists, points at current Pi address; check SSID/password match actual authorized Wi-Fi.
4. Power off board before connecting sensors; confirm voltage compatibility.
5. ./arduino board list
6. ./arduino compile --fqbn esp32:esp32:esp32 universal-hub/esp32_hub
7. ./arduino upload -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 universal-hub/esp32_hub
8. ./arduino monitor -p /dev/ttyUSB0 --config baudrate=115200
9. Watch HTTP 200 / values, then open http://10.30.97.140/exam-hub/.
If required board differs, use actual FQBN and serial port. Upload replaces ESP32 firmware.
For cloud uploads, stop foreground hub with Ctrl+C, run ./hub esp --cloud.
## Pi-only sensor hub/server
1. ./hub stop; edit universal-hub/pi-sensors.local.json in VS Code. Set enabled true only on connected modules.
2. Current local profile enables DHT22, IR, flame, two LEDs using latest direct-Pi pins.
3. ./hub deploy
4. If taking over existing physical pins, stop old service: ./pi run 'sudo systemctl stop pidb-direct-gpio'
5. ./hub pi (or ./hub pi --cloud).
6. Open Apache view for readings. For Pi LED/relay controls, use ./pi tunnel 8089 then http://127.0.0.1:8089.
7. Ctrl+C when done; restore original service: ./pi run 'sudo systemctl start pidb-direct-gpio'
For only your current sensors, prefer ./hub existing: no service change necessary.
## Both Pi and ESP32
Same raw GPIO handoff as above, ./hub both instead of pi. Pi and ESP values are shown separately.
Cloud config source=merged sends union of fresh values, preferring valid Pi value if a metric exists on both devices.
For separate identical metrics, use separate feeds/datastreams/channels or switch source=esp/pi.
## Pin allocation (BCM on Pi; GPIO on classic ESP32)
| Sensor/output | Pi BCM | Pi header | ESP32 GPIO |
|---|---:|---:|---:|
| DHT11/DHT22 data | 24 | 18 | 4 |
| IR obstacle DO | 17 | 11 | 27 |
| Flame DO | 27 | 13 | 26 |
| PIR DO | 16 | 36 | 39 (input only) |
| Rain DO | 26 | 37 | 13 |
| Vibration DO | 20 | 38 | 14 |
| Ultrasonic TRIG | 5 | 29 | 16 |
| Ultrasonic ECHO (level-shift!) | 6 | 31 | 17 |
| LED red | 22 | 15 | 18 |
| LED blue | 23 | 16 | 19 |
| Relay control (low-voltage only) | 18 | 12 | 23 |
| Servo signal | 13 | 33 | 25 |
| Gas DO | 25 | 22 | 21 |
| Gas AO | MCP3008 CH0 | SPI | 34 |
| Soil AO | MCP3008 CH1 | SPI | 35 |
| Rain AO | MCP3008 CH2 | SPI | 32 |
| LDR/light AO | MCP3008 CH3 | SPI | 33 |
| ACS712 current AO | MCP3008 CH4 | SPI | 36 |
Pi SPI MCP3008: CE0 BCM8/pin24, MOSI BCM10/pin19, MISO BCM9/pin21, SCLK BCM11/pin23.
MCP3008 VDD and VREF 3.3V; common ground. Enable SPI if needed; ADC must actually be available.
Pi GPIO2/3 are available for I2C. ESP GPIO21 is gas DO when enabled, so cannot simultaneously be I2C SDA. ESP GPIO34/35/36/39 are input-only ADC1. GPIO16/17 assume classic ESP32 without PSRAM pin conflicts; verify board.
## Wiring / optional modules
- GPIO is 3.3V on both controllers. Never directly connect 5V digital or analog outputs.
- Power off before attaching/removing sensors. DHT needs correct voltage and pull-up (often module already has it).
- HC-SR04 commonly has a 5V ECHO: use proper divider/level shifting.
- MQ modules often need separate 5V heater supply and scaled AO/DO. Common ground; do not power heater from GPIO. MQ variants share a raw analog channel template, not calibrated ppm.
- Soil/rain/LDR/ACS712 ADC raw numbers are not calibrated percentages/current. Scale/calibrate against known readings; ACS712 output may exceed 3.3V.
- Pi needs external ADC for AO. If no MCP3008, use available 3.3V-compatible digital threshold outputs or ESP32 for analog.
- LED current limiting resistor. Relay logic defaults active-low, initially OFF; use low-voltage load only.
- Disabled sensors are omitted. Failed DHT/distance is null. Unplugged digital/analog wires cannot reliably be detected by software; do not treat a floating input as genuine data.
- Sensor type, polarity, pins, ADC channels configurable. No claimed universal hot-plug or auto-identification.
- ESP outputs: LEDs follow flame/IR; relay stays OFF unless firmware is adapted. Pi outputs can be controlled on loopback only.
## Cloud
Local private .env and ESP secrets.h are prepared from recovered prior configs. Do not commit them.
cloud.local.json is editable and used only when --cloud is passed. 60s interval.
Adafruit: existing temperature/humidity, ir-obstacle, flame-hazard, led1/led2 feeds were found; authentication verified read-only.
Blynk: existing temp V0, humidity V1; read-only HTTP 200. Add real datastreams in console before mapping other metrics.
ThingSpeak: temperature field1, humidity field2, IR field3, flame field4, red LED field5 and blue LED field6, matching the integrated project from which the write key was recovered. Actual cloud writes unverified. Channel maximum eight fields; use additional channels if needed.
For other metrics create Adafruit feeds, add Blynk datastreams, select up to 8 ThingSpeak fields, then edit cloud.local.json. A mapping example for every metric is in cloud.example.json. Free Adafruit rate limit is shared; 60s and max 20 records/min in this hub. Cloud requests run independently of sensor collection.
Do not publish synthetic tests. Cloud UI widgets are not automatically provisioned. HTTP telemetry on approved lab network only.
## DB access
./pi ssh
sudo mariadb iot_db   # existing admin access, no DB password needed
SHOW TABLES;
DESCRIBE sensor_logs;
SELECT * FROM sensor_logs ORDER BY id DESC LIMIT 10;
exit
mariadb iot_exam      # limited local Unix-socket account bitsiot, SELECT and INSERT
SELECT id,source,payload FROM hub_samples ORDER BY id DESC LIMIT 10;
exit
Existing app: pidb_dashboard table read access, pidb_ingest insert/commands; config /etc/pidb/dashboard-db.ini is protected.
phpMyAdmin installed at http://10.30.97.140/phpmyadmin/; a browser login password has not been verified. Use terminal admin.
## Tests completed
- ESP32 full sensor variant including servo compiled at 81% flash; no flash performed. Servo command/ack and invalid angle tests passed in isolated synthetic API tests on Acer and Pi.
- Pi live API -> new hub -> SQLite and separate MariaDB -> Apache JSON API.
- Isolated ESP HTTP ingestion and all cloud adapter mocked requests.
- Existing Apache homepage remains HTTP 200.
- Actual ESP Wi-Fi/physical sensors and cloud writes remain to test. Existing Pi DHT missing; verify data wire GPIO24/physical18 and power.
