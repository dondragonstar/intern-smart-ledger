"""SettlementEngine — pure algorithm tests. Correctness, minimality, edge cases."""
import random

import pytest

from app.services.settlement_engine import compute_settlements, EPSILON


def apply(balances: dict[int, float], transactions) -> dict[int, float]:
    """Apply the plan: payer's balance rises (debt cleared), receiver's falls."""
    result = dict(balances)
    for frm, to, amount in transactions:
        result[frm] += amount
        result[to] -= amount
    return result


def assert_all_zero(balances: dict[int, float]):
    for member_id, value in balances.items():
        assert abs(value) < EPSILON, f"member {member_id} left with {value}"


# ---- correctness ----

def test_two_person_debt():
    plan = compute_settlements([(1, 50.0), (2, -50.0)])
    assert plan == [(2, 1, 50.0)]


def test_plan_zeroes_all_balances():
    balances = {1: 120.0, 2: -45.5, 3: -74.5, 4: 0.0}
    plan = compute_settlements(list(balances.items()))
    assert_all_zero(apply(balances, plan))


def test_single_payer_trip():
    # one person paid everything for 5 people
    balances = {1: 400.0, 2: -100.0, 3: -100.0, 4: -100.0, 5: -100.0}
    plan = compute_settlements(list(balances.items()))
    assert_all_zero(apply(balances, plan))
    assert len(plan) == 4  # each debtor pays the single creditor once
    assert all(to == 1 for _, to, _ in plan)


def test_already_settled_group_needs_no_transactions():
    assert compute_settlements([(1, 0.0), (2, 0.0)]) == []
    assert compute_settlements([]) == []


def test_amounts_are_positive_and_cent_precise():
    plan = compute_settlements([(1, 33.335), (2, -33.335)])
    for _, _, amount in plan:
        assert amount > 0
        assert round(amount, 2) == pytest.approx(amount)


# ---- minimality ----

def test_at_most_n_minus_1_transactions():
    balances = {1: 90.0, 2: 10.0, 3: -25.0, 4: -25.0, 5: -50.0}
    plan = compute_settlements(list(balances.items()))
    assert len(plan) <= len(balances) - 1
    assert_all_zero(apply(balances, plan))


def test_beats_naive_everyone_pays_everyone():
    # naive: each of 3 debtors pays each of 2 creditors = 6 transactions
    balances = {1: 60.0, 2: 30.0, 3: -30.0, 4: -30.0, 5: -30.0}
    plan = compute_settlements(list(balances.items()))
    assert len(plan) < 6
    assert len(plan) <= 4
    assert_all_zero(apply(balances, plan))


def test_randomized_ledgers_always_converge():
    rng = random.Random(42)
    for _ in range(50):
        n = rng.randint(2, 12)
        cents = [rng.randint(-50000, 50000) for _ in range(n - 1)]
        cents.append(-sum(cents))  # force zero-sum
        balances = {i: c / 100.0 for i, c in enumerate(cents)}
        plan = compute_settlements(list(balances.items()))
        assert len(plan) <= n - 1
        assert_all_zero(apply(balances, plan))


# ---- input contract ----

def test_rejects_non_zero_sum_input():
    with pytest.raises(ValueError):
        compute_settlements([(1, 10.0), (2, -3.0)])


def test_no_side_effects_on_input():
    balances = [(1, 25.0), (2, -25.0)]
    snapshot = list(balances)
    compute_settlements(balances)
    assert balances == snapshot
