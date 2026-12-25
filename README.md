# Banking System

A desktop banking demo in Python and Tkinter. It is a learning project: do not use it for real money.

- Register and log in (passwords hashed with bcrypt)
- Deposit, withdraw, correct or delete transactions, with the balance always kept in step
- Filter and sort history, export it to CSV or PDF
- Banking assistant with built-in answers, or OpenAI if you add a key

## What it is for

Practice in building a complete desktop program: accounts, a database, money rules that must never go out of step, exports and an assistant.

## Screenshots

**Log in**

![Log in](docs/screenshots/banking-1-login.png)

**Account and transactions**

![Account and transactions](docs/screenshots/banking-2-account.png)

**Assistant**

![Assistant](docs/screenshots/banking-3-assistant.png)

All names and figures in the screenshots are made up.

## Run

```bash
pip install -r requirements.txt
python main.py
```

Tkinter ships with Python on Windows and macOS. On Debian or Ubuntu: `sudo apt install python3-tk`.

For AI answers, copy `.env.example` to `.env` and set `OPENAI_API_KEY`.

## How to use it

1. Open the **Register** tab, create an account, then log in.
2. Type an amount and press **Deposit** or **Withdraw**. The balance is at the top right.
3. Narrow the list with the filters and press **Apply**.
4. Select a row to **Edit amount** or **Delete** it. Export the list with **Export CSV** or **Export PDF**.
5. Ask a question in the **Assistant** tab, or pick one from its list.

## Test

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Files

| File | Purpose |
| --- | --- |
| `main.py` | Interface |
| `auth.py` | Accounts and login |
| `transactions.py` | Balance and history rules |
| `export.py` | CSV and PDF |
| `chatbot.py` | Assistant |
| `database.py` | SQLite schema and connections |

## Technology

Python, Tkinter, SQLite, bcrypt and ReportLab.

## AI used

**Inside the app:** OpenAI (`gpt-4o-mini` by default) answers in the assistant if you add a key. Otherwise the answers are built in.

**To build it:** [Claude Code](https://claude.com/claude-code) with Claude Opus 5.6 was used to rewrite most of the original code, write the tests and prepare this documentation.
