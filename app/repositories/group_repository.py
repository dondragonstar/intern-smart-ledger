from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.models import Group, Member


class GroupRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, group_id: int) -> Group | None:
        return self.session.get(Group, group_id)

    def list_all(self) -> list[Group]:
        stmt = select(Group).options(joinedload(Group.members)).order_by(Group.name)
        return list(self.session.execute(stmt).unique().scalars())

    def create(self, group: Group) -> Group:
        self.session.add(group)
        self.session.commit()
        return group

    def update(self, group: Group) -> Group:
        self.session.add(group)
        self.session.commit()
        return group

    def delete(self, group: Group) -> None:
        self.session.delete(group)
        self.session.commit()


class MemberRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, member_id: int) -> Member | None:
        return self.session.get(Member, member_id)

    def list_by_group(self, group_id: int) -> list[Member]:
        stmt = select(Member).where(Member.group_id == group_id).order_by(Member.name)
        return list(self.session.execute(stmt).scalars())

    def create(self, member: Member) -> Member:
        self.session.add(member)
        self.session.commit()
        return member

    def delete(self, member: Member) -> None:
        self.session.delete(member)
        self.session.commit()
