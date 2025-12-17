# Cookie Run Hand-Crow Automation

A GUI-based automation tool for Cookie Run Kingdom's hand-crow farming, using PyAutoGUI for mouse clicks and Tkinter for an intuitive interface. Easily configurable via settings.txt and packaged as a standalone .exe.

## Features
- GUI for easy configuration of click positions
- Real-time mouse position tracking
- Input blocking option (Windows only)
- Automated repetitive tasks with countdown
- Logging for monitoring

## Installation
1. Clone the repository: `git clone <repo-url>`
2. Install dependencies: `pip install -r requirements.txt`
3. Run the script: `python main.py`

## Packaging to .exe
- Install PyInstaller: `pip install pyinstaller`
- Build: `pyinstaller --onefile --noconsole --icon=app_logo.png main.py`
- Output: `dist/main.exe`

## Usage
- Edit `settings.txt` for button positions and duration.
- Launch the GUI and start the macro.
- Use the help button for detailed instructions.

## Requirements
- Python 3.10+
- Windows (for full input blocking support)
- PyAutoGUI, Tkinter, PIL

## License
[Add your license here]