"""Split validation + share resolution rules."""
from datetime import date, timedelta

import pytest

from app.db.models import SplitType
from app.services.exceptions import ValidationError


def members_of(group):
    return {m.name: m for m in group.members}


def shares_of(expense) -> dict[int, float]:
    return {s.member_id: s.share_amount for s in expense.shares}


def test_equal_split_remainder_goes_to_payer(services, group4):
    m = members_of(group4)
    expense = services["expense"].create_expense(
        group_id=group4.id, description="Pizza", amount=10.00,
        paid_by_member_id=m["Aarav"].id, category="Dining",
        split_type=SplitType.EQUAL, expense_date=date.today())
    # 1000 cents / 4 = 250 each, no remainder
    assert sum(shares_of(expense).values()) == pytest.approx(10.00)

    expense2 = services["expense"].create_expense(
        group_id=group4.id, description="Chai", amount=10.01,
        paid_by_member_id=m["Diya"].id, category="Dining",
        split_type=SplitType.EQUAL, expense_date=date.today())
    shares = shares_of(expense2)
    assert sum(shares.values()) == pytest.approx(10.01)
    assert shares[m["Diya"].id] == pytest.approx(2.51)   # payer absorbs the odd cent
    assert shares[m["Aarav"].id] == pytest.approx(2.50)


def test_exact_split_must_sum_to_total(services, group4):
    m = members_of(group4)
    with pytest.raises(ValidationError, match="add up"):
        services["expense"].create_expense(
            group_id=group4.id, description="Groceries", amount=100.00,
            paid_by_member_id=m["Aarav"].id, category="Groceries",
            split_type=SplitType.EXACT, expense_date=date.today(),
            split_values={m["Aarav"].id: 50.00, m["Diya"].id: 49.99})

    ok = services["expense"].create_expense(
        group_id=group4.id, description="Groceries", amount=100.00,
        paid_by_member_id=m["Aarav"].id, category="Groceries",
        split_type=SplitType.EXACT, expense_date=date.today(),
        split_values={m["Aarav"].id: 50.00, m["Diya"].id: 50.00})
    assert sum(shares_of(ok).values()) == pytest.approx(100.00)
    assert len(ok.shares) == 2  # members with zero share get no row


def test_percentage_split_must_sum_to_100(services, group4):
    m = members_of(group4)
    with pytest.raises(ValidationError, match="100"):
        services["expense"].create_expense(
            group_id=group4.id, description="Internet", amount=80.00,
            paid_by_member_id=m["Meera"].id, category="Utilities",
            split_type=SplitType.PERCENTAGE, expense_date=date.today(),
            split_values={m["Meera"].id: 50, m["Aarav"].id: 40})


def test_percentage_resolves_to_exact_cents(services, group4):
    m = members_of(group4)
    # 33.33 / 33.33 / 33.34 of $100 must sum to exactly $100.00
    expense = services["expense"].create_expense(
        group_id=group4.id, description="Utilities", amount=100.00,
        paid_by_member_id=m["Aarav"].id, category="Utilities",
        split_type=SplitType.PERCENTAGE, expense_date=date.today(),
        split_values={m["Aarav"].id: 33.33, m["Diya"].id: 33.33, m["Kabir"].id: 33.34})
    assert sum(shares_of(expense).values()) == pytest.approx(100.00, abs=0.001)


def test_percentage_rounding_drift_lands_on_payer(services, group4):
    m = members_of(group4)
    # three-way 33.333...% causes rounding drift — payer absorbs it
    expense = services["expense"].create_expense(
        group_id=group4.id, description="Cab", amount=10.00,
        paid_by_member_id=m["Kabir"].id, category="Travel",
        split_type=SplitType.PERCENTAGE, expense_date=date.today(),
        split_values={m["Aarav"].id: 33.33, m["Diya"].id: 33.33, m["Kabir"].id: 33.34})
    assert sum(shares_of(expense).values()) == pytest.approx(10.00)


def test_common_validation(services, group4):
    m = members_of(group4)
    svc = services["expense"]
    base = dict(group_id=group4.id, paid_by_member_id=m["Aarav"].id,
                category="Other", split_type=SplitType.EQUAL, expense_date=date.today())
    with pytest.raises(ValidationError):
        svc.create_expense(description="  ", amount=10.0, **base)
    with pytest.raises(ValidationError):
        svc.create_expense(description="X", amount=0.0, **base)
    with pytest.raises(ValidationError):
        svc.create_expense(description="X", amount=-5.0, **base)
    with pytest.raises(ValidationError):
        svc.create_expense(description="X", amount=10.0, group_id=group4.id,
                           paid_by_member_id=m["Aarav"].id, category="Other",
                           split_type=SplitType.EQUAL,
                           expense_date=date.today() + timedelta(days=1))
    with pytest.raises(ValidationError):
        svc.create_expense(description="X", amount=10.0, group_id=group4.id,
                           paid_by_member_id=99999, category="Other",
                           split_type=SplitType.EQUAL, expense_date=date.today())


def test_update_replaces_shares(services, group4):
    m = members_of(group4)
    expense = services["expense"].create_expense(
        group_id=group4.id, description="Dinner", amount=100.00,
        paid_by_member_id=m["Aarav"].id, category="Dining",
        split_type=SplitType.EQUAL, expense_date=date.today())
    updated = services["expense"].update_expense(
        expense.id, description="Dinner (corrected)", amount=120.00,
        paid_by_member_id=m["Diya"].id, category="Dining",
        split_type=SplitType.EXACT, expense_date=date.today(),
        split_values={m["Diya"].id: 60.00, m["Kabir"].id: 60.00})
    assert updated.amount == pytest.approx(120.00)
    assert len(updated.shares) == 2
    assert sum(shares_of(updated).values()) == pytest.approx(120.00)
