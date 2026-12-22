"""Receive the Health Hub SEN0518 V2 serial output and append CSV records.

Run: py sensor_logger.py --port COM3
Stop: Ctrl+C. Close Arduino Serial Monitor before connecting.
"""

import argparse
import csv
import math
import re
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

SCHEMAS = {
    'environment': ('environment_measurements.csv', ['timestamp', 'temperature_c', 'humidity_rh']),
    'vitals': ('vital_measurements.csv', ['timestamp', 'heart_rate_bpm', 'spo2_percent']),
    'events': ('events.csv', ['timestamp', 'source', 'event', 'message']),
}
NUMBER = r'(-?\d+(?:\.\d+)?)'
ENVIRONMENT = re.compile(r'AHT20\s*\|\s*Temperature:\s*' + NUMBER + r'\s*C\s*\|\s*Humidity:\s*' + NUMBER + r'\s*%RH')
VITALS = re.compile(r'MAX MODULE DATA\s*\|\s*Heart rate:\s*(\d+)\s*BPM\s*\|\s*SpO2:\s*(\d+)\s*%')


def parse_measurement(line):
    """Validate the transport values; this is not clinical validation."""
    match = ENVIRONMENT.fullmatch(line.strip())
    if match:
        temperature, humidity = map(float, match.groups())
        if math.isfinite(temperature) and math.isfinite(humidity) and -40 <= temperature <= 85 and 0 <= humidity <= 100:
            return 'environment', [f'{temperature:.2f}', f'{humidity:.2f}']
    match = VITALS.fullmatch(line.strip())
    if match:
        heart_rate, oxygen = map(int, match.groups())
        if 0 < heart_rate < 0xFFFFFFFF and 0 < oxygen <= 100:
            return 'vitals', [heart_rate, oxygen]
    return None


def classify_event(line):
    if line == 'HEALTH HUB SEN0518 V2':
        return 'ESP32', 'device_started'
    if line.startswith('MAX') or line.startswith('SEN0518'):
        source = 'SEN0518'
    elif line.startswith('AHT20'):
        source = 'AHT20'
    else:
        return None
    for token, event in [
        ('NO RESPONSE', 'no_response'), ('RESPONSE RECEIVED', 'connected'),
        ('measurement command sent', 'measurement_started'),
        ('measurement not ready', 'measurement_not_ready'),
        ('waiting for connection', 'waiting_for_connection'),
        ('not ready yet', 'measurement_not_ready'),
        ('connection lost', 'connection_lost'),
        ('could not read', 'read_failed'), ('unexpected', 'unexpected_data'),
        ('command failed', 'start_failed'),
    ]:
        if token in line:
            return source, event
    return None


def timestamp():
    return datetime.now().astimezone().isoformat(timespec='seconds')


class CsvStore:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.stack = ExitStack()
        self.files = {}
        self.writers = {}
        # Check every existing file before opening any output for writing.
        for name, fields in SCHEMAS.values():
            path = self.directory / name
            if path.exists() and path.stat().st_size:
                with path.open(encoding='utf-8-sig', newline='') as stream:
                    if next(csv.reader(stream), None) != fields:
                        raise ValueError(f'Unexpected CSV header in {path}. Existing data was preserved. Choose another --output-dir.')
                with path.open('rb') as stream:
                    stream.seek(-1, 2)
                    if stream.read(1) not in (b'\n', b'\r'):
                        raise ValueError(f'Incomplete last line in {path}. Existing data was preserved. Choose another --output-dir or repair the file.')
        try:
            for kind, (name, fields) in SCHEMAS.items():
                path = self.directory / name
                empty = not path.exists() or path.stat().st_size == 0
                stream = self.stack.enter_context(path.open('a', encoding='utf-8', newline=''))
                writer = csv.writer(stream)
                self.files[kind], self.writers[kind] = stream, writer
                if empty:
                    writer.writerow(fields)
                    stream.flush()
        except BaseException:
            self.stack.close()
            raise

    def write(self, kind, values):
        self.writers[kind].writerow([timestamp(), *values])
        self.files[kind].flush()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.stack.close()


class Recorder:
    def __init__(self, store, environment_interval=60, vitals_interval=0, clock=time.monotonic):
        self.store = store
        self.intervals = {'environment': environment_interval, 'vitals': vitals_interval}
        self.clock = clock
        self.last_saved = {}
        self.last_events = {}
        self.counts = {'environment': 0, 'vitals': 0}

    @property
    def total(self):
        return sum(self.counts.values())

    def process(self, line):
        line = line.strip()
        measurement = parse_measurement(line)
        if measurement:
            kind, values = measurement
            source = 'AHT20' if kind == 'environment' else 'SEN0518'
            self.last_events.pop(source, None)
            now = self.clock()
            if kind not in self.last_saved or now - self.last_saved[kind] >= self.intervals[kind]:
                self.store.write(kind, values)
                self.last_saved[kind] = now
                self.counts[kind] += 1
                print(f'Saved {kind} #{self.counts[kind]}: {values}', flush=True)
        else:
            event = classify_event(line)
            if event:
                source, name = event
                state = (name, line)
                if self.last_events.get(source) != state:
                    self.store.write('events', [source, name, line])
                    self.last_events[source] = state
                    print(f'{source}: {name} | {line}', flush=True)


def serial_lines(connection):
    """Join partial reads and reject noise/oversized lines without fabricating data."""
    pending = bytearray()
    discarding = False
    while True:
        chunk = connection.read_until(b'\n', 512)
        if not chunk:
            yield None
            continue
        complete = chunk.endswith(b'\n')
        if discarding:
            if complete:
                discarding = False
            yield None
            continue
        pending.extend(chunk)
        if len(pending) > 4096:
            pending.clear()
            discarding = not complete
            yield None
        elif complete:
            raw = bytes(pending)
            pending.clear()
            try:
                yield raw.decode('utf-8').strip()
            except UnicodeDecodeError:
                yield None
        else:
            yield None


def run(args):
    if args.input_file and args.output_dir is None:
        raise ValueError('Replay requires an explicit --output-dir, for example demo_data. Keep simulated data separate from real measurements.')
    directory = args.output_dir or Path(__file__).resolve().parent / 'data'
    with CsvStore(directory) as store:
        recorder = Recorder(store, args.environment_interval, args.vitals_interval)
        print(f'CSV directory: {store.directory}', flush=True)
        try:
            if args.input_file:
                print('REPLAY MODE: input is a text file, not a connected sensor.', flush=True)
                store.write('events', ['LOGGER', 'replay_started', str(args.input_file)])
                with args.input_file.open(encoding='utf-8') as stream:
                    for line in stream:
                        recorder.process(line)
                        if args.max_records and recorder.total >= args.max_records:
                            break
            else:
                try:
                    import serial
                except ImportError as error:
                    raise RuntimeError('Install pyserial first: py -m pip install pyserial==3.5') from error
                deadline = time.monotonic() + args.seconds if args.seconds else None
                store.write('events', ['LOGGER', 'logger_started', f'{args.port}, {args.baud} baud'])
                print(f'Listening on {args.port}, {args.baud} baud. Stop: Ctrl+C.', flush=True)
                while deadline is None or time.monotonic() < deadline:
                    connection = serial.Serial(baudrate=args.baud, timeout=1)
                    connection.port = args.port
                    connection.dtr = False
                    connection.rts = False
                    try:
                        connection.open()
                        with connection:
                            store.write('events', ['SERIAL', 'connected', args.port])
                            for line in serial_lines(connection):
                                if line is not None:
                                    recorder.process(line)
                                if args.max_records and recorder.total >= args.max_records:
                                    return recorder.counts
                                if deadline is not None and time.monotonic() >= deadline:
                                    return recorder.counts
                    except serial.SerialException as error:
                        connection.close()
                        message = str(error)
                        store.write('events', ['SERIAL', 'disconnected', message])
                        print(f'Serial connection unavailable: {message}', flush=True)
                        print('Check USB/port and close Arduino Serial Monitor. Retrying in 3 seconds...', flush=True)
                        time.sleep(3)
        except KeyboardInterrupt:
            print('\nStopped by user.', flush=True)
        finally:
            store.write('events', ['LOGGER', 'logger_stopped', f"environment={recorder.counts['environment']}, vitals={recorder.counts['vitals']}"])
            print(f'Saved rows: {recorder.counts}', flush=True)
        return recorder.counts


def nonnegative_number(value):
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise argparse.ArgumentTypeError('Use a finite, non-negative number.')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default='COM3')
    parser.add_argument('--baud', type=int, default=115200)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--environment-interval', type=nonnegative_number, default=60, help='Minimum seconds between environment rows; first valid row is saved immediately.')
    parser.add_argument('--vitals-interval', type=nonnegative_number, default=0, help='Minimum seconds between vital rows; 0 saves each valid module report.')
    parser.add_argument('--max-records', '--samples', dest='max_records', type=int, default=0, help='Stop after this many measurement rows; 0 means no limit.')
    parser.add_argument('--seconds', type=nonnegative_number, default=0, help='Live-mode duration; 0 means no time limit.')
    parser.add_argument('--input-file', type=Path, help='Replay a serial text file without hardware; requires --output-dir.')
    args = parser.parse_args(argv)
    if args.max_records < 0 or args.baud <= 0:
        parser.error('--max-records must be non-negative and --baud must be positive.')
    try:
        counts = run(args)
    except (OSError, ValueError, RuntimeError, csv.Error) as error:
        print(f'Error: {error}', flush=True)
        return 2
    if not sum(counts.values()):
        print('No measurement rows saved. Check the firmware output and sensor state.', flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
