"""Shared Chinese-first bilingual UI widgets."""
from html import escape

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout


def set_bilingual_label(label, chinese, english, english_size=11, english_color="#859087"):
    """Render Chinese first with a compact English translation below it."""
    label.setTextFormat(Qt.TextFormat.RichText)
    label.setText(
        f'<span>{escape(chinese)}</span><br>'
        f'<span style="font-size:{english_size}px;font-weight:500;color:{english_color};">'
        f'{escape(english)}</span>'
    )


class BilingualButton(QPushButton):
    """A clickable two-line button with optional supplied artwork."""
    def __init__(self, chinese, english, parent=None, icon_path=None, icon_size=44):
        super().__init__(parent)
        self.setText("")
        self.setMinimumHeight(48)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(9 if icon_path else 0)
        row.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        if icon_path:
            icon_label = QLabel(self)
            icon_label.setPixmap(QPixmap(str(icon_path)).scaled(
                icon_size, icon_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
            icon_label.setFixedSize(icon_size, icon_size)
            icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            row.addWidget(icon_label)

        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(0)
        text_column.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.chinese_label = QLabel(chinese, self)
        self.chinese_label.setObjectName("buttonChinese")
        self.english_label = QLabel(english, self)
        self.english_label.setObjectName("buttonEnglish")
        for child in (self.chinese_label, self.english_label):
            child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        text_column.addWidget(self.chinese_label)
        text_column.addWidget(self.english_label)
        if icon_path:
            row.addLayout(text_column, 1)
        else:
            row.addStretch(1)
            row.addLayout(text_column)
            row.addStretch(1)

    def setTextColors(self, chinese_color, english_color, chinese_size=14, english_size=10):
        self.chinese_label.setStyleSheet(
            f"font-size:{chinese_size}px;font-weight:600;color:{chinese_color};background:transparent;border:0;"
        )
        self.english_label.setStyleSheet(
            f"font-size:{english_size}px;font-weight:500;color:{english_color};background:transparent;border:0;"
        )
