from app.db.models import Group, Member
from app.services.exceptions import ValidationError


class GroupService:
    def __init__(self, group_repo, member_repo, expense_repo, settlement_repo):
        self.groups = group_repo
        self.members = member_repo
        self.expenses = expense_repo
        self.settlements = settlement_repo

    def list_groups(self) -> list[Group]:
        return self.groups.list_all()

    def create_group(self, name: str, member_names: list[str] | None = None) -> Group:
        name = (name or "").strip()
        if not name:
            raise ValidationError("Group name is required.")
        group = Group(name=name)
        for member_name in member_names or []:
            if member_name.strip():
                group.members.append(Member(name=member_name.strip()))
        return self.groups.create(group)

    def rename_group(self, group_id: int, name: str) -> Group:
        group = self.groups.get_by_id(group_id)
        if not group:
            raise ValidationError("Group not found.")
        if not name.strip():
            raise ValidationError("Group name is required.")
        group.name = name.strip()
        return self.groups.update(group)

    def delete_group(self, group_id: int) -> None:
        group = self.groups.get_by_id(group_id)
        if not group:
            raise ValidationError("Group not found.")
        self.groups.delete(group)

    def add_member(self, group_id: int, name: str) -> Member:
        name = (name or "").strip()
        if not name:
            raise ValidationError("Member name is required.")
        existing = [m.name.lower() for m in self.members.list_by_group(group_id)]
        if name.lower() in existing:
            raise ValidationError(f"'{name}' is already in this group.")
        return self.members.create(Member(group_id=group_id, name=name))

    def remove_member(self, member_id: int) -> None:
        member = self.members.get_by_id(member_id)
        if not member:
            raise ValidationError("Member not found.")
        if self.expenses.member_has_activity(member_id) or \
                self.settlements.member_has_activity(member_id):
            raise ValidationError(
                f"'{member.name}' has expenses or settlements on record and cannot "
                f"be removed — that would corrupt the ledger history.")
        self.members.delete(member)
