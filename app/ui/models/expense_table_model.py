from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PyQt6.QtGui import QColor

from app.db.models import Expense, SplitType
from app.ui.theme import COLORS

HEADERS = ["ID", "Date", "Description", "Category", "Paid by", "Split", "Amount"]


class ExpenseTableModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._expenses: list[Expense] = []
        self.currency = "$"

    def set_expenses(self, expenses: list[Expense], currency: str) -> None:
        self.beginResetModel()
        self._expenses = expenses
        self.currency = currency
        self.endResetModel()

    def expense_at(self, row: int) -> Expense | None:
        return self._expenses[row] if 0 <= row < len(self._expenses) else None

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._expenses)

    def columnCount(self, parent=QModelIndex()):
        return len(HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        e = self._expenses[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            return [
                e.id, e.expense_date.strftime("%d %b %Y"), e.description, e.category,
                e.paid_by.name if e.paid_by else "—",
                SplitType.LABELS.get(e.split_type, e.split_type),
                f"{self.currency}{e.amount:,.2f}",
            ][col]
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col == 0:
                return Qt.AlignmentFlag.AlignCenter
            if col == 6:
                return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        if role == Qt.ItemDataRole.ForegroundRole and col == 6:
            return QColor(COLORS["text"])
        if role == Qt.ItemDataRole.ToolTipRole:
            shares = ", ".join(
                f"{s.member.name} {self.currency}{s.share_amount:.2f}" for s in e.shares)
            return f"Shares: {shares}" + (f"\n{e.notes}" if e.notes else "")
        return None
