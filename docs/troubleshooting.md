# Troubleshooting

## OLED stays blank

- Confirm the display is SSD1306-compatible and 128×64.
- Confirm SDA → GPIO21, SCL → GPIO22, VCC → 3V3, GND → GND.
- Run an I²C scanner. This project defaults to address `0x3C`.
- If your module uses `0x3D`, change `OLED_ADDR` in the sketch.
- Check that Adafruit SSD1306 and Adafruit GFX are installed.

## Python says the COM port is busy

Close Arduino Serial Monitor, Serial Plotter, PuTTY, or any other program using the ESP32 port. Then rerun the Python agent.

## COM port not found

Open Windows Device Manager → Ports (COM & LPT), identify the ESP32 port, and pass it using `--port`, for example `--port COM4`.

## GPU values show N/A

Run `nvidia-smi` in PowerShell. If Windows cannot find it, check NVIDIA driver installation. CPU and RAM data should still work.

## FPS shows N/A

FPS is optional. Check that:
1. PresentMon executable path is correct.
2. Your PresentMon build supports `--output_stdout` and `--no_console_stats`.
3. The CSV output contains a process ID and a frame-time column.
4. Windows permissions allow frame telemetry.

PresentMon versions may have different command-line options and CSV schemas. This repository's reader is best-effort, not a guarantee for every version. Start without `--presentmon` if it causes issues.

## OLED displays corrupted values

- Keep the serial baud rate at 115200 on both sides.
- Do not open Serial Monitor while Python is running.
- Make sure the Python and Arduino CSV field order matches `docs/protocol.md`.
