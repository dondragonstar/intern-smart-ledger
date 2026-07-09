from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableView, QHeaderView,
    QAbstractItemView,
)

from app.ui.models.balance_table_model import BalanceTableModel
from app.ui.theme import COLORS


class BalancesTab(QWidget):
    def __init__(self, balance_service, settings_service, parent=None):
        super().__init__(parent)
        self.balances = balance_service
        self.settings = settings_service
        self.group_id: int | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        title = QLabel("Balances")
        title.setProperty("class", "h1")
        root.addWidget(title)

        self.hint = QLabel("net balance = total paid − share of expenses ± settlements. "
                           "Green means the group owes them; red means they owe the group.")
        self.hint.setProperty("class", "muted")
        self.hint.setWordWrap(True)
        root.addWidget(self.hint)

        self.model = BalanceTableModel(self)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        root.addWidget(self.table, stretch=1)

        self.zero_check = QLabel("")
        self.zero_check.setProperty("class", "muted")
        root.addWidget(self.zero_check)

    def set_group(self, group_id: int | None) -> None:
        self.group_id = group_id
        self.refresh()

    def refresh(self) -> None:
        if not self.group_id:
            self.model.set_balances([], self.settings.currency)
            self.zero_check.setText("")
            return
        balances = self.balances.calculate(self.group_id)
        self.model.set_balances(balances, self.settings.currency)
        total = sum(b.net for b in balances)
        # ledger invariant, surfaced in the UI as a trust signal
        if abs(total) < 0.005:
            self.zero_check.setText("✓ Ledger check: all balances sum to zero.")
            self.zero_check.setStyleSheet(f"color: {COLORS['green']};")
        else:
            self.zero_check.setText(
                f"⚠ Ledger check failed: balances sum to {total:+.2f} — report this bug.")
            self.zero_check.setStyleSheet(f"color: {COLORS['red']};")
