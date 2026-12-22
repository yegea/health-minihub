# Health Diary CLI

Run `py diary/main.py` from the repository folder. This is the earlier Python
application for recording a daily entry and comparing energy scores with
yesterday and the preceding 7 and 30 days.

- Menu **1** records sleep, energy, exercise, meals, medication entries, and notes.
- Menu **2** shows energy comparisons when data is available.
- Menu **6** shows the development progress.
- Menu **7** belongs to the standalone AHT20 example. It uses
  [aht20_usb.ino](firmware/aht20_usb/aht20_usb.ino) and the companion
  [requirements.txt](requirements.txt). For the combined AHT20 + SEN0518
  firmware, use the [root logger](../sensor_logger.py).
- Device management, reminders, and integrated pulse reading are placeholders.

The diary creates `health_diary.csv` next to the script when you save your first
entry and writes the column headers automatically. Daily entries work without a
serial connection. The medication list contains example names you can edit
locally. Generated CSV files are excluded from the repository.

