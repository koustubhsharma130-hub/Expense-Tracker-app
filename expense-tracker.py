import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
from datetime import datetime

DB_FILE = "expenses.db"
MASTER_PASSWORD = "your_password"


# ---------------- DATABASE ----------------
con = sqlite3.connect(DB_FILE)
cur = con.cursor()

cur.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        expense_date TEXT NOT NULL,
        expense_time TEXT NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        description TEXT
    )
""")
con.commit()


# ---------------- WINDOW HELPER ----------------
def center_window(win, width, height):
    screen_width = win.winfo_screenwidth()
    screen_height = win.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")


# ---------------- UI HELPERS ----------------
def set_status(message):
    status_label.config(text=message)


def add_hover_effect(button, normal_color, hover_color):
    button.bind("<Enter>", lambda e: button.config(bg=hover_color))
    button.bind("<Leave>", lambda e: button.config(bg=normal_color))


# ---------------- INPUT HELPERS ----------------
def clear_fields():
    expense_date_entry.delete(0, tk.END)
    expense_date_entry.insert(0, datetime.today().strftime("%Y-%m-%d"))

    expense_time_entry.delete(0, tk.END)
    expense_time_entry.insert(0, datetime.now().strftime("%H:%M"))

    category_var.set("")
    amount_entry.delete(0, tk.END)
    desc_text.delete("1.0", tk.END)
    set_status("Fields cleared.")


def validate_inputs():
    expense_date = expense_date_entry.get().strip()
    expense_time = expense_time_entry.get().strip()
    category = category_var.get().strip()
    amount = amount_entry.get().strip()
    description = desc_text.get("1.0", tk.END).strip()

    if not expense_date or not expense_time or not category or not amount:
        messagebox.showwarning("Input Error", "Date, time, category, and amount are required.")
        return None

    try:
        datetime.strptime(expense_date, "%Y-%m-%d")
    except ValueError:
        messagebox.showwarning("Date Error", "Expense date must be in YYYY-MM-DD format.")
        return None

    try:
        datetime.strptime(expense_time, "%H:%M")
    except ValueError:
        messagebox.showwarning("Time Error", "Expense time must be in HH:MM format.")
        return None

    try:
        amount = float(amount)
        if amount <= 0:
            messagebox.showwarning("Amount Error", "Amount must be greater than 0.")
            return None
    except ValueError:
        messagebox.showwarning("Amount Error", "Amount must be a valid number.")
        return None

    return expense_date, expense_time, category, amount, description


# ---------------- CRUD ----------------
def add_expense():
    data = validate_inputs()
    if not data:
        return

    expense_date, expense_time, category, amount, description = data
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        cur.execute("""
            INSERT INTO expenses (created_at, expense_date, expense_time, category, amount, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (created_at, expense_date, expense_time, category, amount, description))
        con.commit()

        show_expenses()
        show_total()
        show_monthly_summary()
        clear_fields()
        set_status("Expense added successfully.")
        messagebox.showinfo("Success", "Expense added successfully.")
    except Exception as e:
        messagebox.showerror("Database Error", f"Failed to add expense.\n{e}")


def update_expense():
    selected = expense_table.focus()
    if not selected:
        messagebox.showwarning("Selection Error", "Please select an expense to update.")
        return

    values = expense_table.item(selected, "values")
    expense_id = values[0]

    data = validate_inputs()
    if not data:
        return

    expense_date, expense_time, category, amount, description = data

    try:
        cur.execute("""
            UPDATE expenses
            SET expense_date = ?, expense_time = ?, category = ?, amount = ?, description = ?
            WHERE id = ?
        """, (expense_date, expense_time, category, amount, description, expense_id))
        con.commit()

        show_expenses()
        show_total()
        show_monthly_summary()
        clear_fields()
        set_status(f"Expense ID {expense_id} updated.")
        messagebox.showinfo("Success", "Expense updated successfully.")
    except Exception as e:
        messagebox.showerror("Update Error", f"Failed to update expense.\n{e}")


def delete_expense():
    selected = expense_table.focus()
    if not selected:
        messagebox.showwarning("Selection Error", "Please select an expense to delete.")
        return

    values = expense_table.item(selected, "values")
    expense_id = values[0]

    confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this expense?")
    if not confirm:
        return

    try:
        cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        con.commit()

        show_expenses()
        show_total()
        show_monthly_summary()
        clear_fields()
        set_status(f"Expense ID {expense_id} deleted.")
        messagebox.showinfo("Success", "Expense deleted successfully.")
    except Exception as e:
        messagebox.showerror("Delete Error", f"Failed to delete expense.\n{e}")


def show_expenses(query=None, params=()):
    try:
        for row in expense_table.get_children():
            expense_table.delete(row)

        sql = """
            SELECT id, created_at, expense_date, expense_time, category, amount, description
            FROM expenses
        """
        if query:
            sql += " " + query
        else:
            sql += " ORDER BY id DESC"

        cur.execute(sql, params)
        rows = cur.fetchall()

        for row in rows:
            expense_table.insert("", tk.END, values=row)

        set_status("Expense list loaded.")
    except Exception as e:
        messagebox.showerror("Display Error", f"Failed to load expenses.\n{e}")


def on_row_select(event):
    selected = expense_table.focus()
    if not selected:
        return

    values = expense_table.item(selected, "values")
    if not values:
        return

    expense_date_entry.delete(0, tk.END)
    expense_date_entry.insert(0, values[2])

    expense_time_entry.delete(0, tk.END)
    expense_time_entry.insert(0, values[3])

    category_var.set(values[4])

    amount_entry.delete(0, tk.END)
    amount_entry.insert(0, values[5])

    desc_text.delete("1.0", tk.END)
    desc_text.insert("1.0", values[6])

    set_status(f"Selected expense ID {values[0]}.")


# ---------------- FILTERS ----------------
def filter_by_category():
    category = filter_category_var.get().strip()

    if category == "" or category == "All":
        show_expenses()
        return

    show_expenses("WHERE category = ? ORDER BY id DESC", (category,))
    set_status(f"Filtered by category: {category}")


def filter_by_date_range():
    start_date = start_date_entry.get().strip()
    end_date = end_date_entry.get().strip()

    if not start_date or not end_date:
        messagebox.showwarning("Input Error", "Enter both start and end date.")
        return

    try:
        datetime.strptime(start_date, "%Y-%m-%d")
        datetime.strptime(end_date, "%Y-%m-%d")
    except ValueError:
        messagebox.showwarning("Date Error", "Dates must be in YYYY-MM-DD format.")
        return

    show_expenses(
        "WHERE expense_date BETWEEN ? AND ? ORDER BY expense_date DESC, expense_time DESC",
        (start_date, end_date)
    )
    set_status(f"Filtered from {start_date} to {end_date}.")


def show_all_expenses():
    show_expenses()
    show_total()
    set_status("Showing all expenses.")


# ---------------- SUMMARY / TOTAL ----------------
def show_total():
    try:
        cur.execute("SELECT SUM(amount) FROM expenses")
        total = cur.fetchone()[0] or 0
        total_label.config(text=f"Total Expense: ₹ {total:.2f}")
    except Exception as e:
        messagebox.showerror("Total Error", f"Failed to calculate total.\n{e}")


def show_monthly_summary():
    try:
        summary_box.delete("1.0", tk.END)

        cur.execute("""
            SELECT substr(expense_date, 1, 7) AS month, SUM(amount)
            FROM expenses
            GROUP BY substr(expense_date, 1, 7)
            ORDER BY month DESC
        """)
        rows = cur.fetchall()

        if not rows:
            summary_box.insert(tk.END, "No monthly summary available.")
            return

        for month, total in rows:
            summary_box.insert(tk.END, f"{month}  →  ₹ {total:.2f}\n")
    except Exception as e:
        messagebox.showerror("Summary Error", f"Failed to load monthly summary.\n{e}")


# ---------------- EXPORT ----------------
def export_to_csv():
    try:
        cur.execute("""
            SELECT id, created_at, expense_date, expense_time, category, amount, description
            FROM expenses
            ORDER BY id DESC
        """)
        rows = cur.fetchall()

        if not rows:
            messagebox.showwarning("No Data", "No expenses available to export.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            title="Save CSV File"
        )

        if not file_path:
            return

        with open(file_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["ID", "Created At", "Expense Date", "Expense Time", "Category", "Amount", "Description"])
            writer.writerows(rows)

        set_status("CSV exported successfully.")
        messagebox.showinfo("Success", "Expenses exported successfully.")
    except Exception as e:
        messagebox.showerror("Export Error", f"Failed to export CSV.\n{e}")


# ---------------- LOGIN ----------------
def check_master_login():
    entered_password = master_entry.get().strip()
    if entered_password == MASTER_PASSWORD:
        login_window.destroy()
        open_main_app()
    else:
        messagebox.showerror("Login Failed", "Incorrect master password.")


# ---------------- CLOSE ----------------
def close_app():
    con.close()
    root.destroy()


# ---------------- MAIN APP ----------------
def open_main_app():
    global root
    global expense_date_entry, expense_time_entry, category_var, amount_entry, desc_text
    global filter_category_var, start_date_entry, end_date_entry
    global expense_table, total_label, status_label, summary_box

    root = tk.Tk()
    root.title("Advanced Smart Expense Tracker")
    center_window(root, 1230, 820)
    root.config(bg="#0f172a")
    root.resizable(False, False)

    # ---------- TITLE ----------
    title_frame = tk.Frame(root, bg="#0f172a")
    title_frame.pack(pady=12)

    tk.Label(
        title_frame,
        text="💰 Advanced Smart Expense Tracker",
        font=("Segoe UI", 22, "bold"),
        bg="#0f172a",
        fg="white"
    ).pack()

    tk.Label(
        title_frame,
        text="Track, filter, summarize, and export expenses with date and time details",
        font=("Segoe UI", 10),
        bg="#0f172a",
        fg="#cbd5e1"
    ).pack(pady=4)

    # ---------- MAIN CARD ----------
    card = tk.Frame(root, bg="#1e293b")
    card.pack(fill="both", expand=True, padx=20, pady=10)

    # ---------- INPUT SECTION ----------
    input_section = tk.Frame(card, bg="#1e293b")
    input_section.pack(fill="x", padx=20, pady=(20, 12))

    tk.Label(input_section, text="Expense Date", font=("Segoe UI", 11, "bold"), bg="#1e293b", fg="white").grid(row=0, column=0, sticky="w", pady=(0, 6))
    expense_date_entry = tk.Entry(input_section, width=18, font=("Segoe UI", 11), bg="#f8fafc", fg="#0f172a")
    expense_date_entry.grid(row=1, column=0, padx=(0, 12), pady=5)

    tk.Label(input_section, text="Expense Time", font=("Segoe UI", 11, "bold"), bg="#1e293b", fg="white").grid(row=0, column=1, sticky="w", pady=(0, 6))
    expense_time_entry = tk.Entry(input_section, width=15, font=("Segoe UI", 11), bg="#f8fafc", fg="#0f172a")
    expense_time_entry.grid(row=1, column=1, padx=(0, 12), pady=5)

    tk.Label(input_section, text="Category", font=("Segoe UI", 11, "bold"), bg="#1e293b", fg="white").grid(row=0, column=2, sticky="w", pady=(0, 6))
    category_var = tk.StringVar()
    category_dropdown = ttk.Combobox(
        input_section,
        textvariable=category_var,
        values=["Food", "Travel", "Shopping", "Bills", "Health", "Entertainment", "Education", "Other"],
        font=("Segoe UI", 11),
        width=18,
        state="readonly"
    )
    category_dropdown.grid(row=1, column=2, padx=(0, 12), pady=5)

    tk.Label(input_section, text="Amount", font=("Segoe UI", 11, "bold"), bg="#1e293b", fg="white").grid(row=0, column=3, sticky="w", pady=(0, 6))
    amount_entry = tk.Entry(input_section, width=18, font=("Segoe UI", 11), bg="#f8fafc", fg="#0f172a")
    amount_entry.grid(row=1, column=3, padx=(0, 12), pady=5)

    tk.Label(input_section, text="Description", font=("Segoe UI", 11, "bold"), bg="#1e293b", fg="white").grid(row=2, column=0, sticky="w", pady=(14, 6))

    desc_frame = tk.Frame(input_section, bg="#1e293b")
    desc_frame.grid(row=3, column=0, columnspan=4, sticky="w")

    desc_scroll = tk.Scrollbar(desc_frame, orient="vertical")
    desc_text = tk.Text(
        desc_frame,
        width=95,
        height=4,
        font=("Segoe UI", 10),
        bg="#f8fafc",
        fg="#0f172a",
        yscrollcommand=desc_scroll.set
    )
    desc_scroll.config(command=desc_text.yview)
    desc_text.pack(side="left", fill="both")
    desc_scroll.pack(side="right", fill="y")

    # ---------- ACTIONS ----------
    action_section = tk.Frame(card, bg="#1e293b")
    action_section.pack(fill="x", padx=20, pady=12)

    add_btn = tk.Button(action_section, text="➕ Add", command=add_expense, width=14, font=("Segoe UI", 11, "bold"), bg="#16a34a", fg="white", bd=0, cursor="hand2")
    add_btn.grid(row=0, column=0, padx=8, pady=8)

    update_btn = tk.Button(action_section, text="✏ Update", command=update_expense, width=14, font=("Segoe UI", 11, "bold"), bg="#2563eb", fg="white", bd=0, cursor="hand2")
    update_btn.grid(row=0, column=1, padx=8, pady=8)

    delete_btn = tk.Button(action_section, text="🗑 Delete", command=delete_expense, width=14, font=("Segoe UI", 11, "bold"), bg="#dc2626", fg="white", bd=0, cursor="hand2")
    delete_btn.grid(row=0, column=2, padx=8, pady=8)

    clear_btn = tk.Button(action_section, text="🧹 Clear", command=clear_fields, width=14, font=("Segoe UI", 11, "bold"), bg="#475569", fg="white", bd=0, cursor="hand2")
    clear_btn.grid(row=0, column=3, padx=8, pady=8)

    export_btn = tk.Button(action_section, text="📤 Export CSV", command=export_to_csv, width=14, font=("Segoe UI", 11, "bold"), bg="#0ea5e9", fg="white", bd=0, cursor="hand2")
    export_btn.grid(row=0, column=4, padx=8, pady=8)

    # ---------- FILTERS ----------
    filter_section = tk.Frame(card, bg="#1e293b")
    filter_section.pack(fill="x", padx=20, pady=12)

    tk.Label(filter_section, text="Filter Category", font=("Segoe UI", 11, "bold"), bg="#1e293b", fg="white").grid(row=0, column=0, sticky="w", pady=(0, 6))
    filter_category_var = tk.StringVar()
    filter_dropdown = ttk.Combobox(
        filter_section,
        textvariable=filter_category_var,
        values=["All", "Food", "Travel", "Shopping", "Bills", "Health", "Entertainment", "Education", "Other"],
        font=("Segoe UI", 11),
        width=18,
        state="readonly"
    )
    filter_dropdown.grid(row=1, column=0, padx=(0, 12), pady=5)
    filter_dropdown.set("All")

    tk.Label(filter_section, text="Start Date", font=("Segoe UI", 11, "bold"), bg="#1e293b", fg="white").grid(row=0, column=1, sticky="w", pady=(0, 6))
    start_date_entry = tk.Entry(filter_section, width=16, font=("Segoe UI", 11), bg="#f8fafc", fg="#0f172a")
    start_date_entry.grid(row=1, column=1, padx=(0, 12), pady=5)

    tk.Label(filter_section, text="End Date", font=("Segoe UI", 11, "bold"), bg="#1e293b", fg="white").grid(row=0, column=2, sticky="w", pady=(0, 6))
    end_date_entry = tk.Entry(filter_section, width=16, font=("Segoe UI", 11), bg="#f8fafc", fg="#0f172a")
    end_date_entry.grid(row=1, column=2, padx=(0, 12), pady=5)

    filter_cat_btn = tk.Button(filter_section, text="🔍 Category", command=filter_by_category, width=14, font=("Segoe UI", 11, "bold"), bg="#f59e0b", fg="white", bd=0, cursor="hand2")
    filter_cat_btn.grid(row=1, column=3, padx=8)

    filter_date_btn = tk.Button(filter_section, text="📅 Date Range", command=filter_by_date_range, width=14, font=("Segoe UI", 11, "bold"), bg="#3b82f6", fg="white", bd=0, cursor="hand2")
    filter_date_btn.grid(row=1, column=4, padx=8)

    show_all_btn = tk.Button(filter_section, text="🔄 Show All", command=show_all_expenses, width=14, font=("Segoe UI", 11, "bold"), bg="#14b8a6", fg="white", bd=0, cursor="hand2")
    show_all_btn.grid(row=1, column=5, padx=8)

    # ---------- MIDDLE SECTION ----------
    middle_frame = tk.Frame(card, bg="#1e293b")
    middle_frame.pack(fill="both", expand=True, padx=20, pady=12)

    # TABLE
    table_frame = tk.Frame(middle_frame, bg="#1e293b")
    table_frame.pack(side="left", fill="both", expand=True, padx=(0, 14))

    style = ttk.Style()
    style.theme_use("default")
    style.configure(
        "Treeview",
        background="#f8fafc",
        foreground="#0f172a",
        rowheight=28,
        fieldbackground="#f8fafc",
        font=("Segoe UI", 10)
    )
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    table_scroll_y = tk.Scrollbar(table_frame, orient="vertical")
    table_scroll_x = tk.Scrollbar(table_frame, orient="horizontal")

    expense_table = ttk.Treeview(
        table_frame,
        columns=("ID", "Created At", "Expense Date", "Expense Time", "Category", "Amount", "Description"),
        yscrollcommand=table_scroll_y.set,
        xscrollcommand=table_scroll_x.set
    )

    table_scroll_y.config(command=expense_table.yview)
    table_scroll_x.config(command=expense_table.xview)

    table_scroll_y.pack(side="right", fill="y")
    table_scroll_x.pack(side="bottom", fill="x")

    for col in ("ID", "Created At", "Expense Date", "Expense Time", "Category", "Amount", "Description"):
        expense_table.heading(col, text=col)

    expense_table["show"] = "headings"
    expense_table.column("ID", width=50, anchor="center")
    expense_table.column("Created At", width=150, anchor="center")
    expense_table.column("Expense Date", width=110, anchor="center")
    expense_table.column("Expense Time", width=100, anchor="center")
    expense_table.column("Category", width=120, anchor="center")
    expense_table.column("Amount", width=100, anchor="center")
    expense_table.column("Description", width=260, anchor="w")

    expense_table.pack(fill="both", expand=True)
    expense_table.bind("<<TreeviewSelect>>", on_row_select)

    # SUMMARY
    summary_frame = tk.Frame(middle_frame, bg="#334155", width=280)
    summary_frame.pack(side="right", fill="y")
    summary_frame.pack_propagate(False)

    tk.Label(
        summary_frame,
        text="📘 Monthly Summary",
        font=("Segoe UI", 13, "bold"),
        bg="#334155",
        fg="white"
    ).pack(pady=(16, 10))

    summary_text_frame = tk.Frame(summary_frame, bg="#334155")
    summary_text_frame.pack(fill="both", expand=True, padx=12, pady=10)

    summary_scroll = tk.Scrollbar(summary_text_frame, orient="vertical")
    summary_box = tk.Text(
        summary_text_frame,
        width=28,
        height=18,
        font=("Segoe UI", 10),
        bg="#f8fafc",
        fg="#0f172a",
        yscrollcommand=summary_scroll.set
    )
    summary_scroll.config(command=summary_box.yview)
    summary_box.pack(side="left", fill="both", expand=True)
    summary_scroll.pack(side="right", fill="y")

    # ---------- BOTTOM ----------
    bottom_frame = tk.Frame(root, bg="#0f172a")
    bottom_frame.pack(fill="x", padx=22, pady=(0, 10))

    total_label = tk.Label(
        bottom_frame,
        text="Total Expense: ₹ 0.00",
        font=("Segoe UI", 13, "bold"),
        bg="#0f172a",
        fg="white"
    )
    total_label.pack(side="left", padx=4)

    exit_btn = tk.Button(
        bottom_frame,
        text="❌ Exit",
        width=12,
        font=("Segoe UI", 11, "bold"),
        command=close_app,
        bg="#dc2626",
        fg="white",
        bd=0,
        cursor="hand2"
    )
    exit_btn.pack(side="right", padx=4)

    status_label = tk.Label(
        root,
        text="Ready.",
        font=("Segoe UI", 10),
        bg="#0f172a",
        fg="#cbd5e1",
        anchor="w"
    )
    status_label.pack(fill="x", padx=24, pady=(0, 10))

    # ---------- HOVER ----------
    add_hover_effect(add_btn, "#16a34a", "#15803d")
    add_hover_effect(update_btn, "#2563eb", "#1d4ed8")
    add_hover_effect(delete_btn, "#dc2626", "#b91c1c")
    add_hover_effect(clear_btn, "#475569", "#334155")
    add_hover_effect(export_btn, "#0ea5e9", "#0284c7")
    add_hover_effect(filter_cat_btn, "#f59e0b", "#d97706")
    add_hover_effect(filter_date_btn, "#3b82f6", "#2563eb")
    add_hover_effect(show_all_btn, "#14b8a6", "#0f766e")
    add_hover_effect(exit_btn, "#dc2626", "#b91c1c")

    # ---------- DEFAULTS ----------
    expense_date_entry.insert(0, datetime.today().strftime("%Y-%m-%d"))
    expense_time_entry.insert(0, datetime.now().strftime("%H:%M"))
    start_date_entry.insert(0, datetime.today().replace(day=1).strftime("%Y-%m-%d"))
    end_date_entry.insert(0, datetime.today().strftime("%Y-%m-%d"))

    show_expenses()
    show_total()
    show_monthly_summary()

    root.mainloop()


# ---------------- LOGIN WINDOW ----------------
login_window = tk.Tk()
login_window.title("Master Login")
center_window(login_window, 1050, 630)
login_window.config(bg="#0f172a")
login_window.resizable(False, False)

login_card = tk.Frame(login_window, bg="#1e293b")
login_card.pack(expand=True, fill="both", padx=25, pady=25)

tk.Label(
    login_card,
    text="🔐 Secure Master Login",
    font=("Segoe UI", 18, "bold"),
    bg="#1e293b",
    fg="white"
).pack(pady=(25, 10))

tk.Label(
    login_card,
    text="Enter your master password to continue",
    font=("Segoe UI", 10),
    bg="#1e293b",
    fg="#cbd5e1"
).pack(pady=(0, 15))

master_entry = tk.Entry(
    login_card,
    width=25,
    font=("Segoe UI", 12),
    show="*",
    justify="center",
    bg="#f8fafc",
    fg="#0f172a"
)
master_entry.pack(pady=8)

login_btn = tk.Button(
    login_card,
    text="🔓 Login",
    width=15,
    font=("Segoe UI", 11, "bold"),
    bg="#22c55e",
    fg="white",
    bd=0,
    cursor="hand2",
    command=check_master_login
)
login_btn.pack(pady=18)

add_hover_effect(login_btn, "#22c55e", "#16a34a")

login_window.mainloop()
