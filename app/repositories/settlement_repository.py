from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload

from app.db.models import Settlement


class SettlementRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_by_group(self, group_id: int) -> list[Settlement]:
        stmt = (
            select(Settlement)
            .options(joinedload(Settlement.from_member), joinedload(Settlement.to_member))
            .where(Settlement.group_id == group_id)
            .order_by(Settlement.settled_at.desc())
        )
        return list(self.session.execute(stmt).scalars())

    def paid_totals_by_member(self, group_id: int) -> dict[int, float]:
        stmt = (
            select(Settlement.from_member_id, func.sum(Settlement.amount))
            .where(Settlement.group_id == group_id)
            .group_by(Settlement.from_member_id)
        )
        return {mid: total or 0.0 for mid, total in self.session.execute(stmt)}

    def received_totals_by_member(self, group_id: int) -> dict[int, float]:
        stmt = (
            select(Settlement.to_member_id, func.sum(Settlement.amount))
            .where(Settlement.group_id == group_id)
            .group_by(Settlement.to_member_id)
        )
        return {mid: total or 0.0 for mid, total in self.session.execute(stmt)}

    def member_has_activity(self, member_id: int) -> bool:
        count = self.session.execute(
            select(func.count(Settlement.id)).where(
                (Settlement.from_member_id == member_id) | (Settlement.to_member_id == member_id))
        ).scalar_one()
        return bool(count)

    def create(self, settlement: Settlement) -> Settlement:
        self.session.add(settlement)
        self.session.commit()
        return settlement

    def delete(self, settlement: Settlement) -> None:
        self.session.delete(settlement)
        self.session.commit()
