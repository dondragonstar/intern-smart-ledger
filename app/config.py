"""Runtime paths that work in dev and inside a PyInstaller onefile build.

When frozen, the DB lives next to the executable so data survives across runs.
"""
import sys
from pathlib import Path

APP_NAME = "Shared Expense Ledger"
APP_VERSION = "1.0.0"


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


DATA_DIR = app_root() / "data"
DB_PATH = DATA_DIR / "ledger.db"

DEFAULT_CURRENCY = "$"
DEFAULT_SPLIT_TYPE = "equal"
DEFAULT_CATEGORIES = [
    "Rent", "Groceries", "Utilities", "Dining", "Travel",
    "Entertainment", "Household", "Other",
]


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
