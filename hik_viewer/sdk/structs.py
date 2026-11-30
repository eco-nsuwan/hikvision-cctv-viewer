"""ctypes Structure definitions matching incEn/HCNetSDK.h (Win64 natural alignment)."""

import ctypes
from ctypes import (
    Structure,
    Union,
    c_byte,
    c_char,
    c_int,
    c_long,
    c_ubyte,
    c_uint32,
    c_uint16,
    c_void_p,
)
from ctypes.wintypes import HWND

from .constants import (
    CARDNUM_LEN_OUT,
    GUID_LEN,
    NET_DVR_DEV_ADDRESS_MAX_LEN,
    NET_DVR_LOGIN_PASSWD_MAX_LEN,
    NET_DVR_LOGIN_USERNAME_MAX_LEN,
    SERIALNO_LEN,
    STREAM_ID_LEN,
)

BYTE = c_ubyte
WORD = c_uint16
DWORD = c_uint32
LONG = c_long
BOOL = c_int


class NET_DVR_TIME(Structure):
    _fields_ = [
        ("dwYear", DWORD),
        ("dwMonth", DWORD),
        ("dwDay", DWORD),
        ("dwHour", DWORD),
        ("dwMinute", DWORD),
        ("dwSecond", DWORD),
    ]


class NET_DVR_DEVICEINFO_V30(Structure):
    _fields_ = [
        ("sSerialNumber", BYTE * SERIALNO_LEN),
        ("byAlarmInPortNum", BYTE),
        ("byAlarmOutPortNum", BYTE),
        ("byDiskNum", BYTE),
        ("byDVRType", BYTE),
        ("byChanNum", BYTE),
        ("byStartChan", BYTE),
        ("byAudioChanNum", BYTE),
        ("byIPChanNum", BYTE),
        ("byZeroChanNum", BYTE),
        ("byMainProto", BYTE),
        ("bySubProto", BYTE),
        ("bySupport", BYTE),
        ("bySupport1", BYTE),
        ("bySupport2", BYTE),
        ("wDevType", WORD),
        ("bySupport3", BYTE),
        ("byMultiStreamProto", BYTE),
        ("byStartDChan", BYTE),
        ("byStartDTalkChan", BYTE),
        ("byHighDChanNum", BYTE),
        ("bySupport4", BYTE),
        ("byLanguageType", BYTE),
        ("byVoiceInChanNum", BYTE),
        ("byStartVoiceInChanNo", BYTE),
        ("bySupport5", BYTE),
        ("bySupport6", BYTE),
        ("byMirrorChanNum", BYTE),
        ("wStartMirrorChanNo", WORD),
        ("bySupport7", BYTE),
        ("byRes2", BYTE),
    ]


class NET_DVR_DEVICEINFO_V40(Structure):
    _fields_ = [
        ("struDeviceV30", NET_DVR_DEVICEINFO_V30),
        ("bySupportLock", BYTE),
        ("byRetryLoginTime", BYTE),
        ("byPasswordLevel", BYTE),
        ("byProxyType", BYTE),
        ("dwSurplusLockTime", DWORD),
        ("byCharEncodeType", BYTE),
        ("bySupportDev5", BYTE),
        ("bySupport", BYTE),
        ("byLoginMode", BYTE),
        ("dwOEMCode", DWORD),
        ("iResidualValidity", c_int),
        ("byResidualValidity", BYTE),
        ("bySingleStartDTalkChan", BYTE),
        ("bySingleDTalkChanNums", BYTE),
        ("byPassWordResetLevel", BYTE),
        ("bySupportStreamEncrypt", BYTE),
        ("byMarketType", BYTE),
        ("byTLSCap", BYTE),
        ("byChildManage", BYTE),
        ("byPlaybackNewPosCap", BYTE),
        ("bySecondaryAuth", BYTE),
        ("byHttpsResult", BYTE),
        ("byRes2", BYTE * 233),
    ]


class NET_DVR_USER_LOGIN_INFO(Structure):
    # Matches HCNetSDK.h lines 32315-32339 on Win64 (OS_WINDOWS64)
    _fields_ = [
        ("sDeviceAddress", c_char * NET_DVR_DEV_ADDRESS_MAX_LEN),
        ("byUseTransport", BYTE),
        ("wPort", WORD),
        ("sUserName", c_char * NET_DVR_LOGIN_USERNAME_MAX_LEN),
        ("sPassword", c_char * NET_DVR_LOGIN_PASSWD_MAX_LEN),
        ("cbLoginResult", c_void_p),
        ("pUser", c_void_p),
        ("bUseAsynLogin", BOOL),
        ("byProxyType", BYTE),
        ("byUseUTCTime", BYTE),
        ("byLoginMode", BYTE),
        ("byHttps", BYTE),
        ("iProxyID", LONG),
        ("byVerifyMode", BYTE),
        ("byRes1", BYTE * 3),
        ("cbLoginResultV40", c_void_p),
        ("byRes3", BYTE * 109),
    ]


class NET_DVR_PREVIEWINFO(Structure):
    _fields_ = [
        ("lChannel", LONG),
        ("dwStreamType", DWORD),
        ("dwLinkMode", DWORD),
        ("hPlayWnd", HWND),
        ("bBlocked", DWORD),
        ("bPassbackRecord", DWORD),
        ("byPreviewMode", BYTE),
        ("byStreamID", BYTE * STREAM_ID_LEN),
        ("byProtoType", BYTE),
        ("byRes1", BYTE),
        ("byVideoCodingType", BYTE),
        ("dwDisplayBufNum", DWORD),
        ("byNPQMode", BYTE),
        ("byRecvMetaData", BYTE),
        ("byDataType", BYTE),
        ("byReconnect", BYTE),
        ("byRes", BYTE * 212),
    ]


class NET_DVR_JPEGPARA(Structure):
    _fields_ = [
        ("wPicSize", WORD),
        ("wPicQuality", WORD),
    ]


class NET_DVR_STREAM_INFO(Structure):
    _fields_ = [
        ("dwSize", DWORD),
        ("byID", BYTE * STREAM_ID_LEN),
        ("dwChannel", DWORD),
        ("byRes", BYTE * 32),
    ]


class NET_DVR_ATMFINDINFO(Structure):
    _fields_ = [
        ("byTransactionType", BYTE),
        ("byRes", BYTE * 3),
        ("dwTransationAmount", DWORD),
    ]


class NET_DVR_SPECIAL_FINDINFO_UNION(Union):
    _fields_ = [
        ("byLenth", BYTE * 8),
        ("struATMFindInfo", NET_DVR_ATMFINDINFO),
    ]


class NET_DVR_FILECOND_V40(Structure):
    _fields_ = [
        ("lChannel", LONG),
        ("dwFileType", DWORD),
        ("dwIsLocked", DWORD),
        ("dwUseCardNo", DWORD),
        ("sCardNumber", BYTE * CARDNUM_LEN_OUT),
        ("struStartTime", NET_DVR_TIME),
        ("struStopTime", NET_DVR_TIME),
        ("byDrawFrame", BYTE),
        ("byFindType", BYTE),
        ("byQuickSearch", BYTE),
        ("bySpecialFindInfoType", BYTE),
        ("dwVolumeNum", DWORD),
        ("byWorkingDeviceGUID", BYTE * GUID_LEN),
        ("uSpecialFindInfo", NET_DVR_SPECIAL_FINDINFO_UNION),
        ("byStreamType", BYTE),
        ("byAudioFile", BYTE),
        ("byRes2", BYTE * 30),
    ]


class NET_DVR_FINDDATA_V40(Structure):
    _fields_ = [
        ("sFileName", c_char * 100),
        ("struStartTime", NET_DVR_TIME),
        ("struStopTime", NET_DVR_TIME),
        ("dwFileSize", DWORD),
        ("sCardNum", c_char * 32),
        ("byLocked", BYTE),
        ("byFileType", BYTE),
        ("byQuickSearch", BYTE),
        ("byRes", BYTE),
        ("dwFileIndex", DWORD),
        ("byStreamType", BYTE),
        ("byRes1", BYTE * 127),
    ]


class NET_DVR_VOD_PARA(Structure):
    _fields_ = [
        ("dwSize", DWORD),
        ("struIDInfo", NET_DVR_STREAM_INFO),
        ("struBeginTime", NET_DVR_TIME),
        ("struEndTime", NET_DVR_TIME),
        ("hWnd", HWND),
        ("byDrawFrame", BYTE),
        ("byVolumeType", BYTE),
        ("byVolumeNum", BYTE),
        ("byStreamType", BYTE),
        ("dwFileIndex", DWORD),
        ("byAudioFile", BYTE),
        ("byCourseFile", BYTE),
        ("byDownload", BYTE),
        ("byOptimalStreamType", BYTE),
        ("byUseAsyn", BYTE),
        ("byRes2", BYTE * 19),
    ]


class NET_DVR_PLAYCOND(Structure):
    _fields_ = [
        ("dwChannel", DWORD),
        ("struStartTime", NET_DVR_TIME),
        ("struStopTime", NET_DVR_TIME),
        ("byDrawFrame", BYTE),
        ("byStreamType", BYTE),
        ("byStreamID", BYTE * STREAM_ID_LEN),
        ("byCourseFile", BYTE),
        ("byDownload", BYTE),
        ("byOptimalStreamType", BYTE),
        ("byVODFileType", BYTE),
        ("byRes", BYTE * 26),
    ]
