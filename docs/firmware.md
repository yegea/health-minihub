# Firmware setup

The tested prototype uses an ESP32-WROOM-32U development board, a DFRobot
AHT20 SEN0528 breakout, and the DFRobot SEN0518 finger measurement module.
The combined sketch reads both sensors about every four seconds. The I²C
bus runs at 100 kHz on GPIO21 (SDA) and GPIO22 (SCL).

## Setup and connection check

- Disconnect USB power before moving wires or changing the SEN0518 I²C/UART switch.
- Follow the [pin mapping](../README.md#connect-the-prototype). Both sensors
  have a common ground with the ESP32.
- Install Arduino IDE's ESP32 board support and **DFRobot_AHT20**.
  The Arduino core supplies `Wire`; the sketch does not need the SparkFun MAX30105 driver.
- An optional [I²C connection sketch](../firmware/i2c_connection_test/i2c_connection_test.ino)
  checks for responses at `0x38` and `0x57`. Uploading it replaces the currently
  running sketch. Upload the combined firmware again for measurements.

## Upload and inspect

1. Open [health_hub_sen0518_v2.ino](../firmware/health_hub_sen0518_v2/health_hub_sen0518_v2.ino).
   Keep the file in a folder with the same base name.
2. Select **ESP32 Dev Module** and the board's serial port in Arduino IDE.
   Close any serial reader before uploading.
3. Upload. An initial build can succeed even if flashing fails.
   If you see `Wrong boot mode (0x13)`, retry with **BOOT** held.
   If needed, briefly press and release **EN** while still holding BOOT
   when `Connecting...` appears. Release BOOT once writing begins.
4. Open Serial Monitor at **115200 baud**. Press EN once with BOOT released
   if you need to repeat the startup messages.
5. Look for the `HEALTH HUB SEN0518 V2` banner, an AHT20 initialization
   result of `0`, and `MAX [0x57] RESPONSE RECEIVED.`.

After the board detects the module, rest a finger lightly on the optical
sensor and wait several cycles. The `MAX MODULE DATA` line contains the
module's own heart rate and SpO₂ output. A response at `0x57` confirms
communication; it does not establish signal quality.

## Reading problems

| Message or symptom | What to check |
| --- | --- |
| SEN0518 has no response | Confirm I²C switch position, module power, ground, SDA and SCL. |
| AHT20 initializes with a nonzero result | Confirm the AHT20 address and both power and data connections. |
| No or garbled serial output | Confirm the port and baud rate, then check whether the V2 banner appears after reset. |
| Measurement not ready | Place a finger gently and keep it still. Some module readings may not immediately clear after removal. |
| Python cannot open the port | Close Serial Monitor or another program using the same port. |

## References

- [DFRobot SEN0518 documentation](https://wiki.dfrobot.com/sen0518/)
- [SEN0518 reference driver](https://github.com/DFRobot/DFRobot_BloodOxygen_S)
- [Espressif boot mode selection](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)

