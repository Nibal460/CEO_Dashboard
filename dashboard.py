import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import os
import sys
import requests
import time

# -----------------------------
# Dynamischer Pfad zur DB
# -----------------------------
BASE_DIR = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
DB_FILE = os.path.join(BASE_DIR, "companies.db")

# -----------------------------
# DB sicherstellen
# -----------------------------
def ensure_db():
    if not os.path.exists(DB_FILE):
        messagebox.showerror("Fehler", "Keine companies.db gefunden! Bitte zuerst import_companies_alpha.py ausführen.")
        sys.exit(1)

# -----------------------------
# Firmen laden
# -----------------------------
def lade_firmen():
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql("SELECT DISTINCT name FROM companies ORDER BY name", conn)
    conn.close()
    return df["name"].tolist()

# -----------------------------
# Daten für Firma laden (historische Kurse)
# -----------------------------
def lade_daten(firma):
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql("SELECT ticker FROM companies WHERE name = ?", conn, params=(firma,))
    conn.close()
    if df.empty:
        return pd.DataFrame()
    ticker = df.iloc[0]["ticker"]

    # Alpha Vantage TIME_SERIES_DAILY_ADJUSTED API
    API_KEY = "9Z6WEJDVRBH2Y0W6"
    url = f"https://www.alphavantage.co/query?function=TIME_SERIES_DAILY_ADJUSTED&symbol={ticker}&outputsize=compact&apikey={API_KEY}"
    try:
        r = requests.get(url)
        r.raise_for_status()
        data = r.json()
        if "Time Series (Daily)" not in data:
            return pd.DataFrame()
        df_data = pd.DataFrame.from_dict(data["Time Series (Daily)"], orient="index")
        df_data = df_data.rename(columns={
            "1. open": "open",
            "2. high": "high",
            "3. low": "low",
            "4. close": "close",
            "6. volume": "volume"
        })
        df_data.index = pd.to_datetime(df_data.index)
        df_data = df_data.sort_index()
        df_data = df_data.astype(float)
        return df_data
    except Exception as e:
        print(f"Fehler beim Laden der Kurse für {firma}: {e}")
        return pd.DataFrame()

# -----------------------------
# GUI-Logik
# -----------------------------
def update_suggestions(event=None):
    typed = entry_var.get().lower()
    suggestions = [f for f in firmenliste if f.lower().startswith(typed)]
    listbox.delete(0, tk.END)
    for s in suggestions:
        listbox.insert(tk.END, s)

def firma_ausgewaehlt(event=None):
    selected = listbox.curselection()
    if not selected:
        return
    firma = listbox.get(selected[0])
    df = lade_daten(firma)
    if df.empty:
        messagebox.showwarning("Keine Daten", f"Keine Kursdaten für {firma} gefunden.")
        return

    # Plot
    fig, ax = plt.subplots(figsize=(7,4))
    ax.plot(df.index, df["close"], marker="o", linestyle="-", label="Close")
    ax.set_title(f"Kursverlauf: {firma}")
    ax.set_xlabel("Datum")
    ax.set_ylabel("Kurs (€)")
    ax.grid(True)
    ax.legend()

    for widget in plot_frame.winfo_children():
        widget.destroy()
    canvas = FigureCanvasTkAgg(fig, master=plot_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # Tabelle
    update_table(df)

def update_table(df):
    for row in tree.get_children():
        tree.delete(row)
    for idx, row in df.iterrows():
        tree.insert("", tk.END, values=(
            idx.strftime("%Y-%m-%d"),
            f"{row['open']:.2f}",
            f"{row['high']:.2f}",
            f"{row['low']:.2f}",
            f"{row['close']:.2f}",
            int(row["volume"])
        ))

# -----------------------------
# Exporte
# -----------------------------
def export_png():
    selected = listbox.curselection()
    if not selected:
        messagebox.showwarning("Fehler", "Bitte zuerst eine Firma auswählen.")
        return
    firma = listbox.get(selected[0])
    df = lade_daten(firma)
    if df.empty:
        return
    file_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Dateien","*.png")])
    if file_path:
        fig, ax = plt.subplots(figsize=(7,4))
        ax.plot(df.index, df["close"], marker="o", linestyle="-", label="Close")
        ax.set_title(f"Kursverlauf: {firma}")
        ax.set_xlabel("Datum")
        ax.set_ylabel("Kurs (€)")
        ax.grid(True)
        ax.legend()
        fig.savefig(file_path, dpi=300)
        messagebox.showinfo("Export", f"Diagramm gespeichert unter:\n{file_path}")

def export_csv():
    selected = listbox.curselection()
    if not selected:
        messagebox.showwarning("Fehler", "Bitte zuerst eine Firma auswählen.")
        return
    firma = listbox.get(selected[0])
    df = lade_daten(firma)
    if df.empty:
        return
    file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Dateien","*.csv")])
    if file_path:
        df.to_csv(file_path)
        messagebox.showinfo("Export", f"Daten gespeichert unter:\n{file_path}")

# -----------------------------
# GUI erstellen
# -----------------------------
ensure_db()
firmenliste = lade_firmen()

root = tk.Tk()
root.title("📊 Aktien-Dashboard")
root.geometry("1200x700")

# Suchfeld & Liste
entry_var = tk.StringVar()
entry = tk.Entry(root, textvariable=entry_var, font=("Arial",12))
entry.pack(fill=tk.X, padx=10, pady=5)
entry.bind("<KeyRelease>", update_suggestions)

listbox = tk.Listbox(root, height=10, font=("Arial",12))
listbox.pack(fill=tk.X, padx=10)
listbox.bind("<<ListboxSelect>>", firma_ausgewaehlt)

# Plot
plot_frame = tk.Frame(root)
plot_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# Tabelle
table_frame = tk.Frame(root)
table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

columns = ("Datum","Open","High","Low","Close","Volume")
tree = ttk.Treeview(table_frame, columns=columns, show="headings")
for col in columns:
    tree.heading(col, text=col)
    tree.column(col, anchor=tk.CENTER, width=100)
tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
scrollbar.pack(side=tk.RIGHT, fill="y")
tree.configure(yscrollcommand=scrollbar.set)

# Export Buttons
btn_frame = tk.Frame(root)
btn_frame.pack(side=tk.TOP, fill=tk.X, pady=5)
tk.Button(btn_frame, text="📷 PNG Export", command=export_png, bg="#d1e7dd").pack(side=tk.LEFT, padx=5)
tk.Button(btn_frame, text="📑 CSV Export", command=export_csv, bg="#f8d7da").pack(side=tk.LEFT, padx=5)

root.mainloop()
