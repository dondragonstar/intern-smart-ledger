"""Expense creation with split resolution.

Shares are resolved to fixed cent amounts ONCE at creation and stored in
expense_shares — historical shares never drift if settings change later.
"""
from datetime import date

from app.db.models import Expense, ExpenseShare, SplitType
from app.services.exceptions import ValidationError
from app.services.money import to_cents, to_dollars, split_equal_cents


class ExpenseService:
    def __init__(self, expense_repo, member_repo):
        self.expense_repo = expense_repo
        self.member_repo = member_repo

    # ---- queries ----

    def get(self, expense_id: int) -> Expense:
        expense = self.expense_repo.get_by_id(expense_id)
        if not expense:
            raise ValidationError(f"Expense #{expense_id} not found.")
        return expense

    def search(self, group_id: int, **filters) -> list[Expense]:
        return self.expense_repo.list_filtered(group_id, **filters)

    # ---- share resolution ----

    def _resolve_shares(self, *, total_cents: int, split_type: str,
                        member_ids: list[int], payer_id: int,
                        split_values: dict[int, float] | None) -> dict[int, int]:
        """Returns {member_id: share_cents} summing exactly to total_cents."""
        if split_type == SplitType.EQUAL:
            return split_equal_cents(total_cents, member_ids, payer_id)

        if not split_values:
            raise ValidationError("This split type needs per-member values.")
        unknown = set(split_values) - set(member_ids)
        if unknown:
            raise ValidationError("Split includes someone who is not in this group.")

        if split_type == SplitType.EXACT:
            shares = {mid: to_cents(v) for mid, v in split_values.items() if to_cents(v) != 0}
            diff = total_cents - sum(shares.values())
            if diff != 0:
                raise ValidationError(
                    f"Exact amounts must add up to the total — "
                    f"off by {to_dollars(abs(diff)):.2f}.")
            if any(c < 0 for c in shares.values()):
                raise ValidationError("Share amounts cannot be negative.")
            return shares

        if split_type == SplitType.PERCENTAGE:
            pct_sum = sum(split_values.values())
            if abs(pct_sum - 100.0) > 0.001:
                raise ValidationError(
                    f"Percentages must add up to 100% — currently {pct_sum:g}%.")
            if any(p < 0 for p in split_values.values()):
                raise ValidationError("Percentages cannot be negative.")
            shares = {mid: int(round(total_cents * pct / 100.0))
                      for mid, pct in split_values.items() if pct > 0}
            # rounding drift (±few cents) goes to the payer, else largest share
            diff = total_cents - sum(shares.values())
            if diff:
                target = payer_id if payer_id in shares else max(shares, key=shares.get)
                shares[target] += diff
            return shares

        raise ValidationError(f"Unknown split type '{split_type}'.")

    def _validate_common(self, *, group_id: int, description: str, amount: float,
                         paid_by_member_id: int, expense_date) -> list[int]:
        if not description or not description.strip():
            raise ValidationError("Description is required.")
        if amount is None or to_cents(amount) <= 0:
            raise ValidationError("Amount must be greater than zero.")
        if expense_date is None:
            raise ValidationError("Expense date is required.")
        if expense_date > date.today():
            raise ValidationError("Expense date cannot be in the future.")
        members = self.member_repo.list_by_group(group_id)
        if not members:
            raise ValidationError("This group has no members yet.")
        member_ids = [m.id for m in members]
        if paid_by_member_id not in member_ids:
            raise ValidationError("The payer must be a member of this group.")
        return member_ids

    # ---- commands ----

    def create_expense(self, *, group_id: int, description: str, amount: float,
                       paid_by_member_id: int, category: str, split_type: str,
                       expense_date: date, split_values: dict[int, float] | None = None,
                       notes: str = "") -> Expense:
        member_ids = self._validate_common(
            group_id=group_id, description=description, amount=amount,
            paid_by_member_id=paid_by_member_id, expense_date=expense_date)

        total_cents = to_cents(amount)
        shares = self._resolve_shares(
            total_cents=total_cents, split_type=split_type, member_ids=member_ids,
            payer_id=paid_by_member_id, split_values=split_values)

        # expense + shares persist in one commit — atomic by construction
        expense = Expense(
            group_id=group_id, description=description.strip(),
            amount=to_dollars(total_cents), paid_by_member_id=paid_by_member_id,
            category=(category or "Other").strip(), split_type=split_type,
            expense_date=expense_date, notes=notes.strip(),
            shares=[ExpenseShare(member_id=mid, share_amount=to_dollars(cents))
                    for mid, cents in shares.items()],
        )
        return self.expense_repo.create(expense)

    def update_expense(self, expense_id: int, *, description: str, amount: float,
                       paid_by_member_id: int, category: str, split_type: str,
                       expense_date: date, split_values: dict[int, float] | None = None,
                       notes: str = "") -> Expense:
        expense = self.get(expense_id)
        member_ids = self._validate_common(
            group_id=expense.group_id, description=description, amount=amount,
            paid_by_member_id=paid_by_member_id, expense_date=expense_date)

        total_cents = to_cents(amount)
        shares = self._resolve_shares(
            total_cents=total_cents, split_type=split_type, member_ids=member_ids,
            payer_id=paid_by_member_id, split_values=split_values)

        expense.description = description.strip()
        expense.amount = to_dollars(total_cents)
        expense.paid_by_member_id = paid_by_member_id
        expense.category = (category or "Other").strip()
        expense.split_type = split_type
        expense.expense_date = expense_date
        expense.notes = notes.strip()
        expense.shares = [ExpenseShare(member_id=mid, share_amount=to_dollars(cents))
                          for mid, cents in shares.items()]
        return self.expense_repo.update(expense)

    def delete_expense(self, expense_id: int) -> None:
        self.expense_repo.delete(self.get(expense_id))
