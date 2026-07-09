"""Service-layer tests run against in-memory SQLite — fast, no files, no GUI."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Base, Group, Member
from app.repositories.group_repository import GroupRepository, MemberRepository
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.settlement_repository import SettlementRepository
from app.services.expense_service import ExpenseService
from app.services.balance_service import BalanceService
from app.services.settlement_service import SettlementService


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, future=True)
    s = factory()
    yield s
    s.close()


@pytest.fixture()
def repos(session):
    return {
        "group": GroupRepository(session),
        "member": MemberRepository(session),
        "expense": ExpenseRepository(session),
        "settlement": SettlementRepository(session),
    }


@pytest.fixture()
def services(repos):
    balance = BalanceService(repos["expense"], repos["settlement"], repos["member"])
    return {
        "expense": ExpenseService(repos["expense"], repos["member"]),
        "balance": balance,
        "settlement": SettlementService(repos["settlement"], repos["member"], balance),
    }


@pytest.fixture()
def group4(session):
    """Group with 4 members: Aarav, Diya, Kabir, Meera (alphabetical ids)."""
    group = Group(name="Test Flat", members=[
        Member(name="Aarav"), Member(name="Diya"),
        Member(name="Kabir"), Member(name="Meera"),
    ])
    session.add(group)
    session.commit()
    return group
