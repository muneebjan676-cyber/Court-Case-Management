"""
د محکمې د دوسیو مدیریت
Professional Court Case Management System
"""

import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QFrame,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QFileDialog,
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt, QTimer

# د پروژې اصلي مسیر
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from security.login_window import LoginWindow
from database.cases import (
    count_cases,
    create_case,
    delete_case,
    get_case,
    update_case,
    get_case_statistics,
    list_cases,
    search_cases,
)
from database.initialization import initialize_database
from app.case_dialog import CaseDialog
from app.record_pages import RecordPage
from app.category_manager import CategoryManagerDialog
from app.branding import BrandWatermarkWidget, SplashDialog, make_app_icon, make_logo_pixmap, CREATOR_NAME
from app.about_dialog import AboutDialog
from app.judicial_workflows import JudicialWorkflowPage
from app.auxiliary_pages import AuxiliaryManagementPage


class CourtManagementApp(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("د محکمې د دوسیو مدیریت — فريد احمد منيب")
        self.setWindowIcon(make_app_icon())
        self.resize(1200, 750)
        self.setMinimumSize(900, 600)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.dashboard_page = None
        self.cases_page = None
        self.setup_ui()

    def setup_ui(self):
        central = BrandWatermarkWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setFixedWidth(240)
        sidebar.setObjectName("sidebar")

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(15, 25, 15, 20)
        sidebar_layout.setSpacing(12)

        logo_icon = QLabel()
        logo_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_icon.setPixmap(make_logo_pixmap(104, 104))
        sidebar_layout.addWidget(logo_icon)

        logo = QLabel(CREATOR_NAME)
        logo.setObjectName("logo")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setFont(QFont("Arabic Typesetting", 22, QFont.Weight.Bold))
        sidebar_layout.addWidget(logo)

        product_name = QLabel("د محکمې د دوسیو مدیریت")
        product_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        product_name.setStyleSheet("color:#dce5f1; font-size:16px;")
        sidebar_layout.addWidget(product_name)
        sidebar_layout.addSpacing(25)

        self.pages = QStackedWidget()
        self.pages.setStyleSheet('background: transparent;')

        menu_items = [
            "عمومي داشبورډ",
            "د دوسیو مدیریت",
            "د اشخاصو مدیریت",
            "د جلساتو مدیریت",
            "د اجراآتو مدیریت",
            "اسناد او مکتوبونه",
            "قضایي جریانونه",
            "مالي دعوې، دندې او یادونې",
            "راپورونه",
            "تنظیمات",
        ]

        for index, item in enumerate(menu_items):
            button = QPushButton(item)
            button.setObjectName("menu_button")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, i=index: self.switch_page(i)
            )
            sidebar_layout.addWidget(button)

            if index == 0:
                self.dashboard_page = self.create_dashboard_page()
                self.pages.addWidget(self.dashboard_page)
            elif index == 1:
                self.cases_page = self.create_cases_page()
                self.pages.addWidget(self.cases_page)
            elif index in (2, 3, 4, 5):
                record_keys = {2: "persons", 3: "hearings", 4: "proceedings", 5: "documents"}
                record_page = RecordPage(record_keys[index])
                record_page.setStyleSheet("background: transparent;")
                self.pages.addWidget(record_page)
            elif index == 6:
                self.pages.addWidget(JudicialWorkflowPage())
            elif index == 7:
                self.pages.addWidget(AuxiliaryManagementPage())
            elif index == 8:
                self.pages.addWidget(self.create_reports_page())
            else:
                self.pages.addWidget(self.create_settings_page())

        sidebar_layout.addStretch()

        about_button = QPushButton('زموږ په اړه')
        about_button.setObjectName('menu_button')
        about_button.clicked.connect(lambda: AboutDialog(self).exec())
        sidebar_layout.addWidget(about_button)

        version = QLabel("نسخه 1.0")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version.setObjectName("version")
        sidebar_layout.addWidget(version)

        content = QWidget()
        content.setObjectName('main_content')
        content.setStyleSheet('background: transparent;')
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(25, 20, 25, 25)

        header = QLabel("د محکمې د دوسیو مدیریت سیستم")
        header.setObjectName("header")
        header.setAlignment(Qt.AlignmentFlag.AlignRight)

        content_layout.addWidget(header)
        content_layout.addSpacing(15)
        content_layout.addWidget(self.pages)

        main_layout.addWidget(content, 1)
        main_layout.addWidget(sidebar)

        self.refresh_dashboard()

    def switch_page(self, index):
        self.pages.setCurrentIndex(index)
        if index == 0:
            self.refresh_dashboard()
        elif index == 1 and hasattr(self, "_reload_cases"):
            self._reload_cases()

    def create_dashboard_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        page.setStyleSheet("background: transparent;")

        heading = QLabel("عمومي داشبورډ")
        heading.setObjectName("page_title")
        heading.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(heading)
        layout.addSpacing(15)

        self.dashboard_error = QLabel("")
        self.dashboard_error.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.dashboard_error.hide()
        layout.addWidget(self.dashboard_error)

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)

        self.stat_labels = {}
        for key, title in [
            ("total", "ټولې دوسیې"),
            ("open", "پرانیستې دوسیې"),
            ("closed", "تړل شوې دوسیې"),
        ]:
            card = QFrame()
            card.setObjectName("stat_card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 16, 18, 16)

            lbl_title = QLabel(title)
            lbl_title.setAlignment(Qt.AlignmentFlag.AlignRight)
            lbl_title.setObjectName("stat_title")

            lbl_value = QLabel("0")
            lbl_value.setAlignment(Qt.AlignmentFlag.AlignRight)
            lbl_value.setObjectName("stat_value")

            card_layout.addWidget(lbl_title)
            card_layout.addWidget(lbl_value)
            cards_layout.addWidget(card)
            self.stat_labels[key] = lbl_value

        layout.addLayout(cards_layout)
        return page

    def refresh_dashboard(self):
        if not hasattr(self, "stat_labels"):
            return

        try:
            total_cases = count_cases()
            stats = get_case_statistics() or {}
            total_cases = stats.get("total", total_cases)
            closed_cases = stats.get("closed", 0)
            open_cases = stats.get("open", total_cases - closed_cases)

            self.stat_labels["total"].setText(str(total_cases))
            self.stat_labels["open"].setText(str(open_cases))
            self.stat_labels["closed"].setText(str(closed_cases))
            self.dashboard_error.hide()
        except Exception as error:
            self.dashboard_error.setText(f"د شمېرو په راخیستلو کې ستونزه: {error}")
            self.dashboard_error.show()

    def create_cases_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        page.setStyleSheet("background: transparent;")

        heading = QLabel("د دوسیو مدیریت")
        heading.setObjectName("page_title")
        heading.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(heading)
        layout.addSpacing(12)

        search_row = QHBoxLayout()
        search_input = QLineEdit()
        search_input.setPlaceholderText("لټون: شمېره، عنوان، قاضي یا کارمند...")
        search_input.setAlignment(Qt.AlignmentFlag.AlignRight)

        search_btn = QPushButton("لټون")
        search_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        search_row.addWidget(search_btn)
        search_row.addWidget(search_input, 1)
        layout.addLayout(search_row)
        layout.addSpacing(12)

        table = QTableWidget(0, 5)
        table.setHorizontalHeaderLabels([
            "شمېره",
            "د دوسیې شمېره",
            "عنوان",
            "وضعیت",
            "قاضي / کارمند",
        ])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(table)

        actions_row = QHBoxLayout()
        add_btn = QPushButton("نوې دوسیه")
        edit_btn = QPushButton("سمون")
        delete_btn = QPushButton("حذف")
        for action_button in (add_btn, edit_btn, delete_btn):
            action_button.setCursor(Qt.CursorShape.PointingHandCursor)
        actions_row.addStretch()
        actions_row.addWidget(add_btn)
        actions_row.addWidget(edit_btn)
        actions_row.addWidget(delete_btn)
        layout.addLayout(actions_row)

        def load_rows(query_text=None):
            text = (search_input.text() if query_text is None else query_text).strip()
            try:
                rows = search_cases(text) if text else list_cases()
            except Exception as error:
                QMessageBox.warning(page, "تېروتنه", f"د دوسیو لست رانغی: {error}")
                return

            table.setRowCount(len(rows))
            for r_idx, item in enumerate(rows):
                assignee = item.get("assigned_judge") or item.get("assigned_employee") or ""
                values = [
                    str(item.get("id", "")),
                    str(item.get("case_number", "")),
                    str(item.get("case_title", "")),
                    str(item.get("procedural_status", "")),
                    str(assignee),
                ]
                for c_idx, val in enumerate(values):
                    cell = QTableWidgetItem(val)
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    table.setItem(r_idx, c_idx, cell)

        def selected_case():
            row = table.currentRow()
            if row < 0:
                QMessageBox.information(page, "خبرتیا", "لومړی له جدول څخه دوسیه وټاکئ.")
                return None
            id_item = table.item(row, 0)
            if not id_item or not id_item.text().isdigit():
                QMessageBox.warning(page, "تېروتنه", "د دوسیې آی ډي ناسمه ده.")
                return None
            return get_case(int(id_item.text()))

        def add_new_case():
            dialog = CaseDialog(page)
            if dialog.exec() == dialog.DialogCode.Accepted:
                load_rows()
                self.refresh_dashboard()

        def edit_selected_case():
            case = selected_case()
            if not case:
                return
            dialog = CaseDialog(page, case=case)
            if dialog.exec() == dialog.DialogCode.Accepted:
                load_rows()
                self.refresh_dashboard()

        def delete_selected_case():
            row = table.currentRow()
            if row < 0:
                QMessageBox.information(page, "خبرتیا", "لومړی له جدول څخه دوسیه وټاکئ.")
                return

            id_item = table.item(row, 0)
            if not id_item or not id_item.text().isdigit():
                QMessageBox.warning(page, "تېروتنه", "د دوسیې آی ډي ناسمه ده.")
                return

            case_id = int(id_item.text())
            confirm = QMessageBox.question(
                page,
                "تایید",
                f"ایا غواړئ #{case_id} دوسیه حذف کړئ؟",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return

            try:
                delete_case(case_id)
            except Exception as error:
                QMessageBox.warning(page, "تېروتنه", f"دوسیه حذف نه شوه: {error}")
                return

            load_rows()
            self.refresh_dashboard()

        self._reload_cases = load_rows

        search_btn.clicked.connect(lambda: load_rows())
        search_input.returnPressed.connect(lambda: load_rows())
        add_btn.clicked.connect(add_new_case)
        edit_btn.clicked.connect(edit_selected_case)
        delete_btn.clicked.connect(delete_selected_case)
        table.doubleClicked.connect(lambda *_: edit_selected_case())

        load_rows()
        return page

    def create_reports_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        page.setStyleSheet("background: transparent;")
        heading = QLabel("راپورونه او احصائیې")
        heading.setObjectName("page_title")
        heading.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(heading)
        report = QLabel()
        report.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        report.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(report)
        try:
            from database.connection import database_connection
            with database_connection() as conn:
                counts = {}
                for table, label in [
                    ("cases", "ټولې دوسیې"), ("persons", "اشخاص"),
                    ("hearings", "جلسې"), ("proceedings", "اجراآت"),
                    ("documents", "اسناد")
                ]:
                    counts[label] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            report.setText("\\n".join(f"{label}: {value}" for label, value in counts.items()))
        except Exception as error:
            report.setText(f"د راپور په جوړولو کې ستونزه: {error}")
        return page

    def create_settings_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        page.setStyleSheet("background: transparent;")
        heading = QLabel("د محکمې تنظیمات")
        heading.setObjectName("page_title")
        heading.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(heading)
        info = QLabel(
            "ډیټابیس په دې کمپیوټر کې ساتل کېږي.\n"
            "د محرمیت لپاره د Windows حساب رمز او د وسیلې کوډول فعال وساتئ.\n"
            "د ډیټابیس مسیر: " + str(__import__("database.connection", fromlist=["get_database_path"]).get_database_path())
        )
        info.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(info)

        categories_button = QPushButton("د دوسیو کټګورۍ تنظیمول")
        backup_button = QPushButton("اوسنی ډیټابیس بیک‌اپ کول")
        restore_button = QPushButton("له بیک‌اپ څخه ډیټابیس بېرته راوستل")
        layout.addWidget(categories_button)
        layout.addWidget(backup_button)
        layout.addWidget(restore_button)

        categories_button.clicked.connect(
            lambda: CategoryManagerDialog(self).exec()
        )

        def create_backup_now():
            try:
                from database.backup import create_backup
                result = create_backup()
                QMessageBox.information(
                    page, "بیک‌اپ جوړ شو",
                    "بیک‌اپ په بریالیتوب جوړ او تایید شو.\\n" + result["backup_path"]
                )
            except Exception as error:
                QMessageBox.critical(page, "بیک‌اپ ناکام شو", str(error))

        def restore_backup_now():
            path, _ = QFileDialog.getOpenFileName(
                page, "د بیک‌اپ فایل وټاکئ", "", "SQLite Database (*.db)"
            )
            if not path:
                return
            answer = QMessageBox.question(
                page, "د بیک‌اپ تایید",
                "د اوسني ډیټابیس پر ځای د ټاکل شوي بیک‌اپ معلومات راوګرځول شي؟\\n"
                "مخکې له بدلون څخه د اوسني ډیټابیس خوندي کاپي جوړېږي.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            try:
                from database.backup import restore_database
                result = restore_database(path)
                QMessageBox.information(
                    page, "بېرته راوستل بشپړ شول",
                    "ډیټابیس بېرته راوستل شو. د بدلونونو د تازه کېدو لپاره پروګرام بند او بیا پرانیزئ.\\n"
                    + str(result.get("safety_copy") or "")
                )
            except Exception as error:
                QMessageBox.critical(page, "بېرته راوستل ناکام شول", str(error))

        backup_button.clicked.connect(create_backup_now)
        restore_button.clicked.connect(restore_backup_now)
        return page


def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(make_app_icon())
    app.setFont(QFont("Arabic Typesetting", 14))

    splash = SplashDialog()
    splash.show()
    QTimer.singleShot(1400, splash.accept)
    splash.exec()

    app.setStyleSheet("""
        QMainWindow, QWidget {
            background-color: #f4f6f9;
            color: #202938;
        }

        #sidebar {
            background-color: #172b4d;
        }

        #logo {
            color: white;
            font-size: 25px;
            font-weight: bold;
        }

        #menu_button {
            background-color: transparent;
            color: white;
            border: none;
            padding: 12px;
            text-align: right;
            font-size: 17px;
            border-radius: 6px;
        }

        #menu_button:hover {
            background-color: #29466f;
        }

        #version {
            color: #bdc9d8;
            font-size: 13px;
        }

        #header {
            font-size: 23px;
            font-weight: bold;
            padding: 10px;
        }

        #page_title {
            font-size: 25px;
            font-weight: bold;
            color: #172b4d;
        }

        #description {
            font-size: 17px;
            color: #667085;
        }

        #stat_card {
            background-color: white;
            border: 1px solid #d0d7de;
            border-radius: 8px;
        }

        #stat_title {
            font-size: 16px;
            color: #667085;
        }

        #stat_value {
            font-size: 26px;
            font-weight: bold;
            color: #172b4d;
        }
    """)

    # Create and validate the local database before login or dashboard queries.
    try:
        initialization = initialize_database()
    except Exception as error:
        QMessageBox.critical(
            None,
            "د ډیټابیس ستونزه",
            "د محکمې ډیټابیس جوړ یا پرانیستل نه شو.\n"
            "ستونزه: " + str(error)
        )
        return 1

    login = LoginWindow()
    if login.exec() != login.DialogCode.Accepted:
        sys.exit(0)

    window = CourtManagementApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
    
