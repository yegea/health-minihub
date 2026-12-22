"""Health Hub: uygulamanin baslangic dosyasi."""

import csv

import devices
import environment_sensor
import health_diary
import pulse_sensor
import reminders
import storage


def show_project_progress():
    """Tamamlanan isleri ve donanimdan uygulamaya gecis sirasini goster."""
    progress = storage.read_project_progress()
    print("\n--- Project progress & hardware steps ---")
    print(f"Last updated: {progress['updated_on']}")
    print(f"Current focus: {progress['current_focus']}")

    print("\nCOMPLETED")
    for milestone in progress["completed"]:
        print(f"- {milestone}")

    print("\nNEXT STEPS IN ORDER")
    for number, stage in enumerate(progress["stages"], start=1):
        print(f"{number}. [{stage['status']}] {stage['title']}")
        print(f"   {stage['detail']}")

    print("\nNEXT ACTION")
    print(progress["next_action"])


def main():
    # import edilen dosyalar kendi baslarina baslamaz; secilen run() cagrilir.
    while True:
        print("\n--- Health Hub ---")
        print("1. Add a daily entry")
        print("2. Compare energy scores")
        print("3. Device center (planned)")
        print("4. Measurement reminders (planned)")
        print("5. Pulse sensor connection (planned)")
        print("6. Project progress & hardware steps")
        print("7. Room temperature & humidity (AHT20 USB)")
        print("0. Exit")

        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                health_diary.run()
            elif choice == "2":
                health_diary.show_energy_comparison()
            elif choice == "3":
                devices.run()
            elif choice == "4":
                reminders.run()
            elif choice == "5":
                pulse_sensor.run()
            elif choice == "6":
                show_project_progress()
            elif choice == "7":
                environment_sensor.run()
            elif choice == "0":
                print("Goodbye.")
                return
            else:
                print("Please choose a listed option.")
        except (OSError, ValueError, csv.Error) as error:
            # Ornegin CSV Excel'de aciksa kaydetme hatasini goster.
            print(f"The operation could not be completed: {error}")


if __name__ == "__main__":
    # main.py dogrudan calistirilinca baslar; import edilince baslamaz.
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nEntry cancelled. Goodbye.")
