import json

from app import config
from app.db.models import SplitType

KEY_CURRENCY = "currency_symbol"
KEY_DEFAULT_SPLIT = "default_split_type"
KEY_CATEGORIES = "categories"


class SettingsService:
    def __init__(self, settings_repo):
        self.repo = settings_repo

    @property
    def currency(self) -> str:
        return self.repo.get(KEY_CURRENCY) or config.DEFAULT_CURRENCY

    def set_currency(self, symbol: str) -> None:
        self.repo.set(KEY_CURRENCY, (symbol or config.DEFAULT_CURRENCY).strip()[:4])

    @property
    def default_split_type(self) -> str:
        value = self.repo.get(KEY_DEFAULT_SPLIT)
        return value if value in SplitType.ALL else config.DEFAULT_SPLIT_TYPE

    def set_default_split_type(self, split_type: str) -> None:
        if split_type in SplitType.ALL:
            self.repo.set(KEY_DEFAULT_SPLIT, split_type)

    @property
    def categories(self) -> list[str]:
        raw = self.repo.get(KEY_CATEGORIES)
        if raw:
            try:
                cats = json.loads(raw)
                if isinstance(cats, list) and cats:
                    return [str(c) for c in cats]
            except json.JSONDecodeError:
                pass
        return list(config.DEFAULT_CATEGORIES)

    def set_categories(self, categories: list[str]) -> None:
        cleaned = [c.strip() for c in categories if c and c.strip()]
        seen, result = set(), []
        for c in cleaned:
            if c.lower() not in seen:
                seen.add(c.lower())
                result.append(c)
        self.repo.set(KEY_CATEGORIES, json.dumps(result or config.DEFAULT_CATEGORIES))
