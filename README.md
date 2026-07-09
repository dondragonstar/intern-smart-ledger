# Shared Expense Ledger

Desktop app for groups that share costs — roommates, trips, project teams. Log an expense once, split it (equally, exact amounts, or percentages), and let the **settlement engine** compute the minimum number of payments that bring everyone to zero. Fully offline, one SQLite file, packages into a single `.exe`.

![Stack](https://img.shields.io/badge/Python-3.11%2B-blue) ![GUI](https://img.shields.io/badge/GUI-PyQt6-green) ![DB](https://img.shields.io/badge/DB-SQLite%20%2B%20SQLAlchemy-lightgrey)

## Highlights

- **Debt simplification engine** — greedy max-creditor/max-debtor matching via heaps, O(n log n), guaranteed ≤ n−1 transactions. Pure function: zero DB or Qt imports, exhaustively unit-tested (including a 50-ledger randomized convergence test).
- **Three split models** — equal (odd cents go to the payer), exact amounts (must sum to the total), percentages (must sum to 100%, resolved to fixed cents at creation). Validation lives in the service layer; the dialog's live counters are just UX.
- **Integer-cent arithmetic** — no floating-point drift; every ledger provably sums to zero, and the Balances tab surfaces that invariant as a visible self-check.
- **Immutable share history** — shares are resolved to fixed amounts at creation and never recomputed, so old expenses can't drift.
- **Reports** — CSV expense export, PDF balance sheet, PDF settlement plan (reportlab).
- **Multi-group** — independent ledgers with a persistent group switcher.

## Architecture

Strict 3-layer separation — the GUI never touches the database:

```
PyQt6 widgets → Services (validation, splits, settlement engine) → Repositories (SQLAlchemy) → SQLite
```

Tables use Qt Model/View (`QAbstractTableModel` + `QTableView`). Swapping SQLite for PostgreSQL touches only the engine URL.

## Quick start

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

First run seeds a demo group ("Apartment 4B" — 4 members, 8 expenses across all split types, 1 settlement).

- **[Getting Started](docs/GETTING_STARTED.md)** — setup, tests, packaging to .exe
- **[User Guide](docs/USER_GUIDE.md)** — every screen and rule explained

## Tests

```powershell
pytest
```

28 tests: settlement engine correctness + minimality + randomized convergence, split validation and cent-exact resolution, balance math with partial settlements, full-lifecycle audit (mixed splits → partial settlement → plan → ledger clears to zero).

## Known limitations (by design)

- Single machine, one user at a time (SQLite file locking).
- Records settlements; does not move money (no payment gateway).
- Single currency; the symbol is configurable display-only.
