
"""
د محکمې د دوسیو مدیریت
Secure Login Window
"""

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from app.branding import CREATOR_NAME, make_app_icon, make_logo_pixmap

from security.authentication import (
    is_password_set,
    create_password,
    verify_password,
)


class LoginWindow(QDialog):

    def __init__(self):
        super().__init__()

        self.authenticated = False

        self.setWindowTitle("د محکمې د دوسیو مدیریت")
        self.setWindowIcon(make_app_icon())
        self.setFixedSize(400, 300)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.setup_ui()

    def setup_ui(self):

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(30, 20, 30, 24)

        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(make_logo_pixmap(100, 100))
        layout.addWidget(logo)

        creator = QLabel(CREATOR_NAME)
        creator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        creator.setFont(QFont('Arabic Typesetting', 23, QFont.Weight.Bold))
        layout.addWidget(creator)

        title = QLabel("د محکمې د دوسیو مدیریت")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 23px; font-weight: bold;"
        )

        layout.addWidget(title)

        if is_password_set():
            message = "خپل امنیتي رمز ولیکئ"
            button_text = "ننوتل"
        else:
            message = "د لومړي ځل لپاره نوی رمز جوړ کړئ"
            button_text = "رمز ثبتول"

        self.message = QLabel(message)
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.message)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("امنیتي رمز")
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password_input.setMinimumHeight(40)

        layout.addWidget(self.password_input)

        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText("رمز بیا ولیکئ")
        self.confirm_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.confirm_input.setMinimumHeight(40)

        if is_password_set():
            self.confirm_input.hide()

        layout.addWidget(self.confirm_input)

        self.login_button = QPushButton(button_text)
        self.login_button.setMinimumHeight(42)
        self.login_button.clicked.connect(self.authenticate)

        layout.addWidget(self.login_button)

        self.password_input.returnPressed.connect(
            self.authenticate
        )

        self.setStyleSheet("""
            QDialog {
                background-color: #f4f6f9;
                color: #172b4d;
            }

            QLineEdit {
                padding: 8px;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                background: white;
            }

            QPushButton {
                background-color: #172b4d;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 17px;
                padding: 8px;
            }

            QPushButton:hover {
                background-color: #29466f;
            }
        """)

    def authenticate(self):

        password = self.password_input.text()

        if not is_password_set():

            confirm = self.confirm_input.text()

            if len(password) < 6:
                QMessageBox.warning(
                    self,
                    "خبرتیا",
                    "رمز باید لږ تر لږه ۶ توري یا شمېرې ولري."
                )
                return

            if password != confirm:
                QMessageBox.warning(
                    self,
                    "خبرتیا",
                    "دواړه رمزونه سره برابر نه دي."
                )
                return

            try:
                create_password(password)

                QMessageBox.information(
                    self,
                    "بریالی",
                    "امنیتي رمز په بریالیتوب ثبت شو."
                )

                self.authenticated = True
                self.accept()

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "ستونزه",
                    str(error)
                )

            return

        if verify_password(password):

            self.authenticated = True
            self.accept()

        else:

            QMessageBox.warning(
                self,
                "ناسم رمز",
                "امنیتي رمز ناسم دی."
            )

            self.password_input.clear()
            self.password_input.setFocus()
            
