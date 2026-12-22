"""ESP32 + AHT20 olcumlerini USB'den oku ve ayri CSV'ye ekle.

ESP32'ye firmware/aht20_usb/aht20_usb.ino yuklenmelidir.
Bu modul bilgisayarda calisir. pyserial yalnizca run() icinde yuklenir;
boylece sensor paketi kurulmadan da gunluk menusu kullanilabilir.
"""

import csv
from datetime import datetime
import math
from pathlib import Path


BAUD_RATE = 115200
CSV_PATH = Path(__file__).resolve().parent / "environment_measurements.csv"
CSV_FIELDS = ["received_at", "temperature_c", "relative_humidity_pct"]
MAX_LINE_BYTES = 256


def parse_reading(line):
    """AHT20,22.60,48.30 satirini iki sayiya cevir; bozuksa None don.

    C derece ve nem yuzdesi Arduino kutuphanesinde hesaplandi.
    Burada yalnizca USB'den gelen metni Python sayilarina ceviriyoruz.
    """
    fields = line.strip().split(",")
    if len(fields) != 3 or fields[0] != "AHT20":
        return None
    try:
        temperature = float(fields[1])
        humidity = float(fields[2])
    except ValueError:
        return None
    if not (math.isfinite(temperature) and math.isfinite(humidity)):
        return None
    if not (-40 <= temperature <= 85 and 0 <= humidity <= 100):
        return None
    return temperature, humidity


def serial_lines(connection):
    """Zaman asiminda parcalanan satirlari birlestir, asiri uzunlari atla."""
    pending = bytearray()
    dropping = False
    while True:
        fragment = connection.read_until(b"\n", size=MAX_LINE_BYTES)
        if not fragment:
            continue
        if not dropping:
            pending.extend(fragment)
            if len(pending) > MAX_LINE_BYTES:
                pending.clear()
                dropping = True
        if fragment.endswith(b"\n"):
            if not dropping:
                yield pending.decode("utf-8", errors="replace").strip()
            pending.clear()
            dropping = False


def save_reading(temperature, humidity, path=CSV_PATH):
    """Olcumu alindigi bilgisayar saatiyle ekle; eski CSV'yi koru."""
    # Seri port disindaki bir cagri da gecersiz veri kaydetmesin.
    if parse_reading(f"AHT20,{temperature},{humidity}") is None:
        raise ValueError("Invalid temperature or humidity; no record saved.")
    path = Path(path)
    has_header = path.exists() and path.stat().st_size > 0
    if has_header:
        with path.open("r", newline="", encoding="utf-8-sig") as file:
            if next(csv.reader(file), None) != CSV_FIELDS:
                raise ValueError(f"Unexpected columns in {path}; file preserved.")
    received_at = datetime.now().astimezone().isoformat(timespec="seconds")
    with path.open("a", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        if not has_header:
            writer.writerow(CSV_FIELDS)
        writer.writerow([received_at, f"{temperature:.2f}", f"{humidity:.2f}"])
    return received_at


def run():
    """Portu kullanicidan al; Ctrl+C ile baglantiyi kapatip menuye don."""
    try:
        import serial
        from serial.tools import list_ports
    except ImportError:
        print("\nAHT20 USB reading needs the pyserial package.")
        print("In the health_hub terminal, run:")
        print("  python -m pip install -r requirements.txt")
        print("Then choose option 7 again. Daily entries work without this package.")
        return

    print("\n--- Room temperature & humidity: AHT20 ---")
    print("First upload firmware/aht20_usb/aht20_usb.ino to the ESP32.")
    print("Close Arduino Serial Monitor before using this reader.")
    try:
        ports = list(list_ports.comports())
        for port_info in ports:
            print(f"  {port_info.device}: {port_info.description}")
        if not ports:
            print("No ports listed. Check the USB connection/driver, or enter a known port.")
        port = input("USB port (e.g. COM3; Enter to go back): ").strip()
        if not port:
            return

        with serial.Serial(port, BAUD_RATE, timeout=1) as connection:
            print("Connected to the port. Waiting for real AHT20 readings...")
            print(f"Valid readings are saved to: {CSV_PATH}")
            print("A reading arrives about every 8 seconds. Ctrl+C returns to the menu.")
            # Portun acilmasi ESP32'yi yeniden baslatabilir. Acilis metni
            # olcum olarak kaydedilmez. Yalnizca AHT20 satirlari islenir.
            for line in serial_lines(connection):
                if line.startswith("#"):
                    print(f"ESP32: {line.lstrip('# ')}")
                    continue
                reading = parse_reading(line)
                if reading is None:
                    if line.startswith("AHT20,"):
                        print("Skipped an invalid AHT20 sample.")
                    continue
                temperature, humidity = reading
                received_at = save_reading(temperature, humidity)
                print(f"{received_at} | {temperature:.2f} C | {humidity:.2f} %RH")
    except (KeyboardInterrupt, EOFError):
        print("\nAHT20 reading stopped.")
    except (serial.SerialException, OSError, ValueError, csv.Error) as error:
        print(f"AHT20 reading could not continue: {error}")
        print("Check the COM port, USB cable and whether another program uses the port.")


if __name__ == "__main__":
    run()
