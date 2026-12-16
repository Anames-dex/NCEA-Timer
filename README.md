# NCEA Timer

A lightweight, fullscreen exam and assessment countdown timer built for **NCEA** sessions. Designed for clear room-wide visibility with high-contrast black-on-yellow defaults, a 3-hour standard exam duration, and flexible scheduled announcements.

## Features

- **NCEA-Ready Defaults**: Starts at `03:00:00` with high-contrast black text (`#000000`) on a yellow background (`#FFFF00`).
- **Fullscreen Setup & Display**: Both the setup screen and countdown view launch in fullscreen and auto-scale across screen resolutions and DPI settings.
- **4-Phase Scheduled Messages**: Display announcements at any valid time:
  - **Before start** — shown while waiting to start the timer
  - **Remaining** — triggered at a specific remaining time during the countdown
  - **Elapsed** — triggered at a specific elapsed time after starting
  - **After finish** — shown after the countdown reaches `00:00:00`
- **Non-Overlapping Message Stack**: Multiple simultaneous messages stack cleanly above the countdown without overlapping each other or the timer.
- **Distraction-Free Alerts**: Inline validation in setup (no error popups) and an on-screen finish message (no blocking "Time's up" dialog), with a toggleable alarm sound.
- **Live System Clock**: Displays current local time (`HH:MM`) beneath the countdown.
- **Customizable Appearance**: Adjust font size (`12–500`), text colour, and background colour with live previews.

## Download

Pre-built binaries are available on the [Releases](https://github.com/Anames-dex/NCEA-Timer/releases) page:

- **Windows 10 / 11 (`x86_64`)** *(Primary target)*: `NCEA-Timer-windows-x86_64.exe`
- **Debian / Ubuntu Linux (`x86_64`)**: `NCEA-Timer-linux-x86_64`
- **Arch Linux (`x86_64`)**: `NCEA-Timer-archlinux-x86_64`
- **macOS (`arm64` / Apple Silicon)**: `NCEA-Timer-macos-arm64.zip`

## Running from Source

Requires **Python 3.10+** with Tkinter.

### Install Tkinter (Linux only, if not already installed)
- **Debian / Ubuntu**:
  ```bash
  sudo apt update && sudo apt install python3-tk
  ```
- **Arch Linux**:
  ```bash
  sudo pacman -S tk
  ```

### Run
```bash
git clone https://github.com/Anames-dex/NCEA-Timer.git
cd NCEA-Timer
python Timer.py
```

### Build a Standalone Executable Locally
```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name NCEA-Timer Timer.py
```

## Keyboard Shortcuts

| Screen | Key | Action |
|---|---|---|
| Setup | `F11` | Toggle fullscreen |
| Setup | `Esc` | Exit fullscreen |
| Timer | `Space` | Start / Pause countdown |
| Timer | `Esc` | Return to setup |

## License

This project is licensed under the [MIT License](LICENSE).
