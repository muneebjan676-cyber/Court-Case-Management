"""د دعوو، دندو، یادونو او فعالیتونو د ډیسکتاپ پاڼې."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QTabWidget,QLabel,
    QPushButton,QComboBox,QLineEdit,QTextEdit,QTableWidget,QTableWidgetItem,
    QHeaderView,QMessageBox,QInputDialog
)
from database.connection import database_connection
from database.claims import create_claim,get_claims_by_case,delete_claim,get_claim_statistics
from database.tasks import create_task,list_tasks,set_task_status,delete_task
from database.reminders import create_reminder,get_all_reminders,complete_reminder,reopen_reminder,delete_reminder
from database.audit_logs import get_recent_activities


def _query(sql,params=()):
    with database_connection() as conn:
        return [dict(x) for x in conn.execute(sql,params).fetchall()]


def _case_options():
    return _query("SELECT id,case_number,case_title FROM cases WHERE is_deleted=0 ORDER BY id DESC")


def _fill_cases(combo,optional=False):
    combo.clear()
    if optional:
        combo.addItem("— له دوسیې سره نه تړل کېږي —",None)
    for row in _case_options():
        combo.addItem(f"{row['case_number']} — {row['case_title']}",row["id"])


def _table(headers):
    table=QTableWidget(0,len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setAlternatingRowColors(True)
    return table


def _populate(table,rows,fields):
    table.setRowCount(len(rows))
    for i,row in enumerate(rows):
        for j,field in enumerate(fields):
            value=row.get(field,"")
            cell=QTableWidgetItem("" if value is None else str(value))
            cell.setTextAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            table.setItem(i,j,cell)


class ClaimsTab(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        layout=QVBoxLayout(self)
        row=QHBoxLayout()
        self.case=QComboBox();_fill_cases(self.case)
        self.add=QPushButton("نوې دعوه")
        self.delete=QPushButton("دعوه حذفول")
        self.stats=QLabel("")
        row.addWidget(QLabel("دوسیه:"));row.addWidget(self.case,1);row.addWidget(self.stats);row.addWidget(self.add);row.addWidget(self.delete)
        layout.addLayout(row)
        self.table=_table(["ID","د دعوې موضوع","مبلغ","اسعار","د دعوې دلیل","تشریح"])
        layout.addWidget(self.table)
        self.case.currentIndexChanged.connect(self.refresh)
        self.add.clicked.connect(self.add_claim)
        self.delete.clicked.connect(self.remove_claim)
        self.refresh()

    def refresh(self):
        case_id=self.case.currentData()
        rows=get_claims_by_case(case_id) if case_id else []
        _populate(self.table,rows,["id","claim_subject","claim_amount","currency","claim_reason","explanation"])
        stats=get_claim_statistics(case_id) if case_id else get_claim_statistics()
        self.stats.setText(f"ټولې دعوې: {stats.get('total_claims',0)}")

    def add_claim(self):
        case_id=self.case.currentData()
        if not case_id:
            QMessageBox.information(self,"خبرتیا","لومړی دوسیه وټاکئ.")
            return
        dialog=QDialog(self);dialog.setWindowTitle("د دعوې ثبت");dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form=QFormLayout(dialog)
        subject=QLineEdit();amount=QLineEdit();currency=QComboBox();currency.addItems(["AFN","USD","EUR"])
        reason=QTextEdit();explanation=QTextEdit();notes=QLineEdit()
        form.addRow("د دعوې موضوع:",subject);form.addRow("مبلغ:",amount);form.addRow("اسعار:",currency)
        form.addRow("د دعوې دلیل:",reason);form.addRow("تشریح:",explanation);form.addRow("یادښت:",notes)
        buttons=QHBoxLayout();save=QPushButton("ثبت");cancel=QPushButton("لغوه");buttons.addWidget(save);buttons.addWidget(cancel);form.addRow(buttons)
        save.clicked.connect(dialog.accept);cancel.clicked.connect(dialog.reject)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        try:
            create_claim(case_id,claim_amount=amount.text().strip() or None,currency=currency.currentText(),
                         claim_subject=subject.text().strip(),claim_reason=reason.toPlainText(),
                         explanation=explanation.toPlainText(),notes=notes.text().strip())
            self.refresh()
        except Exception as error:QMessageBox.warning(self,"دعوه ثبت نه شوه",str(error))

    def remove_claim(self):
        row=self.table.currentRow()
        if row<0:return
        claim_id=int(self.table.item(row,0).text())
        if QMessageBox.question(self,"تایید","دعوه د Recycle Bin له لارې حذف شي؟")!=QMessageBox.StandardButton.Yes:return
        try:delete_claim(claim_id);self.refresh()
        except Exception as error:QMessageBox.warning(self,"حذف ناکام شو",str(error))


class TasksTab(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        layout=QVBoxLayout(self)
        row=QHBoxLayout()
        self.add=QPushButton("نوې دنده");self.status=QPushButton("دنده بشپړه/ناتکمیله");self.delete=QPushButton("حذف")
        row.addWidget(self.add);row.addWidget(self.status);row.addWidget(self.delete);layout.addLayout(row)
        self.table=_table(["ID","عنوان","دوسیه ID","د پای نېټه","لومړیتوب","حالت"])
        layout.addWidget(self.table)
        self.add.clicked.connect(self.add_task);self.status.clicked.connect(self.change_status);self.delete.clicked.connect(self.remove_task)
        self.refresh()

    def refresh(self):
        rows=list_tasks()
        _populate(self.table,rows,["id","title","case_id","due_date","priority","completion_status"])

    def add_task(self):
        dialog=QDialog(self);dialog.setWindowTitle("د نوې دندې ثبت");dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form=QFormLayout(dialog);title=QLineEdit();description=QTextEdit();due=QLineEdit();due.setPlaceholderText("YYYY-MM-DD")
        case=QComboBox();_fill_cases(case,optional=True)
        priority=QComboBox()
        for label,value in [("عادي","normal"),("ټیټ","low"),("لوړ","high"),("بیړنی","urgent")]:priority.addItem(label,value)
        form.addRow("عنوان:",title);form.addRow("تشریح:",description);form.addRow("اړونده دوسیه:",case);form.addRow("د پای نېټه:",due);form.addRow("لومړیتوب:",priority)
        buttons=QHBoxLayout();save=QPushButton("ثبت");cancel=QPushButton("لغوه");buttons.addWidget(save);buttons.addWidget(cancel);form.addRow(buttons)
        save.clicked.connect(dialog.accept);cancel.clicked.connect(dialog.reject)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        try:
            create_task(title.text(),description.toPlainText(),case.currentData(),due.text().strip() or None,priority.currentData())
            self.refresh()
        except Exception as error:QMessageBox.warning(self,"دنده ثبت نه شوه",str(error))

    def change_status(self):
        row=self.table.currentRow()
        if row<0:return
        task_id=int(self.table.item(row,0).text())
        labels=["ناتکمیل","تر کار لاندې","بشپړه","لغوه"]
        values=["pending","in_progress","completed","cancelled"]
        selected,ok=QInputDialog.getItem(self,"د دندې حالت","نوی حالت:",labels,0,False)
        if not ok:return
        try:set_task_status(task_id,values[labels.index(selected)]);self.refresh()
        except Exception as error:QMessageBox.warning(self,"سمون ناکام شو",str(error))

    def remove_task(self):
        row=self.table.currentRow()
        if row<0:return
        task_id=int(self.table.item(row,0).text())
        if QMessageBox.question(self,"تایید","دنده په نرم حذف سره حذف شي؟")!=QMessageBox.StandardButton.Yes:return
        try:delete_task(task_id);self.refresh()
        except Exception as error:QMessageBox.warning(self,"حذف ناکام شو",str(error))


class RemindersTab(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        layout=QVBoxLayout(self);row=QHBoxLayout()
        self.add=QPushButton("نوې یادونه");self.complete=QPushButton("بشپړه/بېرته فعاله");self.delete=QPushButton("حذف")
        row.addWidget(self.add);row.addWidget(self.complete);row.addWidget(self.delete);layout.addLayout(row)
        self.table=_table(["ID","عنوان","نېټه","دوسیه ID","جلسه ID","حالت","ډول"])
        layout.addWidget(self.table)
        self.add.clicked.connect(self.add_reminder);self.complete.clicked.connect(self.toggle);self.delete.clicked.connect(self.remove)
        self.refresh()

    def refresh(self):
        rows=get_all_reminders()
        for row in rows:row["status_label"]="بشپړه" if row.get("is_completed") else "پاتې"
        _populate(self.table,rows,["id","title","reminder_date","case_id","hearing_id","status_label","reminder_type"])

    def add_reminder(self):
        dialog=QDialog(self);dialog.setWindowTitle("د یادونې ثبت");dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form=QFormLayout(dialog);title=QLineEdit();date=QLineEdit();date.setPlaceholderText("YYYY-MM-DD")
        case=QComboBox();_fill_cases(case,optional=True);kind=QLineEdit();notes=QTextEdit()
        form.addRow("عنوان:",title);form.addRow("نېټه:",date);form.addRow("اړونده دوسیه:",case);form.addRow("ډول:",kind);form.addRow("یادښت:",notes)
        buttons=QHBoxLayout();save=QPushButton("ثبت");cancel=QPushButton("لغوه");buttons.addWidget(save);buttons.addWidget(cancel);form.addRow(buttons)
        save.clicked.connect(dialog.accept);cancel.clicked.connect(dialog.reject)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        try:create_reminder(title.text(),date.text(),case_id=case.currentData(),reminder_type=kind.text(),notes=notes.toPlainText());self.refresh()
        except Exception as error:QMessageBox.warning(self,"یادونه ثبت نه شوه",str(error))

    def toggle(self):
        row=self.table.currentRow()
        if row<0:return
        reminder_id=int(self.table.item(row,0).text())
        completed=self.table.item(row,5).text()=="بشپړه"
        try:
            (reopen_reminder if completed else complete_reminder)(reminder_id);self.refresh()
        except Exception as error:QMessageBox.warning(self,"بدلون ناکام شو",str(error))

    def remove(self):
        row=self.table.currentRow()
        if row<0:return
        reminder_id=int(self.table.item(row,0).text())
        if QMessageBox.question(self,"تایید","یادونه حذف شي؟")!=QMessageBox.StandardButton.Yes:return
        try:delete_reminder(reminder_id);self.refresh()
        except Exception as error:QMessageBox.warning(self,"حذف ناکام شو",str(error))


class ActivityTab(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        layout=QVBoxLayout(self)
        info=QLabel("وروستي ثبت شوي فعالیتونه — دا لېست یوازې د کتلو لپاره دی.")
        info.setAlignment(Qt.AlignmentFlag.AlignRight);layout.addWidget(info)
        self.table=_table(["ID","کاروونکی","ډول","ریکارډ ID","عمل","تشریح","نېټه"])
        layout.addWidget(self.table)
        refresh=QPushButton("تازه کول");refresh.clicked.connect(self.refresh);layout.addWidget(refresh)
        self.refresh()

    def refresh(self):
        rows=get_recent_activities(100)
        _populate(self.table,rows,["id","user_id","entity_type","entity_id","action","description","action_date"])


class AuxiliaryManagementPage(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        layout=QVBoxLayout(self)
        heading=QLabel("دعوې، دندې، یادونې او فعالیتونه")
        heading.setAlignment(Qt.AlignmentFlag.AlignRight)
        heading.setStyleSheet("font-size:24px;font-weight:bold;color:#172b4d;")
        layout.addWidget(heading)
        tabs=QTabWidget()
        tabs.addTab(ClaimsTab(),"مالي دعوې")
        tabs.addTab(TasksTab(),"دندې")
        tabs.addTab(RemindersTab(),"یادونې")
        tabs.addTab(ActivityTab(),"د فعالیتونو تاریخچه")
        layout.addWidget(tabs)
