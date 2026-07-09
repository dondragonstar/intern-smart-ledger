import shutil
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QPushButton, QListWidget, QMessageBox, QFileDialog, QFrame,
)

from app import config
from app.db.models import SplitType


def _card(title_text: str) -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setProperty("class", "card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(20, 16, 20, 16)
    layout.setSpacing(10)
    title = QLabel(title_text)
    title.setProperty("class", "h2")
    layout.addWidget(title)
    return card, layout


class SettingsTab(QWidget):
    def __init__(self, settings_service, on_settings_changed=None, parent=None):
        super().__init__(parent)
        self.settings = settings_service
        self.on_settings_changed = on_settings_changed or (lambda: None)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        title = QLabel("Settings")
        title.setProperty("class", "h1")
        root.addWidget(title)

        row = QHBoxLayout()
        row.setSpacing(16)

        general_card, general = _card("General")
        cur_row = QHBoxLayout()
        cur_row.addWidget(QLabel("Currency symbol"))
        self.currency_edit = QLineEdit(self.settings.currency)
        self.currency_edit.setMaxLength(4)
        self.currency_edit.setFixedWidth(70)
        self.currency_edit.editingFinished.connect(self._save_currency)
        cur_row.addWidget(self.currency_edit)
        cur_row.addStretch()
        general.addLayout(cur_row)

        split_row = QHBoxLayout()
        split_row.addWidget(QLabel("Default split type"))
        self.split_combo = QComboBox()
        for st in SplitType.ALL:
            self.split_combo.addItem(SplitType.LABELS[st], st)
        idx = self.split_combo.findData(self.settings.default_split_type)
        self.split_combo.setCurrentIndex(max(idx, 0))
        self.split_combo.currentIndexChanged.connect(self._save_split)
        split_row.addWidget(self.split_combo)
        split_row.addStretch()
        general.addLayout(split_row)

        backup_btn = QPushButton("Back up database…")
        backup_btn.clicked.connect(self._backup_db)
        general.addWidget(backup_btn)
        general.addStretch()
        row.addWidget(general_card, stretch=1)

        cat_card, cat_layout = _card("Expense categories")
        self.category_list = QListWidget()
        for cat in self.settings.categories:
            self.category_list.addItem(cat)
        cat_layout.addWidget(self.category_list)
        cat_row = QHBoxLayout()
        self.new_cat_edit = QLineEdit()
        self.new_cat_edit.setPlaceholderText("New category name")
        self.new_cat_edit.returnPressed.connect(self._add_category)
        add_btn = QPushButton("Add")
        add_btn.clicked.connect(self._add_category)
        remove_btn = QPushButton("Remove selected")
        remove_btn.clicked.connect(self._remove_category)
        cat_row.addWidget(self.new_cat_edit, stretch=1)
        cat_row.addWidget(add_btn)
        cat_row.addWidget(remove_btn)
        cat_layout.addLayout(cat_row)
        row.addWidget(cat_card, stretch=1)

        root.addLayout(row)
        root.addStretch()

    def _save_currency(self) -> None:
        self.settings.set_currency(self.currency_edit.text())
        self.currency_edit.setText(self.settings.currency)
        self.on_settings_changed()

    def _save_split(self) -> None:
        self.settings.set_default_split_type(self.split_combo.currentData())

    def _backup_db(self) -> None:
        default_name = f"ledger_backup_{datetime.now():%Y%m%d_%H%M}.db"
        path, _ = QFileDialog.getSaveFileName(
            self, "Back up database", default_name, "SQLite DB (*.db)")
        if not path:
            return
        shutil.copy2(config.DB_PATH, path)
        QMessageBox.information(self, "Backup complete", f"Database copied to:\n{path}")

    def _current_categories(self) -> list[str]:
        return [self.category_list.item(i).text() for i in range(self.category_list.count())]

    def _persist_categories(self) -> None:
        self.settings.set_categories(self._current_categories())
        self.on_settings_changed()

    def _add_category(self) -> None:
        name = self.new_cat_edit.text().strip()
        if not name:
            return
        if name.lower() in (c.lower() for c in self._current_categories()):
            QMessageBox.information(self, "Duplicate", f"'{name}' already exists.")
            return
        self.category_list.addItem(name)
        self.new_cat_edit.clear()
        self._persist_categories()

    def _remove_category(self) -> None:
        row = self.category_list.currentRow()
        if row < 0:
            return
        if self.category_list.count() == 1:
            QMessageBox.warning(self, "Cannot remove", "At least one category is required.")
            return
        self.category_list.takeItem(row)
        self._persist_categories()
