"""Playback and video download tab using HCNetSDK playback APIs."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import QDateTime, Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSlider,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..sdk import DeviceSession, HCNetSDKClient, RecordFileInfo, SDKError
from ..sdk import constants as C
from ..storage import DeviceConfig, DeviceStore


class PlaybackTab(QWidget):
    """Search, play back, seek, and download recorded footage from NVR/IPC."""

    def __init__(self, sdk: HCNetSDKClient, store: DeviceStore, parent=None):
        super().__init__(parent)
        self.sdk = sdk
        self.store = store

        self._sessions: Dict[str, DeviceSession] = {}
        self._configs: Dict[str, DeviceConfig] = {}
        self._found_files: List[RecordFileInfo] = []
        self._play_handle: int = -1
        self._is_paused: bool = False
        self._download_handle: int = -1
        self._download_path: Optional[Path] = None
        self._seeking: bool = False

        self._build_ui()

        self._pos_timer = QTimer(self)
        self._pos_timer.setInterval(500)
        self._pos_timer.timeout.connect(self._poll_status)
        self._pos_timer.start()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        # Top query bar
        query_bar = QHBoxLayout()
        query_bar.setSpacing(8)

        query_bar.addWidget(QLabel("Device:"))
        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(160)
        self.device_combo.currentIndexChanged.connect(self._on_device_changed)
        query_bar.addWidget(self.device_combo)

        query_bar.addWidget(QLabel("Channel:"))
        self.channel_combo = QComboBox()
        self.channel_combo.setMinimumWidth(150)
        query_bar.addWidget(self.channel_combo)

        now = QDateTime.currentDateTime()
        start_of_day = QDateTime(now.date(), now.time())
        start_of_day.setTime(start_of_day.time().fromMSecsSinceStartOfDay(0))

        query_bar.addWidget(QLabel("From:"))
        self.start_dt_edit = QDateTimeEdit(start_of_day)
        self.start_dt_edit.setCalendarPopup(True)
        self.start_dt_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        query_bar.addWidget(self.start_dt_edit)

        query_bar.addWidget(QLabel("To:"))
        self.end_dt_edit = QDateTimeEdit(now)
        self.end_dt_edit.setCalendarPopup(True)
        self.end_dt_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        query_bar.addWidget(self.end_dt_edit)

        self.search_btn = QPushButton("Search Files")
        self.search_btn.setObjectName("primaryBtn")
        self.search_btn.clicked.connect(self._search_files)
        query_bar.addWidget(self.search_btn)

        self.play_range_btn = QPushButton("Play Range")
        self.play_range_btn.clicked.connect(self._play_by_time)
        query_bar.addWidget(self.play_range_btn)

        self.download_btn = QPushButton("Download MP4")
        self.download_btn.clicked.connect(self._toggle_download)
        query_bar.addWidget(self.download_btn)

        query_bar.addStretch(1)
        root.addLayout(query_bar)

        # Center splitter: video surface (left) + file list (right)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        video_container = QWidget()
        v_layout = QVBoxLayout(video_container)
        v_layout.setContentsMargins(0, 0, 0, 0)
        v_layout.setSpacing(6)

        self.surface = QWidget()
        self.surface.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.surface.setStyleSheet("background-color: #05070b; border: 1px solid #2b3345;")
        self.surface.setMinimumSize(480, 320)
        v_layout.addWidget(self.surface, 1)

        # Seek slider + status
        seek_row = QHBoxLayout()
        self.pos_label = QLabel("0%")
        self.pos_label.setFixedWidth(40)
        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 100)
        self.seek_slider.sliderPressed.connect(self._on_seek_start)
        self.seek_slider.sliderReleased.connect(self._on_seek_release)
        seek_row.addWidget(QLabel("Progress:"))
        seek_row.addWidget(self.seek_slider, 1)
        seek_row.addWidget(self.pos_label)
        v_layout.addLayout(seek_row)

        # Transport controls
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(6)

        self.btn_pause = QPushButton("Pause / Resume")
        self.btn_pause.clicked.connect(self._toggle_pause)
        self.btn_slow = QPushButton("Slow")
        self.btn_slow.clicked.connect(lambda: self._send_ctrl(C.NET_DVR_PLAYSLOW))
        self.btn_normal = QPushButton("1x Normal")
        self.btn_normal.clicked.connect(lambda: self._send_ctrl(C.NET_DVR_PLAYNORMAL))
        self.btn_fast = QPushButton("Fast")
        self.btn_fast.clicked.connect(lambda: self._send_ctrl(C.NET_DVR_PLAYFAST))
        self.btn_frame = QPushButton("Step Frame")
        self.btn_frame.clicked.connect(lambda: self._send_ctrl(C.NET_DVR_PLAYFRAME))
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.setObjectName("dangerBtn")
        self.btn_stop.clicked.connect(self.stop_playback)

        for b in (
            self.btn_pause,
            self.btn_slow,
            self.btn_normal,
            self.btn_fast,
            self.btn_frame,
            self.btn_stop,
        ):
            ctrl_row.addWidget(b)
        ctrl_row.addStretch(1)
        v_layout.addLayout(ctrl_row)

        # Download progress bar
        dl_row = QHBoxLayout()
        self.dl_label = QLabel("Download: Idle")
        self.dl_progress = QProgressBar()
        self.dl_progress.setRange(0, 100)
        self.dl_progress.setValue(0)
        self.dl_progress.setFixedHeight(18)
        dl_row.addWidget(self.dl_label)
        dl_row.addWidget(self.dl_progress, 1)
        v_layout.addLayout(dl_row)

        splitter.addWidget(video_container)

        # File list table
        self.file_table = QTableWidget(0, 4)
        self.file_table.setHorizontalHeaderLabels(["Start Time", "End Time", "Size (MB)", "File Name"])
        self.file_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.file_table.horizontalHeader().setStretchLastSection(True)
        self.file_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.file_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.file_table.setAlternatingRowColors(True)
        self.file_table.cellDoubleClicked.connect(self._on_file_double_clicked)
        splitter.addWidget(self.file_table)

        splitter.setSizes([700, 420])
        root.addWidget(splitter, 1)

    def update_connected_devices(
        self,
        configs: Dict[str, DeviceConfig],
        sessions: Dict[str, DeviceSession],
    ) -> None:
        self._configs = dict(configs)
        self._sessions = dict(sessions)
        prev_dev_id = self.device_combo.currentData()

        self.device_combo.blockSignals(True)
        self.device_combo.clear()
        for dev_id, session in sessions.items():
            cfg = configs.get(dev_id)
            label = f"{cfg.name} ({session.ip})" if cfg else session.ip
            self.device_combo.addItem(label, dev_id)
        if prev_dev_id is not None:
            idx = self.device_combo.findData(prev_dev_id)
            if idx >= 0:
                self.device_combo.setCurrentIndex(idx)
        self.device_combo.blockSignals(False)
        self._on_device_changed()

    def _on_device_changed(self) -> None:
        self.channel_combo.clear()
        dev_id = self.device_combo.currentData()
        session = self._sessions.get(dev_id) if dev_id else None
        if not session:
            return
        for ch in session.channels:
            self.channel_combo.addItem(ch.name, ch.channel_no)

    def _selected_session_and_channel(self):
        dev_id = self.device_combo.currentData()
        ch_no = self.channel_combo.currentData()
        if not dev_id or ch_no is None:
            QMessageBox.information(self, "Playback", "Please connect a device and select a channel first.")
            return None, None
        session = self._sessions.get(dev_id)
        if not session:
            QMessageBox.warning(self, "Playback", "Selected device is not connected.")
            return None, None
        return session, int(ch_no)

    def _get_time_range(self):
        start_dt = self.start_dt_edit.dateTime().toPython()
        end_dt = self.end_dt_edit.dateTime().toPython()
        if end_dt <= start_dt:
            QMessageBox.warning(self, "Invalid Time Range", "End time must be after start time.")
            return None, None
        return start_dt, end_dt

    def _search_files(self) -> None:
        session, ch_no = self._selected_session_and_channel()
        if not session:
            return
        start_dt, end_dt = self._get_time_range()
        if not start_dt:
            return

        try:
            files = self.sdk.find_files(session.user_id, ch_no, start_dt, end_dt)
        except SDKError as exc:
            QMessageBox.critical(self, "Search Failed", str(exc))
            return

        self._found_files = files
        self.file_table.setRowCount(len(files))
        for row, info in enumerate(files):
            size_mb = info.file_size / (1024 * 1024)
            self.file_table.setItem(row, 0, QTableWidgetItem(info.start_time.strftime("%Y-%m-%d %H:%M:%S")))
            self.file_table.setItem(row, 1, QTableWidgetItem(info.stop_time.strftime("%Y-%m-%d %H:%M:%S")))
            self.file_table.setItem(row, 2, QTableWidgetItem(f"{size_mb:.2f}"))
            self.file_table.setItem(row, 3, QTableWidgetItem(info.file_name))

        if not files:
            QMessageBox.information(self, "Search Complete", "No recordings found in the selected time range.")

    def _on_file_double_clicked(self, row: int, _col: int) -> None:
        session, _ = self._selected_session_and_channel()
        if not session or row < 0 or row >= len(self._found_files):
            return
        file_info = self._found_files[row]
        self.stop_playback()
        try:
            self.surface.setUpdatesEnabled(False)
            self._play_handle = self.sdk.playback_by_name(
                session.user_id, file_info.file_name, int(self.surface.winId())
            )
            self._is_paused = False
            self.btn_pause.setText("Pause")
        except SDKError as exc:
            self.surface.setUpdatesEnabled(True)
            QMessageBox.critical(self, "Playback Failed", str(exc))

    def _play_by_time(self) -> None:
        session, ch_no = self._selected_session_and_channel()
        if not session:
            return
        start_dt, end_dt = self._get_time_range()
        if not start_dt:
            return

        self.stop_playback()
        try:
            self.surface.setUpdatesEnabled(False)
            self._play_handle = self.sdk.playback_by_time(
                session.user_id, ch_no, start_dt, end_dt, int(self.surface.winId())
            )
            self._is_paused = False
            self.btn_pause.setText("Pause")
        except SDKError as exc:
            self.surface.setUpdatesEnabled(True)
            QMessageBox.critical(self, "Playback Failed", str(exc))

    def _toggle_pause(self) -> None:
        if self._play_handle < 0:
            return
        try:
            if self._is_paused:
                self.sdk.playback_control(self._play_handle, C.NET_DVR_PLAYRESTART)
                self._is_paused = False
                self.btn_pause.setText("Pause")
            else:
                self.sdk.playback_control(self._play_handle, C.NET_DVR_PLAYPAUSE)
                self._is_paused = True
                self.btn_pause.setText("Resume")
        except SDKError as exc:
            QMessageBox.warning(self, "Playback Control", str(exc))

    def _send_ctrl(self, cmd: int) -> None:
        if self._play_handle < 0:
            return
        try:
            self.sdk.playback_control(self._play_handle, cmd)
            if cmd == C.NET_DVR_PLAYNORMAL:
                self._is_paused = False
                self.btn_pause.setText("Pause")
        except SDKError as exc:
            QMessageBox.warning(self, "Playback Control", str(exc))

    def _on_seek_start(self) -> None:
        self._seeking = True

    def _on_seek_release(self) -> None:
        self._seeking = False
        if self._play_handle < 0:
            return
        try:
            self.sdk.set_playback_pos(self._play_handle, self.seek_slider.value())
        except SDKError:
            pass

    def stop_playback(self) -> None:
        if self._play_handle >= 0:
            self.sdk.stop_playback(self._play_handle)
            self._play_handle = -1
            self._is_paused = False
            self.btn_pause.setText("Pause / Resume")
            self.seek_slider.setValue(0)
            self.pos_label.setText("0%")
            self.surface.setUpdatesEnabled(True)
            self.surface.update()

    def _toggle_download(self) -> None:
        if self._download_handle >= 0:
            self.sdk.stop_download(self._download_handle)
            self._download_handle = -1
            self.download_btn.setText("Download MP4")
            self.dl_label.setText("Download: Cancelled")
            return

        session, ch_no = self._selected_session_and_channel()
        if not session:
            return
        start_dt, end_dt = self._get_time_range()
        if not start_dt:
            return

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = self.store.downloads_dir / f"playback_{session.ip}_ch{ch_no}_{stamp}.mp4"
        try:
            self._download_handle = self.sdk.start_download_by_time(
                session.user_id, ch_no, start_dt, end_dt, out_path
            )
            self._download_path = out_path
            self.download_btn.setText("Stop Download")
            self.dl_progress.setValue(0)
            self.dl_label.setText(f"Downloading: {out_path.name}")
        except SDKError as exc:
            QMessageBox.critical(self, "Download Failed", str(exc))

    def _poll_status(self) -> None:
        if self._play_handle >= 0 and not self._seeking:
            pos = self.sdk.get_playback_pos(self._play_handle)
            if 0 <= pos <= 100:
                self.seek_slider.setValue(pos)
                self.pos_label.setText(f"{pos}%")
                if pos == 100:
                    self.stop_playback()
            elif pos == 200:
                self.stop_playback()

        if self._download_handle >= 0:
            dpos = self.sdk.get_download_pos(self._download_handle)
            if 0 <= dpos < 100:
                self.dl_progress.setValue(dpos)
            elif dpos == 100:
                self.dl_progress.setValue(100)
                self.sdk.stop_download(self._download_handle)
                self._download_handle = -1
                self.download_btn.setText("Download MP4")
                self.dl_label.setText(f"Saved: {self._download_path.name if self._download_path else ''}")
                QMessageBox.information(self, "Download Complete", f"Saved to:\n{self._download_path}")
            elif dpos == 200:
                self.sdk.stop_download(self._download_handle)
                self._download_handle = -1
                self.download_btn.setText("Download MP4")
                self.dl_label.setText("Download: Network Error")

    def cleanup(self) -> None:
        self._pos_timer.stop()
        self.stop_playback()
        if self._download_handle >= 0:
            self.sdk.stop_download(self._download_handle)
            self._download_handle = -1
