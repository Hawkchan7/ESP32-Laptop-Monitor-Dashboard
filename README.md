# ESP32 Laptop Monitor Dashboard

A real-time laptop monitoring dashboard using an **ESP32 and a 0.96-inch OLED display**. It displays CPU, RAM, GPU, temperature, VRAM, date, time, media information and gaming statistics.

## Features

- Live CPU and RAM usage
- NVIDIA GPU utilization and temperature
- VRAM utilization
- Current date and time
- Media title, artist and playback information
- Animated vinyl-style media screen
- Gaming information and approximate FPS
- Automatic screen rotation
- Python-to-ESP32 serial communication

## Hardware Requirements

| Component | Requirement |
|---|---|
| Microcontroller | ESP32 DevKit |
| Display | 0.96-inch 128×64 I2C OLED |
| OLED controller | SSD1306 |
| USB cable | Data-capable USB cable |
| Computer | Windows 10/11 |
| GPU | NVIDIA GPU for GPU statistics |

## Software Requirements

- Python 3.10 or newer
- Arduino IDE
- Visual Studio Code (recommended)
- Git
- NVIDIA drivers and `nvidia-smi` for NVIDIA GPU monitoring
- PresentMon for FPS monitoring

## 1. Clone the Repository

Open **Command Prompt**, PowerShell or the VS Code terminal.

Run:

```bash
git clone https://github.com/Hawkchan7/ESP32-Laptop-Monitor-Dashboard.git
```

Enter the project directory:

```bash
cd ESP32-Laptop-Monitor-Dashboard
```

Open the project in VS Code:

```bash
code .
```

## 2. Set Up Python

Check whether Python is installed:

```bash
python --version
```

If Python is not installed, install it from [python.org](https://www.python.org/downloads/).

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install the project dependencies:

```bash
pip install -r pc_agent/requirements.txt
```

## 3. Connect the OLED to ESP32

Connect the OLED display using the following wiring:

| OLED Pin | ESP32 Pin |
|---|---|
| VCC | 3.3V |
| GND | GND |
| SDA | GPIO 21 |
| SCL | GPIO 22 |

Make sure the connections are secure before powering the board.

## 4. Set Up Arduino IDE

1. Install [Arduino IDE](https://www.arduino.cc/en/software).
2. Open Arduino IDE.
3. Install ESP32 board support through Boards Manager.
4. Search for and install **esp32 by Espressif Systems**.
5. Install the following libraries through Library Manager:
   - Adafruit GFX Library
   - Adafruit SSD1306

## 5. Upload ESP32 Firmware

Open:

```text
firmware/esp32_dashboard/esp32_dashboard.ino
```

In Arduino IDE:

1. Select your ESP32 board.
2. Select the correct COM port.
3. Connect the ESP32 using USB.
4. Click Verify.
5. Click Upload.

The OLED should start displaying the dashboard once it receives valid data from the Python application.

## 6. Configure the Python Application

Open:

```text
pc_agent/dashboard.py
```

Check the serial port configuration:

```python
COM_PORT = "COM4"
```

Change `COM4` to the COM port assigned to your ESP32 if necessary.

Check the PresentMon executable path in the same file and update `PRESENTMON_EXE` to the location of your local PresentMon executable.

You can find the ESP32 COM port in:

**Windows Device Manager → Ports (COM & LPT)**

Download PresentMon from its official [GitHub releases](https://github.com/GameTechDev/PresentMon/releases) if you want FPS monitoring.

## 7. Run the Dashboard

Make sure:

- ESP32 is connected to the laptop.
- Correct COM port is configured.
- Arduino Serial Monitor is closed.
- Python virtual environment is activated.

From the project root directory, run:

```bash
python pc_agent/dashboard.py
```

The Python application will collect system statistics and transmit them to the ESP32 through USB serial communication.

## 8. Troubleshooting

| Problem | Possible Solution |
|---|---|
| OLED is blank | Check wiring, power and I2C address |
| COM port not found | Check Device Manager and USB cable |
| Access denied on COM port | Close Arduino Serial Monitor and other serial applications |
| GPU shows N/A | Check NVIDIA drivers and `nvidia-smi` |
| FPS shows N/A | Check PresentMon path and permissions |
| Python module missing | Activate `.venv` and reinstall requirements |
| OLED displays corrupted text | Check serial baud rate and packet format |

For more help, see [Troubleshooting Guide](docs/troubleshooting.md).

## Project Structure

```text
ESP32-Laptop-Monitor-Dashboard/
│
├── assets/
│   ├── project-overview.png
│   └── wiring.png
│
├── docs/
│   ├── protocol.md
│   └── troubleshooting.md
│
├── firmware/
│   └── esp32_dashboard/
│       └── esp32_dashboard.ino
│
├── pc_agent/
│   ├── dashboard.py
│   └── requirements.txt
│
├── tests/
│   └── test_protocol.py
│
├── .gitignore
├── LICENSE
└── README.md
```

## Communication Protocol

The Python application communicates with the ESP32 using USB serial communication at **115200 baud**.

The dashboard uses a 15-field pipe-separated packet.

See [Serial Communication Protocol](docs/protocol.md) for the complete specification.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
