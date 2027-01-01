"""د قضایي جریانونو ګرافیکي مدیریت: اړخونه، حاضري، انتقال او ختمول."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QTabWidget,
    QLabel, QPushButton, QComboBox, QLineEdit, QTextEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox
)

from database.connection import database_connection
from database.categories import list_category_tree
from database.case_parties import add_case_party, get_case_parties, remove_case_party
from database.hearing_attendance import (
    add_attendance, get_hearing_attendance, delete_attendance,
    get_attendance_statistics
)
from database.case_transfers import create_case_transfer, list_case_transfers
from database.case_closures import create_case_closure, list_case_closures


PARTY_TYPES = [
    ("مدعي", "plaintiff"), ("مدعي علیه", "defendant"),
    ("وکیل", "lawyer"), ("استازی", "representative"),
    ("شاهد", "witness"), ("بل", "other")
]
ATTENDANCE_STATUSES = [
    ("حاضر", "present"), ("غایب", "absent"),
    ("معذور", "excused"), ("نامعلوم", "unknown")
]


def _rows(sql, params=()):
    with database_connection() as conn:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def _fill_combo(combo, rows, label_fn):
    combo.clear()
    for row in rows:
        combo.addItem(label_fn(row), row["id"])


def _cases():
    return _rows("SELECT id,case_number,case_title,category_id,subcategory_id FROM cases WHERE is_deleted=0 ORDER BY id DESC")


def _people():
    return _rows("SELECT id,full_name,father_name FROM persons WHERE is_deleted=0 ORDER BY full_name")


def _hearings():
    return _rows("""SELECT h.id,h.hearing_date,h.hearing_number,c.case_number
        FROM hearings h JOIN cases c ON c.id=h.case_id
        WHERE c.is_deleted=0 ORDER BY h.hearing_date DESC,h.id DESC""")


def _table(columns):
    table = QTableWidget(0, len(columns))
    table.setHorizontalHeaderLabels(columns)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setAlternatingRowColors(True)
    return table


def _put(table, rows, fields):
    table.setRowCount(len(rows))
    for r, item in enumerate(rows):
        for col, field in enumerate(fields):
            value = item.get(field, "")
            cell = QTableWidgetItem("" if value is None else str(value))
            cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            table.setItem(r, col, cell)


class CasePartiesTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.case_combo = QComboBox()
        _fill_combo(self.case_combo, _cases(), lambda x: f"{x['case_number']} — {x['case_title']}")
        row.addWidget(QLabel("دوسیه:"))
        row.addWidget(self.case_combo, 1)
        self.add_btn = QPushButton("شخص/اړخ زیاتول")
        self.delete_btn = QPushButton("ټاکل شوی ثبت حذفول")
        row.addWidget(self.add_btn)
        row.addWidget(self.delete_btn)
        layout.addLayout(row)
        self.table = _table(["ID", "نوم", "د پلار نوم", "رول", "توضیحات"])
        layout.addWidget(self.table)
        self.case_combo.currentIndexChanged.connect(self.refresh)
        self.add_btn.clicked.connect(self.add_party)
        self.delete_btn.clicked.connect(self.delete_party)
        self.refresh()

    def refresh(self):
        case_id = self.case_combo.currentData()
        rows = get_case_parties(case_id) if case_id else []
        labels = dict((value, label) for label, value in PARTY_TYPES)
        for row in rows:
            row["role_label"] = labels.get(row.get("party_type"), row.get("party_type"))
        _put(self.table, rows, ["id", "full_name", "father_name", "role_label", "notes"])

    def add_party(self):
        case_id = self.case_combo.currentData()
        people = _people()
        if not case_id or not people:
            QMessageBox.information(self, "خبرتیا", "لومړی دوسیه او شخص ثبت کړئ.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("د دوسیې اړخ ثبتول")
        dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form = QFormLayout(dialog)
        person = QComboBox()
        _fill_combo(person, people, lambda x: f"{x['full_name']} — {x.get('father_name') or ''} (ID: {x['id']})")
        role = QComboBox()
        for label, value in PARTY_TYPES:
            role.addItem(label, value)
        notes = QLineEdit()
        form.addRow("شخص:", person)
        form.addRow("رول:", role)
        form.addRow("یادښت:", notes)
        buttons = QHBoxLayout()
        save = QPushButton("ثبت")
        cancel = QPushButton("لغوه")
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        form.addRow(buttons)
        save.clicked.connect(dialog.accept)
        cancel.clicked.connect(dialog.reject)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            add_case_party(case_id, person.currentData(), role.currentData(), notes.text())
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "ثبت ناکام شو", str(error))

    def delete_party(self):
        row = self.table.currentRow()
        if row < 0:
            return
        party_id = int(self.table.item(row, 0).text())
        if QMessageBox.question(self, "تایید", "ټاکل شوی اړخ حذف شي؟") != QMessageBox.StandardButton.Yes:
            return
        try:
            remove_case_party(party_id)
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "حذف ناکام شو", str(error))


class AttendanceTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.hearing_combo = QComboBox()
        _fill_combo(self.hearing_combo, _hearings(), lambda x: f"{x['case_number']} — جلسه {x.get('hearing_number') or ''} — {x['hearing_date']} (ID:{x['id']})")
        row.addWidget(QLabel("جلسه:"))
        row.addWidget(self.hearing_combo, 1)
        self.stats = QLabel("")
        row.addWidget(self.stats)
        self.add_btn = QPushButton("حاضري ثبتول")
        self.delete_btn = QPushButton("حذف")
        row.addWidget(self.add_btn)
        row.addWidget(self.delete_btn)
        layout.addLayout(row)
        self.table = _table(["ID", "نوم", "د پلار نوم", "حالت", "رول", "یادښت"])
        layout.addWidget(self.table)
        self.hearing_combo.currentIndexChanged.connect(self.refresh)
        self.add_btn.clicked.connect(self.add_attendee)
        self.delete_btn.clicked.connect(self.delete_attendee)
        self.refresh()

    def refresh(self):
        hearing_id = self.hearing_combo.currentData()
        rows = get_hearing_attendance(hearing_id) if hearing_id else []
        labels = dict((value, label) for label, value in ATTENDANCE_STATUSES)
        for row in rows:
            row["status_label"] = labels.get(row.get("attendance_status"), row.get("attendance_status"))
        _put(self.table, rows, ["id", "full_name", "father_name", "status_label", "attendance_role", "notes"])
        if hearing_id:
            stats = get_attendance_statistics(hearing_id)
            self.stats.setText(f"حاضر: {stats['present']} | غایب: {stats['absent']} | ټول: {stats['total']}")
        else:
            self.stats.setText("")

    def add_attendee(self):
        hearing_id = self.hearing_combo.currentData()
        people = _people()
        if not hearing_id or not people:
            QMessageBox.information(self, "خبرتیا", "لومړی جلسه او اشخاص ثبت کړئ.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("د جلسې حاضري")
        dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form = QFormLayout(dialog)
        person = QComboBox()
        _fill_combo(person, people, lambda x: f"{x['full_name']} — {x.get('father_name') or ''} (ID:{x['id']})")
        status = QComboBox()
        for label, value in ATTENDANCE_STATUSES:
            status.addItem(label, value)
        role = QLineEdit()
        notes = QLineEdit()
        form.addRow("شخص:", person)
        form.addRow("حالت:", status)
        form.addRow("د شخص رول:", role)
        form.addRow("یادښت:", notes)
        buttons = QHBoxLayout()
        save, cancel = QPushButton("ثبت"), QPushButton("لغوه")
        buttons.addWidget(save); buttons.addWidget(cancel); form.addRow(buttons)
        save.clicked.connect(dialog.accept); cancel.clicked.connect(dialog.reject)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            add_attendance(hearing_id, person.currentData(), status.currentData(), role.text(), notes.text())
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "ثبت ناکام شو", str(error))

    def delete_attendee(self):
        row = self.table.currentRow()
        if row < 0:
            return
        attendance_id = int(self.table.item(row, 0).text())
        if QMessageBox.question(self, "تایید", "ټاکل شوی حاضري ثبت حذف شي؟") != QMessageBox.StandardButton.Yes:
            return
        try:
            delete_attendance(attendance_id)
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "حذف ناکام شو", str(error))


class TransferTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.case_combo = QComboBox()
        _fill_combo(self.case_combo, _cases(), lambda x: f"{x['case_number']} — {x['case_title']}")
        row.addWidget(QLabel("دوسیه:")); row.addWidget(self.case_combo, 1)
        self.add_btn = QPushButton("انتقال ثبتول")
        row.addWidget(self.add_btn)
        layout.addLayout(row)
        self.table = _table(["ID", "دوسیه", "نېټه", "د انتقال دلیل", "یادښت"])
        layout.addWidget(self.table)
        self.case_combo.currentIndexChanged.connect(self.refresh)
        self.add_btn.clicked.connect(self.add_transfer)
        self.refresh()

    def refresh(self):
        case_id = self.case_combo.currentData()
        rows = list_case_transfers(case_id) if case_id else []
        _put(self.table, rows, ["id", "case_number", "transfer_date", "transfer_reason", "notes"])

    def add_transfer(self):
        case_id = self.case_combo.currentData()
        if not case_id:
            return
        roots = list_category_tree()
        dialog = QDialog(self)
        dialog.setWindowTitle("د دوسیې انتقال")
        dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form = QFormLayout(dialog)
        root = QComboBox()
        for item in roots:
            root.addItem(item["name"], item["id"])
        child = QComboBox()
        def load_children():
            child.clear()
            selected = next((x for x in roots if x["id"] == root.currentData()), None)
            if selected:
                for sub in selected.get("children", []):
                    if sub.get("is_active"):
                        child.addItem(sub["name"], sub["id"])
        root.currentIndexChanged.connect(load_children)
        load_children()
        date = QLineEdit()
        date.setPlaceholderText("YYYY-MM-DD")
        reason = QLineEdit()
        notes = QTextEdit()
        form.addRow("نوې اصلي کټګوري:", root)
        form.addRow("نوې فرعي کټګوري:", child)
        form.addRow("د انتقال نېټه:", date)
        form.addRow("د انتقال دلیل:", reason)
        form.addRow("یادښتونه:", notes)
        buttons = QHBoxLayout()
        save, cancel = QPushButton("ثبت"), QPushButton("لغوه")
        buttons.addWidget(save); buttons.addWidget(cancel); form.addRow(buttons)
        save.clicked.connect(dialog.accept); cancel.clicked.connect(dialog.reject)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if not date.text().strip():
            QMessageBox.warning(self, "نېټه اړینه ده", "د انتقال نېټه ولیکئ.")
            return
        try:
            create_case_transfer(case_id, date.text().strip(), new_category_id=root.currentData(),
                                  new_subcategory_id=child.currentData(), transfer_reason=reason.text(),
                                  notes=notes.toPlainText())
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "انتقال ثبت نه شو", str(error))


class ClosureTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.case_combo = QComboBox()
        _fill_combo(self.case_combo, _cases(), lambda x: f"{x['case_number']} — {x['case_title']}")
        row.addWidget(QLabel("دوسیه:")); row.addWidget(self.case_combo, 1)
        self.add_btn = QPushButton("دوسیه ختمول")
        row.addWidget(self.add_btn)
        layout.addLayout(row)
        self.table = _table(["ID", "دوسیه", "د ختمولو ډول", "نېټه", "د حکم شمېره"])
        layout.addWidget(self.table)
        self.case_combo.currentIndexChanged.connect(self.refresh)
        self.add_btn.clicked.connect(self.add_closure)
        self.refresh()

    def refresh(self):
        rows = list_case_closures()
        case_id = self.case_combo.currentData()
        rows = [x for x in rows if x.get("case_id") == case_id] if case_id else []
        _put(self.table, rows, ["id", "case_number", "closing_type", "closing_date", "order_number"])

    def add_closure(self):
        case_id = self.case_combo.currentData()
        if not case_id:
            return
        tree = list_category_tree()
        root = next((x for x in tree if x["name"].strip() == "خارج شوې دوسيې"), None)
        if not root or not root.get("children"):
            QMessageBox.warning(self, "کټګوري نشته", "د «خارج شوې دوسيې» کټګوري او فرعي کټګورۍ لومړی تنظیم کړئ.")
            return
        outcomes = [x for x in root["children"] if x.get("is_active")]
        if not outcomes:
            QMessageBox.warning(self, "فرعي کټګوري نشته", "د ختمولو فعاله فرعي کټګوري نشته.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("د دوسیې د ختمولو ثبت")
        dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form = QFormLayout(dialog)
        outcome = QComboBox()
        for item in outcomes:
            outcome.addItem(item["name"], item["id"])
        date = QLineEdit()
        date.setPlaceholderText("YYYY-MM-DD")
        order = QLineEdit()
        explanation = QTextEdit()
        notes = QTextEdit()
        judge = QLineEdit()
        form.addRow("د ختمولو نتیجه:", outcome)
        form.addRow("د ختمولو نېټه:", date)
        form.addRow("د حکم شمېره:", order)
        form.addRow("تشریح:", explanation)
        form.addRow("بشپړ یادښت:", notes)
        form.addRow("قاضي:", judge)
        buttons = QHBoxLayout()
        save, cancel = QPushButton("ثبت او دوسیه ختمول"), QPushButton("لغوه")
        buttons.addWidget(save); buttons.addWidget(cancel); form.addRow(buttons)
        save.clicked.connect(dialog.accept); cancel.clicked.connect(dialog.reject)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if not date.text().strip():
            QMessageBox.warning(self, "نېټه اړینه ده", "د ختمولو نېټه ولیکئ.")
            return
        try:
            create_case_closure(case_id, outcome.currentText(), date.text().strip(),
                                closing_subcategory_id=outcome.currentData(),
                                order_number=order.text().strip() or None,
                                explanation=explanation.toPlainText(),
                                full_notes=notes.toPlainText(), judge_name=judge.text().strip() or None)
            self.refresh()
            QMessageBox.information(self, "بریالی", "د ختمولو ثبت وشو او دوسیه د «خارج شوې دوسيې» کټګورۍ ته ولېږدول شوه.")
        except Exception as error:
            QMessageBox.warning(self, "دوسیه ختمه نه شوه", str(error))


class JudicialWorkflowPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        heading = QLabel("د دوسیو قضایي جریانونه")
        heading.setAlignment(Qt.AlignmentFlag.AlignRight)
        heading.setStyleSheet("font-size:24px;font-weight:bold;color:#172b4d;")
        layout.addWidget(heading)
        tabs = QTabWidget()
        tabs.addTab(CasePartiesTab(), "د دوسیې اړخونه")
        tabs.addTab(AttendanceTab(), "د جلسې حاضري")
        tabs.addTab(TransferTab(), "د دوسیو انتقال")
        tabs.addTab(ClosureTab(), "ختم شوې دوسیې")
        layout.addWidget(tabs)
