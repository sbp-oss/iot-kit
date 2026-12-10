# IoT lab rapid deployment toolkit

Begin with [START_HERE.md](START_HERE.md), [exam commands](EXAM_CHEATSHEET.md) and the [universal hub guide](universal-hub/README.md).

Pi/ESP32 sensor hub, SQLite/MariaDB, Apache dashboards, optional Adafruit IO, Blynk and ThingSpeak. No AWS. Local config, credentials, SSH keys, old recovered projects and logs are excluded from Git.

On a fresh checkout, run ./setup-local and configure your actual board, authorized Wi-Fi, Pi SSH target and private keys. Install the necessary Arduino board core and libraries; install the Pi Python dependencies and configure the database/Apache paths for your environment. The ready-to-use deployment commands in this kit target the existing prepared Pi installation. ./hub mock works locally without a Pi. See the detailed guide before connecting hardware.
