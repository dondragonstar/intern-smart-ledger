from datetime import date

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QDateEdit, QPushButton,
    QFileDialog, QMessageBox, QFrame, QGridLayout,
)


class ReportsTab(QWidget):
    def __init__(self, report_service, settings_service, parent=None):
        super().__init__(parent)
        self.reports = report_service
        self.settings = settings_service
        self.group_id: int | None = None
        self.group_name: str = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        title = QLabel("Reports & Export")
        title.setProperty("class", "h1")
        root.addWidget(title)

        self.from_edit = QDateEdit(QDate.currentDate().addMonths(-1))
        self.from_edit.setCalendarPopup(True)
        self.to_edit = QDateEdit(QDate.currentDate())
        self.to_edit.setCalendarPopup(True)
        for edit in (self.from_edit, self.to_edit):
            edit.dateChanged.connect(self.refresh)
        range_row = QHBoxLayout()
        range_row.addWidget(QLabel("From"))
        range_row.addWidget(self.from_edit)
        range_row.addWidget(QLabel("To"))
        range_row.addWidget(self.to_edit)
        range_row.addStretch()
        root.addLayout(range_row)

        card = QFrame()
        card.setProperty("class", "card")
        grid = QGridLayout(card)
        grid.setContentsMargins(20, 16, 20, 16)
        grid.setHorizontalSpacing(40)
        self.stat_labels: dict[str, QLabel] = {}
        for col, (key, caption) in enumerate([
            ("count", "Expenses"), ("total", "Total spent"), ("top", "Top category"),
        ]):
            value = QLabel("—")
            value.setProperty("class", "stat-value")
            cap = QLabel(caption.upper())
            cap.setProperty("class", "stat-label")
            grid.addWidget(value, 0, col)
            grid.addWidget(cap, 1, col)
            self.stat_labels[key] = value
        root.addWidget(card)

        self.category_label = QLabel("")
        self.category_label.setProperty("class", "muted")
        self.category_label.setWordWrap(True)
        root.addWidget(self.category_label)

        exports = QHBoxLayout()
        csv_btn = QPushButton("Export expenses CSV")
        csv_btn.setProperty("class", "primary")
        csv_btn.clicked.connect(self._export_csv)
        balances_btn = QPushButton("Export balance sheet PDF")
        balances_btn.clicked.connect(self._export_balances_pdf)
        plan_btn = QPushButton("Export settlement plan PDF")
        plan_btn.clicked.connect(self._export_plan_pdf)
        exports.addWidget(csv_btn)
        exports.addWidget(balances_btn)
        exports.addWidget(plan_btn)
        exports.addStretch()
        root.addLayout(exports)
        root.addStretch()

    def set_group(self, group_id: int | None, group_name: str = "") -> None:
        self.group_id = group_id
        self.group_name = group_name
        self.refresh()

    def _range(self) -> tuple[date, date]:
        f, t = self.from_edit.date(), self.to_edit.date()
        return date(f.year(), f.month(), f.day()), date(t.year(), t.month(), t.day())

    def refresh(self) -> None:
        if not self.group_id:
            for lbl in self.stat_labels.values():
                lbl.setText("—")
            self.category_label.setText("Select a group first.")
            return
        date_from, date_to = self._range()
        cur = self.settings.currency
        expenses = self.reports.expenses.list_filtered(
            self.group_id, date_from=date_from, date_to=date_to)
        by_cat = self.reports.expenses.category_totals(self.group_id, date_from, date_to)
        total = sum(e.amount for e in expenses)
        self.stat_labels["count"].setText(str(len(expenses)))
        self.stat_labels["total"].setText(f"{cur}{total:,.2f}")
        top = max(by_cat.items(), key=lambda kv: kv[1]) if by_cat else None
        self.stat_labels["top"].setText(top[0] if top else "—")
        if by_cat:
            parts = sorted(by_cat.items(), key=lambda kv: -kv[1])
            self.category_label.setText(
                "By category:  " + "   ·   ".join(f"{c} — {cur}{v:,.2f}" for c, v in parts))
        else:
            self.category_label.setText("No expenses in this date range.")

    def _need_group(self) -> bool:
        if not self.group_id:
            QMessageBox.information(self, "No group", "Select a group first.")
            return True
        return False

    def _export_csv(self) -> None:
        if self._need_group():
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export expenses CSV", "expenses.csv", "CSV (*.csv)")
        if not path:
            return
        date_from, date_to = self._range()
        count = self.reports.export_expenses_csv(path, self.group_id, date_from, date_to)
        QMessageBox.information(self, "Exported", f"Wrote {count} expense(s) to:\n{path}")

    def _export_balances_pdf(self) -> None:
        if self._need_group():
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export balance sheet", "balances.pdf", "PDF (*.pdf)")
        if not path:
            return
        try:
            self.reports.export_balances_pdf(path, self.group_id, self.group_name)
            QMessageBox.information(self, "Exported", f"Balance sheet saved to:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "PDF export failed", str(e))

    def _export_plan_pdf(self) -> None:
        if self._need_group():
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export settlement plan", "settlement_plan.pdf", "PDF (*.pdf)")
        if not path:
            return
        try:
            self.reports.export_settlement_plan_pdf(path, self.group_id, self.group_name)
            QMessageBox.information(self, "Exported", f"Settlement plan saved to:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "PDF export failed", str(e))
