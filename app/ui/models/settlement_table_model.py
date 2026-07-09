from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex

from app.db.models import Settlement

HEADERS = ["Date", "From", "To", "Amount"]


class SettlementTableModel(QAbstractTableModel):
    """History of recorded settlements."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._settlements: list[Settlement] = []
        self.currency = "$"

    def set_settlements(self, settlements: list[Settlement], currency: str) -> None:
        self.beginResetModel()
        self._settlements = settlements
        self.currency = currency
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._settlements)

    def columnCount(self, parent=QModelIndex()):
        return len(HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        s = self._settlements[index.row()]
        col = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            return [
                s.settled_at.strftime("%d %b %Y %H:%M"),
                s.from_member.name if s.from_member else "—",
                s.to_member.name if s.to_member else "—",
                f"{self.currency}{s.amount:,.2f}",
            ][col]
        if role == Qt.ItemDataRole.TextAlignmentRole and col == 3:
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        return None
