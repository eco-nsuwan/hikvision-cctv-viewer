"""Video tile widget with native Windows HWND for HCNetSDK/PlayCtrl rendering."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class VideoTile(QFrame):
    """Single camera viewport in the Live View grid."""

    selected = Signal(int)  # tile index
    double_clicked = Signal(int)  # tile index (maximize/restore)
    stop_requested = Signal(int)
    snapshot_requested = Signal(int)
    record_toggled = Signal(int)

    def __init__(self, index: int, parent=None):
        super().__init__(parent)
        self.index = index
        self.device_id: Optional[str] = None
        self.user_id: int = -1
        self.channel_no: int = -1
        self.stream_type: int = 1
        self.real_handle: int = -1
        self.is_recording: bool = False
        self.record_path: Optional[str] = None
        self._is_selected: bool = False

        self.setFrameShape(QFrame.Shape.Box)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(160, 120)

        root = QVBoxLayout(self)
        root.setContentsMargins(2, 2, 2, 2)
        root.setSpacing(0)

        # Compact top bar
        self.header = QWidget(self)
        self.header.setFixedHeight(26)
        self.header.setStyleSheet("background-color: #181d29;")
        hdr_layout = QHBoxLayout(self.header)
        hdr_layout.setContentsMargins(6, 2, 4, 2)
        hdr_layout.setSpacing(4)

        self.title_label = QLabel(f"Slot {index + 1} - Idle")
        self.title_label.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: 600;")

        self.rec_badge = QLabel("REC")
        self.rec_badge.setStyleSheet(
            "background-color: #dc2626; color: white; font-size: 10px; "
            "font-weight: 700; padding: 1px 5px; border-radius: 3px;"
        )
        self.rec_badge.setVisible(False)

        self.snap_btn = QPushButton("Snap")
        self.snap_btn.setFixedHeight(20)
        self.snap_btn.setStyleSheet("font-size: 10px; padding: 1px 6px;")
        self.snap_btn.clicked.connect(lambda: self.snapshot_requested.emit(self.index))

        self.rec_btn = QPushButton("Rec")
        self.rec_btn.setFixedHeight(20)
        self.rec_btn.setStyleSheet("font-size: 10px; padding: 1px 6px;")
        self.rec_btn.clicked.connect(lambda: self.record_toggled.emit(self.index))

        self.stop_btn = QPushButton("X")
        self.stop_btn.setFixedSize(22, 20)
        self.stop_btn.setStyleSheet("font-size: 10px; padding: 0px;")
        self.stop_btn.clicked.connect(lambda: self.stop_requested.emit(self.index))

        hdr_layout.addWidget(self.title_label, 1)
        hdr_layout.addWidget(self.rec_badge)
        hdr_layout.addWidget(self.snap_btn)
        hdr_layout.addWidget(self.rec_btn)
        hdr_layout.addWidget(self.stop_btn)
        root.addWidget(self.header)

        # Native HWND surface for PlayCtrl direct rendering
        self.surface = QWidget(self)
        self.surface.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.surface.setStyleSheet("background-color: #05070b;")
        self.surface.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        root.addWidget(self.surface, 1)

        self._update_controls()
        self._apply_border()

    @property
    def is_playing(self) -> bool:
        return self.real_handle >= 0

    def hwnd(self) -> int:
        return int(self.surface.winId())

    def set_selected(self, selected: bool) -> None:
        self._is_selected = selected
        self._apply_border()

    def set_stream_info(
        self,
        device_id: str,
        user_id: int,
        channel_no: int,
        label: str,
        stream_type: int,
        real_handle: int,
    ) -> None:
        self.device_id = device_id
        self.user_id = user_id
        self.channel_no = channel_no
        self.stream_type = stream_type
        self.real_handle = real_handle
        stream_tag = "Main" if stream_type == 0 else "Sub"
        self.title_label.setText(f"{label} [{stream_tag}]")
        self.title_label.setStyleSheet("color: #e2e8f0; font-size: 11px; font-weight: 600;")
        # Disable Qt repaint over DirectDraw/Direct3D surface while playing
        self.surface.setUpdatesEnabled(False)
        self._update_controls()

    def set_recording(self, recording: bool, path: Optional[str] = None) -> None:
        self.is_recording = recording
        self.record_path = path if recording else None
        self.rec_badge.setVisible(recording)
        self.rec_btn.setText("Stop" if recording else "Rec")
        if recording:
            self.rec_btn.setStyleSheet(
                "font-size: 10px; padding: 1px 6px; background-color: #dc2626; color: white;"
            )
        else:
            self.rec_btn.setStyleSheet("font-size: 10px; padding: 1px 6px;")

    def clear_stream(self) -> None:
        self.device_id = None
        self.user_id = -1
        self.channel_no = -1
        self.real_handle = -1
        self.set_recording(False)
        self.title_label.setText(f"Slot {self.index + 1} - Idle")
        self.title_label.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: 600;")
        self.surface.setUpdatesEnabled(True)
        self.surface.update()
        self._update_controls()

    def _update_controls(self) -> None:
        playing = self.is_playing
        self.snap_btn.setEnabled(playing)
        self.rec_btn.setEnabled(playing)
        self.stop_btn.setEnabled(playing)

    def _apply_border(self) -> None:
        color = "#3b82f6" if self._is_selected else "#262f42"
        width = 2 if self._is_selected else 1
        self.setStyleSheet(f"VideoTile {{ border: {width}px solid {color}; background-color: #05070b; }}")

    def mousePressEvent(self, event) -> None:
        self.selected.emit(self.index)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        self.selected.emit(self.index)
        self.double_clicked.emit(self.index)
        super().mouseDoubleClickEvent(event)
