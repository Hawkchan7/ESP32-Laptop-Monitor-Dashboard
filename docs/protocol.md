# Serial data protocol

The PC agent sends UTF-8 CSV records terminated by `\n` at 115200 baud.

| Field | Meaning | Unit / unavailable value |
|---|---|---|
| CPU | Total CPU utilization | Percent |
| RAM | Physical memory utilization | Percent |
| GPU | First NVIDIA GPU utilization | Percent; `-1` if unavailable |
| TEMP | GPU temperature | °C; `-1` if unavailable |
| VRAM_USED | Used GPU memory | MB; `-1` if unavailable |
| VRAM_TOTAL | Total GPU memory | MB; `-1` if unavailable |
| FPS | Approximate foreground-app FPS | FPS; `-1` if unavailable |
| APP | Foreground process name | Text, commas replaced |
| DATE | Local date | `DD-MM-YYYY` |
| TIME | Local time | `HH:MM:SS` |

Example:

```text
18.0,62.4,35.0,54.0,2048,8192,120.0,game.exe,29-12-2026,14:25:30
```

The ESP32 parser expects exactly ten fields. If you change field order or count, update both `dashboard.py` and `esp32_dashboard.ino`.
