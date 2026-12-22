"""CSV dosyasini okuma ve kaydetme. Veritabani daha sonraki asama."""

import csv
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


CSV_PATH = Path(__file__).resolve().parent / "health_diary.csv"
PROGRESS_PATH = Path(__file__).resolve().parent / "project_progress.json"


def read_project_progress(path=PROGRESS_PATH):
    """Ilerleme ekraninin verisini gunluk CSV'sinden ayri okur."""
    with Path(path).open("r", encoding="utf-8-sig") as file:
        progress = json.load(file)
    if not isinstance(progress, dict):
        raise ValueError("Project progress must be a JSON object.")
    required_fields = {"updated_on", "current_focus", "completed", "stages", "next_action"}
    if not required_fields.issubset(progress):
        raise ValueError("The project progress file is missing required fields.")
    if not isinstance(progress["completed"], list) or not isinstance(progress["stages"], list):
        raise ValueError("The project progress lists are invalid.")
    for stage in progress["stages"]:
        if not isinstance(stage, dict) or not {"status", "title", "detail"}.issubset(stage):
            raise ValueError("A project stage is incomplete.")
    return progress

CSV_FIELDS = [
    "date", "sleep_start", "wake_up", "sleep_duration_minutes",
    "energy_level", "exercise_done", "exercise_types", "exercise_minutes",
    "exercise_intensity", "breakfast", "lunch", "dinner", "snacks",
    "pills_taken", "pills_missing", "extra_info",
]


def read_entries(path=CSV_PATH):
    """Kayit yoksa bos liste; varsa her satir icin bir sozluk dondurur."""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return []

    # utf-8-sig eski utf-8 dosyalarini ve Excel uyumlu BOM'u okuyabilir.
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != CSV_FIELDS:
            raise ValueError(
                f"Unexpected CSV columns in {path}. "
                "Keep this file and use a separate folder for this version."
            )
        rows = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Incomplete CSV row in {path}; file preserved.")
            rows.append(row)
        return rows


def save_daily_entry(entry, replace_existing=False, path=CSV_PATH):
    """Gun basina bir kayit; degistirmek icin acikca True verilmelidir."""
    if set(entry) != set(CSV_FIELDS):
        raise ValueError("The daily entry does not match the CSV columns.")

    path = Path(path)
    rows = read_entries(path)
    exists = any(row["date"] == entry["date"] for row in rows)
    if exists and not replace_existing:
        raise ValueError("An entry already exists for this date.")

    rows = [row for row in rows if row["date"] != entry["date"]]
    rows.append(entry)

    # Once gecici dosyayi tamamen yaz; sonra asil dosyanin yerine koy.
    # Yazma basarisiz olursa onceki CSV kesilip yarim kalmaz.
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", newline="", encoding="utf-8-sig",
            dir=path.parent, prefix="health_diary_", suffix=".tmp", delete=False,
        ) as file:
            temporary_path = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
