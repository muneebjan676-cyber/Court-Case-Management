"""Reusable RTL record-management pages for the court desktop application."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QFormLayout,
    QDialogButtonBox, QTextEdit, QComboBox, QMessageBox, QFileDialog
)
from database.connection import database_connection, transaction


CONFIG = {
    "persons": {
        "title": "د اشخاصو مدیریت",
        "table": "persons",
        "columns": [("نوم", "full_name"), ("د پلار نوم", "father_name"), ("د تذکرې شمېره", "national_id"), ("اړیکه", "phone")],
        "fields": [
            ("full_name", "بشپړ نوم *", "text"), ("father_name", "د پلار نوم", "text"),
            ("grandfather_name", "د نیکه نوم", "text"), ("national_id", "د تذکرې شمېره", "text"),
            ("phone", "د اړیکې شمېره", "text"), ("address", "استوګنځای", "text"),
            ("notes", "یادښتونه", "memo")
        ],
        "search": ["full_name", "father_name", "national_id", "phone"]
    },
    "hearings": {
        "title": "د جلساتو مدیریت",
        "table": "hearings",
        "columns": [("د دوسیې ID", "case_id"), ("د جلسې نېټه", "hearing_date"), ("وخت", "hearing_time"), ("لنډیز", "hearing_summary")],
        "fields": [
            ("case_id", "د دوسیې ID *", "case"), ("hearing_date", "د جلسې نېټه *", "text"),
            ("hearing_number", "د جلسې شمېره", "text"), ("hearing_time", "وخت", "text"),
            ("hearing_summary", "د جلسې لنډیز", "memo"), ("judge_instructions", "د قاضي لارښوونې", "memo"),
            ("judicial_decision", "قضایي پرېکړه", "memo"), ("next_hearing_date", "د بلې جلسې نېټه", "text"),
            ("absence_details", "د غیرحاضرۍ معلومات", "memo"), ("notes", "یادښتونه", "memo")
        ],
        "search": ["hearing_date", "hearing_summary", "judicial_decision"]
    },
    "proceedings": {
        "title": "د اجراآتو مدیریت",
        "table": "proceedings",
        "columns": [("د دوسیې ID", "case_id"), ("عنوان", "proceeding_title"), ("نېټه", "proceeding_date"), ("مسؤول", "responsible_person")],
        "fields": [
            ("case_id", "د دوسیې ID *", "case"), ("proceeding_type_id", "د اجراآتو ډول ID", "type"),
            ("proceeding_title", "عنوان *", "text"), ("proceeding_date", "نېټه *", "text"),
            ("hearing_id", "د جلسې ID (اختیاري)", "text"), ("description", "تشریحات", "memo"),
            ("responsible_person", "مسؤول شخص", "text"), ("notes", "یادښتونه", "memo")
        ],
        "search": ["proceeding_title", "proceeding_date", "description", "responsible_person"]
    },
    "documents": {
        "title": "اسناد او مکتوبونه",
        "table": "documents",
        "columns": [("عنوان", "document_title"), ("ډول", "document_type"), ("فایل", "file_path"), ("توسیع", "file_extension")],
        "fields": [
            ("document_title", "د سند عنوان *", "text"), ("file_path", "د فایل مسیر *", "file"),
            ("document_type", "د سند ډول", "text"), ("description", "تشریحات", "memo"),
            ("file_extension", "د فایل توسیع", "text"), ("case_id", "اړوند دوسیه (اختیاري)", "case")
        ],
        "search": ["document_title", "document_type", "description", "file_path"]
    }
}


class RecordDialog(QDialog):
    def __init__(self, parent, config, record=None):
        super().__init__(parent)
        self.config, self.record, self.inputs = config, record, {}
        self.setWindowTitle("نوی ثبت" if record is None else "د ثبت سمون")
        self.setMinimumWidth(540)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form = QFormLayout(self)
        for column, label, kind in config["fields"]:
            if kind == "memo":
                widget = QTextEdit()
                widget.setMaximumHeight(90)
                if record:
                    widget.setPlainText(str(record.get(column) or ""))
            elif kind in ("case", "type"):
                widget = QComboBox()
                widget.addItem("— وټاکئ —", None)
                with database_connection() as conn:
                    if kind == "case":
                        rows = conn.execute("SELECT id, case_number FROM cases WHERE is_deleted=0 ORDER BY id DESC").fetchall()
                        for row in rows:
                            widget.addItem(str(row["case_number"]), row["id"])
                    else:
                        rows = conn.execute("SELECT id, type_name FROM proceeding_types ORDER BY id").fetchall()
                        for row in rows:
                            widget.addItem(str(row["type_name"]), row["id"])
                if record and record.get(column) is not None:
                    idx = widget.findData(record[column])
                    if idx >= 0:
                        widget.setCurrentIndex(idx)
            else:
                widget = QLineEdit()
                if record:
                    widget.setText(str(record.get(column) or ""))
                if kind == "file":
                    widget.setReadOnly(True)
                    browse = QPushButton("فایل وټاکئ")
                    browse.clicked.connect(lambda _=False, w=widget: self._browse(w))
                    row = QHBoxLayout()
                    row.addWidget(browse)
                    row.addWidget(widget, 1)
                    form.addRow(label, row)
                    self.inputs[column] = widget
                    continue
            self.inputs[column] = widget
            form.addRow(label, widget)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _browse(self, widget):
        path, _ = QFileDialog.getOpenFileName(self, "د سند فایل وټاکئ")
        if path:
            widget.setText(path)
            ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
            if "file_extension" in self.inputs:
                self.inputs["file_extension"].setText(ext)

    def values(self):
        data = {}
        for column, _label, kind in self.config["fields"]:
            widget = self.inputs[column]
            if kind == "memo":
                value = widget.toPlainText().strip()
            elif kind in ("case", "type"):
                value = widget.currentData()
            else:
                value = widget.text().strip()
            data[column] = value if value not in ("", None) else None
        return data


class RecordPage(QWidget):
    def __init__(self, entity_key):
        super().__init__()
        self.config = CONFIG[entity_key]
        self.entity_key = entity_key
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout = QVBoxLayout(self)
        title = QLabel(self.config["title"])
        title.setObjectName("page_title")
        layout.addWidget(title)
        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("د ثبتونو لټون...")
        search_btn = QPushButton("لټون")
        add_btn = QPushButton("نوی ثبت")
        edit_btn = QPushButton("سمون")
        row.addWidget(add_btn)
        row.addWidget(edit_btn)
        row.addWidget(search_btn)
        row.addWidget(self.search, 1)
        layout.addLayout(row)
        self.table = QTableWidget(0, len(self.config["columns"]) + 1)
        self.table.setHorizontalHeaderLabels(["ID"] + [x[0] for x in self.config["columns"]])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        add_btn.clicked.connect(self.add_record)
        edit_btn.clicked.connect(self.edit_record)
        search_btn.clicked.connect(self.load_rows)
        self.search.returnPressed.connect(self.load_rows)
        self.table.doubleClicked.connect(lambda *_: self.edit_record())
        self.load_rows()

    def load_rows(self):
        table = self.config["table"]
        selected = ["id"] + [column for _label, column in self.config["columns"]]
        query = f"SELECT {', '.join(selected)} FROM {table}"
        params = []
        filters = []
        if table in ("persons", "documents"):
            filters.append("is_deleted = 0")
        term = self.search.text().strip()
        if term:
            clauses = [f"CAST({col} AS TEXT) LIKE ?" for col in self.config["search"]]
            filters.append("(" + " OR ".join(clauses) + ")")
            params.extend([f"%{term}%"] * len(clauses))
        if filters:
            query += " WHERE " + " AND ".join(filters)
        query += " ORDER BY id DESC LIMIT 500"
        try:
            with database_connection() as conn:
                rows = conn.execute(query, params).fetchall()
            self.table.setRowCount(len(rows))
            for r, record in enumerate(rows):
                for col, value in enumerate(record):
                    item = QTableWidgetItem("" if value is None else str(value))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setItem(r, col, item)
        except Exception as error:
            QMessageBox.critical(self, "د معلوماتو ستونزه", str(error))

    def add_record(self):
        dialog = RecordDialog(self, self.config)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self._save(None, dialog.values())

    def edit_record(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "خبرتیا", "لومړی یو ثبت وټاکئ.")
            return
        record_id = int(self.table.item(row, 0).text())
        with database_connection() as conn:
            record = conn.execute(
                f"SELECT * FROM {self.config['table']} WHERE id=?", (record_id,)
            ).fetchone()
        if not record:
            return
        record = dict(record)
        if self.config["table"] == "documents":
            with database_connection() as conn:
                link = conn.execute(
                    "SELECT case_id FROM document_links WHERE document_id=? LIMIT 1",
                    (record_id,)
                ).fetchone()
            record["case_id"] = link["case_id"] if link else None
        dialog = RecordDialog(self, self.config, record)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._save(record_id, dialog.values())

    def _save(self, record_id, values):
        table = self.config["table"]
        related_case_id = values.pop("case_id", None) if table == "documents" else None
        if not values.get("full_name") and table == "persons":
            QMessageBox.warning(self, "اړین معلومات", "بشپړ نوم اړین دی.")
            return
        if table == "documents":
            if not values.get("document_title") or not values.get("file_path"):
                QMessageBox.warning(self, "اړین معلومات", "د سند عنوان او فایل مسیر اړین دي.")
                return
        try:
            if table == "documents":
                from pathlib import Path
                file_path = values.get("file_path")
                values["file_name"] = Path(file_path).name
                try:
                    values["file_size"] = Path(file_path).stat().st_size
                except OSError:
                    raise ValueError("د سند ټاکل شوی فایل نه موندل کېږي.")
                values["file_extension"] = Path(file_path).suffix.lstrip(".").lower() or None
            with database_connection() as conn, transaction(conn):
                if record_id is None:
                    columns = list(values)
                    marks = ", ".join("?" for _ in columns)
                    cursor = conn.execute(
                        f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({marks})",
                        [values[key] for key in columns]
                    )
                    if table == "documents" and values.get("case_id") is not None:
                        conn.execute(
                            "INSERT INTO document_links (document_id, case_id, relation_type) VALUES (?, ?, ?)",
                            (cursor.lastrowid, related_case_id, "case_document")
                        )
                else:
                    assignments = ", ".join(f"{key}=?" for key in values)
                    timestamp_update = "" if table == "documents" else ", updated_at=CURRENT_TIMESTAMP"
                    conn.execute(
                        f"UPDATE {table} SET {assignments}{timestamp_update} WHERE id=?",
                        [values[key] for key in values] + [record_id]
                    )
                    if table == "documents":
                        conn.execute("DELETE FROM document_links WHERE document_id=?", (record_id,))
                        if related_case_id is not None:
                            conn.execute(
                                "INSERT INTO document_links (document_id, case_id, relation_type) VALUES (?, ?, ?)",
                                (record_id, related_case_id, "case_document")
                            )
            self.load_rows()
        except Exception as error:
            QMessageBox.critical(self, "ثبت ناکام شو", str(error))
