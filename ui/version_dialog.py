"""Version picker dialog with non-blocking official manifest loading."""
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (
    QDialog, QComboBox, QLabel, QVBoxLayout, QHBoxLayout
)
from services.minecraft_versions import fetch_minecraft_versions
from widgets.bilingual import BilingualButton, set_bilingual_label


class VersionLoader(QThread):
    loaded = Signal(list)
    failed = Signal(str)

    def run(self):
        try:
            entries = fetch_minecraft_versions()
            self.loaded.emit(entries)
        except Exception as exc:
            self.failed.emit(str(exc))


class VersionDialog(QDialog):
    def __init__(self, current_version="1.21.8", parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择游戏版本 | Choose Game Version")
        self.setMinimumSize(480, 350)
        self.setStyleSheet("""
            QDialog { background-color: #fffefa; color: #2b382f; }
            QLabel { color: #2b382f; font-size: 13px; }
            QComboBox {
                background-color: #fff; color: #344239;
                border: 1px solid #dce2d9; border-radius: 10px;
                padding: 10px 12px; min-height: 24px;
            }
            QComboBox QAbstractItemView {
                background-color: #fff; color: #344239;
                selection-background-color: #e7efe6;
                selection-color: #263b2d; border: 1px solid #dce2d9;
            }
            QPushButton {
                background-color: #f5f6f1; color: #35453b;
                border: 1px solid #dce2d9; border-radius: 10px;
                padding: 10px 14px; min-height: 24px;
            }
            QPushButton:hover { background-color: #eef2e9; }
            QPushButton:pressed { background-color: #e2e9e0; }
            QPushButton:disabled { background-color: #f2f3ef; color: #a8afa8; }
            QPushButton#primary { background-color: #4c8063; color: white; border-color: #4c8063; font-weight: 700; }
            QPushButton#primary:hover { background-color: #3f7056; }
            QPushButton QLabel#buttonChinese { color:#35453b; font-size:13px; font-weight:600; }
            QPushButton QLabel#buttonEnglish { color:#879188; font-size:10px; }
            QPushButton#primary QLabel#buttonChinese { color:white; }
            QPushButton#primary QLabel#buttonEnglish { color:rgba(255,255,255,215); }
        """)
        self._current_version = current_version
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        title = QLabel()
        title.setStyleSheet("font-size: 22px; font-weight: bold; color:#25352d;")
        set_bilingual_label(title,"选择 Minecraft 版本","CHOOSE A MINECRAFT VERSION",english_size=11)
        layout.addWidget(title)

        self.version_list = QComboBox()
        self.version_list.setEnabled(False)
        self.version_list.addItem("正在加载官方版本… / Loading official releases…")
        layout.addWidget(self.version_list)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #78857b; font-size: 13px;")
        set_bilingual_label(self.status_label,"正在连接 Mojang 官方版本清单…","Connecting to the official Mojang version manifest…",english_size=10)
        layout.addWidget(self.status_label)

        buttons = QHBoxLayout()
        self.retry_button = BilingualButton("重新加载","Reload")
        self.retry_button.clicked.connect(self.load_versions)
        self.confirm_button = BilingualButton("确认选择","Confirm")
        self.confirm_button.setObjectName("primary")
        self.confirm_button.setTextColors("#ffffff","rgba(255,255,255,215)",chinese_size=13,english_size=10)
        self.confirm_button.setEnabled(False)
        self.confirm_button.clicked.connect(self.accept)
        cancel_button = BilingualButton("取消","Cancel")
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.retry_button)
        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(self.confirm_button)
        layout.addLayout(buttons)
        self.load_versions()

    def load_versions(self):
        self.retry_button.setEnabled(False)
        self.confirm_button.setEnabled(False)
        self.version_list.setEnabled(False)
        self.version_list.clear()
        self.version_list.addItem("正在加载官方版本… / Loading official releases…")
        set_bilingual_label(self.status_label,"正在连接 Mojang 官方版本清单…","Connecting to the official Mojang version manifest…",english_size=10)
        self.loader = VersionLoader(self)
        self.loader.loaded.connect(self._on_loaded)
        self.loader.failed.connect(self._on_failed)
        self.loader.finished.connect(lambda: self.retry_button.setEnabled(True))
        self.loader.start()

    def _on_loaded(self, versions):
        self.version_list.clear()
        releases = [v for v in versions if v.get("type") == "release"]
        for version in releases:
            self.version_list.addItem(version["id"])
        if not releases:
            self._on_failed("官方清单中没有找到正式版")
            return
        index = self.version_list.findText(self._current_version)
        if index >= 0:
            self.version_list.setCurrentIndex(index)
        self.version_list.setEnabled(True)
        self.confirm_button.setEnabled(True)
        set_bilingual_label(self.status_label,f"已加载 {len(releases)} 个正式版。版本信息来自 Mojang 官方清单。",f"Loaded {len(releases)} releases from the Mojang manifest.",english_size=10)

    def _on_failed(self, message):
        self.version_list.clear()
        self.version_list.addItem("加载失败，请重试 / Load failed; please retry")
        self.version_list.setEnabled(False)
        self.confirm_button.setEnabled(False)
        set_bilingual_label(self.status_label,f"官方版本加载失败：{message}",f"Could not load releases: {message}. Check your connection and reload.",english_size=10)

    def selected_version(self):
        return self.version_list.currentText()

    def closeEvent(self, event):
        if hasattr(self, "loader") and self.loader.isRunning():
            self.loader.quit()
            self.loader.wait(1000)
        super().closeEvent(event)
