# Banking System

A desktop banking demo in Python and Tkinter. It is a learning project: do not use it for real money.

- Register and log in (passwords hashed with bcrypt)
- Deposit, withdraw, correct or delete transactions, with the balance always kept in step
- Filter and sort history, export it to CSV or PDF
- Banking assistant with built-in answers, or OpenAI if you add a key

## Run

```bash
pip install -r requirements.txt
python main.py
```

Tkinter ships with Python on Windows and macOS. On Debian or Ubuntu: `sudo apt install python3-tk`.

For AI answers, copy `.env.example` to `.env` and set `OPENAI_API_KEY`.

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
