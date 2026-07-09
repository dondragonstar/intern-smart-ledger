"""Debt simplification — the core algorithm of the app.

Pure function: no database, no Qt, no side effects. Takes net balances,
returns the minimal transaction list. Greedy max-creditor vs max-debtor
matching via heaps → O(n log n), at most n-1 transactions for n members.

Convention: positive balance = is owed money (creditor),
            negative balance = owes money (debtor).
"""
import heapq

EPSILON = 0.01  # one cent


def compute_settlements(
    balances: list[tuple[int, float]],
) -> list[tuple[int, int, float]]:
    """[(member_id, net_balance)] -> [(from_member_id, to_member_id, amount)]

    Applying every returned payment brings all balances to zero (± epsilon).
    Raises ValueError if the input doesn't sum to ~zero — that signals a bug
    in the balance calculation upstream, not bad user input.
    """
    total = sum(b for _, b in balances)
    if abs(total) > EPSILON * max(1, len(balances)):
        raise ValueError(
            f"Balances must sum to zero, got {total:.4f} — upstream calculation error.")

    # heaps of cents; python heapq is a min-heap, so store negatives for max-heap
    creditors: list[tuple[int, int]] = []  # (-cents_owed_to_them, member_id)
    debtors: list[tuple[int, int]] = []    # (-cents_they_owe, member_id)
    for member_id, balance in balances:
        cents = int(round(balance * 100))
        if cents > 0:
            heapq.heappush(creditors, (-cents, member_id))
        elif cents < 0:
            heapq.heappush(debtors, (cents, member_id))  # already negative

    transactions: list[tuple[int, int, float]] = []
    while creditors and debtors:
        credit_neg, creditor_id = heapq.heappop(creditors)
        debt_neg, debtor_id = heapq.heappop(debtors)
        credit, debt = -credit_neg, -debt_neg

        pay = min(credit, debt)
        if pay > 0:
            transactions.append((debtor_id, creditor_id, pay / 100.0))

        credit -= pay
        debt -= pay
        if credit > 0:
            heapq.heappush(creditors, (-credit, creditor_id))
        if debt > 0:
            heapq.heappush(debtors, (-debt, debtor_id))

    return transactions
