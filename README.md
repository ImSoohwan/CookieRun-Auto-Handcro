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
- will be updated soon

## Requirements
- Python 3.10+
- Windows (for full input blocking support)
- PyAutoGUI, Tkinter, PIL

---

# 쿠키런 손크로 자동화 (Cookie Run Hand-Crow Automation)

PyAutoGUI를 사용한 마우스 클릭 자동화와 Tkinter 기반의 직관적인 GUI를 통해 쿠키런 킹덤의 손크로 파밍을 자동화하는 도구입니다. `settings.txt` 파일을 통해 쉽게 설정할 수 있으며, 단일 실행 파일(.exe)로 패키징할 수 있습니다.

## 주요 기능 (Features)
- 클릭 위치를 쉽게 설정할 수 있는 GUI 제공
- 실시간 마우스 위치 추적
- 사용자 입력 차단 옵션 (Windows 전용)
- 카운트다운 기반 반복 작업 자동화
- 동작 상태를 확인할 수 있는 로그 기능

