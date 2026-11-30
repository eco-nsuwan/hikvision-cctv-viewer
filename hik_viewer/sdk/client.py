"""High-level Python wrapper around Hikvision HCNetSDK.dll (Win64)."""

from __future__ import annotations

import ctypes
import os
import time
from ctypes import byref, c_char_p, c_int, c_long, c_uint32, c_void_p, pointer, sizeof
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .constants import (
    JPEG_MODE,
    LINK_TCP,
    NET_DVR_FILE_NOFIND,
    NET_DVR_FILE_SUCCESS,
    NET_DVR_ISFINDING,
    NET_DVR_NOMOREFILE,
    NET_DVR_PLAYGETPOS,
    NET_DVR_PLAYSETPOS,
    NET_DVR_PLAYSTART,
    STREAM_SUB,
    format_sdk_error,
)
from .structs import (
    BOOL,
    DWORD,
    HWND,
    LONG,
    NET_DVR_DEVICEINFO_V40,
    NET_DVR_FILECOND_V40,
    NET_DVR_FINDDATA_V40,
    NET_DVR_JPEGPARA,
    NET_DVR_PLAYCOND,
    NET_DVR_PREVIEWINFO,
    NET_DVR_TIME,
    NET_DVR_USER_LOGIN_INFO,
    NET_DVR_VOD_PARA,
)


class SDKError(RuntimeError):
    """Raised when an HCNetSDK call fails."""

    def __init__(self, action: str, error_code: int):
        self.action = action
        self.error_code = error_code
        super().__init__(f"{action} failed: {format_sdk_error(error_code)}")


@dataclass
class ChannelInfo:
    channel_no: int
    name: str
    is_digital: bool = False


@dataclass
class DeviceSession:
    user_id: int
    ip: str
    port: int
    username: str
    serial_number: str
    analog_count: int
    ip_count: int
    start_analog_chan: int
    start_ip_chan: int
    channels: List[ChannelInfo] = field(default_factory=list)


@dataclass
class RecordFileInfo:
    file_name: str
    start_time: datetime
    stop_time: datetime
    file_size: int
    file_type: int
    locked: bool


def _to_dvr_time(dt: datetime) -> NET_DVR_TIME:
    return NET_DVR_TIME(
        dwYear=dt.year,
        dwMonth=dt.month,
        dwDay=dt.day,
        dwHour=dt.hour,
        dwMinute=dt.minute,
        dwSecond=dt.second,
    )


def _from_dvr_time(t: NET_DVR_TIME) -> datetime:
    try:
        return datetime(
            int(t.dwYear),
            max(1, min(12, int(t.dwMonth))),
            max(1, min(31, int(t.dwDay))),
            max(0, min(23, int(t.dwHour))),
            max(0, min(59, int(t.dwMinute))),
            max(0, min(59, int(t.dwSecond))),
        )
    except ValueError:
        return datetime(1970, 1, 1)


def _encode_path(path: str | Path) -> bytes:
    """Encode local Windows file path for HCNetSDK char* APIs."""
    return str(Path(path).resolve()).encode("mbcs", errors="replace")


class HCNetSDKClient:
    """Manages HCNetSDK.dll lifecycle and provides Pythonic methods."""

    def __init__(self, lib_dir: Optional[str | Path] = None):
        if lib_dir is None:
            # Default: <workspace_root>/lib
            lib_dir = Path(__file__).resolve().parents[2] / "lib"
        self.lib_dir = Path(lib_dir).resolve()
        self._dll: Optional[ctypes.WinDLL] = None
        self._dll_dir_handles = []
        self._initialized = False

    @property
    def dll(self) -> ctypes.WinDLL:
        if self._dll is None:
            raise RuntimeError("HCNetSDK is not initialized. Call init() first.")
        return self._dll

    def init(self) -> None:
        if self._initialized:
            return

        dll_path = self.lib_dir / "HCNetSDK.dll"
        if not dll_path.exists():
            raise FileNotFoundError(f"HCNetSDK.dll not found at {dll_path}")

        com_dir = self.lib_dir / "HCNetSDKCom"
        # Register DLL search directories for Windows Python 3.8+
        if hasattr(os, "add_dll_directory"):
            self._dll_dir_handles.append(os.add_dll_directory(str(self.lib_dir)))
            if com_dir.exists():
                self._dll_dir_handles.append(os.add_dll_directory(str(com_dir)))

        # Also prepend to PATH so HCNetSDK internal LoadLibrary calls find PlayCtrl/HCNetSDKCom
        path_entries = [str(self.lib_dir)]
        if com_dir.exists():
            path_entries.append(str(com_dir))
        os.environ["PATH"] = ";".join(path_entries) + ";" + os.environ.get("PATH", "")

        self._dll = ctypes.WinDLL(str(dll_path))
        self._configure_signatures()

        if not self._dll.NET_DVR_Init():
            err = self.get_last_error()
            raise SDKError("NET_DVR_Init", err)

        self._dll.NET_DVR_SetConnectTime(3000, 1)
        self._dll.NET_DVR_SetReconnect(10000, 1)
        # Prefer JPEG when capturing from live preview
        self._dll.NET_DVR_SetCapturePictureMode(JPEG_MODE)
        self._initialized = True

    def cleanup(self) -> None:
        if self._initialized and self._dll is not None:
            try:
                self._dll.NET_DVR_Cleanup()
            finally:
                self._initialized = False

    def _configure_signatures(self) -> None:
        d = self._dll
        assert d is not None

        d.NET_DVR_Init.argtypes = []
        d.NET_DVR_Init.restype = BOOL

        d.NET_DVR_Cleanup.argtypes = []
        d.NET_DVR_Cleanup.restype = BOOL

        d.NET_DVR_GetSDKVersion.argtypes = []
        d.NET_DVR_GetSDKVersion.restype = DWORD

        d.NET_DVR_GetSDKBuildVersion.argtypes = []
        d.NET_DVR_GetSDKBuildVersion.restype = DWORD

        d.NET_DVR_GetLastError.argtypes = []
        d.NET_DVR_GetLastError.restype = DWORD

        d.NET_DVR_SetConnectTime.argtypes = [DWORD, DWORD]
        d.NET_DVR_SetConnectTime.restype = BOOL

        d.NET_DVR_SetReconnect.argtypes = [DWORD, BOOL]
        d.NET_DVR_SetReconnect.restype = BOOL

        d.NET_DVR_SetCapturePictureMode.argtypes = [DWORD]
        d.NET_DVR_SetCapturePictureMode.restype = BOOL

        d.NET_DVR_Login_V40.argtypes = [
            ctypes.POINTER(NET_DVR_USER_LOGIN_INFO),
            ctypes.POINTER(NET_DVR_DEVICEINFO_V40),
        ]
        d.NET_DVR_Login_V40.restype = LONG

        d.NET_DVR_Logout.argtypes = [LONG]
        d.NET_DVR_Logout.restype = BOOL

        d.NET_DVR_RealPlay_V40.argtypes = [
            LONG,
            ctypes.POINTER(NET_DVR_PREVIEWINFO),
            c_void_p,
            c_void_p,
        ]
        d.NET_DVR_RealPlay_V40.restype = LONG

        d.NET_DVR_StopRealPlay.argtypes = [LONG]
        d.NET_DVR_StopRealPlay.restype = BOOL

        d.NET_DVR_CaptureJPEGPicture.argtypes = [
            LONG,
            LONG,
            ctypes.POINTER(NET_DVR_JPEGPARA),
            c_char_p,
        ]
        d.NET_DVR_CaptureJPEGPicture.restype = BOOL

        d.NET_DVR_CapturePicture.argtypes = [LONG, c_char_p]
        d.NET_DVR_CapturePicture.restype = BOOL

        d.NET_DVR_SaveRealData.argtypes = [LONG, c_char_p]
        d.NET_DVR_SaveRealData.restype = BOOL

        d.NET_DVR_StopSaveRealData.argtypes = [LONG]
        d.NET_DVR_StopSaveRealData.restype = BOOL

        d.NET_DVR_PTZControlWithSpeed.argtypes = [LONG, DWORD, DWORD, DWORD]
        d.NET_DVR_PTZControlWithSpeed.restype = BOOL

        d.NET_DVR_PTZControlWithSpeed_Other.argtypes = [LONG, LONG, DWORD, DWORD, DWORD]
        d.NET_DVR_PTZControlWithSpeed_Other.restype = BOOL

        d.NET_DVR_PTZPreset.argtypes = [LONG, DWORD, DWORD]
        d.NET_DVR_PTZPreset.restype = BOOL

        d.NET_DVR_PTZPreset_Other.argtypes = [LONG, LONG, DWORD, DWORD]
        d.NET_DVR_PTZPreset_Other.restype = BOOL

        d.NET_DVR_FindFile_V40.argtypes = [LONG, ctypes.POINTER(NET_DVR_FILECOND_V40)]
        d.NET_DVR_FindFile_V40.restype = LONG

        d.NET_DVR_FindNextFile_V40.argtypes = [LONG, ctypes.POINTER(NET_DVR_FINDDATA_V40)]
        d.NET_DVR_FindNextFile_V40.restype = LONG

        d.NET_DVR_FindClose_V30.argtypes = [LONG]
        d.NET_DVR_FindClose_V30.restype = BOOL

        d.NET_DVR_PlayBackByTime_V40.argtypes = [LONG, ctypes.POINTER(NET_DVR_VOD_PARA)]
        d.NET_DVR_PlayBackByTime_V40.restype = LONG

        d.NET_DVR_PlayBackByName.argtypes = [LONG, c_char_p, HWND]
        d.NET_DVR_PlayBackByName.restype = LONG

        d.NET_DVR_PlayBackControl_V40.argtypes = [
            LONG,
            DWORD,
            c_void_p,
            DWORD,
            c_void_p,
            ctypes.POINTER(DWORD),
        ]
        d.NET_DVR_PlayBackControl_V40.restype = BOOL

        d.NET_DVR_StopPlayBack.argtypes = [LONG]
        d.NET_DVR_StopPlayBack.restype = BOOL

        d.NET_DVR_GetFileByTime_V40.argtypes = [
            LONG,
            c_char_p,
            ctypes.POINTER(NET_DVR_PLAYCOND),
        ]
        d.NET_DVR_GetFileByTime_V40.restype = LONG

        d.NET_DVR_StopGetFile.argtypes = [LONG]
        d.NET_DVR_StopGetFile.restype = BOOL

        d.NET_DVR_GetDownloadPos.argtypes = [LONG]
        d.NET_DVR_GetDownloadPos.restype = LONG

    def get_last_error(self) -> int:
        return int(self.dll.NET_DVR_GetLastError())

    def get_sdk_version(self) -> str:
        ver = int(self.dll.NET_DVR_GetSDKBuildVersion())
        major = (ver >> 24) & 0xFF
        minor = (ver >> 16) & 0xFF
        rev = (ver >> 8) & 0xFF
        build = ver & 0xFF
        return f"V{major}.{minor}.{rev}.{build}"

    # ------------------------------------------------------------------
    # Login / Logout
    # ------------------------------------------------------------------
    def login(self, ip: str, port: int, username: str, password: str) -> DeviceSession:
        login_info = NET_DVR_USER_LOGIN_INFO()
        login_info.bUseAsynLogin = 0
        login_info.sDeviceAddress = ip.strip().encode("utf-8")
        login_info.wPort = int(port)
        login_info.sUserName = username.encode("utf-8")
        login_info.sPassword = password.encode("utf-8")

        dev_info = NET_DVR_DEVICEINFO_V40()
        user_id = int(self.dll.NET_DVR_Login_V40(byref(login_info), byref(dev_info)))
        if user_id < 0:
            raise SDKError(f"Login to {ip}:{port}", self.get_last_error())

        v30 = dev_info.struDeviceV30
        serial = bytes(v30.sSerialNumber).split(b"\x00", 1)[0].decode("ascii", errors="replace")

        analog_count = int(v30.byChanNum)
        start_analog = int(v30.byStartChan) if int(v30.byStartChan) > 0 else 1
        ip_count = int(v30.byIPChanNum) + (int(v30.byHighDChanNum) << 8)
        start_ip = int(v30.byStartDChan) if int(v30.byStartDChan) > 0 else 33

        channels: List[ChannelInfo] = []
        # Analog channels (or single-channel IPC where byChanNum=1)
        for i in range(analog_count):
            ch_no = start_analog + i
            label = f"Camera {i + 1} (Ch {ch_no})" if ip_count == 0 else f"Analog {i + 1} (Ch {ch_no})"
            channels.append(ChannelInfo(channel_no=ch_no, name=label, is_digital=False))

        # Digital / IP channels on NVR / Hybrid DVR
        for i in range(ip_count):
            ch_no = start_ip + i
            channels.append(ChannelInfo(channel_no=ch_no, name=f"IP Cam {i + 1} (Ch {ch_no})", is_digital=True))

        # Fallback if device reports 0 channels
        if not channels:
            channels.append(ChannelInfo(channel_no=1, name="Camera 1 (Ch 1)", is_digital=False))

        return DeviceSession(
            user_id=user_id,
            ip=ip.strip(),
            port=int(port),
            username=username,
            serial_number=serial,
            analog_count=analog_count,
            ip_count=ip_count,
            start_analog_chan=start_analog,
            start_ip_chan=start_ip,
            channels=channels,
        )

    def logout(self, user_id: int) -> None:
        if user_id >= 0 and self._initialized:
            self.dll.NET_DVR_Logout(user_id)

    # ------------------------------------------------------------------
    # Live View
    # ------------------------------------------------------------------
    def start_real_play(
        self,
        user_id: int,
        channel: int,
        hwnd: int,
        stream_type: int = STREAM_SUB,
        link_mode: int = LINK_TCP,
    ) -> int:
        info = NET_DVR_PREVIEWINFO()
        info.lChannel = int(channel)
        info.dwStreamType = int(stream_type)
        info.dwLinkMode = int(link_mode)
        info.hPlayWnd = HWND(int(hwnd))
        info.bBlocked = 1
        info.dwDisplayBufNum = 1

        handle = int(self.dll.NET_DVR_RealPlay_V40(user_id, byref(info), None, None))
        if handle < 0:
            raise SDKError(f"Start Live View (Ch {channel})", self.get_last_error())
        return handle

    def stop_real_play(self, real_handle: int) -> None:
        if real_handle >= 0 and self._initialized:
            self.dll.NET_DVR_StopRealPlay(real_handle)

    # ------------------------------------------------------------------
    # Snapshot & Local Recording
    # ------------------------------------------------------------------
    def capture_jpeg(
        self,
        user_id: int,
        channel: int,
        file_path: str | Path,
        real_handle: int = -1,
    ) -> Path:
        out_path = Path(file_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        encoded = _encode_path(out_path)

        jpeg_para = NET_DVR_JPEGPARA(wPicSize=0xFF, wPicQuality=0)
        ok = self.dll.NET_DVR_CaptureJPEGPicture(user_id, int(channel), byref(jpeg_para), encoded)
        if ok:
            return out_path

        # Fallback: capture directly from active preview buffer
        if real_handle >= 0:
            ok2 = self.dll.NET_DVR_CapturePicture(real_handle, encoded)
            if ok2:
                return out_path

        raise SDKError(f"Snapshot (Ch {channel})", self.get_last_error())

    def start_record(self, real_handle: int, file_path: str | Path) -> Path:
        out_path = Path(file_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.dll.NET_DVR_SaveRealData(real_handle, _encode_path(out_path)):
            raise SDKError("Start Recording", self.get_last_error())
        return out_path

    def stop_record(self, real_handle: int) -> None:
        if real_handle >= 0 and self._initialized:
            self.dll.NET_DVR_StopSaveRealData(real_handle)

    # ------------------------------------------------------------------
    # PTZ Control & Presets
    # ------------------------------------------------------------------
    def ptz_control(
        self,
        user_id: int,
        channel: int,
        command: int,
        stop: bool,
        speed: int = 4,
        real_handle: int = -1,
    ) -> None:
        dw_stop = 1 if stop else 0
        dw_speed = max(1, min(7, int(speed)))
        if real_handle >= 0:
            ok = self.dll.NET_DVR_PTZControlWithSpeed(real_handle, int(command), dw_stop, dw_speed)
        else:
            ok = self.dll.NET_DVR_PTZControlWithSpeed_Other(user_id, int(channel), int(command), dw_stop, dw_speed)
        if not ok:
            raise SDKError("PTZ Control", self.get_last_error())

    def ptz_preset(
        self,
        user_id: int,
        channel: int,
        preset_cmd: int,
        preset_index: int,
        real_handle: int = -1,
    ) -> None:
        idx = max(1, min(255, int(preset_index)))
        if real_handle >= 0:
            ok = self.dll.NET_DVR_PTZPreset(real_handle, int(preset_cmd), idx)
        else:
            ok = self.dll.NET_DVR_PTZPreset_Other(user_id, int(channel), int(preset_cmd), idx)
        if not ok:
            raise SDKError("PTZ Preset", self.get_last_error())

    # ------------------------------------------------------------------
    # Playback & Download
    # ------------------------------------------------------------------
    def find_files(
        self,
        user_id: int,
        channel: int,
        start_dt: datetime,
        end_dt: datetime,
        max_results: int = 500,
    ) -> List[RecordFileInfo]:
        cond = NET_DVR_FILECOND_V40()
        cond.lChannel = int(channel)
        cond.dwFileType = 0xFF  # All recording types
        cond.dwIsLocked = 0xFF  # Both locked & unlocked
        cond.dwUseCardNo = 0
        cond.struStartTime = _to_dvr_time(start_dt)
        cond.struStopTime = _to_dvr_time(end_dt)

        find_handle = int(self.dll.NET_DVR_FindFile_V40(user_id, byref(cond)))
        if find_handle < 0:
            raise SDKError(f"Search Recordings (Ch {channel})", self.get_last_error())

        results: List[RecordFileInfo] = []
        try:
            data = NET_DVR_FINDDATA_V40()
            while len(results) < max_results:
                status = int(self.dll.NET_DVR_FindNextFile_V40(find_handle, byref(data)))
                if status == NET_DVR_FILE_SUCCESS:
                    name = data.sFileName.decode("utf-8", errors="replace").strip("\x00")
                    results.append(
                        RecordFileInfo(
                            file_name=name,
                            start_time=_from_dvr_time(data.struStartTime),
                            stop_time=_from_dvr_time(data.struStopTime),
                            file_size=int(data.dwFileSize),
                            file_type=int(data.byFileType),
                            locked=bool(data.byLocked),
                        )
                    )
                elif status == NET_DVR_ISFINDING:
                    time.sleep(0.01)
                elif status in (NET_DVR_FILE_NOFIND, NET_DVR_NOMOREFILE):
                    break
                else:
                    raise SDKError("FindNextFile", self.get_last_error())
        finally:
            self.dll.NET_DVR_FindClose_V30(find_handle)

        return results

    def playback_by_time(
        self,
        user_id: int,
        channel: int,
        start_dt: datetime,
        end_dt: datetime,
        hwnd: int,
    ) -> int:
        vod = NET_DVR_VOD_PARA()
        vod.dwSize = sizeof(NET_DVR_VOD_PARA)
        vod.struIDInfo.dwSize = sizeof(vod.struIDInfo)
        vod.struIDInfo.dwChannel = int(channel)
        vod.struBeginTime = _to_dvr_time(start_dt)
        vod.struEndTime = _to_dvr_time(end_dt)
        vod.hWnd = HWND(int(hwnd))

        play_handle = int(self.dll.NET_DVR_PlayBackByTime_V40(user_id, byref(vod)))
        if play_handle < 0:
            raise SDKError(f"Playback By Time (Ch {channel})", self.get_last_error())

        if not self.dll.NET_DVR_PlayBackControl_V40(play_handle, NET_DVR_PLAYSTART, None, 0, None, None):
            err = self.get_last_error()
            self.dll.NET_DVR_StopPlayBack(play_handle)
            raise SDKError("Start Playback", err)

        return play_handle

    def playback_by_name(self, user_id: int, file_name: str, hwnd: int) -> int:
        play_handle = int(
            self.dll.NET_DVR_PlayBackByName(
                user_id,
                file_name.encode("utf-8"),
                HWND(int(hwnd)),
            )
        )
        if play_handle < 0:
            raise SDKError(f"Playback File ({file_name})", self.get_last_error())

        if not self.dll.NET_DVR_PlayBackControl_V40(play_handle, NET_DVR_PLAYSTART, None, 0, None, None):
            err = self.get_last_error()
            self.dll.NET_DVR_StopPlayBack(play_handle)
            raise SDKError("Start Playback", err)

        return play_handle

    def playback_control(self, play_handle: int, command: int, in_value: Optional[int] = None) -> None:
        if in_value is not None:
            val = DWORD(int(in_value))
            ok = self.dll.NET_DVR_PlayBackControl_V40(
                play_handle, int(command), byref(val), sizeof(val), None, None
            )
        else:
            ok = self.dll.NET_DVR_PlayBackControl_V40(play_handle, int(command), None, 0, None, None)
        if not ok:
            raise SDKError("Playback Control", self.get_last_error())

    def get_playback_pos(self, play_handle: int) -> int:
        pos = DWORD(0)
        out_len = DWORD(0)
        ok = self.dll.NET_DVR_PlayBackControl_V40(
            play_handle, NET_DVR_PLAYGETPOS, None, 0, byref(pos), byref(out_len)
        )
        if not ok:
            return -1
        return int(pos.value)

    def set_playback_pos(self, play_handle: int, percent: int) -> None:
        pct = max(0, min(100, int(percent)))
        self.playback_control(play_handle, NET_DVR_PLAYSETPOS, pct)

    def stop_playback(self, play_handle: int) -> None:
        if play_handle >= 0 and self._initialized:
            self.dll.NET_DVR_StopPlayBack(play_handle)

    def start_download_by_time(
        self,
        user_id: int,
        channel: int,
        start_dt: datetime,
        end_dt: datetime,
        save_path: str | Path,
    ) -> int:
        out_path = Path(save_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)

        cond = NET_DVR_PLAYCOND()
        cond.dwChannel = int(channel)
        cond.struStartTime = _to_dvr_time(start_dt)
        cond.struStopTime = _to_dvr_time(end_dt)

        dl_handle = int(self.dll.NET_DVR_GetFileByTime_V40(user_id, _encode_path(out_path), byref(cond)))
        if dl_handle < 0:
            raise SDKError("Start Download", self.get_last_error())

        if not self.dll.NET_DVR_PlayBackControl_V40(dl_handle, NET_DVR_PLAYSTART, None, 0, None, None):
            err = self.get_last_error()
            self.dll.NET_DVR_StopGetFile(dl_handle)
            raise SDKError("Trigger Download", err)

        return dl_handle

    def get_download_pos(self, dl_handle: int) -> int:
        return int(self.dll.NET_DVR_GetDownloadPos(dl_handle))

    def stop_download(self, dl_handle: int) -> None:
        if dl_handle >= 0 and self._initialized:
            self.dll.NET_DVR_StopGetFile(dl_handle)
