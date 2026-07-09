"""Add/Edit expense dialog with the dynamic split editor.

One reusable editor, three modes:
  Equal      — read-only auto-computed shares
  Exact      — per-member amount fields + live "Remaining to allocate" counter
  Percentage — per-member % fields + live "% remaining" counter
Save stays disabled until the allocation is valid. The service layer
re-validates everything — this dialog is UX, not the source of truth.
"""
from datetime import date

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox,
    QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout, QLabel, QFrame,
    QMessageBox,
)

from app.db.models import Expense, Member, SplitType
from app.services.exceptions import ServiceError
from app.services.money import to_cents, split_equal_cents
from app.ui.theme import COLORS


class SplitEditor(QFrame):
    """Per-member share inputs that reshape themselves per split mode."""

    def __init__(self, members: list[Member], currency: str, parent=None):
        super().__init__(parent)
        self.setProperty("class", "card")
        self.members = members
        self.currency = currency
        self.mode = SplitType.EQUAL
        self.total = 0.0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(6)
        self.rows: dict[int, tuple[QLabel, QDoubleSpinBox, QLabel]] = {}
        for i, member in enumerate(members):
            name = QLabel(member.name)
            spin = QDoubleSpinBox()
            spin.setRange(0.0, 10_000_000.0)
            spin.setDecimals(2)
            spin.valueChanged.connect(self._changed)
            share_lbl = QLabel("")
            share_lbl.setProperty("class", "muted")
            share_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.grid.addWidget(name, i, 0)
            self.grid.addWidget(spin, i, 1)
            self.grid.addWidget(share_lbl, i, 2)
            self.rows[member.id] = (name, spin, share_lbl)
        layout.addLayout(self.grid)

        self.remaining_label = QLabel("")
        self.remaining_label.setStyleSheet("font-weight: 600;")
        layout.addWidget(self.remaining_label)

        self._on_valid_changed = lambda ok: None

    def on_valid_changed(self, callback) -> None:
        self._on_valid_changed = callback

    # ---- state ----

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        for _, spin, _ in self.rows.values():
            spin.setVisible(mode != SplitType.EQUAL)
            if mode == SplitType.EXACT:
                spin.setPrefix(self.currency + " ")
                spin.setSuffix("")
                spin.setMaximum(10_000_000.0)
            elif mode == SplitType.PERCENTAGE:
                spin.setPrefix("")
                spin.setSuffix(" %")
                spin.setMaximum(100.0)
        self._changed()

    def set_total(self, total: float) -> None:
        self.total = total
        self._changed()

    def set_values(self, values: dict[int, float]) -> None:
        for mid, (_, spin, _) in self.rows.items():
            spin.blockSignals(True)
            spin.setValue(values.get(mid, 0.0))
            spin.blockSignals(False)
        self._changed()

    def values(self) -> dict[int, float]:
        return {mid: spin.value() for mid, (_, spin, _) in self.rows.items()}

    # ---- live feedback ----

    def is_valid(self) -> bool:
        if self.mode == SplitType.EQUAL:
            return True
        if self.mode == SplitType.EXACT:
            return to_cents(sum(self.values().values())) == to_cents(self.total)
        return abs(sum(self.values().values()) - 100.0) < 0.001

    def _changed(self, *_):
        cur = self.currency
        if self.mode == SplitType.EQUAL:
            member_ids = list(self.rows.keys())
            shares = split_equal_cents(to_cents(self.total), member_ids, member_ids[0]) \
                if member_ids and self.total > 0 else {}
            for mid, (_, _, lbl) in self.rows.items():
                lbl.setText(f"{cur}{shares.get(mid, 0) / 100:,.2f}")
            self.remaining_label.setText("Shares are computed automatically.")
            self.remaining_label.setStyleSheet(f"color: {COLORS['text2']}; font-weight: 600;")
        elif self.mode == SplitType.EXACT:
            remaining = to_cents(self.total) - to_cents(sum(self.values().values()))
            for mid, (_, _, lbl) in self.rows.items():
                lbl.setText("")
            if remaining == 0:
                self.remaining_label.setText("✓ Fully allocated")
                self.remaining_label.setStyleSheet(f"color: {COLORS['green']}; font-weight: 600;")
            else:
                word = "left to allocate" if remaining > 0 else "over-allocated"
                self.remaining_label.setText(f"{cur}{abs(remaining) / 100:,.2f} {word}")
                self.remaining_label.setStyleSheet(f"color: {COLORS['amber']}; font-weight: 600;")
        else:  # percentage
            total_cents = to_cents(self.total)
            for mid, (_, spin, lbl) in self.rows.items():
                lbl.setText(f"= {cur}{total_cents * spin.value() / 100 / 100:,.2f}")
            remaining = 100.0 - sum(self.values().values())
            if abs(remaining) < 0.001:
                self.remaining_label.setText("✓ 100% allocated")
                self.remaining_label.setStyleSheet(f"color: {COLORS['green']}; font-weight: 600;")
            else:
                word = "remaining" if remaining > 0 else "over 100%"
                self.remaining_label.setText(f"{abs(remaining):g}% {word}")
                self.remaining_label.setStyleSheet(f"color: {COLORS['amber']}; font-weight: 600;")
        self._on_valid_changed(self.is_valid())


class ExpenseFormDialog(QDialog):
    def __init__(self, expense_service, *, group_id: int, members: list[Member],
                 categories: list[str], currency: str, default_split: str,
                 expense: Expense | None = None, parent=None):
        super().__init__(parent)
        self.expense_service = expense_service
        self.group_id = group_id
        self.expense = expense
        self.setWindowTitle("Edit Expense" if expense else "Add Expense")
        self.setMinimumWidth(560)

        self.desc_edit = QLineEdit()
        self.desc_edit.setPlaceholderText("e.g. Weekly groceries")
        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0.0, 10_000_000.0)
        self.amount_spin.setDecimals(2)
        self.amount_spin.setPrefix(currency + " ")
        self.payer_combo = QComboBox()
        for m in members:
            self.payer_combo.addItem(m.name, m.id)
        self.category_combo = QComboBox()
        self.category_combo.addItems(categories)
        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setMaximumDate(QDate.currentDate())
        self.split_combo = QComboBox()
        for st in SplitType.ALL:
            self.split_combo.addItem(SplitType.LABELS[st], st)
        self.notes_edit = QLineEdit()
        self.notes_edit.setPlaceholderText("Optional note")

        form = QFormLayout()
        form.setSpacing(10)
        form.addRow("Description *", self.desc_edit)
        form.addRow("Amount *", self.amount_spin)
        form.addRow("Paid by *", self.payer_combo)
        form.addRow("Category", self.category_combo)
        form.addRow("Date *", self.date_edit)
        form.addRow("Split type", self.split_combo)
        form.addRow("Notes", self.notes_edit)

        self.split_editor = SplitEditor(members, currency)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.save_btn = buttons.button(QDialogButtonBox.StandardButton.Save)
        self.save_btn.setProperty("class", "primary")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)
        root.addLayout(form)
        split_header = QLabel("Split between members")
        split_header.setProperty("class", "h2")
        root.addWidget(split_header)
        root.addWidget(self.split_editor)
        root.addWidget(buttons)

        # wiring
        self.amount_spin.valueChanged.connect(self.split_editor.set_total)
        self.split_combo.currentIndexChanged.connect(
            lambda _: self.split_editor.set_mode(self.split_combo.currentData()))
        self.split_editor.on_valid_changed(self.save_btn.setEnabled)

        if expense:
            self._load(expense)
        else:
            idx = self.split_combo.findData(default_split)
            self.split_combo.setCurrentIndex(max(idx, 0))
            self.split_editor.set_mode(self.split_combo.currentData())

    def _load(self, e: Expense) -> None:
        self.desc_edit.setText(e.description)
        self.amount_spin.setValue(e.amount)
        idx = self.payer_combo.findData(e.paid_by_member_id)
        self.payer_combo.setCurrentIndex(max(idx, 0))
        cat_idx = self.category_combo.findText(e.category)
        if cat_idx == -1:
            self.category_combo.addItem(e.category)
            cat_idx = self.category_combo.count() - 1
        self.category_combo.setCurrentIndex(cat_idx)
        self.date_edit.setDate(QDate(e.expense_date.year, e.expense_date.month, e.expense_date.day))
        self.notes_edit.setText(e.notes or "")
        split_idx = self.split_combo.findData(e.split_type)
        self.split_combo.setCurrentIndex(max(split_idx, 0))
        self.split_editor.set_mode(e.split_type)
        self.split_editor.set_total(e.amount)
        if e.split_type == SplitType.EXACT:
            self.split_editor.set_values({s.member_id: s.share_amount for s in e.shares})
        elif e.split_type == SplitType.PERCENTAGE and e.amount:
            self.split_editor.set_values(
                {s.member_id: round(s.share_amount / e.amount * 100, 2) for s in e.shares})

    def _save(self) -> None:
        qd = self.date_edit.date()
        split_type = self.split_combo.currentData()
        split_values = None if split_type == SplitType.EQUAL else self.split_editor.values()
        kwargs = dict(
            description=self.desc_edit.text(),
            amount=self.amount_spin.value(),
            paid_by_member_id=self.payer_combo.currentData(),
            category=self.category_combo.currentText(),
            split_type=split_type,
            expense_date=date(qd.year(), qd.month(), qd.day()),
            split_values=split_values,
            notes=self.notes_edit.text(),
        )
        try:
            if self.expense:
                self.expense_service.update_expense(self.expense.id, **kwargs)
            else:
                self.expense_service.create_expense(group_id=self.group_id, **kwargs)
            self.accept()
        except ServiceError as e:
            QMessageBox.warning(self, "Cannot save expense", str(e))
