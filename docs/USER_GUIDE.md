# User Guide — Shared Expense Ledger

The app tracks who paid for what in a shared group (flat, trip, project team), keeps a running balance per person, and computes the **minimum number of payments** needed to settle everyone up.

## Core ideas

- **Group** — one shared ledger (e.g. "Apartment 4B"). Switch groups with the dropdown in the top-right; every tab shows only the current group.
- **Expense** — one purchase: who paid, how much, and how it splits across members.
- **Net balance** — per member: everything they paid, minus their share of all expenses, adjusted by settlements. **Positive (green) = the group owes them. Negative (red) = they owe the group.**
- **Settlement** — a real-world repayment between two members, recorded so balances update.

## Groups & members (top-right "Groups…" button)

- Create as many groups as you need; each is an independent ledger.
- Add members by name. A member who already has expenses or settlements **cannot be removed** — that would corrupt the ledger history. Members with no activity can be removed freely.
- Deleting a group deletes all of its expenses and settlements — the app asks for confirmation.

## Expenses tab

**Add an expense** — click *Add expense*, fill in description, amount, who paid, category, date. Then pick a split type:

| Split type | How it works |
|---|---|
| **Split equally** | Every member gets an equal share, shown live. If the amount doesn't divide evenly (e.g. $10.01 four ways), the leftover cent goes to the payer, so shares always sum exactly to the total. |
| **Exact amounts** | Type each member's share. The **"left to allocate"** counter must hit ✓ before Save enables. Members with 0 owe nothing. |
| **Percentages** | Type each member's %. Must total exactly 100% — the live counter shows what remains, plus each member's resolved amount. |

Shares are locked in as fixed money amounts the moment you save — changing categories or settings later never rewrites history.

**Find expenses** — search box (description/notes), category filter, "paid by" filter, date presets. The count + total in the header follows your filters.

**Edit / Delete** — select a row. Editing reopens the same form with the split pre-filled; deleting recalculates all balances.

## Balances tab

One row per member: total paid, share of expenses, net settlements, and **net balance** with a color-coded standing (is owed / owes / settled up).

Bottom line shows the ledger invariant: *all balances sum to zero*. If that check ever fails, something is wrong — it's the app's built-in self-audit.

## Settle Up tab

The top table is the **settlement plan**: the fewest payments (never more than *members − 1*) that clear every balance. Computed fresh from current balances every time you open the tab.

When someone actually pays, select that row → **Mark as paid** → confirm. The payment is recorded, balances update everywhere, and the plan recomputes. You can settle one payment at a time — partial progress is fine.

The bottom table is the full settlement history for the group.

> The app records payments; it does not move money. Use cash/UPI/bank as usual, then record it here.

## Reports tab

- Pick a date range → live totals: expense count, total spent, top category, per-category breakdown.
- **Export expenses CSV** — full ledger rows including per-member shares (opens in Excel).
- **Export balance sheet PDF** — formal statement of every member's position.
- **Export settlement plan PDF** — printable "who pays whom" sheet to share with the group.

## Settings tab

- **Currency symbol** — display only (default `$`). Changes apply everywhere immediately.
- **Default split type** — what the Add Expense form starts on.
- **Categories** — add/remove expense categories.
- **Back up database** — copies the SQLite file wherever you choose. Restore = replace `data\ledger.db` with the backup.

## FAQ

**Why is there no login?** Deliberate design choice — this is a shared household appliance. Auth would add friction without adding trust; documented as an accepted constraint.

**Can two people run it at once?** No — single machine, single user at a time (SQLite file locking). Documented limitation.

**$10 split 3 ways — where does the extra cent go?** To the payer. All money math happens in integer cents; totals always reconcile exactly.
