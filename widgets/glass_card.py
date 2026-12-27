"""Reusable glass-style card widget."""
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QFrame


class GlassCard(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("glass")
        self.setMouseTracking(True)
        self.setAttribute(QEvent.Type.HoverEnter, True) if False else None

    def enterEvent(self, event):
        self.setProperty("hovered", True)
        self.style().unpolish(self)
        self.style().polish(self)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.setProperty("hovered", False)
        self.style().unpolish(self)
        self.style().polish(self)
        super().leaveEvent(event)
