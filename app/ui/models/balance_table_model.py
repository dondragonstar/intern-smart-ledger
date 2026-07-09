from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PyQt6.QtGui import QColor

from app.services.balance_service import MemberBalance
from app.ui.theme import COLORS

HEADERS = ["Member", "Total paid", "Share of expenses", "Settled (net)", "Net balance", "Standing"]


class BalanceTableModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._balances: list[MemberBalance] = []
        self.currency = "$"

    def set_balances(self, balances: list[MemberBalance], currency: str) -> None:
        self.beginResetModel()
        self._balances = balances
        self.currency = currency
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._balances)

    def columnCount(self, parent=QModelIndex()):
        return len(HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        b = self._balances[index.row()]
        col = index.column()
        cur = self.currency

        if role == Qt.ItemDataRole.DisplayRole:
            settled = b.settled_paid - b.settled_received
            if b.net > 0.005:
                standing = "is owed money"
            elif b.net < -0.005:
                standing = "owes money"
            else:
                standing = "settled up"
            return [
                b.name, f"{cur}{b.paid:,.2f}", f"{cur}{b.owed:,.2f}",
                f"{cur}{settled:+,.2f}", f"{cur}{b.net:+,.2f}", standing,
            ][col]
        if role == Qt.ItemDataRole.ForegroundRole and col in (4, 5):
            if b.net > 0.005:
                return QColor(COLORS["green"])
            if b.net < -0.005:
                return QColor(COLORS["red"])
            return QColor(COLORS["text2"])
        if role == Qt.ItemDataRole.BackgroundRole and col == 5:
            if b.net > 0.005:
                return QColor(COLORS["green_bg"])
            if b.net < -0.005:
                return QColor(COLORS["red_bg"])
            return QColor(COLORS["surface2"])
        if role == Qt.ItemDataRole.TextAlignmentRole and col in (1, 2, 3, 4):
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        return None
