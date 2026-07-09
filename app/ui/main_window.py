from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QLabel, QComboBox, QPushButton, QWidget,
    QHBoxLayout,
)

from app import config
from app.ui.expenses_tab import ExpensesTab
from app.ui.balances_tab import BalancesTab
from app.ui.settle_tab import SettleUpTab
from app.ui.reports_tab import ReportsTab
from app.ui.settings_tab import SettingsTab
from app.ui.group_dialog import GroupManagerDialog


class MainWindow(QMainWindow):
    def __init__(self, services: dict):
        super().__init__()
        self.services = services
        self.setWindowTitle(config.APP_NAME)
        self.resize(1200, 760)

        # top bar: persistent group selector + manage button
        top = QWidget()
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(24, 12, 24, 0)
        brand = QLabel(config.APP_NAME)
        brand.setProperty("class", "h2")
        top_layout.addWidget(brand)
        top_layout.addStretch()
        top_layout.addWidget(QLabel("Current group:"))
        self.group_combo = QComboBox()
        self.group_combo.setMinimumWidth(220)
        self.group_combo.currentIndexChanged.connect(self._group_changed)
        top_layout.addWidget(self.group_combo)
        manage_btn = QPushButton("Groups…")
        manage_btn.clicked.connect(self._manage_groups)
        top_layout.addWidget(manage_btn)

        self.expenses_tab = ExpensesTab(
            services["expense"], services["member_repo"], services["settings"])
        self.balances_tab = BalancesTab(services["balance"], services["settings"])
        self.settle_tab = SettleUpTab(
            services["settlement"], services["member_repo"], services["settings"])
        self.reports_tab = ReportsTab(services["reports"], services["settings"])
        self.settings_tab = SettingsTab(
            services["settings"], on_settings_changed=self._settings_changed)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.expenses_tab, "Expenses")
        self.tabs.addTab(self.balances_tab, "Balances")
        self.tabs.addTab(self.settle_tab, "Settle Up")
        self.tabs.addTab(self.reports_tab, "Reports")
        self.tabs.addTab(self.settings_tab, "Settings")
        self.tabs.currentChanged.connect(self._tab_changed)

        container = QWidget()
        from PyQt6.QtWidgets import QVBoxLayout
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(top)
        layout.addWidget(self.tabs)
        self.setCentralWidget(container)

        # any data change ripples to every tab
        self.expenses_tab.data_changed.connect(self._data_changed)
        self.settle_tab.data_changed.connect(self._data_changed)

        self.statusBar().showMessage("Ready")
        self._reload_groups()

    # ---- group context ----

    def _reload_groups(self) -> None:
        self.group_combo.blockSignals(True)
        current = self.group_combo.currentData()
        self.group_combo.clear()
        for group in self.services["group"].list_groups():
            self.group_combo.addItem(group.name, group.id)
        idx = self.group_combo.findData(current)
        self.group_combo.setCurrentIndex(idx if idx != -1 else 0)
        self.group_combo.blockSignals(False)
        self._group_changed()

    def _group_changed(self, *_):
        group_id = self.group_combo.currentData()
        group_name = self.group_combo.currentText()
        self.expenses_tab.set_group(group_id)
        self.balances_tab.set_group(group_id)
        self.settle_tab.set_group(group_id)
        self.reports_tab.set_group(group_id, group_name)
        if group_id:
            self.statusBar().showMessage(f"Group: {group_name}")
        else:
            self.statusBar().showMessage(
                "No groups yet — click 'Groups…' (top right) to create one.")

    def _manage_groups(self) -> None:
        dialog = GroupManagerDialog(self.services["group"], parent=self)
        dialog.exec()
        self._reload_groups()

    # ---- refresh plumbing ----

    def _data_changed(self) -> None:
        self.expenses_tab.refresh()
        self.balances_tab.refresh()
        self.settle_tab.refresh()
        self.reports_tab.refresh()

    def _settings_changed(self) -> None:
        self._data_changed()
        self.expenses_tab.set_group(self.group_combo.currentData())

    def _tab_changed(self, index: int) -> None:
        widget = self.tabs.widget(index)
        if hasattr(widget, "refresh"):
            widget.refresh()
