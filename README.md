# Health MiniHub

An ESP32 prototype for monitoring room temperature and humidity and reading
finger pulse and SpO₂. A Python program receives the measurements over USB and
records them as timestamped CSV rows.

## What works today

| Part | Status |
| --- | --- |
| ESP32 and sensors | The AHT20 and SEN0518 have been run together on the same I²C bus. |
| Python CSV logger | Parsing, sampling, append behavior, and reconnect handling are tested with simulated data. A live recording with this combined logger is the next check. |
| Health diary | A separate command-line prototype records sleep, energy, exercise, meals, medication entries, and notes. |
| Next steps | Measurement sessions, a dashboard, additional sensors, and a mounted enclosure. See the [roadmap](docs/roadmap.md). |

This is an experimental prototype. Pulse and SpO₂ readings have not been
validated for diagnosis or health alerts.

## Try it without hardware

From the repository folder, replay the included fictional serial messages:

```powershell
py sensor_logger.py --input-file examples/simulated_serial.txt --output-dir demo_data --environment-interval 0
```

The example requires Python and uses no serial port. Replay output goes into
`demo_data/`.

## Connect the prototype

| Signal | ESP32 Dev Module | AHT20 / SEN0528 | DFRobot SEN0518 |
| --- | --- | --- | --- |
| Power | 3V3 | + | VCC |
| Ground | GND | − | GND |
| SDA (data) | GPIO21 | D | D/T |
| SCL (clock) | GPIO22 | C | C/T or C/R |

Both modules share SDA and SCL. The AHT20 address is `0x38` and the SEN0518
address is `0x57`. Set the SEN0518 selector to **I²C**. The SEN0518 sketch
uses the DFRobot module's own protocol.

1. Install ESP32 board support and the **DFRobot_AHT20** library in Arduino IDE.
2. Open and upload [the combined sketch](firmware/health_hub_sen0518_v2/health_hub_sen0518_v2.ino)
   with **ESP32 Dev Module** selected. The serial monitor uses **115200 baud**.
   If your board already prints `HEALTH HUB SEN0518 V2`, keep that firmware.
3. Close Arduino Serial Monitor. Open a terminal in the repository folder and run:

   ```powershell
   py -m pip install -r requirements.txt
   py sensor_logger.py --port COM3
   ```

   Use your board's port if it differs from COM3. Stop the logger with **Ctrl+C**.

For pin labels, startup messages, and upload troubleshooting, see the
[firmware guide](docs/firmware.md).

## Where readings go

| File in `data/` | Contents |
| --- | --- |
| `environment_measurements.csv` | Temperature and relative humidity; first valid reading immediately, then at most once per minute by default. |
| `vital_measurements.csv` | Heart rate and SpO₂ from each accepted module report. |
| `events.csv` | Connection and sensor status changes. |

The computer adds the timestamp when it receives a message. The logger appends
rows to existing files with matching headers. Measurement and diary files stay
local and are ignored by Git.

## Files and tests

| Location | Purpose |
| --- | --- |
| [firmware/](firmware/) | Combined Arduino sketch and a two-address I²C connection check. |
| [sensor_logger.py](sensor_logger.py) | Python serial receiver and CSV writer. |
| [examples/](examples/) | Simulated input for a hardware-free demo. |
| [tests/](tests/) | Logger software tests. |
| [diary/](diary/) | Earlier diary application and its standalone AHT20 example. |
| [docs/](docs/) | Setup details and development plan. |

```powershell
py -m unittest discover -s tests -v
```

To explore the diary independently, run `py diary/main.py`. See
[the diary guide](diary/README.md) for its menu and data format.

