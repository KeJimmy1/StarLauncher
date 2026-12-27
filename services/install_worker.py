from PySide6.QtCore import QThread, Signal
from services.game_service import install_version

class InstallWorker(QThread):
    status = Signal(str)
    progress = Signal(int)
    maximum = Signal(int)
    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(self, version: str, parent=None):
        super().__init__(parent)
        self.version = version

    def run(self):
        callback = {
            "setStatus": lambda value: self.status.emit(str(value)),
            "setProgress": lambda value: self.progress.emit(int(value)),
            "setMax": lambda value: self.maximum.emit(int(value)),
        }
        try:
            install_version(self.version, callback)
            self.succeeded.emit(self.version)
        except Exception as exc:
            self.failed.emit(str(exc))
