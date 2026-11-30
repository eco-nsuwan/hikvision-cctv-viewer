"""Dialog for adding or editing a Hikvision NVR / DVR / IP Camera."""

from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QVBoxLayout,
)

from ..storage import DeviceConfig, DeviceStore


class DeviceDialog(QDialog):
    def __init__(self, parent=None, device: Optional[DeviceConfig] = None):
        super().__init__(parent)
        self._existing = device
        self.setWindowTitle("Edit Device" if device else "Add Hikvision Device (NVR / DVR / IPC)")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. Office NVR or Front Gate IPC")

        self.ip_edit = QLineEdit()
        self.ip_edit.setPlaceholderText("e.g. 192.168.1.64")

        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(8000)

        self.user_edit = QLineEdit("admin")

        pwd_row = QHBoxLayout()
        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.show_pwd_cb = QCheckBox("Show")
        self.show_pwd_cb.toggled.connect(
            lambda checked: self.pass_edit.setEchoMode(
                QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
            )
        )
        pwd_row.addWidget(self.pass_edit)
        pwd_row.addWidget(self.show_pwd_cb)

        self.type_combo = QComboBox()
        self.type_combo.addItems(["Auto (NVR / IPC)", "NVR / DVR", "IP Camera (IPC)"])

        form.addRow("Device Name:", self.name_edit)
        form.addRow("IP / Hostname:", self.ip_edit)
        form.addRow("SDK Port (default 8000):", self.port_spin)
        form.addRow("Username:", self.user_edit)
        form.addRow("Password:", pwd_row)
        form.addRow("Device Type:", self.type_combo)
        layout.addLayout(form)

        if device:
            self.name_edit.setText(device.name)
            self.ip_edit.setText(device.ip)
            self.port_spin.setValue(device.port)
            self.user_edit.setText(device.username)
            self.pass_edit.setText(device.password)
            idx = self.type_combo.findText(device.device_type)
            if idx >= 0:
                self.type_combo.setCurrentIndex(idx)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate_and_accept(self) -> None:
        if not self.ip_edit.text().strip():
            QMessageBox.warning(self, "Validation", "Please enter the device IP address or hostname.")
            self.ip_edit.setFocus()
            return
        if not self.user_edit.text().strip():
            QMessageBox.warning(self, "Validation", "Please enter the username.")
            self.user_edit.setFocus()
            return
        self.accept()

    def get_device_config(self) -> DeviceConfig:
        if self._existing:
            return DeviceConfig(
                id=self._existing.id,
                name=self.name_edit.text().strip() or self.ip_edit.text().strip(),
                ip=self.ip_edit.text().strip(),
                port=self.port_spin.value(),
                username=self.user_edit.text().strip(),
                password=self.pass_edit.text(),
                device_type=self.type_combo.currentText(),
            )
        return DeviceStore.new_device(
            name=self.name_edit.text(),
            ip=self.ip_edit.text(),
            port=self.port_spin.value(),
            username=self.user_edit.text(),
            password=self.pass_edit.text(),
            device_type=self.type_combo.currentText(),
        )
