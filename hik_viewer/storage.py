"""Local JSON storage for saved NVR/DVR/IPC devices and capture paths."""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List


@dataclass
class DeviceConfig:
    id: str
    name: str
    ip: str
    port: int = 8000
    username: str = "admin"
    password: str = ""
    device_type: str = "Auto (NVR / IPC)"


class DeviceStore:
    def __init__(self, base_dir: Path | None = None):
        if base_dir is None:
            base_dir = Path(__file__).resolve().parent / "data"
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.base_dir / "devices.json"
        self.snapshots_dir = self.base_dir / "snapshots"
        self.recordings_dir = self.base_dir / "recordings"
        self.downloads_dir = self.base_dir / "downloads"
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        self.recordings_dir.mkdir(parents=True, exist_ok=True)
        self.downloads_dir.mkdir(parents=True, exist_ok=True)

    def load_devices(self) -> List[DeviceConfig]:
        if not self.config_file.exists():
            return []
        try:
            raw = json.loads(self.config_file.read_text(encoding="utf-8"))
            return [DeviceConfig(**item) for item in raw]
        except Exception:
            return []

    def save_devices(self, devices: List[DeviceConfig]) -> None:
        payload = [asdict(d) for d in devices]
        self.config_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def new_device(
        name: str,
        ip: str,
        port: int,
        username: str,
        password: str,
        device_type: str = "Auto (NVR / IPC)",
    ) -> DeviceConfig:
        return DeviceConfig(
            id=str(uuid.uuid4())[:8],
            name=name.strip() or ip.strip(),
            ip=ip.strip(),
            port=int(port),
            username=username.strip(),
            password=password,
            device_type=device_type,
        )
