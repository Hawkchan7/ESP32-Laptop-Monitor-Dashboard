
import asyncio
import subprocess
import time
import datetime
import ctypes
import os

from ctypes import wintypes

import psutil
import serial


# ==========================================
# CONFIGURATION
# ==========================================

COM_PORT = "COM4"       # Change if your ESP32 uses another port
BAUD_RATE = 115200

SEND_INTERVAL = 1.0

# PresentMon will be added after the first test.
PRESENTMON_EXE = None


# ==========================================
# NVIDIA GPU STATISTICS
# ==========================================

def gpu_stats():

    try:
        query = (
            "utilization.gpu,"
            "temperature.gpu,"
            "memory.used,"
            "memory.total"
        )

        output = subprocess.check_output(
            [
                "nvidia-smi",
                f"--query-gpu={query}",
                "--format=csv,noheader,nounits"
            ],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2
        )

        values = [
            float(v.strip())
            for v in output.strip().splitlines()[0].split(",")
        ]

        gpu_usage = values[0]
        temperature = values[1]
        memory_used = values[2]
        memory_total = values[3]

        vram_percent = (
            100 * memory_used / memory_total
            if memory_total else 0
        )

        return gpu_usage, temperature, vram_percent

    except Exception:
        return 0.0, 0.0, 0.0


# ==========================================
# FOREGROUND APPLICATION
# ==========================================

def foreground_process():

    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()

        pid = wintypes.DWORD()

        ctypes.windll.user32.GetWindowThreadProcessId(
            hwnd,
            ctypes.byref(pid)
        )

        if pid.value:
            process = psutil.Process(pid.value)
            return process.name()

    except Exception:
        pass

    return ""


# ==========================================
# CLEAN TEXT FOR SERIAL
# ==========================================

def clean(value, limit=70):

    return (
        str(value or "")
        .replace("|", "/")
        .replace("\n", " ")
        .replace("\r", " ")
    )[:limit]


# ==========================================
# WINDOWS MEDIA INFORMATION
# ==========================================

class MediaReader:

    def __init__(self):

        self.manager = None
        self.checked = 0

    async def read(self):

        try:

            from winsdk.windows.media.control import (
                GlobalSystemMediaTransportControlsSessionManager
                as Manager
            )

            if (
                self.manager is None
                or time.time() - self.checked > 5
            ):

                self.manager = await Manager.request_async()
                self.checked = time.time()

            sessions = self.manager.get_sessions()

            for session in sessions:

                playback = session.get_playback_info()

                status = str(
                    playback.playback_status
                ).lower()

                if "playing" not in status:
                    continue

                properties = (
                    await session.try_get_media_properties_async()
                )

                timeline = session.get_timeline_properties()

                title = properties.title or "Unknown title"
                artist = properties.artist or ""

                app = (
                    session.source_app_user_model_id
                    or "Media"
                ).split("!")[-1]

                position = int(
                    timeline.position.total_seconds()
                )

                duration = int(
                    timeline.end_time.total_seconds()
                )

                return {
                    "playing": True,
                    "title": title,
                    "artist": artist,
                    "app": app,
                    "pos": position,
                    "dur": duration
                }

        except Exception as error:

            # Media API errors should not stop system monitoring.
            pass

        return {
            "playing": False,
            "title": "",
            "artist": "",
            "app": "",
            "pos": 0,
            "dur": 0
        }


# ==========================================
# FPS PLACEHOLDER
# ==========================================

def get_fps():

    # FPS integration will be added after confirming
    # your PresentMon version and executable location.

    return 0.0


# ==========================================
# MAIN PROGRAM
# ==========================================

async def main():

    print("\nESP32 LAPTOP MONITOR")
    print("====================")

    print(f"Connecting to {COM_PORT}...")

    try:

        port = serial.Serial(
            COM_PORT,
            BAUD_RATE,
            timeout=1
        )

    except serial.SerialException as error:

        print(f"\nCannot open {COM_PORT}: {error}")

        print(
            "Check Device Manager > Ports "
            "and close Arduino Serial Monitor."
        )

        return

    media_reader = MediaReader()

    print("ESP32 connected successfully!")
    print("Monitoring started.")
    print("Press CTRL+C to stop.\n")

    try:

        while True:

            # CPU and RAM
            cpu = psutil.cpu_percent(interval=0.2)

            ram = psutil.virtual_memory().percent

            # NVIDIA GPU
            gpu, temperature, vram = gpu_stats()

            # Media metadata
            media = await media_reader.read()

            # Foreground process
            process = foreground_process()

            ignored_apps = (
                "chrome",
                "msedge",
                "firefox",
                "brave",
                "spotify",
                "vlc",
                "explorer",
                "discord",
                "steamwebhelper",
                "python.exe",
                "code.exe"
            )

            game_active = bool(
                process
                and not any(
                    app in process.lower()
                    for app in ignored_apps
                )
            )

            # Determine display mode
            if media["playing"] and game_active:

                mode = "BOTH"

            elif media["playing"]:

                mode = "MEDIA"

            elif game_active:

                mode = "GAME"

            else:

                mode = "IDLE"

            # Current date and time
            now = datetime.datetime.now()

            game_name = (
                os.path.splitext(process)[0]
                if game_active else ""
            )

            # Serial packet: exactly 15 fields
            packet = [

                f"{cpu:.1f}",
                f"{ram:.1f}",
                f"{gpu:.1f}",
                f"{temperature:.1f}",
                f"{vram:.1f}",

                f"{get_fps():.1f}",

                now.strftime("%d-%m-%Y"),
                now.strftime("%H:%M:%S"),

                mode,

                clean(media["title"]),
                clean(media["artist"]),
                clean(media["app"]),

                str(media["pos"]),
                str(media["dur"]),

                clean(game_name)

            ]

            serial_data = "|".join(packet) + "\n"

            port.write(
                serial_data.encode(
                    "utf-8",
                    errors="replace"
                )
            )

            print(
                f"\r{mode:5} | "
                f"CPU {cpu:4.0f}% | "
                f"RAM {ram:4.0f}% | "
                f"GPU {gpu:4.0f}% | "
                f"{process[:20]:20}",
                end=""
            )

            await asyncio.sleep(
                max(0, SEND_INTERVAL - 0.2)
            )

    except KeyboardInterrupt:

        print("\nMonitoring stopped.")

    finally:

        port.close()

        print("Serial port closed.")


if __name__ == "__main__":

    asyncio.run(main())
