"""BalanceService — multi-expense chains, settlements, zero-sum invariant."""
from datetime import date

import pytest

from app.db.models import SplitType
from app.services.settlement_engine import compute_settlements


def members_of(group):
    return {m.name: m for m in group.members}


def balances_by_name(services, group):
    return {b.name: b for b in services["balance"].calculate(group.id)}


def test_single_equal_expense(services, group4):
    m = members_of(group4)
    services["expense"].create_expense(
        group_id=group4.id, description="Rent", amount=2000.00,
        paid_by_member_id=m["Aarav"].id, category="Rent",
        split_type=SplitType.EQUAL, expense_date=date.today())
    b = balances_by_name(services, group4)
    assert b["Aarav"].net == pytest.approx(1500.00)   # paid 2000, owes 500
    assert b["Diya"].net == pytest.approx(-500.00)
    assert sum(x.net for x in b.values()) == pytest.approx(0.0)


def test_mixed_split_chain_sums_to_zero(services, group4):
    m = members_of(group4)
    svc = services["expense"]
    svc.create_expense(group_id=group4.id, description="Rent", amount=2000.00,
                       paid_by_member_id=m["Aarav"].id, category="Rent",
                       split_type=SplitType.EQUAL, expense_date=date.today())
    svc.create_expense(group_id=group4.id, description="Internet", amount=80.00,
                       paid_by_member_id=m["Meera"].id, category="Utilities",
                       split_type=SplitType.PERCENTAGE, expense_date=date.today(),
                       split_values={m["Aarav"].id: 20, m["Diya"].id: 20,
                                     m["Kabir"].id: 20, m["Meera"].id: 40})
    svc.create_expense(group_id=group4.id, description="Supplies", amount=64.20,
                       paid_by_member_id=m["Diya"].id, category="Household",
                       split_type=SplitType.EXACT, expense_date=date.today(),
                       split_values={m["Aarav"].id: 21.40, m["Diya"].id: 21.40,
                                     m["Meera"].id: 21.40})
    b = balances_by_name(services, group4)
    assert sum(x.net for x in b.values()) == pytest.approx(0.0)
    # Kabir: paid 0, owes 500 (rent) + 16 (internet) + 0 (opted out of supplies)
    assert b["Kabir"].net == pytest.approx(-516.00)


def test_settlement_neutralizes_balance(services, group4):
    m = members_of(group4)
    services["expense"].create_expense(
        group_id=group4.id, description="Dinner", amount=100.00,
        paid_by_member_id=m["Aarav"].id, category="Dining",
        split_type=SplitType.EQUAL, expense_date=date.today())
    # Diya owes 25 → pays Aarav 25 → both adjust
    services["settlement"].record_payment(
        group_id=group4.id, from_member_id=m["Diya"].id,
        to_member_id=m["Aarav"].id, amount=25.00)
    b = balances_by_name(services, group4)
    assert b["Diya"].net == pytest.approx(0.0)
    assert b["Aarav"].net == pytest.approx(50.00)   # was 75, received 25
    assert sum(x.net for x in b.values()) == pytest.approx(0.0)


def test_partial_settlement(services, group4):
    m = members_of(group4)
    services["expense"].create_expense(
        group_id=group4.id, description="Trip", amount=400.00,
        paid_by_member_id=m["Meera"].id, category="Travel",
        split_type=SplitType.EQUAL, expense_date=date.today())
    services["settlement"].record_payment(
        group_id=group4.id, from_member_id=m["Kabir"].id,
        to_member_id=m["Meera"].id, amount=40.00)
    b = balances_by_name(services, group4)
    assert b["Kabir"].net == pytest.approx(-60.00)  # owed 100, paid 40


def test_full_lifecycle_plan_clears_ledger(services, group4):
    """The manual-audit scenario from the spec, automated: expenses across all
    three split models + a partial settlement, then the engine's plan must
    bring every member to exactly zero."""
    m = members_of(group4)
    svc = services["expense"]
    svc.create_expense(group_id=group4.id, description="Rent", amount=2000.00,
                       paid_by_member_id=m["Aarav"].id, category="Rent",
                       split_type=SplitType.EQUAL, expense_date=date.today())
    svc.create_expense(group_id=group4.id, description="Power", amount=145.50,
                       paid_by_member_id=m["Diya"].id, category="Utilities",
                       split_type=SplitType.EQUAL, expense_date=date.today())
    svc.create_expense(group_id=group4.id, description="Net", amount=80.00,
                       paid_by_member_id=m["Meera"].id, category="Utilities",
                       split_type=SplitType.PERCENTAGE, expense_date=date.today(),
                       split_values={m["Aarav"].id: 20, m["Diya"].id: 20,
                                     m["Kabir"].id: 20, m["Meera"].id: 40})
    svc.create_expense(group_id=group4.id, description="Supplies", amount=64.20,
                       paid_by_member_id=m["Diya"].id, category="Household",
                       split_type=SplitType.EXACT, expense_date=date.today(),
                       split_values={m["Aarav"].id: 21.40, m["Diya"].id: 21.40,
                                     m["Meera"].id: 21.40})
    services["settlement"].record_payment(
        group_id=group4.id, from_member_id=m["Kabir"].id,
        to_member_id=m["Aarav"].id, amount=100.00)

    net = services["balance"].net_balances(group4.id)
    plan = compute_settlements(net)
    assert len(plan) <= 3  # n-1 for 4 members

    # execute the plan through the real service, then everyone must be at zero
    for frm, to, amount in plan:
        services["settlement"].record_payment(
            group_id=group4.id, from_member_id=frm, to_member_id=to, amount=amount)
    final = balances_by_name(services, group4)
    for balance in final.values():
        assert balance.net == pytest.approx(0.0, abs=0.005)


def test_settlement_validation(services, group4):
    from app.services.exceptions import ValidationError
    m = members_of(group4)
    with pytest.raises(ValidationError):
        services["settlement"].record_payment(
            group_id=group4.id, from_member_id=m["Aarav"].id,
            to_member_id=m["Aarav"].id, amount=10.0)
    with pytest.raises(ValidationError):
        services["settlement"].record_payment(
            group_id=group4.id, from_member_id=m["Aarav"].id,
            to_member_id=m["Diya"].id, amount=0.0)
