"""StarLauncher Windows-first launcher UI."""
import os
import shutil
import webbrowser
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QLinearGradient, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QFrame, QLabel, QMainWindow, QPushButton, QVBoxLayout, QHBoxLayout,
    QWidget, QDialog, QComboBox, QLineEdit, QMessageBox, QProgressBar,
    QInputDialog, QSpinBox, QDialogButtonBox, QGridLayout, QFileDialog, QPlainTextEdit
)
from ui.version_dialog import VersionDialog
from widgets.glass_card import GlassCard
from widgets.bilingual import BilingualButton, set_bilingual_label
from services.game_service import (
    get_versions, installed_versions, launch_game, load_accounts,
    add_offline_account, APP_DIR, GAME_DIR, get_game_dir, set_game_dir, delete_version,
    get_config, save_config, microsoft_login, remove_account, LAUNCH_LOG
)
from services.install_worker import InstallWorker
from resource_utils import resource_path

APP_STYLE = '''
QMainWindow, QWidget { background:#f6f7f2; color:#24312b; font-size:14px; }
QFrame#sidebar { background:#fffefa; border:1px solid #e7e9e1; border-radius:22px; }
QFrame#glass { background:#fffefa; border:1px solid #e6e9e1; border-radius:20px; }
QFrame#glass[hovered="true"] { border:1px solid #cdd9cb; }
QLabel { color:#26332c; background:transparent; border:0; }
QLabel#brand {font-family:"Georgia";font-size:23px;font-weight:700;color:#2e6049;}
QLabel#eyebrow {font-size:11px;font-weight:700;color:#829084;}
QLabel#heading{font-size:30px;font-weight:700;color:#25352d;}
QLabel#sectionTitle{font-size:19px;font-weight:700;color:#2c3b32;}
QLabel#heroEyebrow{color:rgba(255,255,255,225);font-size:11px;font-weight:700;}
QLabel#heroTitle{color:#fff;font-size:34px;font-weight:700;}
QLabel#heroCaption{color:rgba(255,255,255,220);font-size:15px;}
QLabel#muted{color:#7b877e;font-size:14px;}
QLabel#settingTitle {font-size:18px;font-weight:700;color:#2c3b32;}
QLabel#settingValue {font-size:14px;color:#66746b;}
QPushButton {color:#35453b;background:#f5f6f1;border:1px solid #e0e5dc;border-radius:10px;padding:11px 16px;}
QPushButton:hover{background:#eef2e9;border:1px solid #ccd8ca;} QPushButton:disabled{color:#a8afa8;background:#f2f3ef;}
QPushButton#nav{color:#637168;border:1px solid transparent;text-align:left;padding:8px 12px;background:transparent;font-size:15px;}
QPushButton#nav:hover{color:#304b3b;background:#f2f5ef;border:1px solid #e6ebe3;}
QPushButton#nav:checked{color:#fff;background:#4c8063;border:1px solid #4c8063;font-weight:700;}
QPushButton QLabel#buttonChinese{font-size:14px;font-weight:650;color:#35453b;}
QPushButton QLabel#buttonEnglish{font-size:10px;font-weight:500;color:#879188;}
QPushButton#nav QLabel#buttonChinese{font-size:15px;color:#637168;}
QPushButton#nav QLabel#buttonEnglish{font-size:10px;color:#89958c;}
QPushButton#nav:checked QLabel#buttonChinese{color:#fff;}
QPushButton#nav:checked QLabel#buttonEnglish{color:rgba(255,255,255,205);}
QPushButton#primary QLabel#buttonChinese{color:#fff;}
QPushButton#primary QLabel#buttonEnglish{color:rgba(255,255,255,215);}
QPushButton#launch{color:#fff;font-size:16px;font-weight:700;padding:13px 24px;border:1px solid #397657;background:#4c8063;}
QPushButton#launch:hover{background:#3f7056;border:1px solid #35684d;}
QPushButton#launch QLabel#buttonChinese{font-size:16px;color:#fff;}
QPushButton#launch QLabel#buttonEnglish{font-size:10px;color:rgba(255,255,255,215);}
QPushButton#smallAction {padding:8px 13px;min-width:76px;}
QComboBox,QLineEdit,QSpinBox{color:#344239;background:#fff;border:1px solid #dce2d9;border-radius:10px;padding:10px 13px;min-height:25px;selection-background-color:#9ab9a0;}
QComboBox:hover,QLineEdit:focus,QSpinBox:focus{border:1px solid #89a992;background:#fff;}
QComboBox::drop-down{width:30px;border:0;border-left:1px solid #edf0eb;border-top-right-radius:9px;border-bottom-right-radius:9px;}
QComboBox QAbstractItemView{outline:0;padding:5px;border:1px solid #dce2d9;border-radius:8px;background:#fff;color:#344239;selection-background-color:#e7efe6;selection-color:#263b2d;}
QComboBox QAbstractItemView::item{min-height:30px;padding:6px 10px;}
QProgressBar{color:#506356;background:#edf0ea;border:1px solid #e0e5dc;border-radius:7px;text-align:center;min-height:12px;max-height:12px;}
QProgressBar::chunk{background:#6e9a79;border-radius:6px;}
QStatusBar {color:#7b877e;background:#f6f7f2;border-top:1px solid #e7e9e1;}
QMessageBox { background:#fffefa; } QMessageBox QLabel { color:#344239;background:transparent;font-size:14px;min-width:360px; }
QMessageBox QPushButton { color:#35453b;background:#f5f6f1;border:1px solid #dce2d9;border-radius:8px;padding:8px 20px;min-width:80px; } QMessageBox QPushButton:hover { background:#eef2e9; }
'''


class ScenicBanner(QFrame):
    """A cropped landscape banner with a soft, readable editorial overlay."""
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self._image = QPixmap(str(image_path))
        self.setObjectName("scenicBanner")
        self.setMinimumHeight(170)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        bounds = self.rect().adjusted(0, 0, -1, -1)
        clip = QPainterPath()
        clip.addRoundedRect(bounds, 20, 20)
        painter.setClipPath(clip)
        if not self._image.isNull():
            scaled = self._image.scaled(
                self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            source_x = max(0, (scaled.width() - self.width()) // 2)
            source_y = max(0, (scaled.height() - self.height()) // 2)
            painter.drawPixmap(
                0, 0, self.width(), self.height(), scaled,
                source_x, source_y, self.width(), self.height(),
            )
        else:
            painter.fillRect(bounds, QColor("#788d79"))
        overlay = QLinearGradient(0, 0, self.width(), 0)
        overlay.setColorAt(0.0, QColor(24, 40, 31, 205))
        overlay.setColorAt(0.48, QColor(24, 40, 31, 115))
        overlay.setColorAt(0.82, QColor(24, 40, 31, 15))
        overlay.setColorAt(1.0, QColor(24, 40, 31, 0))
        painter.fillRect(bounds, overlay)
        painter.setClipping(False)
        painter.setPen(QColor(255, 255, 255, 110))
        painter.drawPath(clip)


class OfflineProfileDialog(QDialog):
    """A styled, Chinese-language dialog for creating an offline profile."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("创建离线档案 | Create Offline Profile")
        self.setModal(True)
        self.setFixedWidth(440)
        self.setStyleSheet("""
            QDialog { background: #fffefa; border: 1px solid #e2e7df; }
            QLabel { color: #2b382f; background: transparent; }
            QLabel#dialogTitle { font-size: 22px; font-weight: 700; }
            QLabel#hint { color: #78857b; font-size: 13px; }
            QLabel#error { color: #b64b40; font-size: 13px; }
            QLineEdit { color: #344239; background: white; border: 1px solid #dce2d9;
                        border-radius: 10px; padding: 12px 14px; font-size: 15px; }
            QLineEdit:focus { border: 2px solid #89a992; background: white; }
            QPushButton { color: #35453b; background: #f5f6f1; border: 1px solid #dce2d9;
                          border-radius: 9px; padding: 9px 22px; min-width: 76px; }
            QPushButton:hover { background: #eef2e9; }
            QPushButton#primary { color: white; border: 0; font-weight: 600;
                background: #4c8063; }
            QPushButton#primary:hover { background: #3f7056; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 22)
        layout.setSpacing(12)
        title = QLabel()
        title.setObjectName("dialogTitle")
        set_bilingual_label(title, "创建离线档案", "Create Offline Profile", english_size=12)
        hint = QLabel()
        hint.setObjectName("hint")
        set_bilingual_label(
            hint,
            "设置一个游戏昵称，用于本地单人游戏或允许离线玩家的服务器。",
            "Choose a name for single-player or servers that allow offline profiles.",
            english_size=11,
        )
        hint.setWordWrap(True)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("玩家昵称 / Player name")
        self.name_input.setMaxLength(16)
        self.name_input.returnPressed.connect(self.accept)
        self.error_label = QLabel()
        self.error_label.setObjectName("hint")
        set_bilingual_label(self.error_label, "支持 1–16 位英文字母、数字和下划线", "1–16 letters, numbers or underscores")
        buttons = QHBoxLayout()
        buttons.addStretch()
        self.cancel_button = BilingualButton("取消", "Cancel")
        self.cancel_button.clicked.connect(self.reject)
        self.create_button = BilingualButton("创建档案", "Create Profile")
        self.create_button.setObjectName("primary")
        self.create_button.setTextColors("#ffffff","rgba(255,255,255,215)")
        self.create_button.clicked.connect(self.accept)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.create_button)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addSpacing(5)
        layout.addWidget(self.name_input)
        layout.addWidget(self.error_label)
        layout.addSpacing(8)
        layout.addLayout(buttons)
        self.name_input.setFocus()

    def accept(self):
        name = self.name_input.text().strip()
        if not name or len(name) > 16 or not name.replace("_", "").isalnum() or not name.isascii():
            set_bilingual_label(self.error_label, "昵称格式不正确：请使用 1–16 位英文字母、数字或下划线。", "Use 1–16 letters, numbers or underscores.")
            self.error_label.setStyleSheet("color: #b64b40;")
            self.name_input.setFocus()
            return
        super().accept()

    def profile_name(self):
        return self.name_input.text().strip()


class MemoryDialog(QDialog):
    """Styled memory allocation dialog matching StarLauncher's light theme."""
    def __init__(self, parent=None, default=4096):
        super().__init__(parent)
        self.setWindowTitle("内存分配 | Memory Allocation")
        self.setModal(True)
        self.setFixedWidth(430)
        self.setStyleSheet("""
            QDialog { background:#fffefa; border:1px solid #e2e7df; }
            QLabel { color:#2b382f; background:transparent; }
            QLabel#dialogTitle { font-size:22px; font-weight:700; }
            QLabel#hint { color:#78857b; font-size:13px; }
            QSpinBox { color:#344239; background:white; border:1px solid #dce2d9;
                border-radius:10px; padding:10px 12px; font-size:16px; min-height:24px; }
            QSpinBox:focus { border:2px solid #89a992; }
            QSpinBox::up-button, QSpinBox::down-button {
                background:#eef2e9; border:0; width:24px; border-radius:4px; }
            QPushButton { color:#35453b; background:#f5f6f1; border:1px solid #dce2d9;
                border-radius:9px; padding:9px 22px; min-width:82px; }
            QPushButton:hover { background:#eef2e9; }
            QPushButton#primary { color:white; border:0; font-weight:600;
                background:#4c8063; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        title = QLabel()
        title.setObjectName("dialogTitle")
        set_bilingual_label(title, "分配游戏内存", "Allocate Game Memory", english_size=12)
        hint = QLabel()
        hint.setObjectName("hint")
        set_bilingual_label(hint, "建议根据电脑可用内存调整。不要分配超过电脑物理内存的一半。", "Choose an amount that fits your PC. Keep at least half for Windows.")
        hint.setWordWrap(True)
        self.memory = QSpinBox()
        self.memory.setRange(1024, 32768)
        self.memory.setSingleStep(512)
        self.memory.setSuffix(" MB")
        self.memory.setValue(default)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = BilingualButton("取消", "Cancel")
        cancel.clicked.connect(self.reject)
        confirm = BilingualButton("确认启动", "Launch Game")
        confirm.setObjectName("primary")
        confirm.setTextColors("#ffffff","rgba(255,255,255,215)")
        confirm.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addWidget(self.memory)
        layout.addLayout(buttons)

    def value(self):
        return self.memory.value()


class MicrosoftConfigDialog(QDialog):
    """Purpose-built themed configuration dialog for the Microsoft app registration."""
    def __init__(self, parent=None, client_id="", redirect_uri="http://localhost"):
        super().__init__(parent)
        self.setWindowTitle("Microsoft 应用配置 | Microsoft App Setup")
        self.setModal(True)
        self.setMinimumWidth(520)
        self.setStyleSheet("""
            QDialog { background:#fffefa; border:1px solid #e2e7df; }
            QLabel { color:#2b382f; background:transparent; }
            QLabel#dialogTitle { font-size:22px; font-weight:800; }
            QLabel#hint { color:#78857b; font-size:13px; }
            QLineEdit { color:#344239; background:white; border:1px solid #dce2d9; border-radius:11px; padding:12px; min-height:24px; }
            QLineEdit:focus { border:2px solid #89a992; background:white; }
            QPushButton { color:#35453b; background:#f5f6f1; border:1px solid #dce2d9; border-radius:10px; padding:10px 22px; min-width:85px; }
            QPushButton:hover { background:#eef2e9; }
            QPushButton#primary { color:white; border:0; font-weight:700; background:#4c8063; }
        """)
        layout=QVBoxLayout(self); layout.setContentsMargins(26,24,26,22); layout.setSpacing(12)
        title=QLabel(); title.setObjectName("dialogTitle")
        set_bilingual_label(title, "连接 Microsoft 正版账号", "Connect a Microsoft Account", english_size=12)
        hint=QLabel(); hint.setObjectName("hint")
        set_bilingual_label(hint, "填写 Microsoft Entra 应用注册中的 Client ID 和桌面应用重定向 URI。两项必须与应用后台配置一致。", "Enter the Client ID and desktop redirect URI from your Microsoft Entra app registration.")
        hint.setWordWrap(True)
        self.client_id=QLineEdit(client_id); self.client_id.setPlaceholderText("Application (client) ID")
        self.redirect_uri=QLineEdit(redirect_uri); self.redirect_uri.setPlaceholderText("例如：http://localhost / Example: http://localhost")
        self.redirect_uri.setClearButtonEnabled(True)
        buttons=QHBoxLayout(); buttons.addStretch()
        cancel=BilingualButton("取消", "Cancel"); cancel.clicked.connect(self.reject)
        ok=BilingualButton("保存并继续", "Save & Continue"); ok.setObjectName("primary"); ok.setTextColors("#ffffff","rgba(255,255,255,215)"); ok.clicked.connect(self.accept)
        buttons.addWidget(cancel); buttons.addWidget(ok)
        layout.addWidget(title); layout.addWidget(hint)
        client_label=QLabel(); set_bilingual_label(client_label, "应用 Client ID", "Application Client ID")
        redirect_label=QLabel(); set_bilingual_label(redirect_label, "重定向 URI", "Redirect URI")
        layout.addWidget(client_label); layout.addWidget(self.client_id)
        layout.addWidget(redirect_label); layout.addWidget(self.redirect_uri)
        layout.addSpacing(5); layout.addLayout(buttons)
    def values(self):
        return self.client_id.text().strip(), self.redirect_uri.text().strip()


class StarLauncher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_version = "1.21.8"
        self.current_account = None
        self.install_worker = None
        self.launch_process = None
        self.version_label = None
        self.versions_page_label = None
        self.setWindowTitle("StarLauncher | Minecraft Java 启动器")
        self.setWindowIcon(QIcon(str(resource_path("assets_app_icon_square.png"))))
        self.resize(1240, 800); self.setMinimumSize(1040, 680); self.setStyleSheet(APP_STYLE)
        central=QWidget(); self.setCentralWidget(central); root=QHBoxLayout(central); root.setContentsMargins(24,24,24,20); root.setSpacing(20)
        sidebar=QFrame(); sidebar.setObjectName("sidebar"); sidebar.setFixedWidth(238); sl=QVBoxLayout(sidebar); sl.setContentsMargins(18,22,18,18); sl.setSpacing(7)
        brand=QLabel("StarLauncher"); brand.setObjectName("brand"); sl.addWidget(brand)
        tag=QLabel("MINECRAFT JAVA EDITION"); tag.setObjectName("eyebrow"); sl.addWidget(tag); sl.addSpacing(22)
        self.nav_buttons=[]
        for label,english,name,icon_name in [
            ("首页","HOME","首页","home"),
            ("游戏版本","VERSIONS","游戏版本","versions"),
            ("账户管理","ACCOUNTS","账户管理","accounts"),
            ("设置","SETTINGS","设置","settings"),
        ]:
            b=BilingualButton(label,english,icon_path=resource_path(f"assets_nav_{icon_name}.png"),icon_size=44)
            b.setObjectName("nav"); b.setMinimumHeight(62)
            b.setTextColors("#637168","#89958c",chinese_size=15,english_size=10)
            b.setProperty("pageName",name)
            b.setCheckable(True); b.clicked.connect(lambda checked=False,n=name:self.change_page(n))
            sl.addWidget(b); self.nav_buttons.append(b)
        sl.addStretch()
        footer=QLabel(); footer.setObjectName("muted")
        set_bilingual_label(footer,"为每一次探索做好准备","READY FOR EVERY ADVENTURE",english_size=10)
        footer.setAlignment(Qt.AlignmentFlag.AlignLeft); sl.addWidget(footer); root.addWidget(sidebar)
        # 右侧内容区与下载状态区分离：页面切换时只销毁页面内容，
        # 下载进度控件始终存在，避免 QProgressBar/QLabel 被 deleteLater 后继续访问。
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(14)

        self.content = QVBoxLayout()
        self.content.setSpacing(18)
        right_layout.addLayout(self.content, 1)

        self.progress_panel = self.card()
        progress_layout = QVBoxLayout(self.progress_panel)
        progress_layout.setContentsMargins(16, 10, 16, 10)
        progress_layout.setSpacing(6)

        progress_header = QHBoxLayout()
        self.progress_text = QLabel()
        self.progress_text.setObjectName("muted")
        set_bilingual_label(self.progress_text,"准备就绪","READY",english_size=10)
        self.progress_percent = QLabel("0%")
        self.progress_percent.setStyleSheet("font-size:14px;font-weight:700;color:#4d7257;")
        self.progress_percent.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        progress_header.addWidget(self.progress_text, 1)
        progress_header.addWidget(self.progress_percent)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setVisible(False)
        progress_layout.addLayout(progress_header)
        progress_layout.addWidget(self.progress)
        self.progress_panel.setVisible(True)
        right_layout.addWidget(self.progress_panel)

        root.addWidget(right_panel, 1)
        self.statusBar().showMessage(f"游戏目录 / Game directory: {get_game_dir()}")
        self.change_page("首页")

    def clear_content(self):
        self.version_label=None; self.versions_page_label=None
        while self.content.count():
            item=self.content.takeAt(0); w=item.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def change_page(self,name):
        for b in self.nav_buttons:
            active = b.property("pageName") == name
            b.setChecked(active)
            b.setTextColors("#ffffff" if active else "#637168", "rgba(255,255,255,205)" if active else "#89958c", chinese_size=15, english_size=10)
        self.clear_content()
        {"首页":self.show_home,"游戏版本":self.show_versions,"账户管理":self.show_accounts,"设置":self.show_settings}.get(name,self.show_home)()

    def card(self):
        w=GlassCard(); w.setObjectName("glass"); return w

    def show_home(self):
        banner=ScenicBanner(resource_path("assets_reference_autumn.jpg"))
        banner.setFixedHeight(218)
        banner_layout=QVBoxLayout(banner); banner_layout.setContentsMargins(28,22,28,22); banner_layout.setSpacing(7)
        eyebrow=QLabel("A NEW CHAPTER IN YOUR MINECRAFT WORLD"); eyebrow.setObjectName("heroEyebrow")
        hero_title=QLabel(); hero_title.setObjectName("heroTitle")
        set_bilingual_label(hero_title,"走进属于你的方块世界","STEP INTO YOUR BLOCK WORLD",english_size=13,english_color="#f0f2eb")
        caption=QLabel(); caption.setObjectName("heroCaption")
        set_bilingual_label(caption,"选好版本与档案，轻松开启下一段冒险。","Choose a version and profile to begin.",english_size=11,english_color="#e2e8e3")
        banner_layout.addWidget(eyebrow); banner_layout.addWidget(hero_title); banner_layout.addWidget(caption); banner_layout.addStretch()
        self.content.addWidget(banner)
        panel=self.card(); l=QVBoxLayout(panel); l.setContentsMargins(24,20,24,22); l.setSpacing(12)
        header=QHBoxLayout(); header.setSpacing(12)
        title=QLabel(); title.setObjectName("sectionTitle")
        set_bilingual_label(title,"快速启动","QUICK PLAY",english_size=10)
        sub=QLabel(); sub.setObjectName("muted")
        set_bilingual_label(sub,"把常用选择放在一起，准备好就出发。","Your version and profile, ready in one place.",english_size=10)
        title_block=QVBoxLayout(); title_block.setSpacing(3); title_block.addWidget(title); title_block.addWidget(sub)
        header.addLayout(title_block); header.addStretch()
        l.addLayout(header)

        fields=QGridLayout(); fields.setHorizontalSpacing(16); fields.setVerticalSpacing(7)
        version_label=QLabel(); version_label.setObjectName("eyebrow")
        account_label=QLabel(); account_label.setObjectName("eyebrow")
        set_bilingual_label(version_label,"游戏版本","GAME VERSION",english_size=9)
        set_bilingual_label(account_label,"玩家档案","PLAYER PROFILE",english_size=9)
        self.home_version=QComboBox(); self.refresh_version_choices(self.home_version); self.home_version.setMinimumHeight(42)
        self.home_account=QComboBox(); self.refresh_account_choices(self.home_account); self.home_account.setMinimumHeight(42)
        fields.addWidget(version_label,0,0); fields.addWidget(account_label,0,1)
        fields.addWidget(self.home_version,1,0); fields.addWidget(self.home_account,1,1)
        fields.setColumnStretch(0,1); fields.setColumnStretch(1,1)
        l.addLayout(fields)

        actions=QHBoxLayout(); actions.addStretch()
        install=BilingualButton("下载 / 修复版本","Install / Repair")
        install.clicked.connect(lambda:self.begin_install(self.home_version.currentText()))
        launch=BilingualButton("启动游戏","Launch Game"); launch.setObjectName("launch"); launch.setTextColors("#ffffff","rgba(255,255,255,215)",chinese_size=16,english_size=10); launch.setMinimumHeight(54); launch.setMinimumWidth(174)
        launch.clicked.connect(lambda:self.start_game(self.home_version.currentText()))
        actions.addWidget(install); actions.addWidget(launch); l.addLayout(actions)
        self.content.addWidget(panel)
        info=self.card(); il=QHBoxLayout(info); il.setContentsMargins(22,16,22,16); il.setSpacing(18)
        summary=QVBoxLayout(); summary.setSpacing(5)
        it=QLabel(); it.setObjectName("sectionTitle")
        set_bilingual_label(it,"本机安装概况","LOCAL INSTALLATIONS",english_size=10)
        self.installed_label=QLabel(); self.installed_label.setObjectName("muted")
        versions_text=", ".join(installed_versions()) or "暂无 / None"
        set_bilingual_label(self.installed_label,"已安装："+versions_text,"INSTALLED: "+versions_text,english_size=10)
        self.installed_label.setWordWrap(True)
        summary.addWidget(it); summary.addWidget(self.installed_label)
        separator=QFrame(); separator.setFrameShape(QFrame.Shape.VLine); separator.setStyleSheet("color:#e7eae3;")
        directory=QVBoxLayout(); directory.setSpacing(5)
        directory_title=QLabel(); directory_title.setObjectName("eyebrow")
        set_bilingual_label(directory_title,"游戏目录","GAME DIRECTORY",english_size=9)
        directory_path=QLabel(str(get_game_dir())); directory_path.setObjectName("settingValue"); directory_path.setWordWrap(True)
        directory.addWidget(directory_title); directory.addWidget(directory_path)
        il.addLayout(summary,2); il.addWidget(separator); il.addLayout(directory,3)
        self.content.addWidget(info)

    def refresh_version_choices(self,combo):
        combo.clear()
        versions = sorted(installed_versions(), key=lambda value: tuple(
            int(part) if part.isdigit() else part for part in value.replace("-", ".").split(".")
        ), reverse=True)
        if versions:
            combo.addItems(versions)
            combo.setToolTip("这里只显示已经安装、可以直接启动的版本。要安装其他版本，请进入「游戏版本」页面。\nInstalled versions only. Browse more releases on the Versions page.")
        else:
            combo.addItem(self.current_version)
            combo.setToolTip("当前还没有安装版本。请先下载并安装 Minecraft。\nNo versions are installed yet. Browse and install one from the Versions page.")
        index = combo.findText(self.current_version)
        if index >= 0:
            combo.setCurrentIndex(index)
        combo.setMinimumWidth(190)
        combo.setMaxVisibleItems(18)
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(10)

    def refresh_account_choices(self,combo):
        combo.clear(); accounts=load_accounts()
        if not accounts: combo.addItem("请先创建离线档案 / Create an offline profile")
        for a in accounts:
            account_type = "正版 / Microsoft" if a["type"] == "microsoft" else "离线 / Offline"
            combo.addItem(f"{a['name']}（{account_type}）",a)

    def begin_install(self,version):
        if not version: return
        if self.install_worker and self.install_worker.isRunning():
            QMessageBox.information(self,"正在安装 | Installation in Progress","当前已有安装任务，请等待完成。\n\nPlease wait for the current installation to finish."); return
        self.progress.setVisible(True); self.progress.setValue(0); self.progress_percent.setText("0%")
        set_bilingual_label(self.progress_text,f"正在准备安装 {version}…",f"Preparing {version}…",english_size=10)
        self.install_worker=InstallWorker(version,self)
        self.install_worker.status.connect(self.progress_text.setText)
        self.install_worker.progress.connect(self.progress.setValue)
        self.install_worker.progress.connect(self.update_progress_percent)
        self.install_worker.maximum.connect(self.progress.setMaximum)
        self.install_worker.maximum.connect(lambda _value: self.update_progress_percent(self.progress.value()))
        self.install_worker.succeeded.connect(self.install_done); self.install_worker.failed.connect(self.install_failed); self.install_worker.start()

    def update_progress_percent(self, value):
        maximum = max(1, self.progress.maximum())
        percent = max(0, min(100, round(value * 100 / maximum)))
        self.progress_percent.setText(f"{percent}%")

    def install_done(self,version):
        self.progress.setValue(100); self.progress_percent.setText("100%")
        set_bilingual_label(self.progress_text,f"{version} 安装 / 校验完成",f"{version} installed and verified",english_size=10)
        self.statusBar().showMessage(f"{version} 已准备就绪  |  {version} is ready",5000)
        if hasattr(self,"installed_label") and self.installed_label:
            versions_text=", ".join(installed_versions()) or "暂无 / None"
            set_bilingual_label(self.installed_label,"已安装："+versions_text,"INSTALLED: "+versions_text,english_size=10)
        if hasattr(self,"home_version"): self.refresh_version_choices(self.home_version)

    def install_failed(self,message):
        set_bilingual_label(self.progress_text,"安装失败","INSTALL FAILED",english_size=10)
        QMessageBox.critical(self,"安装失败 | Install Failed",f"{message}\n\nPlease review the details above.")

    def start_game(self,version):
        account_data=self.home_account.currentData() if hasattr(self,"home_account") else None
        if not account_data:
            QMessageBox.warning(self,"缺少玩家档案 | No Player Profile","请先创建离线档案，或登录 Microsoft 正版账号。\n\nCreate an offline profile or sign in with a Microsoft account first."); return
        java=None  # 交由服务层扫描本机已安装的 Java，并选择满足版本要求的运行时
        memory_dialog = MemoryDialog(self, default=4096)
        if memory_dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.launch_process = launch_game(version,account_data,java,memory_dialog.value())
            self.statusBar().showMessage(f"已创建 Minecraft {version} 进程，正在检查启动状态… | Checking Minecraft {version} startup…",5000)
            QTimer.singleShot(5000, self.check_launch_process)
        except Exception as exc:
            QMessageBox.critical(self,"启动失败 | Launch Failed",f"{exc}\n\nMinecraft could not be started.")

    def check_launch_process(self):
        process = self.launch_process
        if process is None:
            return
        code = process.poll()
        if code is None:
            self.statusBar().showMessage("Minecraft 进程仍在运行。若没有窗口，请查看启动诊断日志。 | Minecraft is running. Check the launch log if no window appears.", 10000)
            return
        try:
            handle = getattr(process, "_starlauncher_log_handle", None)
            if handle:
                handle.close()
        except Exception:
            pass
        log_path = getattr(process, "_starlauncher_log_path", str(LAUNCH_LOG))
        QMessageBox.critical(self, "Minecraft 启动失败 | Minecraft Launch Failed", f"游戏进程已退出，退出码：{code}\n启动日志：{log_path}\n\nThe game process exited with code {code}. Please review the launch log.")

    def show_versions(self):
        banner=ScenicBanner(resource_path("assets_reference_mountains.jpg"))
        banner.setFixedHeight(175)
        banner_layout=QVBoxLayout(banner); banner_layout.setContentsMargins(26,20,26,18); banner_layout.setSpacing(6)
        eyebrow=QLabel("COLLECT YOUR FAVORITE WORLDS"); eyebrow.setObjectName("heroEyebrow")
        title=QLabel(); title.setObjectName("heroTitle")
        set_bilingual_label(title,"游戏版本","GAME VERSIONS",english_size=13,english_color="#f0f2eb")
        desc=QLabel(); desc.setObjectName("heroCaption")
        set_bilingual_label(desc,"浏览官方正式版，安装或修复本机游戏文件。","Browse official releases and manage local installs.",english_size=11,english_color="#e2e8e3")
        banner_layout.addWidget(eyebrow); banner_layout.addWidget(title); banner_layout.addWidget(desc); banner_layout.addStretch()
        self.content.addWidget(banner)

        p = self.card()
        l = QVBoxLayout(p)
        l.setContentsMargins(24, 22, 24, 22)
        l.setSpacing(13)

        local_title = QLabel()
        local_title.setObjectName("sectionTitle")
        set_bilingual_label(local_title,"本机已安装版本","INSTALLED VERSIONS",english_size=10)

        self.version_combo = QComboBox()
        self.refresh_version_choices(self.version_combo)
        self.version_combo.setToolTip("此列表显示本机已安装的版本。点击下方按钮浏览完整官方版本列表。\nInstalled versions on this PC. Browse official releases below.")

        choose_button = BilingualButton("浏览官方版本…","Browse Releases")
        choose_button.clicked.connect(self.choose_official_version)
        install_button = BilingualButton("下载 / 修复所选版本","Install / Repair")
        install_button.setObjectName("launch")
        install_button.setTextColors("#ffffff","rgba(255,255,255,215)",chinese_size=16,english_size=10)
        install_button.clicked.connect(lambda: self.begin_install(self.version_combo.currentText()))
        delete_button = BilingualButton("删除所选版本","Delete Version")
        delete_button.clicked.connect(self.delete_selected_version)

        self.versions_page_label = QLabel()
        self.versions_page_label.setObjectName("muted")
        self.versions_page_label.setWordWrap(True)
        set_bilingual_label(
            self.versions_page_label,
            f"已安装 {len(installed_versions())} 个版本 · 游戏目录：{get_game_dir()}",
            f"{len(installed_versions())} installed · Game directory: {get_game_dir()}",
            english_size=10,
        )

        l.addWidget(local_title)
        l.addWidget(self.version_combo)
        buttons = QHBoxLayout()
        buttons.addWidget(choose_button)
        buttons.addWidget(install_button)
        buttons.addStretch()
        buttons.addWidget(delete_button)
        l.addLayout(buttons)
        l.addWidget(self.versions_page_label)
        l.addStretch()
        self.content.addWidget(p, 1)

    def delete_selected_version(self):
        version = self.version_combo.currentText()
        if not version or version not in installed_versions():
            QMessageBox.information(self, "无法删除 | Cannot Delete", "当前选择的版本尚未安装。\n\nThe selected version is not installed.")
            return
        answer = QMessageBox.question(self, "确认删除 | Confirm Delete", f"确定删除 Minecraft {version} 吗？\n只删除该版本文件，不会删除共享资源库、其他版本或存档。\n\nDelete Minecraft {version}? Only its version files will be removed; shared libraries, other versions and saves will stay.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            delete_version(version)
            self.refresh_version_choices(self.version_combo)
            if hasattr(self, "home_version"):
                self.refresh_version_choices(self.home_version)
            set_bilingual_label(
                self.versions_page_label,
                f"已安装 {len(installed_versions())} 个版本 · 游戏目录：{get_game_dir()}",
                f"{len(installed_versions())} installed · Game directory: {get_game_dir()}",
                english_size=10,
            )
            QMessageBox.information(self, "删除完成 | Version Removed", f"Minecraft {version} 已删除。\n\nMinecraft {version} has been removed.")
        except Exception as exc:
            QMessageBox.critical(self, "删除失败 | Delete Failed", f"{exc}\n\nThe version could not be removed.")

    def choose_official_version(self):
        dialog = VersionDialog(self.version_combo.currentText(), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            selected = dialog.selected_version()
            if selected:
                if self.version_combo.findText(selected) < 0:
                    self.version_combo.addItem(selected)
                self.version_combo.setCurrentText(selected)
                self.statusBar().showMessage(f"已选择官方版本 {selected} | Selected official release {selected}", 4000)

    def show_accounts(self):
        heading=QLabel(); heading.setObjectName("heading")
        set_bilingual_label(heading,"玩家档案","PLAYER ACCOUNTS",english_size=12)
        intro=QLabel(); intro.setObjectName("muted")
        set_bilingual_label(intro,"管理本机档案，选择适合你的登录方式。","Manage local profiles and choose how to sign in.",english_size=10)
        self.content.addWidget(heading); self.content.addWidget(intro)
        p=self.card(); l=QVBoxLayout(p);l.setContentsMargins(24,22,24,22);l.setSpacing(12)
        note=QLabel(); note.setObjectName("muted")
        set_bilingual_label(note,"离线档案仅用于单人游戏或允许离线玩家的服务器，不具备正版身份，也不能通过正版服务器验证。","Offline profiles work in single-player and servers that allow offline identities.",english_size=10)
        note.setWordWrap(True)
        self.account_list=QComboBox();self.refresh_account_choices(self.account_list)
        self.account_list.setMinimumHeight(42)
        add=BilingualButton("＋ 创建离线档案","Create Offline Profile");add.clicked.connect(self.create_offline)
        ms=BilingualButton("使用 Microsoft 正版账号登录","Sign in with Microsoft");ms.clicked.connect(self.microsoft_login_info)
        remove=BilingualButton("删除选中的账号","Remove Account");remove.clicked.connect(self.delete_selected_account)
        l.addWidget(note);l.addSpacing(4);l.addWidget(self.account_list)
        actions=QHBoxLayout();actions.addWidget(add);actions.addWidget(ms);actions.addStretch();actions.addWidget(remove)
        l.addLayout(actions);l.addStretch();self.content.addWidget(p,1)

    def delete_selected_account(self):
        account = self.account_list.currentData()
        if not account:
            QMessageBox.information(self, "提示 | Notice", "请先选择一个账号。\n\nSelect an account first.")
            return
        if QMessageBox.question(self, "确认删除账号 | Confirm Account Removal", f"确定从 StarLauncher 删除账号 {account['name']}？\n\nRemove {account['name']} from StarLauncher?") != QMessageBox.StandardButton.Yes:
            return
        remove_account(account)
        self.refresh_account_choices(self.account_list)
        if hasattr(self, "home_account"):
            self.refresh_account_choices(self.home_account)
        QMessageBox.information(self, "已删除 | Account Removed", "账号档案已从本机启动器移除。\n\nThe account profile was removed from this launcher.")

    def create_offline(self):
        dialog = OfflineProfileDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        name = dialog.profile_name()
        try:
            add_offline_account(name)
            self.refresh_account_choices(self.account_list)
            if hasattr(self, "home_account"):
                self.refresh_account_choices(self.home_account)
            QMessageBox.information(self, "创建成功 | Profile Created", f"离线档案 {name} 已创建。\n\nOffline profile {name} was created.")
        except Exception as exc:
            QMessageBox.warning(self, "无法创建档案 | Could Not Create Profile", f"{exc}\n\nThe profile could not be created.")

    def show_styled_message(self, icon, title, message, english_title, english_message):
        box = QMessageBox(self)
        box.setIcon(icon)
        box.setWindowTitle(f"{title} | {english_title}")
        box.setText(f"{message}\n\n{english_message}")
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.exec()

    def microsoft_login_info(self):
        cfg = get_config()
        config_dialog = MicrosoftConfigDialog(self, cfg.get("microsoft_client_id", ""), cfg.get("microsoft_redirect_uri", "http://localhost"))
        if config_dialog.exec() != QDialog.DialogCode.Accepted:
            return
        client_id, redirect_uri = config_dialog.values()
        if not client_id or not redirect_uri:
            QMessageBox.warning(self, "配置不完整 | Incomplete Setup", "Client ID 和 Redirect URI 都必须填写。\n\nBoth the Client ID and Redirect URI are required.")
            return
        cfg["microsoft_client_id"] = client_id.strip()
        cfg["microsoft_redirect_uri"] = redirect_uri.strip()
        save_config(cfg)
        import minecraft_launcher_lib
        from services.game_service import APP_DIR
        ms = minecraft_launcher_lib.microsoft_account
        login_url, state, verifier = ms.get_secure_login_data(client_id.strip(), redirect_uri.strip())
        webbrowser.open(login_url)
        callback_url, ok = QInputDialog.getText(
            self, "完成 Microsoft 授权 | Complete Microsoft Authorization",
            "已打开 Microsoft 官方登录页面。请登录并授权；跳转后复制浏览器地址栏中的完整 URL，粘贴到这里。\nStarLauncher 不会获取你的 Microsoft 密码。\n\nSign in and authorize on Microsoft's page, then paste the full redirected URL here. StarLauncher never receives your password."
        )
        if not ok or not callback_url.strip():
            return
        try:
            auth_code = ms.parse_auth_code_url(callback_url.strip(), state)
            data = ms.complete_login(client_id.strip(), None, redirect_uri.strip(), auth_code, verifier)
            try:
                import keyring
                keyring.set_password("StarLauncher", data["id"], data["refresh_token"])
            except Exception as exc:
                raise RuntimeError("Windows 凭据管理器不可用，无法安全保存刷新凭据。") from exc
            account = {"type": "microsoft", "name": data["name"], "uuid": data["id"]}
            accounts = load_accounts()
            accounts = [a for a in accounts if not (a.get("type") == "microsoft" and a.get("uuid") == data["id"])]
            accounts.append(account)
            from services.game_service import save_accounts
            save_accounts(accounts)
            self.refresh_account_choices(self.account_list)
            if hasattr(self, "home_account"):
                self.refresh_account_choices(self.home_account)
            QMessageBox.information(self, "正版登录成功 | Microsoft Sign-in Complete", f"已验证 Minecraft Java Edition 所有权并登录：{data['name']}。\n\nMinecraft Java Edition ownership verified for {data['name']}.")
        except Exception as exc:
            QMessageBox.critical(self, "Microsoft 登录失败 | Microsoft Sign-in Failed", f"官方认证未完成：\n{exc}\n\nConfirm your app registration, Redirect URI, XboxLive.signin permission and Minecraft API access.\nMicrosoft authorization did not complete.")

    def choose_game_directory(self, path_label):
        selected = QFileDialog.getExistingDirectory(
            self, "选择 Minecraft 游戏目录 | Choose Minecraft Game Folder", str(get_game_dir())
        )
        if not selected:
            return
        if self.install_worker and self.install_worker.isRunning():
            self.show_styled_message(
                QMessageBox.Icon.Warning,
                "无法更改目录",
                "当前有安装任务正在运行，请完成后再更改游戏目录。",
                "Cannot Change Folder",
                "An installation is running. Wait for it to finish before changing the game folder.",
            )
            return
        try:
            new_path = set_game_dir(selected)
            path_label.setText(str(new_path))
            self.statusBar().showMessage(f"游戏目录已更改为：{new_path} | Game directory changed: {new_path}", 6000)
            self.show_styled_message(
                QMessageBox.Icon.Information, "目录已更改",
                "新的游戏目录已保存。注意：原目录中的游戏文件不会自动移动；如需继续使用原版本，请先手动复制整个游戏目录，或在新目录重新安装。",
                "Folder Changed",
                "The new folder is saved. Existing game files were not moved. Copy the old folder or reinstall versions here.",
            )
        except Exception as exc:
            self.show_styled_message(QMessageBox.Icon.Warning, "更改失败", str(exc), "Change Failed", "The game folder could not be changed.")

    def open_game_directory(self):
        os.makedirs(get_game_dir(), exist_ok=True)
        try:
            os.startfile(str(get_game_dir()))
        except Exception as exc:
            self.show_styled_message(QMessageBox.Icon.Warning, "无法打开目录", str(exc), "Cannot Open Folder", "The game folder could not be opened.")

    def copy_game_directory(self):
        QGuiApplication.clipboard().setText(str(get_game_dir()))
        self.statusBar().showMessage("游戏目录路径已复制 | Game directory path copied", 3000)

    def show_settings(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(16)

        heading = QLabel()
        heading.setObjectName("heading")
        set_bilingual_label(heading,"设置","SETTINGS",english_size=12)
        intro = QLabel()
        intro.setObjectName("muted")
        set_bilingual_label(intro,"管理游戏文件位置与运行环境。","Manage game files and runtime settings.",english_size=10)
        outer.addWidget(heading)
        outer.addWidget(intro)

        # Game directory section
        directory_card = self.card()
        directory_layout = QVBoxLayout(directory_card)
        directory_layout.setContentsMargins(22, 20, 22, 20)
        directory_layout.setSpacing(10)
        directory_title = QLabel()
        directory_title.setObjectName("settingTitle")
        set_bilingual_label(directory_title,"游戏目录","GAME DIRECTORY",english_size=10)
        directory_desc = QLabel()
        directory_desc.setObjectName("muted")
        set_bilingual_label(directory_desc,"Minecraft 版本、资源文件和运行库都保存在这个位置。","Minecraft versions, assets and libraries are stored here.",english_size=10)
        path_value = QLabel(str(get_game_dir()))
        path_value.setObjectName("settingValue")
        path_value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_value.setWordWrap(True)
        actions = QHBoxLayout()
        open_button = BilingualButton("打开文件夹","Open Folder")
        open_button.setObjectName("smallAction")
        open_button.clicked.connect(self.open_game_directory)
        choose_button = BilingualButton("更改目录","Change Folder")
        choose_button.setObjectName("smallAction")
        choose_button.clicked.connect(lambda: self.choose_game_directory(path_value))
        copy_button = BilingualButton("复制路径","Copy Path")
        copy_button.setObjectName("smallAction")
        copy_button.clicked.connect(self.copy_game_directory)
        actions.addWidget(open_button)
        actions.addWidget(choose_button)
        actions.addWidget(copy_button)
        actions.addStretch()
        directory_layout.addWidget(directory_title)
        directory_layout.addWidget(directory_desc)
        directory_layout.addWidget(path_value)
        directory_layout.addLayout(actions)
        outer.addWidget(directory_card)

        # Java runtime section
        java_card = self.card()
        java_layout = QVBoxLayout(java_card)
        java_layout.setContentsMargins(22, 20, 22, 20)
        java_layout.setSpacing(9)
        java_title = QLabel()
        java_title.setObjectName("settingTitle")
        set_bilingual_label(java_title,"Java 运行环境","JAVA RUNTIME",english_size=10)
        java_path = shutil.which("java")
        java_state = QLabel()
        java_state.setStyleSheet("font-size:14px;font-weight:600;color:#4c8063;")
        if java_path:
            set_bilingual_label(java_state,"已检测到 Java","JAVA FOUND",english_size=10,english_color="#4c8063")
        else:
            set_bilingual_label(java_state,"尚未在 PATH 中检测到 Java","JAVA NOT FOUND IN PATH",english_size=10,english_color="#9b6b59")
        java_value = QLabel()
        java_value.setObjectName("settingValue")
        if java_path:
            set_bilingual_label(java_value,java_path,java_path,english_size=10)
        else:
            set_bilingual_label(java_value,"安装 Java 后，StarLauncher 才能启动 Minecraft。","Install Java before launching Minecraft.",english_size=10)
        java_value.setWordWrap(True)
        java_value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        java_layout.addWidget(java_title)
        java_layout.addWidget(java_state)
        java_layout.addWidget(java_value)
        outer.addWidget(java_card)

        # About section
        about_card = self.card()
        about_layout = QVBoxLayout(about_card)
        about_layout.setContentsMargins(22, 18, 22, 18)
        about_layout.setSpacing(7)
        about_title = QLabel()
        about_title.setObjectName("settingTitle")
        set_bilingual_label(about_title,"关于 StarLauncher","ABOUT STARLAUNCHER",english_size=10)
        about_version = QLabel()
        about_version.setObjectName("settingValue")
        set_bilingual_label(about_version,"Windows 桌面版 · Minecraft Java Edition","WINDOWS DESKTOP · MINECRAFT JAVA EDITION",english_size=10)
        about_note = QLabel()
        about_note.setObjectName("settingValue")
        set_bilingual_label(about_note,"支持自定义游戏目录与原版版本安装；Microsoft 正版登录需先配置应用 Client ID 并完成官方授权。","Supports custom game folders and vanilla installs. Microsoft sign-in requires your app Client ID and authorization.",english_size=10)
        about_note.setWordWrap(True)
        about_layout.addWidget(about_title)
        about_layout.addWidget(about_version)
        about_layout.addWidget(about_note)
        outer.addWidget(about_card)
        outer.addStretch()
        self.content.addWidget(page, 1)

