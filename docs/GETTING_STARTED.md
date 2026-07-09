# Getting Started

## What you need

- Windows 10/11 (macOS/Linux also work — PyQt6 is cross-platform)
- Python 3.11 or newer (3.14 tested) — only for running from source; the packaged `.exe` needs nothing

## Run from source (development)

```powershell
cd shared-expense-ledger
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

> If a `.venv` folder is already in this project (copied from another machine), delete it and recreate it with the commands above — virtual environments do not survive being moved between machines.

First launch creates `data\ledger.db` automatically and seeds a demo group, **Apartment 4B**, with 4 members, 8 expenses across all three split types, and one recorded settlement — so every screen has data immediately.

## Reset the demo data

Close the app, delete `data\ledger.db`, start the app again. It reseeds itself.

## Run the tests

```powershell
.venv\Scripts\python -m pytest
```

28 tests, all service-layer, run in under a second. The settlement engine tests include a 50-ledger randomized convergence check.

## Build the standalone .exe

```powershell
.venv\Scripts\pip install pyinstaller
.venv\Scripts\pyinstaller --onefile --windowed --name SharedExpenseLedger main.py
```

Result: `dist\SharedExpenseLedger.exe`. The app stores its database **next to the executable** (`data\ledger.db`), so the exe folder is portable — copy the folder, keep the ledger.

**Test the exe on a machine without Python before demo day.** Frozen builds break on hardcoded paths; this app resolves paths relative to the executable specifically to avoid that, but verify anyway.

## Project layout

```
app/
├── config.py            # runtime paths (dev + PyInstaller-frozen aware)
├── db/                  # SQLAlchemy models, engine, demo seeder
├── repositories/        # one class per entity — the only SQL boundary
├── services/            # business rules, split validation, settlement engine
│   └── settlement_engine.py   # pure algorithm — no DB, no Qt imports
└── ui/                  # PyQt6 tabs, dialogs, table models, theme
tests/                   # pytest — services against in-memory SQLite
main.py                  # composition root: wires the three layers together
```
