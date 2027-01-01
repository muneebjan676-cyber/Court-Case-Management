"""د دوسیو د کټګوریو او فرعي کټګوریو د مدیریت کړکۍ."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton,
    QInputDialog, QMessageBox
)
from database.categories import (
    list_category_tree, create_category, rename_category,
    set_category_active
)


class CategoryManagerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("د دوسیو د کټګوریو مدیریت")
        self.setMinimumSize(520, 480)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout = QVBoxLayout(self)
        self.items = QListWidget()
        layout.addWidget(self.items)
        row = QHBoxLayout()
        self.add_root = QPushButton("اصلي کټګوري")
        self.add_child = QPushButton("فرعي کټګوري")
        self.rename = QPushButton("نوم بدلول")
        self.toggle = QPushButton("فعال/غیرفعال")
        for button in (self.add_root, self.add_child, self.rename, self.toggle):
            row.addWidget(button)
        layout.addLayout(row)
        self.add_root.clicked.connect(self.add_root_category)
        self.add_child.clicked.connect(self.add_child_category)
        self.rename.clicked.connect(self.rename_category_item)
        self.toggle.clicked.connect(self.toggle_category)
        self.refresh()

    def refresh(self):
        self.items.clear()
        self.lookup = {}
        for root in list_category_tree(include_inactive=True):
            marker = "✓" if root["is_active"] else "×"
            self.items.addItem(f"{marker} {root['name']}  [اصلي]")
            self.lookup[self.items.count() - 1] = root
            for child in root["children"]:
                marker = "✓" if child["is_active"] else "×"
                self.items.addItem(f"    {marker} {child['name']}  [فرعي]")
                self.lookup[self.items.count() - 1] = child

    def selected(self):
        row = self.items.currentRow()
        return self.lookup.get(row)

    def add_root_category(self):
        name, ok = QInputDialog.getText(self, "اصلي کټګوري", "نوم:")
        if ok and name.strip():
            self._run(lambda: create_category(name))

    def add_child_category(self):
        selected = self.selected()
        if not selected:
            QMessageBox.information(self, "خبرتیا", "لومړی اصلي کټګوري وټاکئ.")
            return
        parent_id = selected["id"] if selected["parent_id"] is None else selected["parent_id"]
        name, ok = QInputDialog.getText(self, "فرعي کټګوري", "نوم:")
        if ok and name.strip():
            self._run(lambda: create_category(name, parent_id=parent_id))

    def rename_category_item(self):
        selected = self.selected()
        if not selected:
            return
        name, ok = QInputDialog.getText(self, "نوم بدلول", "نوی نوم:", text=selected["name"])
        if ok and name.strip():
            self._run(lambda: rename_category(selected["id"], name))

    def toggle_category(self):
        selected = self.selected()
        if not selected:
            return
        self._run(lambda: set_category_active(selected["id"], not bool(selected["is_active"])))

    def _run(self, action):
        try:
            action()
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "عملیات ترسره نه شو", str(error))
