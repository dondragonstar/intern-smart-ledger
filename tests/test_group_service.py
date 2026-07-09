from datetime import date

import pytest

from app.db.models import SplitType
from app.repositories.group_repository import GroupRepository, MemberRepository
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.settlement_repository import SettlementRepository
from app.services.group_service import GroupService
from app.services.exceptions import ValidationError


@pytest.fixture()
def svc(session):
    return GroupService(
        GroupRepository(session), MemberRepository(session),
        ExpenseRepository(session), SettlementRepository(session))


def test_create_group_with_members(svc):
    group = svc.create_group("Flat 12", ["Anu", "Ben", "  ", "Cara"])
    assert len(group.members) == 3


def test_group_name_required(svc):
    with pytest.raises(ValidationError):
        svc.create_group("   ")


def test_duplicate_member_rejected(svc):
    group = svc.create_group("Flat", ["Anu"])
    with pytest.raises(ValidationError):
        svc.add_member(group.id, "anu")   # case-insensitive


def test_member_with_history_cannot_be_removed(svc, services, group4):
    m = {x.name: x for x in group4.members}
    services["expense"].create_expense(
        group_id=group4.id, description="Rent", amount=100.0,
        paid_by_member_id=m["Aarav"].id, category="Rent",
        split_type=SplitType.EQUAL, expense_date=date.today())
    with pytest.raises(ValidationError, match="cannot"):
        svc.remove_member(m["Aarav"].id)   # payer
    with pytest.raises(ValidationError, match="cannot"):
        svc.remove_member(m["Diya"].id)    # has a share


def test_member_without_history_removable(svc):
    group = svc.create_group("Flat", ["Anu", "Ben"])
    ben = next(m for m in group.members if m.name == "Ben")
    svc.remove_member(ben.id)   # no expenses — fine
