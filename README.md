# Hikvision CCTV Viewer (Python + PySide6 + HCNetSDK)

Desktop CCTV Video Management System (VMS) for Hikvision **NVR / DVR** and **IP Cameras (IPC)** built with **Python**, **PySide6**, and native **Hikvision HCNetSDK (`HCNetSDK.dll` / `PlayCtrl.dll`)** via `ctypes` + Windows HWND hardware-accelerated rendering.

## Features

- **NVR / DVR & IP Camera Support**: Auto-discovers both analog and digital/IP channels upon login (`NET_DVR_Login_V40`).
- **Multi-Camera Live View**: `1x1`, `2x2`, `3x3`, and `4x4` grid layouts, Main/Sub stream selection, double-click to maximize/restore, native HWND rendering for low CPU usage.
- **Snapshot & Recording**: Instant JPEG snapshot (`NET_DVR_CaptureJPEGPicture` / `NET_DVR_CapturePicture`) and live `.mp4` recording (`NET_DVR_SaveRealData`).
- **PTZ Control**: 8-directional Pan/Tilt, Zoom/Focus/Iris, adjustable speed (1–7), and Presets (Go / Set / Clear).
- **Playback & Download**: Search recorded footage by date/time range (`NET_DVR_FindFile_V40`), play by file or time range (`NET_DVR_PlayBackByTime_V40`), Pause/Resume/Slow/Normal/Fast/Frame Step/Seek, and download `.mp4` clips (`NET_DVR_GetFileByTime_V40`).

## Prerequisites

- **Windows 64-bit** with **Python 3.10+ (64-bit)**
- **Hikvision Device Network SDK (Win64)**: Place the SDK `lib/` folder (containing `HCNetSDK.dll`, `HCCore.dll`, `PlayCtrl.dll`, `HCNetSDKCom/`, etc.) in the project root directory.

## Setup & Run

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
python -m hik_viewer.main
```

Or double-click `run_viewer.bat` on Windows.

## Project Structure

```text
hik_viewer/
├── sdk/
│   ├── constants.py      # SDK constants & error messages
│   ├── structs.py        # Win64 ctypes.Structure definitions matching HCNetSDK.h
│   └── client.py         # High-level HCNetSDK wrapper
├── ui/
│   ├── styles.py         # Dark VMS QSS stylesheet
│   ├── device_dialog.py  # Add/Edit NVR/IPC dialog
│   ├── video_tile.py     # Native-HWND camera viewport tile
│   ├── ptz_panel.py      # PTZ directional pad, lens & preset controls
│   ├── playback_tab.py   # Playback search, transport controls & MP4 download
│   └── main_window.py    # Main VMS window
├── storage.py            # Local device config & capture folder management
└── main.py               # Application entry point
```

## Security Note

Saved device credentials are stored locally in `hik_viewer/data/devices.json`, which is excluded via `.gitignore` and never committed to Git.
