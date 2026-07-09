"""Shared Expense Ledger — entry point.

Composition root: repositories get the DB session, services get repositories,
the GUI gets services. The GUI never touches SQLAlchemy directly.
"""
import sys

from PyQt6.QtWidgets import QApplication

from app import config
from app.db.database import init_db
from app.db.seed import seed
from app.repositories.group_repository import GroupRepository, MemberRepository
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.settlement_repository import SettlementRepository
from app.repositories.settings_repository import SettingsRepository
from app.services.group_service import GroupService
from app.services.expense_service import ExpenseService
from app.services.balance_service import BalanceService
from app.services.settlement_service import SettlementService
from app.services.settings_service import SettingsService
from app.services.report_service import ReportService
from app.ui.theme import STYLESHEET
from app.ui.main_window import MainWindow


def build_services():
    session_factory = init_db()
    seed(session_factory)  # first run only — no-op once groups exist
    session = session_factory()

    group_repo = GroupRepository(session)
    member_repo = MemberRepository(session)
    expense_repo = ExpenseRepository(session)
    settlement_repo = SettlementRepository(session)
    settings_repo = SettingsRepository(session)

    settings = SettingsService(settings_repo)
    group = GroupService(group_repo, member_repo, expense_repo, settlement_repo)
    expense = ExpenseService(expense_repo, member_repo)
    balance = BalanceService(expense_repo, settlement_repo, member_repo)
    settlement = SettlementService(settlement_repo, member_repo, balance)
    reports = ReportService(expense_repo, balance, settlement, member_repo, settings)

    return {
        "group": group, "expense": expense, "balance": balance,
        "settlement": settlement, "settings": settings, "reports": reports,
        "member_repo": member_repo,
    }


def main() -> int:
    config.ensure_dirs()
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setStyleSheet(STYLESHEET)

    window = MainWindow(build_services())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
