from datetime import date, timedelta

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QPushButton, QTableView, QHeaderView, QMessageBox, QAbstractItemView,
)

from app.services.exceptions import ServiceError
from app.ui.expense_dialog import ExpenseFormDialog
from app.ui.models.expense_table_model import ExpenseTableModel

DATE_PRESETS = [("All time", None), ("Last 7 days", 7), ("Last 30 days", 30), ("Last 90 days", 90)]


class ExpensesTab(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, expense_service, member_repo, settings_service, parent=None):
        super().__init__(parent)
        self.expenses = expense_service
        self.member_repo = member_repo
        self.settings = settings_service
        self.group_id: int | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Expenses")
        title.setProperty("class", "h1")
        self.count_label = QLabel("")
        self.count_label.setProperty("class", "muted")
        header.addWidget(title)
        header.addSpacing(10)
        header.addWidget(self.count_label, alignment=Qt.AlignmentFlag.AlignBottom)
        header.addStretch()
        self.add_btn = QPushButton("＋  Add expense")
        self.add_btn.setProperty("class", "primary")
        self.add_btn.clicked.connect(self._add)
        header.addWidget(self.add_btn)
        root.addLayout(header)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search description or notes…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.refresh)
        self.category_combo = QComboBox()
        self.member_combo = QComboBox()
        self.date_combo = QComboBox()
        for label, days in DATE_PRESETS:
            self.date_combo.addItem(label, days)
        for combo in (self.category_combo, self.member_combo, self.date_combo):
            combo.currentIndexChanged.connect(self.refresh)

        filters = QHBoxLayout()
        filters.setSpacing(8)
        filters.addWidget(self.search_edit, stretch=1)
        filters.addWidget(self.category_combo)
        filters.addWidget(self.member_combo)
        filters.addWidget(self.date_combo)
        root.addLayout(filters)

        self.model = ExpenseTableModel(self)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _: self._edit())
        self.table.selectionModel().selectionChanged.connect(self._update_buttons)
        root.addWidget(self.table, stretch=1)

        actions = QHBoxLayout()
        self.edit_btn = QPushButton("Edit")
        self.edit_btn.clicked.connect(self._edit)
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setProperty("class", "danger")
        self.delete_btn.clicked.connect(self._delete)
        actions.addWidget(self.edit_btn)
        actions.addStretch()
        actions.addWidget(self.delete_btn)
        root.addLayout(actions)

        self._update_buttons()

    # ---- context ----

    def set_group(self, group_id: int | None) -> None:
        self.group_id = group_id
        self._reload_filters()
        self.refresh()

    def _reload_filters(self) -> None:
        for combo, items, all_label in (
            (self.category_combo,
             [(c, c) for c in self.settings.categories], "All categories"),
            (self.member_combo,
             [(m.name, m.id) for m in (self.member_repo.list_by_group(self.group_id) if self.group_id else [])],
             "Paid by anyone"),
        ):
            combo.blockSignals(True)
            current = combo.currentData()
            combo.clear()
            combo.addItem(all_label, None)
            for label, data in items:
                combo.addItem(label, data)
            idx = combo.findData(current)
            combo.setCurrentIndex(idx if idx != -1 else 0)
            combo.blockSignals(False)

    def refresh(self) -> None:
        if not self.group_id:
            self.model.set_expenses([], self.settings.currency)
            self.count_label.setText("no group selected")
            self.add_btn.setEnabled(False)
            self._update_buttons()
            return
        self.add_btn.setEnabled(True)
        days = self.date_combo.currentData()
        results = self.expenses.search(
            self.group_id,
            keyword=self.search_edit.text().strip() or None,
            category=self.category_combo.currentData(),
            member_id=self.member_combo.currentData(),
            date_from=date.today() - timedelta(days=days) if days else None,
        )
        self.model.set_expenses(results, self.settings.currency)
        total = sum(e.amount for e in results)
        self.count_label.setText(
            f"{len(results)} expense(s) · {self.settings.currency}{total:,.2f}")
        self._update_buttons()

    def _selected(self):
        rows = self.table.selectionModel().selectedRows()
        return self.model.expense_at(rows[0].row()) if rows else None

    def _update_buttons(self, *_):
        has = self._selected() is not None
        self.edit_btn.setEnabled(has)
        self.delete_btn.setEnabled(has)

    # ---- actions ----

    def _dialog(self, expense=None):
        members = self.member_repo.list_by_group(self.group_id)
        if not members:
            QMessageBox.information(self, "No members",
                                    "Add members to this group first (Groups button, top right).")
            return None
        return ExpenseFormDialog(
            self.expenses, group_id=self.group_id, members=members,
            categories=self.settings.categories, currency=self.settings.currency,
            default_split=self.settings.default_split_type, expense=expense, parent=self)

    def _add(self) -> None:
        dialog = self._dialog()
        if dialog and dialog.exec():
            self.refresh()
            self.data_changed.emit()

    def _edit(self) -> None:
        expense = self._selected()
        if not expense:
            return
        dialog = self._dialog(self.expenses.get(expense.id))
        if dialog and dialog.exec():
            self.refresh()
            self.data_changed.emit()

    def _delete(self) -> None:
        expense = self._selected()
        if not expense:
            return
        answer = QMessageBox.question(
            self, "Delete expense",
            f"Delete '{expense.description}' "
            f"({self.settings.currency}{expense.amount:,.2f})? Balances will recalculate.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.expenses.delete_expense(expense.id)
            self.refresh()
            self.data_changed.emit()
        except ServiceError as e:
            QMessageBox.warning(self, "Cannot delete", str(e))
