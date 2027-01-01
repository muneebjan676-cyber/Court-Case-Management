"""د دوسیې د ثبت او سمون خوندي فورمه."""
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QTextEdit, QComboBox,
    QDialogButtonBox, QMessageBox
)
from PySide6.QtCore import Qt
from database.categories import list_categories
from database.cases import create_case, update_case


class CaseDialog(QDialog):
    def __init__(self, parent=None, case=None):
        super().__init__(parent)
        self.case = case
        self.setWindowTitle("د دوسیې ثبت" if case is None else "د دوسیې معلومات سمول")
        self.setMinimumWidth(520)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form = QFormLayout(self)

        self.number = QLineEdit()
        self.title = QLineEdit()
        self.registration_date = QLineEdit()
        self.registration_date.setPlaceholderText("YYYY-MM-DD")
        self.status = QComboBox()
        self.status.addItem("نوې", "new")
        self.status.addItem("تر کار لاندې", "in_progress")
        self.status.addItem("ځنډول شوې", "pending")
        self.status.addItem("تړل شوې", "closed")
        self.judge = QLineEdit()
        self.employee = QLineEdit()
        self.description = QTextEdit()
        self.description.setMaximumHeight(100)

        self.category = QComboBox()
        self.subcategory = QComboBox()
        self.subcategory.addItem("— فرعي کټګوري نه لري —", None)
        self.category.addItem("— اصلي کټګوري نه لري —", None)
        self._categories = list_categories()
        for item in self._categories:
            self.category.addItem(item["name"], item["id"])
        self.category.currentIndexChanged.connect(self._load_subcategories)

        form.addRow("د دوسیې شمېره *", self.number)
        form.addRow("د دوسیې عنوان *", self.title)
        form.addRow("اصلي کټګوري", self.category)
        form.addRow("فرعي کټګوري", self.subcategory)
        form.addRow("د ثبت نېټه", self.registration_date)
        form.addRow("اجرایي وضعیت", self.status)
        form.addRow("قاضي", self.judge)
        form.addRow("مسؤول کارمند", self.employee)
        form.addRow("تشریحات", self.description)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

        if case:
            self.number.setText(case.get("case_number") or "")
            self.title.setText(case.get("case_title") or "")
            self.registration_date.setText(case.get("registration_date") or "")
            self.judge.setText(case.get("assigned_judge") or "")
            self.employee.setText(case.get("assigned_employee") or "")
            self.description.setPlainText(case.get("description") or "")
            index = self.category.findData(case.get("category_id"))
            self.category.setCurrentIndex(max(index, 0))
            self._load_subcategories()
            child_index = self.subcategory.findData(case.get("subcategory_id"))
            self.subcategory.setCurrentIndex(max(child_index, 0))
            status_index = self.status.findData(case.get("procedural_status") or "new")
            self.status.setCurrentIndex(max(status_index, 0))
        else:
            self._load_subcategories()

    def _load_subcategories(self):
        self.subcategory.blockSignals(True)
        self.subcategory.clear()
        self.subcategory.addItem("— فرعي کټګوري نه لري —", None)
        category_id = self.category.currentData()
        if category_id is not None:
            for item in list_categories(parent_id=category_id):
                self.subcategory.addItem(item["name"], item["id"])
        self.subcategory.blockSignals(False)

    def _save(self):
        number = self.number.text().strip()
        title = self.title.text().strip()
        if not number or not title:
            QMessageBox.warning(self, "اړین معلومات", "د دوسیې شمېره او عنوان حتمي دي.")
            return
        category_id = self.category.currentData()
        values = {
            "case_number": number,
            "case_title": title,
            "category_id": category_id,
            "subcategory_id": self.subcategory.currentData(),
            "registration_date": self.registration_date.text().strip() or None,
            "procedural_status": self.status.currentData(),
            "assigned_judge": self.judge.text().strip() or None,
            "assigned_employee": self.employee.text().strip() or None,
            "description": self.description.toPlainText().strip() or None,
        }
        try:
            is_closed = values["procedural_status"] == "closed"
            if self.case:
                update_case(self.case["id"], is_closed=is_closed, **values)
            else:
                created = create_case(**values)
                if is_closed:
                    update_case(created["id"], is_closed=True)
        except Exception as error:
            QMessageBox.critical(self, "ثبت ناکام شو", str(error))
            return
        self.accept()
