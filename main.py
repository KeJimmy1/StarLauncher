"""StarLauncher application entry point."""
import sys
from PySide6.QtGui import QFont, QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication
from ui.main_window import StarLauncher
from resource_utils import resource_path


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("StarLauncher")
    app.setOrganizationName("StarLauncher")
    app.setWindowIcon(QIcon(str(resource_path("assets_app_icon_square.png"))))
    font_id = QFontDatabase.addApplicationFont(str(resource_path("fonts/NotoSansSC-VF.ttf")))
    font_families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    app.setFont(QFont(font_families[0] if font_families else "Microsoft YaHei UI", 11))
    window = StarLauncher()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
