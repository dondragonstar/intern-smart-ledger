from datetime import date

from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session, joinedload

from app.db.models import Expense, ExpenseShare


class ExpenseRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, expense_id: int) -> Expense | None:
        stmt = (
            select(Expense)
            .options(joinedload(Expense.shares).joinedload(ExpenseShare.member),
                     joinedload(Expense.paid_by))
            .where(Expense.id == expense_id)
        )
        return self.session.execute(stmt).unique().scalar_one_or_none()

    def list_filtered(
        self,
        group_id: int,
        keyword: str | None = None,
        category: str | None = None,
        member_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Expense]:
        stmt = (
            select(Expense)
            .options(joinedload(Expense.paid_by), joinedload(Expense.shares))
            .where(Expense.group_id == group_id)
        )
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(or_(Expense.description.ilike(like), Expense.notes.ilike(like)))
        if category:
            stmt = stmt.where(Expense.category == category)
        if member_id:
            stmt = stmt.where(Expense.paid_by_member_id == member_id)
        if date_from:
            stmt = stmt.where(Expense.expense_date >= date_from)
        if date_to:
            stmt = stmt.where(Expense.expense_date <= date_to)
        stmt = stmt.order_by(Expense.expense_date.desc(), Expense.id.desc())
        return list(self.session.execute(stmt).unique().scalars())

    def paid_totals_by_member(self, group_id: int) -> dict[int, float]:
        stmt = (
            select(Expense.paid_by_member_id, func.sum(Expense.amount))
            .where(Expense.group_id == group_id)
            .group_by(Expense.paid_by_member_id)
        )
        return {mid: total or 0.0 for mid, total in self.session.execute(stmt)}

    def owed_totals_by_member(self, group_id: int) -> dict[int, float]:
        stmt = (
            select(ExpenseShare.member_id, func.sum(ExpenseShare.share_amount))
            .join(Expense, Expense.id == ExpenseShare.expense_id)
            .where(Expense.group_id == group_id)
            .group_by(ExpenseShare.member_id)
        )
        return {mid: total or 0.0 for mid, total in self.session.execute(stmt)}

    def category_totals(self, group_id: int, date_from: date | None = None,
                        date_to: date | None = None) -> dict[str, float]:
        stmt = select(Expense.category, func.sum(Expense.amount)).where(Expense.group_id == group_id)
        if date_from:
            stmt = stmt.where(Expense.expense_date >= date_from)
        if date_to:
            stmt = stmt.where(Expense.expense_date <= date_to)
        stmt = stmt.group_by(Expense.category)
        return {cat: total or 0.0 for cat, total in self.session.execute(stmt)}

    def member_has_activity(self, member_id: int) -> bool:
        paid = self.session.execute(
            select(func.count(Expense.id)).where(Expense.paid_by_member_id == member_id)
        ).scalar_one()
        shares = self.session.execute(
            select(func.count(ExpenseShare.id)).where(ExpenseShare.member_id == member_id)
        ).scalar_one()
        return bool(paid or shares)

    def create(self, expense: Expense) -> Expense:
        self.session.add(expense)
        self.session.commit()
        return expense

    def update(self, expense: Expense) -> Expense:
        self.session.add(expense)
        self.session.commit()
        return expense

    def delete(self, expense: Expense) -> None:
        self.session.delete(expense)
        self.session.commit()
