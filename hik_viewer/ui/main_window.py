"""Main VMS Window: Device/Channel Tree, Multi-Camera Live View, Snapshot/Record, PTZ, Playback."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Dict, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..sdk import ChannelInfo, DeviceSession, HCNetSDKClient, SDKError
from ..sdk import constants as C
from ..storage import DeviceConfig, DeviceStore
from .device_dialog import DeviceDialog
from .playback_tab import PlaybackTab
from .ptz_panel import PTZPanel
from .video_tile import VideoTile

ROLE_NODE_TYPE = Qt.ItemDataRole.UserRole + 1
ROLE_DEVICE_ID = Qt.ItemDataRole.UserRole + 2
ROLE_CHANNEL_NO = Qt.ItemDataRole.UserRole + 3


class MainWindow(QMainWindow):
    def __init__(self, sdk: HCNetSDKClient, store: DeviceStore):
        super().__init__()
        self.sdk = sdk
        self.store = store

        self.devices: Dict[str, DeviceConfig] = {d.id: d for d in self.store.load_devices()}
        self.sessions: Dict[str, DeviceSession] = {}

        self.tiles: List[VideoTile] = []
        self.grid_size: int = 2  # 2x2 default
        self.selected_tile_idx: int = 0
        self._maximized_tile_idx: Optional[int] = None

        self.setWindowTitle(f"Hikvision CCTV Viewer (HCNetSDK {self.sdk.get_sdk_version()})")
        self.resize(1380, 840)

        self._build_ui()
        self._rebuild_device_tree()
        self._apply_grid_layout(2)
        self._select_tile(0)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(6, 6, 6, 6)
        outer.setSpacing(6)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # --------------------------------------------------------------
        # Left Panel: Device & Channel Tree
        # --------------------------------------------------------------
        left_panel = QWidget()
        left_panel.setMinimumWidth(250)
        left_panel.setMaximumWidth(360)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(4, 4, 4, 4)
        left_layout.setSpacing(6)

        hdr = QLabel("Devices (NVR / DVR / IPC)")
        hdr.setStyleSheet("font-size: 14px; font-weight: 700; color: #93c5fd;")
        left_layout.addWidget(hdr)

        btn_row1 = QHBoxLayout()
        self.btn_add_dev = QPushButton("+ Add")
        self.btn_add_dev.setObjectName("primaryBtn")
        self.btn_add_dev.clicked.connect(self._add_device)

        self.btn_edit_dev = QPushButton("Edit")
        self.btn_edit_dev.clicked.connect(self._edit_selected_device)

        self.btn_del_dev = QPushButton("Delete")
        self.btn_del_dev.clicked.connect(self._delete_selected_device)

        btn_row1.addWidget(self.btn_add_dev)
        btn_row1.addWidget(self.btn_edit_dev)
        btn_row1.addWidget(self.btn_del_dev)
        left_layout.addLayout(btn_row1)

        btn_row2 = QHBoxLayout()
        self.btn_connect = QPushButton("Connect")
        self.btn_connect.clicked.connect(self._connect_selected_device)

        self.btn_disconnect = QPushButton("Disconnect")
        self.btn_disconnect.clicked.connect(self._disconnect_selected_device)

        btn_row2.addWidget(self.btn_connect)
        btn_row2.addWidget(self.btn_disconnect)
        left_layout.addLayout(btn_row2)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_tree_context_menu)
        self.tree.itemDoubleClicked.connect(self._on_tree_double_clicked)
        left_layout.addWidget(self.tree, 1)

        hint = QLabel("Tip: Double-click a device to connect,\nor double-click a channel to start Live View.")
        hint.setStyleSheet("color: #64748b; font-size: 11px;")
        hint.setWordWrap(True)
        left_layout.addWidget(hint)

        splitter.addWidget(left_panel)

        # --------------------------------------------------------------
        # Main Area: Tabs (Live View + Playback)
        # --------------------------------------------------------------
        self.tabs = QTabWidget()

        # --- Tab 1: Live View ---
        live_tab = QWidget()
        live_outer = QHBoxLayout(live_tab)
        live_outer.setContentsMargins(6, 6, 6, 6)
        live_outer.setSpacing(6)

        live_center = QVBoxLayout()
        live_center.setSpacing(6)

        # Live View Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(6)

        toolbar.addWidget(QLabel("Layout:"))
        self.grid_buttons: Dict[int, QPushButton] = {}
        for n in (1, 2, 3, 4):
            b = QPushButton(f"{n}x{n}")
            b.setFixedWidth(44)
            b.clicked.connect(lambda _checked=False, size=n: self._apply_grid_layout(size))
            self.grid_buttons[n] = b
            toolbar.addWidget(b)

        toolbar.addSpacing(10)
        toolbar.addWidget(QLabel("Stream:"))
        self.stream_combo = QComboBox()
        self.stream_combo.addItem("Sub Stream (Fast / Multi-Cam)", C.STREAM_SUB)
        self.stream_combo.addItem("Main Stream (HD)", C.STREAM_MAIN)
        toolbar.addWidget(self.stream_combo)

        toolbar.addSpacing(10)
        self.btn_snap = QPushButton("Snapshot")
        self.btn_snap.clicked.connect(lambda: self._snapshot_tile(self.selected_tile_idx))
        toolbar.addWidget(self.btn_snap)

        self.btn_rec = QPushButton("Record")
        self.btn_rec.clicked.connect(lambda: self._toggle_record_tile(self.selected_tile_idx))
        toolbar.addWidget(self.btn_rec)

        self.btn_stop_all = QPushButton("Stop All")
        self.btn_stop_all.setObjectName("dangerBtn")
        self.btn_stop_all.clicked.connect(self._stop_all_tiles)
        toolbar.addWidget(self.btn_stop_all)

        self.btn_open_folder = QPushButton("Open Captures")
        self.btn_open_folder.clicked.connect(self._open_captures_folder)
        toolbar.addWidget(self.btn_open_folder)

        toolbar.addStretch(1)
        live_center.addLayout(toolbar)

        # Video Grid Container (up to 16 tiles)
        self.grid_host = QWidget()
        self.grid_layout = QGridLayout(self.grid_host)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(4)

        for idx in range(16):
            tile = VideoTile(idx, self.grid_host)
            tile.selected.connect(self._select_tile)
            tile.double_clicked.connect(self._toggle_maximize_tile)
            tile.stop_requested.connect(self._stop_tile)
            tile.snapshot_requested.connect(self._snapshot_tile)
            tile.record_toggled.connect(self._toggle_record_tile)
            self.tiles.append(tile)

        live_center.addWidget(self.grid_host, 1)
        live_outer.addLayout(live_center, 1)

        # PTZ Dock on right side of Live View
        self.ptz_panel = PTZPanel()
        self.ptz_panel.ptz_command.connect(self._on_ptz_command)
        self.ptz_panel.preset_command.connect(self._on_ptz_preset)
        live_outer.addWidget(self.ptz_panel)

        self.tabs.addTab(live_tab, "Live View")

        # --- Tab 2: Playback ---
        self.playback_tab = PlaybackTab(self.sdk, self.store)
        self.tabs.addTab(self.playback_tab, "Playback & Download")

        splitter.addWidget(self.tabs)
        splitter.setSizes([270, 1100])
        outer.addWidget(splitter)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready. Add a Hikvision NVR/DVR or IP Camera to begin.")

    # ------------------------------------------------------------------
    # Device Management & Tree
    # ------------------------------------------------------------------
    def _save_devices(self) -> None:
        self.store.save_devices(list(self.devices.values()))

    def _rebuild_device_tree(self) -> None:
        self.tree.clear()
        for dev_id, cfg in self.devices.items():
            session = self.sessions.get(dev_id)
            status_tag = "Online" if session else "Offline"
            dev_item = QTreeWidgetItem([f"{cfg.name} ({cfg.ip}) [{status_tag}]"])
            dev_item.setData(0, ROLE_NODE_TYPE, "device")
            dev_item.setData(0, ROLE_DEVICE_ID, dev_id)
            self.tree.addTopLevelItem(dev_item)

            if session:
                for ch in session.channels:
                    ch_item = QTreeWidgetItem([ch.name])
                    ch_item.setData(0, ROLE_NODE_TYPE, "channel")
                    ch_item.setData(0, ROLE_DEVICE_ID, dev_id)
                    ch_item.setData(0, ROLE_CHANNEL_NO, ch.channel_no)
                    dev_item.addChild(ch_item)
                dev_item.setExpanded(True)

        self.playback_tab.update_connected_devices(self.devices, self.sessions)

    def _current_tree_device_id(self) -> Optional[str]:
        item = self.tree.currentItem()
        if not item:
            return None
        return item.data(0, ROLE_DEVICE_ID)

    def _add_device(self) -> None:
        dlg = DeviceDialog(self)
        if dlg.exec():
            cfg = dlg.get_device_config()
            self.devices[cfg.id] = cfg
            self._save_devices()
            self._rebuild_device_tree()
            self.status_bar.showMessage(f"Added device '{cfg.name}' ({cfg.ip}).")

    def _edit_selected_device(self) -> None:
        dev_id = self._current_tree_device_id()
        if not dev_id or dev_id not in self.devices:
            QMessageBox.information(self, "Edit Device", "Please select a device first.")
            return
        if dev_id in self.sessions:
            QMessageBox.information(self, "Edit Device", "Please disconnect the device before editing.")
            return
        dlg = DeviceDialog(self, self.devices[dev_id])
        if dlg.exec():
            self.devices[dev_id] = dlg.get_device_config()
            self._save_devices()
            self._rebuild_device_tree()

    def _delete_selected_device(self) -> None:
        dev_id = self._current_tree_device_id()
        if not dev_id or dev_id not in self.devices:
            return
        cfg = self.devices[dev_id]
        reply = QMessageBox.question(
            self,
            "Delete Device",
            f"Delete '{cfg.name}' ({cfg.ip})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._disconnect_device(dev_id)
        del self.devices[dev_id]
        self._save_devices()
        self._rebuild_device_tree()

    def _connect_selected_device(self) -> None:
        dev_id = self._current_tree_device_id()
        if dev_id:
            self._connect_device(dev_id)

    def _disconnect_selected_device(self) -> None:
        dev_id = self._current_tree_device_id()
        if dev_id:
            self._disconnect_device(dev_id)

    def _connect_device(self, dev_id: str) -> None:
        if dev_id in self.sessions:
            return
        cfg = self.devices.get(dev_id)
        if not cfg:
            return
        self.status_bar.showMessage(f"Connecting to {cfg.name} ({cfg.ip}:{cfg.port})...")
        try:
            session = self.sdk.login(cfg.ip, cfg.port, cfg.username, cfg.password)
        except SDKError as exc:
            self.status_bar.showMessage(f"Connection failed: {exc}")
            QMessageBox.critical(self, "Login Failed", str(exc))
            return

        self.sessions[dev_id] = session
        self._rebuild_device_tree()
        self.status_bar.showMessage(
            f"Connected to {cfg.name} (SN: {session.serial_number}, Channels: {len(session.channels)})"
        )

    def _disconnect_device(self, dev_id: str) -> None:
        session = self.sessions.pop(dev_id, None)
        if not session:
            return
        for tile in self.tiles:
            if tile.device_id == dev_id:
                self._stop_tile(tile.index)
        self.sdk.logout(session.user_id)
        self._rebuild_device_tree()
        self.status_bar.showMessage(f"Disconnected from {session.ip}.")

    def _on_tree_double_clicked(self, item: QTreeWidgetItem, _col: int) -> None:
        node_type = item.data(0, ROLE_NODE_TYPE)
        dev_id = item.data(0, ROLE_DEVICE_ID)
        if node_type == "device":
            if dev_id in self.sessions:
                self._disconnect_device(dev_id)
            else:
                self._connect_device(dev_id)
        elif node_type == "channel":
            ch_no = int(item.data(0, ROLE_CHANNEL_NO))
            stream_type = int(self.stream_combo.currentData())
            self._play_channel_in_target_tile(dev_id, ch_no, item.text(0), stream_type)

    def _on_tree_context_menu(self, pos) -> None:
        item = self.tree.itemAt(pos)
        if not item:
            return
        node_type = item.data(0, ROLE_NODE_TYPE)
        dev_id = item.data(0, ROLE_DEVICE_ID)
        menu = QMenu(self)

        if node_type == "device":
            if dev_id in self.sessions:
                act_all = QAction("Play All Channels (Sub Stream)", self)
                act_all.triggered.connect(lambda: self._play_all_channels(dev_id))
                menu.addAction(act_all)
                act_disc = QAction("Disconnect", self)
                act_disc.triggered.connect(lambda: self._disconnect_device(dev_id))
                menu.addAction(act_disc)
            else:
                act_conn = QAction("Connect", self)
                act_conn.triggered.connect(lambda: self._connect_device(dev_id))
                menu.addAction(act_conn)
        elif node_type == "channel":
            ch_no = int(item.data(0, ROLE_CHANNEL_NO))
            label = item.text(0)
            act_main = QAction("Play Main Stream (HD)", self)
            act_main.triggered.connect(
                lambda: self._play_channel_in_target_tile(dev_id, ch_no, label, C.STREAM_MAIN)
            )
            act_sub = QAction("Play Sub Stream", self)
            act_sub.triggered.connect(
                lambda: self._play_channel_in_target_tile(dev_id, ch_no, label, C.STREAM_SUB)
            )
            menu.addAction(act_main)
            menu.addAction(act_sub)

        if menu.actions():
            menu.exec(self.tree.viewport().mapToGlobal(pos))

    # ------------------------------------------------------------------
    # Live View Grid
    # ------------------------------------------------------------------
    def _apply_grid_layout(self, size: int) -> None:
        self.grid_size = size
        self._maximized_tile_idx = None

        for n, btn in self.grid_buttons.items():
            btn.setObjectName("activeGridBtn" if n == size else "")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        # Clear current layout positions without deleting widgets
        while self.grid_layout.count():
            self.grid_layout.takeAt(0)

        total = size * size
        for idx, tile in enumerate(self.tiles):
            if idx < total:
                row, col = divmod(idx, size)
                self.grid_layout.addWidget(tile, row, col)
                tile.show()
            else:
                tile.hide()

        if self.selected_tile_idx >= total:
            self._select_tile(0)

    def _toggle_maximize_tile(self, idx: int) -> None:
        if self._maximized_tile_idx == idx:
            self._apply_grid_layout(self.grid_size)
            return

        self._maximized_tile_idx = idx
        while self.grid_layout.count():
            self.grid_layout.takeAt(0)
        for i, tile in enumerate(self.tiles):
            if i == idx:
                self.grid_layout.addWidget(tile, 0, 0)
                tile.show()
            else:
                tile.hide()

    def _select_tile(self, idx: int) -> None:
        self.selected_tile_idx = idx
        for i, tile in enumerate(self.tiles):
            tile.set_selected(i == idx)
        self._update_ptz_target()

    def _update_ptz_target(self) -> None:
        tile = self.tiles[self.selected_tile_idx]
        if tile.is_playing:
            self.ptz_panel.set_target_text(tile.title_label.text())
        else:
            self.ptz_panel.set_target_text(f"Slot {tile.index + 1} (Idle)")

    def _find_target_tile(self) -> int:
        # Use selected tile if idle, otherwise find first idle visible tile, else overwrite selected
        if not self.tiles[self.selected_tile_idx].is_playing:
            return self.selected_tile_idx
        visible_count = self.grid_size * self.grid_size
        for i in range(visible_count):
            if not self.tiles[i].is_playing:
                return i
        return self.selected_tile_idx

    def _play_channel_in_target_tile(
        self, dev_id: str, channel_no: int, ch_label: str, stream_type: int
    ) -> None:
        self.tabs.setCurrentIndex(0)
        target_idx = self._find_target_tile()
        self._play_in_tile(target_idx, dev_id, channel_no, ch_label, stream_type)
        self._select_tile(target_idx)

    def _play_all_channels(self, dev_id: str) -> None:
        session = self.sessions.get(dev_id)
        if not session:
            return
        self.tabs.setCurrentIndex(0)
        count = len(session.channels)
        if count > 9:
            self._apply_grid_layout(4)
        elif count > 4:
            self._apply_grid_layout(3)
        elif count > 1:
            self._apply_grid_layout(2)
        else:
            self._apply_grid_layout(1)

        max_slots = min(count, 16)
        for i in range(max_slots):
            ch: ChannelInfo = session.channels[i]
            self._play_in_tile(i, dev_id, ch.channel_no, ch.name, C.STREAM_SUB)

    def _play_in_tile(
        self, tile_idx: int, dev_id: str, channel_no: int, ch_label: str, stream_type: int
    ) -> None:
        session = self.sessions.get(dev_id)
        cfg = self.devices.get(dev_id)
        if not session:
            return

        self._stop_tile(tile_idx)
        tile = self.tiles[tile_idx]
        try:
            handle = self.sdk.start_real_play(
                user_id=session.user_id,
                channel=channel_no,
                hwnd=tile.hwnd(),
                stream_type=stream_type,
            )
        except SDKError as exc:
            self.status_bar.showMessage(f"Live view failed: {exc}")
            QMessageBox.warning(self, "Live View Error", str(exc))
            return

        prefix = cfg.name if cfg else session.ip
        tile.set_stream_info(
            device_id=dev_id,
            user_id=session.user_id,
            channel_no=channel_no,
            label=f"{prefix} - {ch_label}",
            stream_type=stream_type,
            real_handle=handle,
        )
        self.status_bar.showMessage(f"Playing {prefix} - {ch_label} in Slot {tile_idx + 1}.")
        self._update_ptz_target()

    def _stop_tile(self, tile_idx: int) -> None:
        tile = self.tiles[tile_idx]
        if tile.is_recording and tile.real_handle >= 0:
            self.sdk.stop_record(tile.real_handle)
        if tile.real_handle >= 0:
            self.sdk.stop_real_play(tile.real_handle)
        tile.clear_stream()
        if tile_idx == self.selected_tile_idx:
            self._update_ptz_target()

    def _stop_all_tiles(self) -> None:
        for i in range(len(self.tiles)):
            if self.tiles[i].is_playing:
                self._stop_tile(i)
        self.status_bar.showMessage("Stopped all live streams.")

    # ------------------------------------------------------------------
    # Snapshot & Recording
    # ------------------------------------------------------------------
    def _snapshot_tile(self, tile_idx: int) -> None:
        tile = self.tiles[tile_idx]
        if not tile.is_playing:
            QMessageBox.information(self, "Snapshot", "Select an active camera tile first.")
            return

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = self.store.snapshots_dir / f"snap_ch{tile.channel_no}_{stamp}.jpg"
        try:
            saved = self.sdk.capture_jpeg(tile.user_id, tile.channel_no, out_path, tile.real_handle)
        except SDKError as exc:
            QMessageBox.warning(self, "Snapshot Failed", str(exc))
            return

        self.status_bar.showMessage(f"Snapshot saved: {saved}")

    def _toggle_record_tile(self, tile_idx: int) -> None:
        tile = self.tiles[tile_idx]
        if not tile.is_playing:
            QMessageBox.information(self, "Record", "Select an active camera tile first.")
            return

        if tile.is_recording:
            self.sdk.stop_record(tile.real_handle)
            saved_path = tile.record_path
            tile.set_recording(False)
            self.status_bar.showMessage(f"Recording stopped: {saved_path}")
        else:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_path = self.store.recordings_dir / f"rec_ch{tile.channel_no}_{stamp}.mp4"
            try:
                saved = self.sdk.start_record(tile.real_handle, out_path)
            except SDKError as exc:
                QMessageBox.warning(self, "Record Failed", str(exc))
                return
            tile.set_recording(True, str(saved))
            self.status_bar.showMessage(f"Recording started: {saved}")

    def _open_captures_folder(self) -> None:
        os.startfile(str(self.store.base_dir))

    # ------------------------------------------------------------------
    # PTZ Control
    # ------------------------------------------------------------------
    def _on_ptz_command(self, command: int, stop: bool, speed: int) -> None:
        tile = self.tiles[self.selected_tile_idx]
        if not tile.is_playing:
            return
        try:
            self.sdk.ptz_control(
                user_id=tile.user_id,
                channel=tile.channel_no,
                command=command,
                stop=stop,
                speed=speed,
                real_handle=tile.real_handle,
            )
        except SDKError as exc:
            if not stop:
                self.status_bar.showMessage(f"PTZ error: {exc}")

    def _on_ptz_preset(self, preset_cmd: int, preset_index: int) -> None:
        tile = self.tiles[self.selected_tile_idx]
        if not tile.is_playing:
            QMessageBox.information(self, "PTZ Preset", "Select an active camera tile first.")
            return
        try:
            self.sdk.ptz_preset(
                user_id=tile.user_id,
                channel=tile.channel_no,
                preset_cmd=preset_cmd,
                preset_index=preset_index,
                real_handle=tile.real_handle,
            )
            self.status_bar.showMessage(f"PTZ Preset #{preset_index} executed.")
        except SDKError as exc:
            QMessageBox.warning(self, "PTZ Preset Error", str(exc))

    # ------------------------------------------------------------------
    # Clean Shutdown
    # ------------------------------------------------------------------
    def closeEvent(self, event) -> None:
        self._stop_all_tiles()
        self.playback_tab.cleanup()
        for dev_id in list(self.sessions.keys()):
            session = self.sessions.pop(dev_id)
            self.sdk.logout(session.user_id)
        self.sdk.cleanup()
        super().closeEvent(event)
