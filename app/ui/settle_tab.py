from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QTableView, QHeaderView, QMessageBox, QAbstractItemView,
)

from app.services.exceptions import ServiceError
from app.ui.models.settlement_table_model import SettlementTableModel
from app.ui.theme import COLORS


class SettleUpTab(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, settlement_service, member_repo, settings_service, parent=None):
        super().__init__(parent)
        self.settlements = settlement_service
        self.member_repo = member_repo
        self.settings = settings_service
        self.group_id: int | None = None
        self._plan: list[tuple[int, int, float]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        title = QLabel("Settle Up")
        title.setProperty("class", "h1")
        root.addWidget(title)

        self.plan_label = QLabel("")
        self.plan_label.setProperty("class", "h2")
        root.addWidget(self.plan_label)

        hint = QLabel("Minimum-transaction plan computed by the settlement engine. "
                      "Select a row and click 'Mark as paid' once the money actually changed hands.")
        hint.setProperty("class", "muted")
        hint.setWordWrap(True)
        root.addWidget(hint)

        # suggested plan (QTableWidget — small, transient, rebuilt on every refresh)
        self.plan_table = QTableWidget(0, 4)
        self.plan_table.setHorizontalHeaderLabels(["#", "Who pays", "Receives", "Amount"])
        self.plan_table.verticalHeader().setVisible(False)
        self.plan_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.plan_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.plan_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.plan_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.plan_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.plan_table.itemSelectionChanged.connect(self._update_buttons)
        root.addWidget(self.plan_table, stretch=2)

        pay_row = QHBoxLayout()
        pay_row.addStretch()
        self.mark_paid_btn = QPushButton("✓  Mark as paid")
        self.mark_paid_btn.setProperty("class", "success")
        self.mark_paid_btn.clicked.connect(self._mark_paid)
        pay_row.addWidget(self.mark_paid_btn)
        root.addLayout(pay_row)

        history_label = QLabel("Settlement history")
        history_label.setProperty("class", "h2")
        root.addWidget(history_label)
        self.history_model = SettlementTableModel(self)
        self.history_table = QTableView()
        self.history_table.setModel(self.history_model)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.history_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.history_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        root.addWidget(self.history_table, stretch=1)

        self._update_buttons()

    def set_group(self, group_id: int | None) -> None:
        self.group_id = group_id
        self.refresh()

    def refresh(self) -> None:
        cur = self.settings.currency
        self.plan_table.setRowCount(0)
        self._plan = []
        if not self.group_id:
            self.plan_label.setText("")
            self.history_model.set_settlements([], cur)
            self._update_buttons()
            return

        names = {m.id: m.name for m in self.member_repo.list_by_group(self.group_id)}
        try:
            self._plan = self.settlements.suggested_plan(self.group_id)
        except ValueError as e:
            self.plan_label.setText(f"⚠ {e}")
            self.plan_label.setStyleSheet(f"color: {COLORS['red']};")
            self._plan = []
        else:
            if self._plan:
                self.plan_label.setText(
                    f"{len(self._plan)} payment(s) clear every balance in the group")
                self.plan_label.setStyleSheet("")
            else:
                self.plan_label.setText("🎉 Everyone is settled up — nothing to pay.")
                self.plan_label.setStyleSheet(f"color: {COLORS['green']};")

        self.plan_table.setRowCount(len(self._plan))
        for row, (frm, to, amount) in enumerate(self._plan):
            for col, text in enumerate([
                str(row + 1), names.get(frm, f"#{frm}"),
                names.get(to, f"#{to}"), f"{cur}{amount:,.2f}",
            ]):
                self.plan_table.setItem(row, col, QTableWidgetItem(text))

        self.history_model.set_settlements(self.settlements.history(self.group_id), cur)
        self._update_buttons()

    def _update_buttons(self, *_):
        self.mark_paid_btn.setEnabled(bool(self.plan_table.selectionModel() and
                                           self.plan_table.selectedItems()))

    def _mark_paid(self) -> None:
        row = self.plan_table.currentRow()
        if row < 0 or row >= len(self._plan):
            return
        frm, to, amount = self._plan[row]
        names = {m.id: m.name for m in self.member_repo.list_by_group(self.group_id)}
        answer = QMessageBox.question(
            self, "Record payment",
            f"Record that {names.get(frm)} paid {names.get(to)} "
            f"{self.settings.currency}{amount:,.2f}?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.settlements.record_payment(
                group_id=self.group_id, from_member_id=frm, to_member_id=to, amount=amount)
            self.refresh()
            self.data_changed.emit()
        except ServiceError as e:
            QMessageBox.warning(self, "Cannot record payment", str(e))
