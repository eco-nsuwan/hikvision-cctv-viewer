"""Entry point for Hikvision CCTV Viewer (PySide6 + HCNetSDK)."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from .sdk import HCNetSDKClient
from .storage import DeviceStore
from .ui import DARK_VMS_QSS, MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Hikvision CCTV Viewer")
    app.setStyleSheet(DARK_VMS_QSS)

    sdk = HCNetSDKClient()
    try:
        sdk.init()
    except Exception as exc:
        QMessageBox.critical(
            None,
            "HCNetSDK Initialization Failed",
            f"Could not initialize HCNetSDK.dll from ./lib:\n\n{exc}",
        )
        return 1

    store = DeviceStore()
    win = MainWindow(sdk=sdk, store=store)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
