"""Turns the engine's suggestions into persistent settlement records."""
from app.db.models import Settlement
from app.services.exceptions import ValidationError
from app.services.money import to_cents, to_dollars
from app.services.settlement_engine import compute_settlements


class SettlementService:
    def __init__(self, settlement_repo, member_repo, balance_service):
        self.repo = settlement_repo
        self.members = member_repo
        self.balances = balance_service

    def suggested_plan(self, group_id: int) -> list[tuple[int, int, float]]:
        return compute_settlements(self.balances.net_balances(group_id))

    def history(self, group_id: int):
        return self.repo.list_by_group(group_id)

    def record_payment(self, *, group_id: int, from_member_id: int,
                       to_member_id: int, amount: float) -> Settlement:
        if from_member_id == to_member_id:
            raise ValidationError("Payer and receiver must be different members.")
        cents = to_cents(amount)
        if cents <= 0:
            raise ValidationError("Settlement amount must be greater than zero.")
        for mid in (from_member_id, to_member_id):
            member = self.members.get_by_id(mid)
            if not member or member.group_id != group_id:
                raise ValidationError("Both members must belong to this group.")
        return self.repo.create(Settlement(
            group_id=group_id, from_member_id=from_member_id,
            to_member_id=to_member_id, amount=to_dollars(cents)))
