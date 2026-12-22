"""Gunluk sorulari, giris kontrolleri, uyku hesabi ve enerji karsilastirmasi."""

from datetime import date, timedelta

import storage


# Ornek adlar: kendi planindaki adlarla degistir. Liste bossa soru atlanir.
PLANNED_PILLS = ["Pill A", "Pill B", "Pill C"]


def get_time(prompt):
    while True:
        parts = input(prompt).strip().split(":")
        if (
            len(parts) != 2
            or len(parts[0]) not in (1, 2)
            or len(parts[1]) != 2
        ):
            print("Use H:MM or HH:MM, for example 7:00 or 07:00.")
            continue
        if not all(part.isascii() and part.isdigit() for part in parts):
            print("Enter numbers for the hour and minute.")
            continue
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            print("Enter a time between 00:00 and 23:59.")
            continue
        return hour, minute


def get_yes_no(prompt):
    while True:
        answer = input(prompt).strip().lower()
        if answer in ("yes", "no"):
            return answer
        print("Please enter only yes or no.")


def get_integer(prompt, minimum, maximum=None):
    while True:
        try:
            value = int(input(prompt))
        except ValueError:
            print("Please enter a whole number.")
            continue
        if value < minimum:
            print(f"Enter a number of at least {minimum}.")
            continue
        if maximum is not None and value > maximum:
            print(f"Enter a number no higher than {maximum}.")
            continue
        return value


def get_required_text(prompt):
    while True:
        text = input(prompt).strip()
        if text:
            return text
        print("Please enter a value.")


def get_pill_status():
    if not PLANNED_PILLS:
        return "", ""
    print("Planned pills:", ", ".join(PLANNED_PILLS))
    answer = get_yes_no("Did you take all your planned pills? (yes/no): ")
    if answer == "yes":
        taken_pills = PLANNED_PILLS.copy()
    else:
        while True:
            text = input(
                "Which pills did you take? Use commas; leave blank if none: "
            )
            names = [name.strip().lower() for name in text.split(",")
                     if name.strip()]
            planned_names = [pill.lower() for pill in PLANNED_PILLS]
            unknown = [name for name in names if name not in planned_names]
            if unknown:
                print("Unknown names:", ", ".join(unknown))
                print("Use names from the planned list.")
                continue
            taken_pills = [pill for pill in PLANNED_PILLS
                           if pill.lower() in names]
            break
    missing_pills = [pill for pill in PLANNED_PILLS if pill not in taken_pills]
    if missing_pills:
        print("Not recorded as taken:", ", ".join(missing_pills))
        print("For missed doses, follow the instructions for your medicine.")
    else:
        print("All planned pills are recorded as taken.")
    return "; ".join(taken_pills), "; ".join(missing_pills)


def calculate_sleep_minutes(start_hour, start_minute, wake_hour, wake_minute):
    start_total = start_hour * 60 + start_minute
    wake_total = wake_hour * 60 + wake_minute
    duration = wake_total - start_total
    if duration < 0:
        duration += 24 * 60
    return duration


def show_energy_comparison(today=None, entries=None):
    if today is None:
        today = date.today()
    if entries is None:
        entries = storage.read_entries()

    energy_by_date = {}
    for row in entries:
        try:
            saved_date = date.fromisoformat(row["date"])
            saved_energy = int(row["energy_level"])
        except (ValueError, TypeError, KeyError):
            continue
        if 1 <= saved_energy <= 5:
            energy_by_date[saved_date] = saved_energy

    today_energy = energy_by_date.get(today)
    print("\n--- Energy comparison ---")
    if today_energy is None:
        print("Save today's entry to compare it with previous days.")
        return
    print(f"Today's energy: {today_energy}/5")

    yesterday = today - timedelta(days=1)
    if yesterday in energy_by_date:
        previous = energy_by_date[yesterday]
        print(f"Yesterday: {previous}/5; difference: {today_energy - previous:+d} points")
    else:
        print("No energy entry for yesterday.")

    # Bugun ortalamaya katilmaz; kayit olmayan gunler sifir sayilmaz.
    for days in (7, 30):
        first_date = today - timedelta(days=days)
        values = [energy for saved_date, energy in energy_by_date.items()
                  if first_date <= saved_date < today]
        if not values:
            print(f"No energy entries in the previous {days} days.")
            continue
        average = sum(values) / len(values)
        print(
            f"Previous {days} days: {average:.1f}/5 average "
            f"({len(values)} recorded days); "
            f"today's difference: {today_energy - average:+.1f} points"
        )


def run():
    today = date.today()
    entry_date = today.isoformat()
    entries = storage.read_entries()
    exists = any(row["date"] == entry_date for row in entries)
    if exists:
        answer = get_yes_no(
            "An entry already exists for today. Replace it with a new entry? (yes/no): "
        )
        if answer == "no":
            print("Existing entry kept.")
            return

    while True:
        start_hour, start_minute = get_time("When did you go to sleep? (H:MM): ")
        wake_hour, wake_minute = get_time("When did you wake up? (H:MM): ")
        sleep_minutes = calculate_sleep_minutes(
            start_hour, start_minute, wake_hour, wake_minute
        )
        if sleep_minutes != 0:
            break
        if get_yes_no("Same times mean 0 minutes here. Record 0? (yes/no): ") == "yes":
            break

    print(f"Recorded sleep interval: {sleep_minutes // 60} hours {sleep_minutes % 60} minutes.")
    if sleep_minutes <= 7 * 60:
        print("Recorded interval: 7 hours or less.")
    elif sleep_minutes >= 9 * 60:
        print("Recorded interval: 9 hours or more.")
    else:
        print("Recorded interval: between 7 and 9 hours.")

    energy = get_integer("How was your energy today? (1=low, 5=high): ", 1, 5)
    exercise_done = get_yes_no("Did you exercise today? (yes/no): ")
    exercise_types, exercise_minutes, exercise_intensity = "", 0, ""
    if exercise_done == "yes":
        while True:
            text = input("Which activities? Separate them with commas: ")
            activities = [item.strip() for item in text.split(",") if item.strip()]
            if activities:
                exercise_types = "; ".join(activities)
                break
            print("Enter at least one activity.")
        exercise_minutes = get_integer("Total exercise time in minutes: ", 1, 1440)
        exercise_intensity = get_integer("Overall effort (1=easy, 5=very hard): ", 1, 5)

    print("\nMeals: enter food, 'skipped', or leave blank if not recorded.")
    breakfast = input("Breakfast: ").strip()
    lunch = input("Lunch: ").strip()
    dinner = input("Dinner: ").strip()
    snacks = input("Snacks (blank if not recorded): ").strip()
    pills_taken, pills_missing = get_pill_status()
    note = ""
    if get_yes_no("Would you like to add a daily note? (yes/no): ") == "yes":
        note = get_required_text("Write your note: ")

    entry = {
        "date": entry_date,
        "sleep_start": f"{start_hour:02d}:{start_minute:02d}",
        "wake_up": f"{wake_hour:02d}:{wake_minute:02d}",
        "sleep_duration_minutes": sleep_minutes,
        "energy_level": energy,
        "exercise_done": exercise_done,
        "exercise_types": exercise_types,
        "exercise_minutes": exercise_minutes,
        "exercise_intensity": exercise_intensity,
        "breakfast": breakfast,
        "lunch": lunch,
        "dinner": dinner,
        "snacks": snacks,
        "pills_taken": pills_taken,
        "pills_missing": pills_missing,
        "extra_info": note,
    }
    storage.save_daily_entry(entry, replace_existing=exists)
    print(f"\nDaily entry saved to: {storage.CSV_PATH}")
    show_energy_comparison(today)
