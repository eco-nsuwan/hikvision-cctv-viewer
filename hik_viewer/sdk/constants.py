"""Hikvision HCNetSDK constants and human-readable error codes."""

# String/buffer length constants from HCNetSDK.h
NET_DVR_DEV_ADDRESS_MAX_LEN = 129
NET_DVR_LOGIN_USERNAME_MAX_LEN = 64
NET_DVR_LOGIN_PASSWD_MAX_LEN = 64
SERIALNO_LEN = 48
STREAM_ID_LEN = 32
CARDNUM_LEN_OUT = 32
GUID_LEN = 16

# Stream types (NET_DVR_PREVIEWINFO.dwStreamType)
STREAM_MAIN = 0
STREAM_SUB = 1
STREAM_THIRD = 2

# Link modes (NET_DVR_PREVIEWINFO.dwLinkMode)
LINK_TCP = 0
LINK_UDP = 1
LINK_MULTICAST = 2
LINK_RTP = 3
LINK_RTP_RTSP = 4
LINK_RTSP_HTTP = 5

# Capture picture modes (NET_DVR_SetCapturePictureMode)
BMP_MODE = 0
JPEG_MODE = 1

# PTZ commands
SET_PRESET = 8
CLE_PRESET = 9
ZOOM_IN = 11
ZOOM_OUT = 12
FOCUS_NEAR = 13
FOCUS_FAR = 14
IRIS_OPEN = 15
IRIS_CLOSE = 16
TILT_UP = 21
TILT_DOWN = 22
PAN_LEFT = 23
PAN_RIGHT = 24
UP_LEFT = 25
UP_RIGHT = 26
DOWN_LEFT = 27
DOWN_RIGHT = 28
GOTO_PRESET = 39

# Playback control commands (NET_DVR_PlayBackControl_V40)
NET_DVR_PLAYSTART = 1
NET_DVR_PLAYPAUSE = 3
NET_DVR_PLAYRESTART = 4
NET_DVR_PLAYFAST = 5
NET_DVR_PLAYSLOW = 6
NET_DVR_PLAYNORMAL = 7
NET_DVR_PLAYFRAME = 8
NET_DVR_PLAYSETPOS = 12
NET_DVR_PLAYGETPOS = 13
NET_DVR_PLAYGETTIME = 14

# File search status (NET_DVR_FindNextFile_V40)
NET_DVR_FILE_SUCCESS = 1000
NET_DVR_FILE_NOFIND = 1001
NET_DVR_ISFINDING = 1002
NET_DVR_NOMOREFILE = 1003
NET_DVR_FILE_EXCEPTION = 1004

# Common HCNetSDK error codes
ERROR_MESSAGES = {
    0: "No error",
    1: "Username or password is incorrect",
    2: "Insufficient user permissions",
    3: "SDK is not initialized",
    4: "Invalid channel number",
    5: "Exceeded maximum connections to the device",
    6: "SDK and device version mismatch",
    7: "Failed to connect to device (offline, wrong IP/port, or firewall)",
    8: "Failed to send data to device",
    9: "Failed to receive data from device",
    10: "Timed out receiving data from device",
    11: "Data sent/received does not match device format",
    12: "Invalid call order",
    17: "Invalid parameter",
    23: "Device does not support this function",
    29: "Device operation failed",
    34: "Failed to create file (check folder permissions/path)",
    43: "Buffer too small",
    44: "Failed to create directory",
    47: "User ID does not exist (device disconnected)",
    64: "Failed to load PlayCtrl.dll",
    152: "Username does not exist",
    153: "Device user is locked (too many failed logins)",
}


def format_sdk_error(code: int) -> str:
    msg = ERROR_MESSAGES.get(code, "SDK error")
    return f"[{code}] {msg}"
