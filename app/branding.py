"""Visual identity for the offline Windows desktop application."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout, QWidget


INK = QColor("#172b4d")
GOLD = QColor("#b18a45")
APP_NAME = "د محکمې د دوسیو مدیریت"
CREATOR_NAME = "فريد احمد منيب"


def _draw_scales(painter, x, y, size, color):
    """Draw a simple justice balance only: no person, statue, or figure."""
    painter.save()
    painter.translate(x, y)
    painter.scale(size / 200.0, size / 200.0)
    pen = QPen(color, 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawLine(100, 28, 100, 158)
    painter.drawLine(72, 160, 128, 160)
    painter.drawLine(58, 174, 142, 174)
    painter.drawLine(100, 30, 100, 42)
    painter.drawLine(38, 56, 162, 56)
    painter.drawLine(100, 42, 100, 56)
    painter.drawLine(45, 56, 31, 112)
    painter.drawLine(45, 56, 59, 112)
    painter.drawLine(155, 56, 141, 112)
    painter.drawLine(155, 56, 169, 112)
    painter.drawLine(18, 112, 72, 112)
    painter.drawArc(18, 93, 54, 38, 0, -180 * 16)
    painter.drawLine(128, 112, 182, 112)
    painter.drawArc(128, 93, 54, 38, 0, -180 * 16)
    painter.drawEllipse(93, 21, 14, 14)
    painter.restore()


def make_logo_pixmap(width=180, height=180, include_name=False):
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    logo_size = min(width, height) * (0.78 if include_name else 0.82)
    _draw_scales(painter, (width-logo_size)/2, 4, logo_size, INK)
    if include_name:
        painter.setPen(INK)
        painter.setFont(QFont("Arabic Typesetting", max(16, int(height * 0.13))))
        painter.drawText(0, int(height * 0.78), width, int(height * 0.18),
                         Qt.AlignmentFlag.AlignCenter, CREATOR_NAME)
    painter.end()
    return pixmap


def make_app_icon():
    return QIcon(make_logo_pixmap(256, 256, include_name=False))


class BrandWatermarkWidget(QWidget):
    """Central surface with a subtle balance-and-name watermark."""
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#f4f6f9"))
        size = min(230, max(150, int(min(self.width(), self.height()) * 0.30)))
        color = QColor(23, 43, 77, 17)
        x = (self.width() - size) / 2
        y = (self.height() - size) / 2 - 20
        _draw_scales(painter, x, y, size, color)
        painter.setPen(color)
        painter.setFont(QFont("Arabic Typesetting", 34))
        painter.drawText(0, int(y + size + 8), self.width(), 55,
                         Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                         CREATOR_NAME)
        painter.end()


class SplashDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(make_app_icon())
        self.setFixedSize(440, 390)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setWindowFlags(Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet("QDialog { background:#f4f6f9; border:2px solid #b18a45; } QLabel { color:#172b4d; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 24)
        layout.setSpacing(8)
        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(make_logo_pixmap(190, 190))
        layout.addWidget(logo)
        name = QLabel(CREATOR_NAME)
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setFont(QFont("Arabic Typesetting", 30, QFont.Weight.Bold))
        layout.addWidget(name)
        title = QLabel(APP_NAME)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFont(QFont("Arabic Typesetting", 23))
        layout.addWidget(title)
        subtitle = QLabel("نسخه د Windows لپاره")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setFont(QFont("Arabic Typesetting", 17))
        layout.addWidget(subtitle)
