# Pick the smallest suitable example
- pi_dashboard: standard-library Python + SQLite, mock default, Pi GPIO mode, ESP HTTP telemetry receiver. Run dashboard.py --help.
- esp32_standalone: DHT22, IR, flame and two LED automatic controls. Confirm board and pin mapping.
- esp32_http: copy secrets.example.h to secrets.h, set receiver and approved Wi-Fi, compile/upload. Set matching IOT_INGEST_KEY on receiver. HTTP is plaintext; use only a trusted lab network and disposable demo key.
- cloud_examples.py: explicit Adafruit IO MQTT or ThingSpeak HTTP, credentials via env. Requires paho-mqtt only for MQTT. Never send simulated measurements as real.
For Pi GPIO mode, install drivers on the Pi (not the Acer) and stop any conflicting GPIO service. Defaults use last direct-Pi pin map; older map differs.
