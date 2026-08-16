# Finance Tracker — Project Documentation

## Project Goal

Build a personal finance tracker in Python that does two things:
1. **Automatically imports** a Chase bank statement CSV and organizes it into a clean schema
2. **Manually accepts entries** through a tkinter GUI where the user can add and edit transactions

Everything feeds into one central file — `Financial_Info.csv` — which is the single source of truth for the entire application.

---

## File Structure

```
Finance Tracker/
    transaction.py       ← data model (Step 2 ✓)
    repository.py        ← file read/write (Step 3 ✓)
    importer.py          ← bank statement parser (Step 4 — in progress)
    Main.py              ← GUI (Step 5 — pending)
    Financial_Info.csv   ← your clean organized data
    bankStatemente.CSV   ← raw Chase bank input
    test.py              ← manual testing file
```

---

## Canonical Schema

Every transaction — whether imported from the bank or entered manually — uses these exact six fields:

| Field | Type | Notes |
|---|---|---|
| Date | string | Always stored as YYYY-MM-DD |
| Description | string | Merchant or description text |
| Amount | float | Never stored as string |
| Type | string | Only "Income" or "Expense" |
| Category | string or None | Can be empty initially |
| Balance | float or None | Manual entries may not have this |

---

## Architecture — Three Layers

```
Layer 1 — Data Model       transaction.py, repository.py
Layer 2 — Import Pipeline  importer.py
Layer 3 — GUI              Main.py
```

Each layer only talks to the layer below it. The GUI never touches a file directly. The importer never touches the GUI. Clean boundaries in every direction.

---

## Core Design Principles

| Principle | How it shows up |
|---|---|
| Single Responsibility | Each class has exactly one job |
| Separation of Concerns | GUI never touches files, importer never touches GUI |
| Single Source of Truth | Everything reads and writes through the Repository |
| Fail Fast | Transaction validates itself immediately on creation |
| OOP | Data, behavior, and state are encapsulated in objects |

---

## Layer 1 — Data Model

### `transaction.py` — The Transaction Class

The foundational data object. Represents one single row of financial data. Has no dependencies on pandas, tkinter, or any file paths.

**Responsibilities:**
- Hold exactly 6 fields: date, description, amount, type1, category, balance
- Validate itself on creation — raises ValueError on bad data
- Convert to dictionary via `to_dict()` for the Repository to write to CSV
- Reconstruct itself from a CSV row dictionary via `from_dict()`

**Key design decisions:**
- `amount` is always converted to float inside `__init__` before validation runs
- `category` and `balance` default to None — not every entry will have them
- `type1` only accepts "Income" or "Expense" — nothing else passes validation
- `_validate()` is called automatically at the end of `__init__` — a Transaction object can never exist in an invalid state
- Private methods prefixed with `_` are internal only — convention, not enforced by Python

**Method breakdown:**

`__init__(self, date, description, amount, type1, category=None, balance=None)`
- Converts amount to float immediately using try/except
- Assigns all fields to self
- Calls self._validate() at the end

`_validate(self)`
- Checks required fields are not empty using `not` operator
- Checks type1 is in ("Income", "Expense") using `not in`
- Raises ValueError with a descriptive message on failure
- Returns nothing — silence means success

`to_dict(self)`
- Returns a plain dictionary with exact CSV column name keys
- Keys must match CSV headers exactly: "Date", "Description", "Amount", "Type", "Category", "Balance"
- Used by Repository during save()

`from_dict(cls, row_dict)` — decorated with @classmethod
- Takes a dictionary (one CSV row from pandas)
- Pulls each value out by its column name key
- Handles Balance conversion: `float(row_dict["Balance"]) if row_dict["Balance"] else None`
- Constructs and returns the object using cls(...)
- Called by Repository during load()

---

### `repository.py` — The TransactionRepository Class

The gatekeeper between the application and `Financial_Info.csv`. Nothing else in the app reads or writes this file directly — everything goes through here.

**Responsibilities:**
- Own the filepath to Financial_Info.csv
- Maintain self.transactions — an in-memory list of Transaction objects
- load(), save(), add(), get_all()

**Key design decisions:**
- filepath is passed in at construction — no hardcoded paths
- File is loaded automatically when Repository is created
- FileNotFoundError and EmptyDataError both handled — app starts clean if no file exists yet
- The temporary DataFrame in save() is never stored on self — exists only long enough to write the file
- get_all() returns the in-memory list — GUI never reads from the file directly

**Method breakdown:**

`__init__(self, filepath)`
- Stores filepath as self.filepath
- Initializes self.transactions = []
- Calls self.load() automatically

`load(self)`
- Reads CSV with pd.read_csv(self.filepath)
- Loops with `for index, row in df.iterrows()`
- Calls Transaction.from_dict(row) for each row
- Appends result to self.transactions
- Catches FileNotFoundError and EmptyDataError — sets self.transactions = [] in both cases

`save(self)`
- Builds list of dicts: `[t.to_dict() for t in self.transactions]`
- Creates temporary DataFrame: `pd.DataFrame(rows)`
- Writes to file: `df.to_csv(self.filepath, index=False)`

`add(self, transaction)`
- Appends Transaction object to self.transactions
- Calls self.save()

`get_all(self)`
- Returns self.transactions

---

## Layer 2 — Import Pipeline

### `importer.py` — The BankStatementImporter Class

Bridges the gap between the raw Chase bank statement and the clean application schema.

**Responsibilities:**
- Read bankStatemente.CSV
- Map bank columns to application schema
- Clean and convert data (dates, types)
- Detect and skip duplicates
- Feed clean Transaction objects to the Repository

**Bank statement columns:**

```
Details         → used for Type mapping (DEBIT/CREDIT)
Posting Date    → Date (needs reformatting)
Description     → Description
Amount          → Amount
Type            → DROPPED (too granular — DEBIT_CARD, QUICKPAY_CREDIT etc.)
Balance         → Balance
Check or Slip # → DROPPED
```

**Column mapping:**

```
Bank "Posting Date"  →  Date  (reformatted M/D/YY → YYYY-MM-DD)
Bank "Description"   →  Description
Bank "Amount"        →  Amount
Bank "Details"       →  Type  (DEBIT → "Expense", CREDIT → "Income")
Bank "Balance"       →  Balance
Category             →  None by default (rule-based assignment in Step 6)
```

**Method breakdown:**

`__init__(self, filepath, repository)`
- filepath = path to bankStatemente.CSV
- repository = a TransactionRepository instance passed in from outside
- Stores both as self.filepath and self.repository

`_parse_date(self, raw_date)` — private
- Takes raw bank date string like "5/8/26"
- Uses datetime.strptime(raw_date, "%m/%d/%y") to parse
- Uses date_obj.strftime("%Y-%m-%d") to reformat
- Returns clean date string like "2026-05-08"
- Requires: `from datetime import datetime` at top of file

`_map_type(self, detail)` — private
- Takes bank "Details" column value: "DEBIT" or "CREDIT"
- Returns "Expense" for DEBIT
- Returns "Income" for CREDIT

`_is_duplicate(self, date, amount, description)` — private
- Calls self.repository.get_all() to get existing transactions
- Loops through and compares date + amount + description against each
- Returns True if match found, False if not
- Three-field combination is a strong enough unique key

`run(self)` — public
- Reads bank CSV with pd.read_csv(self.filepath)
- Loops over rows with iterrows()
- Calls _parse_date(), _map_type() on each row
- Calls _is_duplicate() — skips row if True
- Creates Transaction object from cleaned data
- Calls self.repository.add(transaction)
- Tracks imported and skipped counts
- Returns summary string: "Imported: X, Skipped: Y"

---

## Layer 3 — GUI (Step 5 — Pending)

### `Main.py` — Rebuilt on top of the working foundation

**Changes from original:**
- Remove `global df` — replaced by a shared TransactionRepository instance
- Upgrade view from Text widget → ttk.Treeview sortable table
- Update manual entry form to write through Repository, not directly to file
- Add Import button that triggers BankStatementImporter
- Add edit mode — click a row, fields populate, save updates that row

**Classes to build:**

`MainWindow` — root window and navigation only, launches child views

`ManualEntryForm` — the current add form, calls TransactionRepository.add() instead of touching the file. Gains an edit mode where fields pre-populate from an existing transaction.

`TransactionTableView` — replaces the plain Text widget. Uses ttk.Treeview for a real sortable table with columns. Rows are clickable, leading to edit mode in the form.

`ImportView` — file picker button that triggers BankStatementImporter and reports how many records were imported vs skipped.

---

## Step 6 — Category Assignment (Pending)

Two modes:
- **Auto-assign on import** — rule-based logic inside BankStatementImporter (e.g. if "PUBLIX" in description → "Groceries")
- **Manual override** — editable in the GUI table

---

## The Full Data Flow

```
bankStatemente.CSV (raw Chase data)
        ↓
BankStatementImporter.run()
    _parse_date()     → M/D/YY → YYYY-MM-DD
    _map_type()       → DEBIT/CREDIT → Expense/Income
    _is_duplicate()   → skip if already imported
        ↓
Transaction objects (validated, clean)
        ↓
TransactionRepository.add()
        ↓
Financial_Info.csv (single source of truth)
        ↓
Main.py GUI
    Treeview table    → displays all transactions
    Manual entry      → adds new rows
    Edit mode         → updates existing rows
    Import button     → triggers BankStatementImporter
```

---

## Build Order and Status

| Step | What | Status |
|---|---|---|
| 1 | Finalize schema | ✓ Done |
| 2 | Transaction class | ✓ Done |
| 3 | TransactionRepository class | ✓ Done |
| 4 | BankStatementImporter | In progress |
| 5 | Rebuild GUI | Pending |
| 6 | Category assignment | Pending |

Steps 4 and 5 can be worked on in parallel once Step 3 is solid — both are consumers of the Repository.

---

## Key Python Concepts Used

**`@classmethod` and `cls`**
Used on `from_dict()`. Allows constructing a Transaction from a different starting point (a dictionary) rather than individual arguments. `cls(...)` is used instead of `Transaction(...)` so subclasses work correctly.

**`not in`**
Used for type validation. `if self.type1 not in ("Income", "Expense")` is cleaner and logically correct compared to chained `!=` comparisons.

**List comprehension**
Used in `save()`: `[t.to_dict() for t in self.transactions]` — equivalent to a for loop that builds a new list. Compact and readable.

**`iterrows()`**
Pandas method that yields `(index, row)` tuples when looping over a DataFrame. Always unpack both: `for index, row in df.iterrows()`.

**Private methods**
Prefixed with `_` by convention (e.g. `_validate`, `_parse_date`). Signals internal use only. Not enforced by Python but respected by convention.

**`try/except` for validation**
Amount conversion uses `try: float(amount) except ValueError: raise ValueError(...)` — catches the conversion failure and re-raises with a descriptive message.

---

## Common Mistakes to Avoid

| Mistake | Correct approach |
|---|---|
| `self.amount = amount` after float conversion | Remove — the try block already assigned self.amount |
| `return ValueError` | Use `raise ValueError("message")` |
| `if x or y or z == None` | Use `if not x or not y or not z` |
| `if x != "A" or x != "B"` | Use `if x not in ("A", "B")` |
| Integer keys in to_dict | Use exact CSV column name strings as keys |
| Calling from_dict inside from_dict | Use `return cls(...)` to construct the object |
| Missing `@classmethod` on from_dict | Always decorate classmethod with `@classmethod` |
| `for row in df.iterrows()` | Always unpack: `for index, row in df.iterrows()` |
| Only catching FileNotFoundError in load() | Also catch `pd.errors.EmptyDataError` |
