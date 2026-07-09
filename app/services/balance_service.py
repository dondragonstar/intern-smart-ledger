"""Ground-truth balance math.

net = paid − owed + settlements_paid − settlements_received

Paying a settlement raises your net (clears your debt); receiving one
lowers it (your credit has been repaid). With this sign convention the
group's balances always sum to zero — proven in the test suite.
"""
from dataclasses import dataclass

from app.services.money import to_cents, to_dollars


@dataclass
class MemberBalance:
    member_id: int
    name: str
    paid: float
    owed: float
    settled_paid: float
    settled_received: float
    net: float


class BalanceService:
    def __init__(self, expense_repo, settlement_repo, member_repo):
        self.expenses = expense_repo
        self.settlements = settlement_repo
        self.members = member_repo

    def calculate(self, group_id: int) -> list[MemberBalance]:
        members = self.members.list_by_group(group_id)
        paid = self.expenses.paid_totals_by_member(group_id)
        owed = self.expenses.owed_totals_by_member(group_id)
        s_paid = self.settlements.paid_totals_by_member(group_id)
        s_received = self.settlements.received_totals_by_member(group_id)

        result = []
        for m in members:
            p, o = to_cents(paid.get(m.id, 0.0)), to_cents(owed.get(m.id, 0.0))
            sp, sr = to_cents(s_paid.get(m.id, 0.0)), to_cents(s_received.get(m.id, 0.0))
            net_cents = p - o + sp - sr
            result.append(MemberBalance(
                member_id=m.id, name=m.name,
                paid=to_dollars(p), owed=to_dollars(o),
                settled_paid=to_dollars(sp), settled_received=to_dollars(sr),
                net=to_dollars(net_cents),
            ))
        return result

    def net_balances(self, group_id: int) -> list[tuple[int, float]]:
        """Input format for the settlement engine."""
        return [(b.member_id, b.net) for b in self.calculate(group_id)]
