"""Manage groups and members."""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QListWidget, QMessageBox, QInputDialog,
)

from app.services.exceptions import ServiceError


class GroupManagerDialog(QDialog):
    def __init__(self, group_service, parent=None):
        super().__init__(parent)
        self.groups = group_service
        self.setWindowTitle("Manage Groups & Members")
        self.setMinimumSize(560, 420)

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        # groups column
        left = QVBoxLayout()
        left.addWidget(QLabel("Groups"))
        self.group_list = QListWidget()
        self.group_list.currentRowChanged.connect(self._group_selected)
        left.addWidget(self.group_list)
        group_row = QHBoxLayout()
        self.new_group_edit = QLineEdit()
        self.new_group_edit.setPlaceholderText("New group name")
        self.new_group_edit.returnPressed.connect(self._add_group)
        add_group_btn = QPushButton("Add")
        add_group_btn.clicked.connect(self._add_group)
        group_row.addWidget(self.new_group_edit, stretch=1)
        group_row.addWidget(add_group_btn)
        left.addLayout(group_row)
        group_actions = QHBoxLayout()
        rename_btn = QPushButton("Rename")
        rename_btn.clicked.connect(self._rename_group)
        delete_btn = QPushButton("Delete group")
        delete_btn.setProperty("class", "danger")
        delete_btn.clicked.connect(self._delete_group)
        group_actions.addWidget(rename_btn)
        group_actions.addWidget(delete_btn)
        left.addLayout(group_actions)
        root.addLayout(left, stretch=1)

        # members column
        right = QVBoxLayout()
        right.addWidget(QLabel("Members"))
        self.member_list = QListWidget()
        right.addWidget(self.member_list)
        member_row = QHBoxLayout()
        self.new_member_edit = QLineEdit()
        self.new_member_edit.setPlaceholderText("New member name")
        self.new_member_edit.returnPressed.connect(self._add_member)
        add_member_btn = QPushButton("Add")
        add_member_btn.clicked.connect(self._add_member)
        member_row.addWidget(self.new_member_edit, stretch=1)
        member_row.addWidget(add_member_btn)
        right.addLayout(member_row)
        remove_member_btn = QPushButton("Remove member")
        remove_member_btn.clicked.connect(self._remove_member)
        right.addWidget(remove_member_btn)
        root.addLayout(right, stretch=1)

        self._groups_cache = []
        self._members_cache = []
        self._reload_groups()

    def _current_group(self):
        row = self.group_list.currentRow()
        return self._groups_cache[row] if 0 <= row < len(self._groups_cache) else None

    def _reload_groups(self, select_row: int = 0) -> None:
        self._groups_cache = self.groups.list_groups()
        self.group_list.clear()
        for g in self._groups_cache:
            self.group_list.addItem(f"{g.name}  ({len(g.members)} members)")
        if self._groups_cache:
            self.group_list.setCurrentRow(min(select_row, len(self._groups_cache) - 1))
        else:
            self.member_list.clear()

    def _group_selected(self, row: int) -> None:
        self.member_list.clear()
        self._members_cache = []
        group = self._current_group()
        if group:
            self._members_cache = self.groups.members.list_by_group(group.id)
            for m in self._members_cache:
                self.member_list.addItem(m.name)

    def _add_group(self) -> None:
        try:
            self.groups.create_group(self.new_group_edit.text())
            self.new_group_edit.clear()
            self._reload_groups(select_row=self.group_list.count())
        except ServiceError as e:
            QMessageBox.warning(self, "Cannot add group", str(e))

    def _rename_group(self) -> None:
        group = self._current_group()
        if not group:
            return
        name, ok = QInputDialog.getText(self, "Rename group", "New name:", text=group.name)
        if not ok:
            return
        try:
            self.groups.rename_group(group.id, name)
            self._reload_groups(select_row=self.group_list.currentRow())
        except ServiceError as e:
            QMessageBox.warning(self, "Cannot rename", str(e))

    def _delete_group(self) -> None:
        group = self._current_group()
        if not group:
            return
        answer = QMessageBox.question(
            self, "Delete group",
            f"Delete '{group.name}' with ALL its expenses and settlements? "
            f"This cannot be undone.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.groups.delete_group(group.id)
            self._reload_groups()
        except ServiceError as e:
            QMessageBox.warning(self, "Cannot delete", str(e))

    def _add_member(self) -> None:
        group = self._current_group()
        if not group:
            QMessageBox.information(self, "No group", "Create or select a group first.")
            return
        try:
            self.groups.add_member(group.id, self.new_member_edit.text())
            self.new_member_edit.clear()
            self._reload_groups(select_row=self.group_list.currentRow())
        except ServiceError as e:
            QMessageBox.warning(self, "Cannot add member", str(e))

    def _remove_member(self) -> None:
        row = self.member_list.currentRow()
        if row < 0 or row >= len(self._members_cache):
            return
        member = self._members_cache[row]
        try:
            self.groups.remove_member(member.id)
            self._reload_groups(select_row=self.group_list.currentRow())
        except ServiceError as e:
            QMessageBox.warning(self, "Cannot remove member", str(e))
