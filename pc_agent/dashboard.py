
import asyncio
import csv
import ctypes
import io
import os
import subprocess
import threading
import time
from collections import deque
from datetime import datetime

import psutil
import serial

from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager
)


# ==================================================
# CONFIGURATION
# ==================================================

COM_PORT = "COM4"
BAUD_RATE = 115200

SEND_INTERVAL = 1.0
SYSTEM_INTERVAL = 2.0
GPU_INTERVAL = 5.0
MEDIA_INTERVAL = 2.0

PRESENTMON_EXE = (
    r"C:\Users\chitp\Downloads\Programs"
    r"\PresentMon-2.6.1-x64.exe"
)

# FPS is calculated from a rolling window of frame times.
FPS_WINDOW_SECONDS = 1.5

# ==================================================
# GLOBAL STATE
# ==================================================

esp = None

cached_cpu = 0
cached_ram = 0
cached_gpu = 0
cached_temp = 0
cached_vram = 0

last_system_update = 0
last_gpu_update = 0
last_media_update = 0

cached_media = None

presentmon_process = None
presentmon_pid = None
presentmon_thread = None

frame_times = deque(maxlen=300)
frame_lock = threading.Lock()

latest_fps = 0


# ==================================================
# APPLICATIONS NOT TREATED AS GAMES
# ==================================================

EXCLUDED_APPS = {
    "explorer.exe",
    "chrome.exe",
    "msedge.exe",
    "firefox.exe",
    "brave.exe",
    "spotify.exe",
    "vlc.exe",
    "discord.exe",
    "code.exe",
    "python.exe",
    "pythonw.exe",
    "steam.exe",
    "steamwebhelper.exe",
    "epicgameslauncher.exe",
    "applicationframehost.exe",
    "searchhost.exe",
    "textinputhost.exe",
    "taskmgr.exe",
    "powershell.exe",
    "windowsterminal.exe",
    "cmd.exe",
    "dwm.exe",
    "shellexperiencehost.exe",
    "startmenuexperiencehost.exe",
    "systemsettings.exe"
}


# ==================================================
# ESP32 CONNECTION
# ==================================================

def connect_esp32():
    try:
        connection = serial.Serial(
            COM_PORT,
            BAUD_RATE,
            timeout=0.2,
            write_timeout=1
        )

        time.sleep(2)

        print(f"[OK] ESP32 connected: {COM_PORT}")
        return connection

    except serial.SerialException as error:
        print(f"[SERIAL ERROR] {error}")
        return None


# ==================================================
# CPU AND RAM
# ==================================================

def update_system_stats():
    global cached_cpu, cached_ram
    global last_system_update

    now = time.monotonic()

    if now - last_system_update < SYSTEM_INTERVAL:
        return

    cached_cpu = round(psutil.cpu_percent(interval=None))
    cached_ram = round(psutil.virtual_memory().percent)

    last_system_update = now


# ==================================================
# NVIDIA GPU
# ==================================================

def update_gpu_stats():
    global cached_gpu, cached_temp, cached_vram
    global last_gpu_update

    now = time.monotonic()

    if now - last_gpu_update < GPU_INTERVAL:
        return

    last_gpu_update = now

    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,temperature.gpu,"
                "memory.used,memory.total",
                "--format=csv,noheader,nounits"
            ],
            capture_output=True,
            text=True,
            timeout=2,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        if result.returncode != 0:
            return

        values = result.stdout.strip().split(",")

        if len(values) >= 4:
            cached_gpu = round(float(values[0].strip()))
            cached_temp = round(float(values[1].strip()))

            used = float(values[2].strip())
            total = float(values[3].strip())

            if total > 0:
                cached_vram = round(used * 100 / total)

    except Exception as error:
        print(f"[GPU WARNING] {error}")


# ==================================================
# FOREGROUND PROCESS
# ==================================================

def get_foreground_process():
    try:
        user32 = ctypes.windll.user32

        hwnd = user32.GetForegroundWindow()

        if not hwnd:
            return None, ""

        pid = ctypes.c_ulong()

        user32.GetWindowThreadProcessId(
            hwnd,
            ctypes.byref(pid)
        )

        process = psutil.Process(pid.value)

        return pid.value, process.name()

    except Exception:
        return None, ""


def is_game_candidate(process_name):
    if not process_name:
        return False

    return process_name.lower() not in EXCLUDED_APPS


# ==================================================
# PRESENTMON MANAGEMENT
# ==================================================

def stop_presentmon():
    global presentmon_process
    global presentmon_pid
    global presentmon_thread
    global latest_fps

    if presentmon_process is not None:
        try:
            if presentmon_process.poll() is None:
                presentmon_process.terminate()

                try:
                    presentmon_process.wait(timeout=1.5)
                except subprocess.TimeoutExpired:
                    presentmon_process.kill()

        except Exception:
            pass

    presentmon_process = None
    presentmon_pid = None
    presentmon_thread = None

    with frame_lock:
        frame_times.clear()

    latest_fps = 0


def read_presentmon_output(process):
    global latest_fps

    try:
        reader = csv.reader(process.stdout)

        header = None

        # Wait for the CSV header.
        for row in reader:
            if "MsBetweenPresents" in row:
                header = row
                break

        if header is None:
            return

        column_index = header.index("MsBetweenPresents")

        for row in reader:
            if process.poll() is not None:
                break

            if len(row) <= column_index:
                continue

            try:
                frame_ms = float(row[column_index].strip())

                if frame_ms <= 0 or frame_ms > 1000:
                    continue

                with frame_lock:
                    frame_times.append(
                        (time.monotonic(), frame_ms)
                    )

            except (ValueError, IndexError):
                continue

    except Exception as error:
        print(f"[PRESENTMON WARNING] {error}")


def start_presentmon(pid):
    global presentmon_process
    global presentmon_pid
    global presentmon_thread

    if not os.path.isfile(PRESENTMON_EXE):
        print("[ERROR] PresentMon executable not found.")
        return

    try:
        command = [
            PRESENTMON_EXE,
            "--process_id", str(pid),
            "--output_stdout",
            "--no_console_stats",
            "--no_track_input",
            "--terminate_on_proc_exit"
        ]

        presentmon_process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8-sig",
            errors="replace",
            bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        presentmon_pid = pid

        presentmon_thread = threading.Thread(
            target=read_presentmon_output,
            args=(presentmon_process,),
            daemon=True
        )

        presentmon_thread.start()

        print(f"[PRESENTMON] Capturing process ID {pid}")

    except Exception as error:
        print(f"[PRESENTMON ERROR] {error}")
        stop_presentmon()


def update_presentmon():
    global latest_fps

    pid, process_name = get_foreground_process()

    if not is_game_candidate(process_name) or pid is None:
        if presentmon_process is not None:
            stop_presentmon()

        return "", 0

    if pid != presentmon_pid:
        stop_presentmon()
        start_presentmon(pid)

    now = time.monotonic()

    with frame_lock:
        while frame_times:
            if now - frame_times[0][0] > FPS_WINDOW_SECONDS:
                frame_times.popleft()
            else:
                break

        if frame_times:
            total_ms = sum(item[1] for item in frame_times)

            if total_ms > 0:
                latest_fps = round(
                    len(frame_times) * 1000 / total_ms
                )
        else:
            latest_fps = 0

    return process_name.replace(".exe", ""), latest_fps


# ==================================================
# WINDOWS MEDIA API
# ==================================================

def timespan_to_seconds(value):
    if value is None:
        return 0

    # Python WinRT commonly projects TimeSpan as timedelta.
    if hasattr(value, "total_seconds"):
        return max(0, int(value.total_seconds()))

    # Fallback: raw Windows TimeSpan ticks.
    if hasattr(value, "duration"):
        return max(
            0,
            int(value.duration / 10_000_000)
        )

    return 0


async def get_media_info():
    try:
        manager = (
            await GlobalSystemMediaTransportControlsSessionManager
            .request_async()
        )

        session = manager.get_current_session()

        if session is None:
            return None

        properties = await session.try_get_media_properties_async()

        timeline = session.get_timeline_properties()

        position = timespan_to_seconds(timeline.position)
        start = timespan_to_seconds(timeline.start_time)
        end = timespan_to_seconds(timeline.end_time)

        duration = max(0, end - start)

        return {
            "title": properties.title or "Unknown Title",
            "artist": properties.artist or "Unknown Artist",
            "app": (
                session.source_app_user_model_id or "Media"
            ).split("!")[-1],
            "position": position,
            "duration": duration
        }

    except Exception as error:
        print(f"[MEDIA WARNING] {error}")
        return None


async def update_media():
    global cached_media, last_media_update

    now = time.monotonic()

    if now - last_media_update >= MEDIA_INTERVAL:
        cached_media = await get_media_info()
        last_media_update = now

    return cached_media


# ==================================================
# FORMATTING
# ==================================================

def format_seconds(seconds):
    seconds = max(0, int(seconds))

    minutes = seconds // 60
    remaining = seconds % 60

    return f"{minutes:02d}:{remaining:02d}"


def clean_field(value):
    # Keep the serial pipe-delimited protocol safe.
    return str(value).replace("|", " ").replace("\n", " ").replace("\r", " ")


# ==================================================
# SERIAL PACKET
# ==================================================

def create_packet(
    cpu,
    ram,
    gpu,
    temperature,
    vram,
    fps,
    mode,
    media,
    game
):
    now = datetime.now()

    date = now.strftime("%d-%m-%Y")
    clock = now.strftime("%H:%M:%S")

    if media:
        title = clean_field(media["title"])
        artist = clean_field(media["artist"])
        app = clean_field(media["app"])

        position = format_seconds(media["position"])
        duration = format_seconds(media["duration"])

    else:
        title = ""
        artist = ""
        app = ""
        position = "00:00"
        duration = "00:00"

    packet = [
        str(cpu),
        str(ram),
        str(gpu),
        str(temperature),
        str(vram),
        str(fps),
        date,
        clock,
        mode,
        title,
        artist,
        app,
        position,
        duration,
        clean_field(game)
    ]

    return "|".join(packet) + "\n"


# ==================================================
# MAIN
# ==================================================

async def main():
    global esp

    print("=" * 48)
    print("       ESP32 LAPTOP MONITOR")
    print("=" * 48)

    if not os.path.isfile(PRESENTMON_EXE):
        print("[WARNING] PresentMon executable not found:")
        print(PRESENTMON_EXE)
        print("[WARNING] FPS monitoring will not work.")

    esp = connect_esp32()

    if esp is None:
        return

    psutil.cpu_percent(interval=None)

    print("[OK] Monitoring started.")
    print("[INFO] OLED screen duration: 5 seconds")
    print("[INFO] Press CTRL+C to exit.")

    try:
        while True:
            update_system_stats()
            update_gpu_stats()

            media = await update_media()

            game, fps = update_presentmon()

            if media and game:
                mode = "BOTH"
            elif media:
                mode = "MEDIA"
            elif game:
                mode = "GAME"
            else:
                mode = "IDLE"

            packet = create_packet(
                cached_cpu,
                cached_ram,
                cached_gpu,
                cached_temp,
                cached_vram,
                fps,
                mode,
                media,
                game
            )

            try:
                esp.write(packet.encode("utf-8"))
            except serial.SerialException as error:
                print(f"[SERIAL ERROR] {error}")
                break

            print(
                f"[{mode}] "
                f"CPU:{cached_cpu}% "
                f"RAM:{cached_ram}% "
                f"GPU:{cached_gpu}% "
                f"TEMP:{cached_temp}C "
                f"VRAM:{cached_vram}% "
                f"FPS:{fps}"
            )

            if media:
                print(
                    "MEDIA:",
                    media["title"],
                    "-",
                    media["artist"],
                    format_seconds(media["position"]),
                    "/",
                    format_seconds(media["duration"])
                )

            if game:
                print("GAME:", game)

            await asyncio.sleep(SEND_INTERVAL)

    except KeyboardInterrupt:
        print("\n[INFO] Dashboard stopped.")

    finally:
        stop_presentmon()

        if esp is not None and esp.is_open:
            esp.close()

        print("[INFO] Connections closed.")


if __name__ == "__main__":
    asyncio.run(main())
