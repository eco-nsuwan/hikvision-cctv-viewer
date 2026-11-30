"""PTZ Control Panel widget (Pan/Tilt, Zoom, Focus, Iris, Speed, Presets)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..sdk import constants as C


class PTZPanel(QWidget):
    """Emits PTZ start/stop commands and preset actions for the selected camera."""

    ptz_command = Signal(int, bool, int)  # (command, stop, speed)
    preset_command = Signal(int, int)  # (preset_cmd, preset_index)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(250)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(10)

        self.target_label = QLabel("Target: None selected")
        self.target_label.setWordWrap(True)
        self.target_label.setStyleSheet("color: #93c5fd; font-weight: 600; padding: 2px;")
        layout.addWidget(self.target_label)

        # Directional Pad
        dir_group = QGroupBox("Pan / Tilt")
        dir_grid = QGridLayout(dir_group)
        dir_grid.setSpacing(5)

        buttons = [
            ("UL", C.UP_LEFT, 0, 0),
            ("Up", C.TILT_UP, 0, 1),
            ("UR", C.UP_RIGHT, 0, 2),
            ("Left", C.PAN_LEFT, 1, 0),
            ("Right", C.PAN_RIGHT, 1, 2),
            ("DL", C.DOWN_LEFT, 2, 0),
            ("Down", C.TILT_DOWN, 2, 1),
            ("DR", C.DOWN_RIGHT, 2, 2),
        ]
        for label, cmd, r, c in buttons:
            btn = self._make_ptz_button(label, cmd)
            dir_grid.addWidget(btn, r, c)

        center_lbl = QLabel("PTZ")
        center_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center_lbl.setStyleSheet("color: #64748b; font-weight: 700;")
        dir_grid.addWidget(center_lbl, 1, 1)
        layout.addWidget(dir_group)

        # Lens Controls
        lens_group = QGroupBox("Lens Control")
        lens_grid = QGridLayout(lens_group)
        lens_grid.setSpacing(6)
        lens_grid.addWidget(self._make_ptz_button("Zoom +", C.ZOOM_IN), 0, 0)
        lens_grid.addWidget(self._make_ptz_button("Zoom -", C.ZOOM_OUT), 0, 1)
        lens_grid.addWidget(self._make_ptz_button("Focus +", C.FOCUS_NEAR), 1, 0)
        lens_grid.addWidget(self._make_ptz_button("Focus -", C.FOCUS_FAR), 1, 1)
        lens_grid.addWidget(self._make_ptz_button("Iris +", C.IRIS_OPEN), 2, 0)
        lens_grid.addWidget(self._make_ptz_button("Iris -", C.IRIS_CLOSE), 2, 1)
        layout.addWidget(lens_group)

        # Speed Slider
        speed_group = QGroupBox("PTZ Speed")
        speed_layout = QHBoxLayout(speed_group)
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(1, 7)
        self.speed_slider.setValue(4)
        self.speed_val_label = QLabel("4")
        self.speed_val_label.setFixedWidth(18)
        self.speed_slider.valueChanged.connect(lambda v: self.speed_val_label.setText(str(v)))
        speed_layout.addWidget(self.speed_slider)
        speed_layout.addWidget(self.speed_val_label)
        layout.addWidget(speed_group)

        # Presets
        preset_group = QGroupBox("Presets (1 - 255)")
        preset_layout = QVBoxLayout(preset_group)
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Preset #:"))
        self.preset_spin = QSpinBox()
        self.preset_spin.setRange(1, 255)
        self.preset_spin.setValue(1)
        row1.addWidget(self.preset_spin)
        preset_layout.addLayout(row1)

        row2 = QHBoxLayout()
        btn_go = QPushButton("Go")
        btn_go.setObjectName("primaryBtn")
        btn_go.clicked.connect(lambda: self.preset_command.emit(C.GOTO_PRESET, self.preset_spin.value()))

        btn_set = QPushButton("Set")
        btn_set.clicked.connect(lambda: self.preset_command.emit(C.SET_PRESET, self.preset_spin.value()))

        btn_clr = QPushButton("Clear")
        btn_clr.clicked.connect(lambda: self.preset_command.emit(C.CLE_PRESET, self.preset_spin.value()))

        row2.addWidget(btn_go)
        row2.addWidget(btn_set)
        row2.addWidget(btn_clr)
        preset_layout.addLayout(row2)
        layout.addWidget(preset_group)

        layout.addStretch(1)

    def _make_ptz_button(self, text: str, command: int) -> QPushButton:
        btn = QPushButton(text)
        btn.setMinimumHeight(32)
        btn.pressed.connect(lambda cmd=command: self.ptz_command.emit(cmd, False, self.speed_slider.value()))
        btn.released.connect(lambda cmd=command: self.ptz_command.emit(cmd, True, self.speed_slider.value()))
        return btn

    def set_target_text(self, text: str) -> None:
        self.target_label.setText(f"Target: {text}")
