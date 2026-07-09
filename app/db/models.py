"""SQLAlchemy models — the single definition of the schema.

Money is stored as REAL dollars rounded to 2 decimals; all arithmetic in the
service layer happens in integer cents to avoid floating-point drift.
"""
from __future__ import annotations

from datetime import datetime, date

from sqlalchemy import String, Text, Date, DateTime, Float, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SplitType:
    EQUAL = "equal"
    EXACT = "exact"
    PERCENTAGE = "percentage"

    ALL = [EQUAL, EXACT, PERCENTAGE]

    LABELS = {
        EQUAL: "Split equally",
        EXACT: "Exact amounts",
        PERCENTAGE: "Percentages",
    }


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    members: Mapped[list[Member]] = relationship(back_populates="group", cascade="all, delete-orphan")
    expenses: Mapped[list[Expense]] = relationship(back_populates="group", cascade="all, delete-orphan")


class Member(Base):
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    group: Mapped[Group] = relationship(back_populates="members")


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (
        Index("ix_expenses_group_date", "group_id", "expense_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    paid_by_member_id: Mapped[int] = mapped_column(ForeignKey("members.id"), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="Other")
    split_type: Mapped[str] = mapped_column(String(16), nullable=False, default=SplitType.EQUAL)
    notes: Mapped[str] = mapped_column(Text, default="")
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    group: Mapped[Group] = relationship(back_populates="expenses")
    paid_by: Mapped[Member] = relationship()
    shares: Mapped[list[ExpenseShare]] = relationship(
        back_populates="expense", cascade="all, delete-orphan")


class ExpenseShare(Base):
    __tablename__ = "expense_shares"
    __table_args__ = (
        Index("ix_shares_expense", "expense_id"),
        Index("ix_shares_member", "member_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    expense_id: Mapped[int] = mapped_column(ForeignKey("expenses.id"), nullable=False)
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"), nullable=False)
    # resolved dollar amount, computed once at creation — never recomputed
    share_amount: Mapped[float] = mapped_column(Float, nullable=False)

    expense: Mapped[Expense] = relationship(back_populates="shares")
    member: Mapped[Member] = relationship()


class Settlement(Base):
    __tablename__ = "settlements"
    __table_args__ = (
        Index("ix_settlements_group", "group_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), nullable=False)
    from_member_id: Mapped[int] = mapped_column(ForeignKey("members.id"), nullable=False)
    to_member_id: Mapped[int] = mapped_column(ForeignKey("members.id"), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    settled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    from_member: Mapped[Member] = relationship(foreign_keys=[from_member_id])
    to_member: Mapped[Member] = relationship(foreign_keys=[to_member_id])


class Setting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
