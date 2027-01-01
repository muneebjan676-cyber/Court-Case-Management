"""About and authorship information for the application."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout, QPushButton

from app.branding import APP_NAME, CREATOR_NAME, make_app_icon, make_logo_pixmap


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("زموږ په اړه")
        self.setWindowIcon(make_app_icon())
        self.setMinimumSize(620, 610)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setStyleSheet("""
            QDialog { background:#f4f6f9; color:#172b4d; }
            QLabel { color:#172b4d; }
            QPushButton { background:#172b4d; color:white; border:0; border-radius:6px; padding:9px 22px; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(make_logo_pixmap(150, 150))
        layout.addWidget(logo)

        creator = QLabel(CREATOR_NAME)
        creator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        creator.setFont(QFont("Arabic Typesetting", 28, QFont.Weight.Bold))
        layout.addWidget(creator)

        heading = QLabel(APP_NAME)
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setFont(QFont("Arabic Typesetting", 23, QFont.Weight.Bold))
        layout.addWidget(heading)

        description = QLabel(
            "دا پروګرام د کابل ولایت ښاري ابتدائیه محکمې د پنځم زون د دیوان تجارت «باء جزء» "
            "د محرر قضایي فريد احمد منيب له خوا د قضایي دوسیو د ثبت، تنظیم، ساتنې او تعقیب "
            "د چارو د اسانتیا په موخه طرح او جوړ شوی دی. موخه یې د ورځنیو اداري چارو منظمول، "
            "د معلوماتو چټک موندل او د اسنادو د مدیریت بهیر اسانه کول دي."
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignRight)
        description.setFont(QFont("Arabic Typesetting", 19))
        layout.addWidget(description)

        note = QLabel(
            "دا د پروګرام لومړنۍ بشپړه خپرونه ده. د هر نوي تخنیکي کار په څېر، کېدای شي "
            "د کارونې پر مهال ځینې نیمګړتیاوې یا نااټکل شوې ستونزې څرګندې شي. د کاروونکو "
            "د تجربو، کره ازموینو او رغنده وړاندیزونو پر بنسټ به دا نیمګړتیاوې په دوامدار "
            "ډول وڅېړل شي، اصلاح او د پروګرام کیفیت به لا لوړ شي."
        )
        note.setWordWrap(True)
        note.setAlignment(Qt.AlignmentFlag.AlignRight)
        note.setFont(QFont("Arabic Typesetting", 18))
        layout.addWidget(note)

        disclaimer = QLabel(
            "یادونه: دا یو تخنیکي مرستندوی پروګرام دی؛ د محکمې د رسمي اسنادو، قضایي حکمونو "
            "او نافذه اداري کړنلارو ځای نه نیسي. د محرمیت، بیک‌اپ او د معلوماتو د کره‌والي "
            "مسوولانه رعایت اړین دی."
        )
        disclaimer.setWordWrap(True)
        disclaimer.setAlignment(Qt.AlignmentFlag.AlignRight)
        disclaimer.setFont(QFont("Arabic Typesetting", 17))
        layout.addWidget(disclaimer)

        leader = QLabel("عالیقدر امیر المؤمنین شیخ الاسلام مولوي هبة الله اخندزاده صاحب حفظه اللّٰه تعالی و رعاه")
        leader.setWordWrap(True)
        leader.setAlignment(Qt.AlignmentFlag.AlignCenter)
        leader.setFont(QFont("Arabic Typesetting", 20, QFont.Weight.Bold))
        layout.addWidget(leader)

        state = QLabel("د افغانستان اسلامي امارت")
        state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        state.setFont(QFont("Arabic Typesetting", 20, QFont.Weight.Bold))
        layout.addWidget(state)

        close = QPushButton("بندول")
        close.clicked.connect(self.accept)
        layout.addWidget(close)
