from sqlalchemy.orm import Session

from app.db.models import Setting


class SettingsRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, key: str) -> str | None:
        row = self.session.get(Setting, key)
        return row.value if row else None

    def set(self, key: str, value: str) -> None:
        row = self.session.get(Setting, key)
        if row:
            row.value = value
        else:
            self.session.add(Setting(key=key, value=value))
        self.session.commit()
