"""Demo data seeder. Run:  python -m app.db.seed
Creates 'Apartment 4B' (4 members, 8 expenses across all split types,
1 settlement) and an empty 'Goa Trip 2026'. Skips if groups exist.
"""
from datetime import date, timedelta

from app.db.database import init_db
from app.db.models import Group
from app.db.models import SplitType
from app.repositories.group_repository import GroupRepository, MemberRepository
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.settlement_repository import SettlementRepository
from app.services.expense_service import ExpenseService
from app.services.settlement_service import SettlementService
from app.services.balance_service import BalanceService
from app.services.group_service import GroupService


def seed(session_factory=None) -> bool:
    factory = session_factory or init_db()
    session = factory()
    try:
        if session.query(Group).count() > 0:
            return False

        group_repo = GroupRepository(session)
        member_repo = MemberRepository(session)
        expense_repo = ExpenseRepository(session)
        settlement_repo = SettlementRepository(session)
        groups = GroupService(group_repo, member_repo, expense_repo, settlement_repo)
        expenses = ExpenseService(expense_repo, member_repo)
        balances = BalanceService(expense_repo, settlement_repo, member_repo)
        settlements = SettlementService(settlement_repo, member_repo, balances)

        apt = groups.create_group("Apartment 4B", ["Aarav", "Diya", "Kabir", "Meera"])
        groups.create_group("Goa Trip 2026", ["Aarav", "Kabir"])
        aarav, diya, kabir, meera = sorted(apt.members, key=lambda m: m.name)

        today = date.today()

        def d(days_ago: int) -> date:
            return today - timedelta(days=days_ago)

        expenses.create_expense(
            group_id=apt.id, description="Monthly rent", amount=2000.00,
            paid_by_member_id=aarav.id, category="Rent",
            split_type=SplitType.EQUAL, expense_date=d(28))
        expenses.create_expense(
            group_id=apt.id, description="Electricity bill", amount=145.50,
            paid_by_member_id=diya.id, category="Utilities",
            split_type=SplitType.EQUAL, expense_date=d(25))
        expenses.create_expense(
            group_id=apt.id, description="Weekly groceries", amount=210.75,
            paid_by_member_id=kabir.id, category="Groceries",
            split_type=SplitType.EQUAL, expense_date=d(21))
        expenses.create_expense(
            group_id=apt.id, description="Internet (Meera works from home, pays more)",
            amount=80.00, paid_by_member_id=meera.id, category="Utilities",
            split_type=SplitType.PERCENTAGE, expense_date=d(18),
            split_values={aarav.id: 20, diya.id: 20, kabir.id: 20, meera.id: 40})
        expenses.create_expense(
            group_id=apt.id, description="Housewarming dinner", amount=186.40,
            paid_by_member_id=aarav.id, category="Dining",
            split_type=SplitType.EQUAL, expense_date=d(14))
        expenses.create_expense(
            group_id=apt.id, description="Cleaning supplies (Kabir opted out)",
            amount=64.20, paid_by_member_id=diya.id, category="Household",
            split_type=SplitType.EXACT, expense_date=d(10),
            split_values={aarav.id: 21.40, diya.id: 21.40, meera.id: 21.40})
        expenses.create_expense(
            group_id=apt.id, description="Streaming subscriptions", amount=45.00,
            paid_by_member_id=meera.id, category="Entertainment",
            split_type=SplitType.EQUAL, expense_date=d(7))
        expenses.create_expense(
            group_id=apt.id, description="Weekly groceries", amount=198.30,
            paid_by_member_id=kabir.id, category="Groceries",
            split_type=SplitType.EQUAL, expense_date=d(3))

        # one partial settlement so the demo shows history + adjusted balances
        settlements.record_payment(
            group_id=apt.id, from_member_id=diya.id, to_member_id=aarav.id, amount=300.00)

        return True
    finally:
        session.close()


if __name__ == "__main__":
    created = seed()
    print("Seeded demo data." if created else "Database already has groups — skipped.")
