# Development plan

## Next checks

1. Run the combined CSV logger with the physical ESP32. Check the three
   output files, unplug and reconnect, and confirm the logger resumes.
2. Measure the boards, header heights, and space needed for wires. Mount
   the existing hardware in a simple enclosure so the wiring stays in place.
3. Add a third module, such as an MPU6050. Verify the exact board's voltage,
   address, and I²C wiring. Test it alone before connecting it to the shared bus.
   An IMU mounted to the case measures motion of the case.

## Measurement modes

- Keep temperature and humidity sampling independent of the rate at which
  measurements are stored. Consider one-minute summary rows later.
- Add a user-started, approximately 30-second finger measurement. Store a
  session result only when there are enough usable samples. Otherwise,
  show a retry message.
- Add a device status page, measurement history, and diary integration.
  Evaluate SQLite when the history needs filtering across sensors and dates.
- Evaluate independent power and storage before making the hub work without
  a connected computer. Keep local notifications independent of network access.
- Any future smoke monitoring is supplementary to an independent smoke alarm.

## Physical build

Start with a fixed base for the breadboard and mount the sensors separately.
Leave an air path to the AHT20 and a finger opening for the SEN0518. Allow access
to USB, BOOT, and EN.

Once the wiring is stable, move to soldered perfboard. Use sockets and cable
connectors where modules need replacement or are mounted away from the board.
A custom PCB is an option once the layout and connections are settled.

