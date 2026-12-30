# \# ESP32 Laptop Monitoring Dashboard

# 

# A real-time laptop monitoring dashboard built using an ESP32 and a 0.96-inch OLED display. It displays Windows system statistics, GPU information, date and time, media playback information, and gaming performance.

# 

# \## Features

# 

# \- Real-time CPU utilization

# \- RAM usage monitoring

# \- NVIDIA GPU utilization

# \- GPU temperature and VRAM usage

# \- Media player information

# \- Animated vinyl record on the media screen

# \- Gaming mode with FPS monitoring using PresentMon

# \- Date and time display

# \- Automatic OLED screen rotation

# \- Wireless-looking compact hardware dashboard using USB serial communication

# 

# \## Hardware Requirements

# 

# \- ESP32 DevKit V1

# \- 0.96-inch 128×64 SSD1306 I2C OLED

# \- USB cable

# \- Windows 11 PC

# \- NVIDIA GPU for NVIDIA-specific statistics

# 

# \## Wiring

# 

# | OLED | ESP32 |

# |---|---|

# | VCC | 3.3V |

# | GND | GND |

# | SDA | GPIO 21 |

# | SCL | GPIO 22 |

# 

# OLED I2C address: `0x3C`

# 

# \## Software Requirements

# 

# \- Python 3

# \- Arduino IDE

# \- ESP32 board package

# \- Adafruit GFX Library

# \- Adafruit SSD1306 Library

# \- NVIDIA drivers and NVIDIA-SMI

# \- PresentMon 2.6.1 for FPS monitoring

# 

# \## Installation

# 

# \### 1. Clone the repository

# 

# ```bash

# git clone https://github.com/Hawkchan7/ESP32-Laptop-Monitor.git

# cd ESP32-Laptop-Monitor

# ```

# 

# \### 2. Install Python dependencies

# 

# ```bash

# python -m venv .venv

# ```

# 

# Windows PowerShell:

# 

# ```powershell

# .\\.venv\\Scripts\\Activate.ps1

# pip install -r requirements.txt

# ```

# 

# \### 3. Configure the ESP32

# 

# 1\. Open the Arduino sketch.

# 2\. Install Adafruit GFX and Adafruit SSD1306 libraries.

# 3\. Select your ESP32 board and COM port.

# 4\. Upload the firmware.

# 

# \### 4. Configure the Python application

# 

# Open `pc\_agent/dashboard.py` and configure the serial COM port and PresentMon executable path to match your computer.

# 

# \### 5. Start monitoring

# 

# ```powershell

# python pc\_agent/dashboard.py

# ```

# 

# Close Arduino Serial Monitor before starting the Python application.

# 

# \## Communication Protocol

# 

# The PC monitoring application sends telemetry to the ESP32 using a serial connection.

# 

# The packet contains 15 pipe-separated fields:

# 

# `CPU|RAM|GPU|TEMP|VRAM|FPS|DATE|TIME|MODE|TITLE|ARTIST|APP|POS|DUR|GAME`

# 

# Communication baud rate: `115200`

# 

# \## Project Architecture

# 

# \*\*Windows PC → Python Monitoring Application → USB Serial → ESP32 → OLED Display\*\*

# 

# Python collects and processes the system information. The ESP32 receives the telemetry and manages the OLED screen rotation and vinyl animation.

# 

# \## Screens

# 

# 1\. System Monitor

# 2\. Date and Time

# 3\. Media Player

# 4\. Gaming Monitor

# 

# Each screen is displayed for approximately five seconds.

# 

# \## Future Improvements

# 

# \- Bluetooth telemetry

# \- Custom OLED themes

# \- Additional GPU support

# \- Configurable screen rotation

# \- Improved FPS tracking

# \- User-configurable monitoring intervals

# 

# \## Author

# 

# \*\*Hawkchan7\*\*

# 

# GitHub: https://github.com/Hawkchan7

# 

# \## License

# 

# This project is licensed under the MIT License. See `LICENSE` for details.

