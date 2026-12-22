import csv
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sensor_logger import CsvStore, Recorder, parse_measurement, serial_lines, run

ENV = 'AHT20 | Temperature: 21.36 C | Humidity: 54.93 %RH'
VITAL = 'MAX MODULE DATA | Heart rate: 72 BPM | SpO2: 98 %'


class LoggerTests(unittest.TestCase):
    def test_exact_firmware_messages_and_invalid_values(self):
        self.assertEqual(parse_measurement(ENV), ('environment', ['21.36', '54.93']))
        self.assertEqual(parse_measurement(VITAL), ('vitals', [72, 98]))
        for line in ['entry 0x400805b4', ENV.replace('54.93', '101'), VITAL.replace('72 BPM', '0 BPM'), VITAL.replace('98 %', '101 %'), 'MAX: measurement not ready yet.']:
            self.assertIsNone(parse_measurement(line))

    def test_independent_streams_and_intervals(self):
        with tempfile.TemporaryDirectory() as directory:
            now = [0]
            with CsvStore(directory) as store:
                recorder = Recorder(store, clock=lambda: now[0])
                recorder.process(ENV)
                recorder.process(VITAL)
                now[0] = 4
                recorder.process(ENV)
                recorder.process(VITAL)
                now[0] = 60
                recorder.process(ENV)
                self.assertEqual(recorder.counts, {'environment': 2, 'vitals': 2})

    def test_restart_appends_without_duplicate_header(self):
        with tempfile.TemporaryDirectory() as directory:
            for _ in range(2):
                with CsvStore(directory) as store:
                    Recorder(store, environment_interval=0).process(ENV)
            path = Path(directory) / 'environment_measurements.csv'
            with path.open(newline='') as file:
                rows = list(csv.reader(file))
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[1][1:], rows[2][1:])

    def test_wrong_schema_and_truncated_files_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'environment_measurements.csv'
            for data in [b'wrong,header\nkeep,this\n', b'timestamp,temperature_c,humidity_rh\npartial']:
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    CsvStore(directory)
                self.assertEqual(path.read_bytes(), data)

    def test_statuses_do_not_generate_zero_or_stale_measurements(self):
        with tempfile.TemporaryDirectory() as directory:
            with CsvStore(directory) as store:
                recorder = Recorder(store)
                status = 'MAX: I2C packet received; measurement not ready yet. Keep your finger still.'
                recorder.process(status)
                recorder.process(status)
                recorder.process(VITAL)
                recorder.process(status)
                self.assertEqual(recorder.counts, {'environment': 0, 'vitals': 1})
            with (Path(directory) / 'events.csv').open(newline='') as file:
                self.assertEqual(len(list(csv.DictReader(file))), 2)

    def test_partial_noise_lines_and_serial_failure(self):
        class FakeSerial:
            def __init__(self):
                self.chunks = iter([b'\xffnoise\n', b'MAX MODULE DATA | Heart ', b'rate: 72 BPM | SpO2: 98 %\n', b'x' * 4097, b'remainder\n', (ENV + '\n').encode()])
            def read_until(self, *_):
                try:
                    return next(self.chunks)
                except StopIteration:
                    raise OSError('Simulated USB disconnect')
        with tempfile.TemporaryDirectory() as directory:
            with CsvStore(directory) as store:
                recorder = Recorder(store)
                with self.assertRaises(OSError):
                    for line in serial_lines(FakeSerial()):
                        if line is not None:
                            recorder.process(line)
                self.assertEqual(recorder.counts, {'environment': 1, 'vitals': 1})
            with (Path(directory) / 'vital_measurements.csv').open(newline='') as file:
                self.assertEqual(len(list(csv.DictReader(file))), 1)

    def test_live_loop_reconnects_after_failed_open(self):
        class FakeSerialException(OSError):
            pass
        class FakeConnection:
            attempts = 0
            def __init__(self, **_):
                self.lines = iter([(ENV + '\n').encode(), (VITAL + '\n').encode()])
            def open(self):
                FakeConnection.attempts += 1
                if FakeConnection.attempts == 1:
                    raise FakeSerialException('Simulated port unavailable')
            def close(self):
                pass
            def __enter__(self):
                return self
            def __exit__(self, *_):
                self.close()
            def read_until(self, *_):
                return next(self.lines)
        fake_module = SimpleNamespace(Serial=FakeConnection, SerialException=FakeSerialException)
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(input_file=None, output_dir=Path(directory), environment_interval=60, vitals_interval=0, seconds=0, max_records=2, port='SIMULATED', baud=115200)
            with patch.dict(sys.modules, {'serial': fake_module}), patch('sensor_logger.time.sleep'):
                self.assertEqual(run(args), {'environment': 1, 'vitals': 1})
            self.assertEqual(FakeConnection.attempts, 2)


if __name__ == '__main__':
    unittest.main()
