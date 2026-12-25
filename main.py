"""Desktop interface for the banking system. Run: python main.py"""
import threading
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

from auth import get_user_name, login_user, register_user
from chatbot import FAQ, chatbot_response
from database import init_db
from export import export_csv, export_pdf
from transactions import (SORTS, TransactionError, delete_transaction, deposit, get_balance,
                          get_transaction_history, modify_transaction, withdraw)

PAD = {"padx": 6, "pady": 4}


class BankingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Banking System")
        self.geometry("1080x640")
        self.minsize(1060, 540)
        self.user_id = None
        self.page = None
        init_db()
        self.show_login()

    def _new_page(self):
        if self.page:
            self.page.destroy()
        self.page = ttk.Frame(self, padding=16)
        self.page.pack(fill="both", expand=True)
        return self.page

    def _field(self, parent, label, row, secret=False):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", **PAD)
        entry = ttk.Entry(parent, width=32, show="*" if secret else "")
        entry.grid(row=row, column=1, **PAD)
        if secret:
            button = ttk.Button(parent, text="Show", width=6)
            button.config(command=lambda: self._toggle(entry, button))
            button.grid(row=row, column=2, **PAD)
        return entry

    @staticmethod
    def _toggle(entry, button):
        hidden = entry.cget("show") == "*"
        entry.config(show="" if hidden else "*")
        button.config(text="Hide" if hidden else "Show")

    # ---- signed out ----
    def show_login(self):
        page = self._new_page()
        ttk.Label(page, text="Banking System", font=("Segoe UI", 20, "bold")).pack(pady=(10, 16))
        self.auth_tabs = tabs = ttk.Notebook(page)
        tabs.pack()

        login = ttk.Frame(tabs, padding=16)
        tabs.add(login, text="Log in")
        self.login_email = self._field(login, "Email", 0)
        self.login_password = self._field(login, "Password", 1, secret=True)
        ttk.Button(login, text="Log in", command=self.log_in).grid(row=2, column=1, sticky="e", **PAD)
        self.login_password.bind("<Return>", lambda _e: self.log_in())

        register = ttk.Frame(tabs, padding=16)
        tabs.add(register, text="Register")
        self.reg_name = self._field(register, "Name", 0)
        self.reg_email = self._field(register, "Email", 1)
        self.reg_password = self._field(register, "Password", 2, secret=True)
        ttk.Button(register, text="Create account", command=self.register).grid(row=3, column=1, sticky="e", **PAD)
        self.login_email.focus()

    def register(self):
        ok, message = register_user(self.reg_name.get(), self.reg_email.get(), self.reg_password.get())
        if not ok:
            messagebox.showerror("Registration", message)
            return
        messagebox.showinfo("Registration", message)
        self.login_email.delete(0, tk.END)
        self.login_email.insert(0, self.reg_email.get().strip())
        self.auth_tabs.select(0)

    def log_in(self):
        user_id = login_user(self.login_email.get(), self.login_password.get())
        if user_id is None:
            messagebox.showerror("Log in", "Wrong email or password.")
            return
        self.user_id = user_id
        self.show_account()

    def log_out(self):
        self.user_id = None
        self.show_login()

    # ---- signed in ----
    def show_account(self):
        page = self._new_page()
        header = ttk.Frame(page)
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(header, text=f"Hello, {get_user_name(self.user_id)}", font=("Segoe UI", 14)).pack(side="left")
        ttk.Button(header, text="Log out", command=self.log_out).pack(side="right")
        self.balance = tk.StringVar()
        ttk.Label(header, textvariable=self.balance, font=("Segoe UI", 14, "bold")).pack(side="right", padx=16)

        tabs = ttk.Notebook(page)
        tabs.pack(fill="both", expand=True)
        history, assistant = ttk.Frame(tabs, padding=10), ttk.Frame(tabs, padding=10)
        tabs.add(history, text="Transactions")
        tabs.add(assistant, text="Assistant")
        self._build_history(history)
        self._build_assistant(assistant)
        self.refresh()

    def _build_history(self, parent):
        money = ttk.Frame(parent)
        money.pack(fill="x")
        ttk.Label(money, text="Amount (₹)").pack(side="left", **PAD)
        self.amount = ttk.Entry(money, width=14)
        self.amount.pack(side="left", **PAD)
        ttk.Button(money, text="Deposit", command=lambda: self.move_money(deposit)).pack(side="left", **PAD)
        ttk.Button(money, text="Withdraw", command=lambda: self.move_money(withdraw)).pack(side="left", **PAD)

        filters = ttk.LabelFrame(parent, text="Filter", padding=6)
        filters.pack(fill="x", pady=8)
        self.filters = {}
        for column, (key, label) in enumerate((("min_amount", "Min ₹"), ("max_amount", "Max ₹"),
                                               ("start_date", "From (YYYY-MM-DD)"), ("end_date", "To (YYYY-MM-DD)"))):
            ttk.Label(filters, text=label).grid(row=0, column=column, sticky="w", padx=4)
            self.filters[key] = ttk.Entry(filters, width=16)
            self.filters[key].grid(row=1, column=column, padx=4)
        ttk.Label(filters, text="Type").grid(row=0, column=4, sticky="w", padx=4)
        self.kind = ttk.Combobox(filters, values=["All", "deposit", "withdraw"], width=10, state="readonly")
        self.kind.set("All")
        self.kind.grid(row=1, column=4, padx=4)
        ttk.Label(filters, text="Sort").grid(row=0, column=5, sticky="w", padx=4)
        self.sort = ttk.Combobox(filters, values=list(SORTS), width=10, state="readonly")
        self.sort.set("Date ↓")
        self.sort.grid(row=1, column=5, padx=4)
        ttk.Button(filters, text="Apply", command=self.refresh).grid(row=1, column=6, padx=4)
        ttk.Button(filters, text="Clear", command=self.clear_filters).grid(row=1, column=7, padx=4)

        # Packed before the table so the buttons stay visible in a small window.
        actions = ttk.Frame(parent)
        actions.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(actions, text="Edit amount", command=self.edit_selected).pack(side="left", **PAD)
        ttk.Button(actions, text="Delete", command=self.delete_selected).pack(side="left", **PAD)
        ttk.Button(actions, text="Export PDF", command=lambda: self.export("pdf")).pack(side="right", **PAD)
        ttk.Button(actions, text="Export CSV", command=lambda: self.export("csv")).pack(side="right", **PAD)

        table = ttk.Frame(parent)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table, columns=("id", "type", "amount", "date"), show="headings", selectmode="browse")
        for key, label in (("id", "ID"), ("type", "Type"), ("amount", "Amount"), ("date", "Date (UTC)")):
            self.tree.heading(key, text=label)
            self.tree.column(key, anchor="e" if key == "amount" else "center", width=120)
        scroll = ttk.Scrollbar(table, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

    def _build_assistant(self, parent):
        row = ttk.Frame(parent)
        row.pack(fill="x")
        self.question = ttk.Combobox(row, values=list(FAQ))
        self.question.pack(side="left", fill="x", expand=True, **PAD)
        self.question.bind("<Return>", lambda _e: self.ask())
        self.ask_button = ttk.Button(row, text="Ask", command=self.ask)
        self.ask_button.pack(side="left", **PAD)
        self.answer = tk.Text(parent, wrap="word", height=12, state="disabled", font=("Segoe UI", 11), padx=8, pady=8)
        self.answer.pack(fill="both", expand=True, **PAD)

    def current_filters(self):
        values = {key: entry.get().strip() for key, entry in self.filters.items()}
        for key in ("min_amount", "max_amount"):
            if values[key]:
                try:
                    values[key] = float(values[key])
                except ValueError:
                    raise TransactionError("Filter amounts must be numbers.") from None
        for key in ("start_date", "end_date"):
            if values[key]:
                try:
                    values[key] = datetime.strptime(values[key], "%Y-%m-%d").strftime("%Y-%m-%d")
                except ValueError:
                    raise TransactionError("Dates must look like 2026-01-31.") from None
        kind = self.kind.get()
        return {**values, "kind": None if kind == "All" else kind, "sort": self.sort.get()}

    def clear_filters(self):
        for entry in self.filters.values():
            entry.delete(0, tk.END)
        self.kind.set("All")
        self.sort.set("Date ↓")
        self.refresh()

    def refresh(self):
        self.balance.set(f"₹{get_balance(self.user_id):,.2f}")
        try:
            self.rows = get_transaction_history(self.user_id, **self.current_filters())
        except TransactionError as error:
            messagebox.showerror("Filter", str(error))
            return
        self.tree.delete(*self.tree.get_children())
        for number, kind, amount, date in self.rows:
            self.tree.insert("", "end", iid=str(number), values=(number, kind.capitalize(), f"₹{amount:,.2f}", date))

    def attempt(self, action, *args):
        """Run a change, show why if it is refused, then refresh."""
        try:
            action(self.user_id, *args)
        except TransactionError as error:
            messagebox.showerror("Not completed", str(error))
            return False
        self.refresh()
        return True

    def move_money(self, action):
        try:
            amount = float(self.amount.get().replace(",", ""))
        except ValueError:
            messagebox.showerror("Amount", "Enter a valid amount.")
            return
        if self.attempt(action, amount):
            self.amount.delete(0, tk.END)

    def selected(self):
        chosen = self.tree.selection()
        if not chosen:
            messagebox.showinfo("Transactions", "Select a transaction first.")
            return None
        return int(chosen[0])

    def edit_selected(self):
        number = self.selected()
        if number is None:
            return
        amount = simpledialog.askfloat("Edit amount", f"New amount for transaction {number}:", parent=self)
        if amount is not None:
            self.attempt(modify_transaction, number, amount)

    def delete_selected(self):
        number = self.selected()
        if number is not None and messagebox.askyesno("Delete", f"Delete transaction {number} and undo its effect on the balance?"):
            self.attempt(delete_transaction, number)

    def export(self, kind):
        path = filedialog.asksaveasfilename(defaultextension=f".{kind}", initialfile=f"transactions.{kind}",
                                            filetypes=[(kind.upper(), f"*.{kind}")])
        if not path:
            return
        try:
            (export_csv if kind == "csv" else export_pdf)(self.rows, path)
        except OSError as error:
            messagebox.showerror("Export", f"Could not save the file: {error.strerror}")
            return
        messagebox.showinfo("Export", f"Saved {len(self.rows)} transactions to {path}")

    def ask(self):
        question = self.question.get().strip()
        if not question:
            return
        self.ask_button.config(state="disabled")
        self.show_answer("Thinking...")
        reply = []
        # The request can take seconds; keep it off the interface thread.
        worker = threading.Thread(target=lambda: reply.append(chatbot_response(question)), daemon=True)
        worker.start()
        answer_box = self.answer

        def check():
            if not answer_box.winfo_exists():
                return
            if worker.is_alive():
                self.after(100, check)
                return
            self.show_answer(reply[0] if reply else "Something went wrong. Please try again.")
            self.ask_button.config(state="normal")

        self.after(50, check)

    def show_answer(self, text):
        self.answer.config(state="normal")
        self.answer.delete("1.0", tk.END)
        self.answer.insert("1.0", text)
        self.answer.config(state="disabled")


if __name__ == "__main__":
    BankingApp().mainloop()
