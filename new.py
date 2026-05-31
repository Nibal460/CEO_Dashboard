import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import subprocess
import os

DB_FILE = "companies.db"

# -----------------------------
# Datenbank prüfen & ggf. importieren
# -----------------------------
def check_and_import():
    """Prüft, ob die Tabelle stock_data existiert. Falls nicht, importiere Daten."""
    if not os.path.exists(DB_FILE):
        print("⚠️ Datenbank nicht gefunden → import_companies.py wird ausgeführt...")
        subprocess.run(["python", "import_companies.py"])
        return

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='stock_data'")
    table_exists = c.fetchone()
    conn.close()

    if not table_exists:
        print("⚠️ Tabelle stock_data fehlt → import_companies.py wird ausgeführt...")
        subprocess.run(["python", "import_companies.py"])

# -----------------------------
# Datenbank-Abfragen
# -----------------------------
def lade_firmen():
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql("SELECT DISTINCT company FROM stock_data", conn)
    conn.close()
    return df["company"].tolist()

def lade_daten(firma):
    conn = sqlite3.connect(DB_FILE)
    query = f"SELECT date, open, high, low, close, volume FROM stock_data WHERE company='{firma}' ORDER BY date"
    df = pd.read_sql(query, conn)
    conn.close()

    # Datum sauber konvertieren
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"].str.extract(r'(\d{4}-\d{2}-\d{2})')[0], errors="coerce")
        df = df.dropna(subset=["date"])
    return df

# -----------------------------
# GUI-Logik
# -----------------------------
def firma_ausgewaehlt(event=None):
    firma = combo.get()
    if not firma:
        return

    df = lade_daten(firma)
    if df.empty:
        messagebox.showwarning("Keine Daten", f"Keine Daten für {firma} gefunden.")
        return

    # Plot erstellen
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(df["date"], df["close"], marker="o", linestyle="-", label="Close")
    ax.set_title(f"Kursverlauf von {firma}")
    ax.set_xlabel("Datum")
    ax.set_ylabel("Kurs (€)")
    ax.legend()
    ax.grid(True)

    # Falls schon ein Canvas existiert → löschen
    for widget in plot_frame.winfo_children():
        widget.destroy()

    canvas = FigureCanvasTkAgg(fig, master=plot_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # Tabelle anzeigen
    for widget in table_frame.winfo_children():
        widget.destroy()

    tree = ttk.Treeview(table_frame, columns=list(df.columns), show="headings")
    tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

    # Spaltenüberschriften setzen
    for col in df.columns:
        tree.heading(col, text=col)
        tree.column(col, anchor="center", width=120)

    # Daten einfügen
    for _, row in df.iterrows():
        tree.insert("", tk.END, values=list(row))

    # Scrollbar hinzufügen
    scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
    tree.configure(yscroll=scrollbar.set)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

def export_png():
    firma = combo.get()
    if not firma:
        messagebox.showwarning("Fehler", "Bitte zuerst eine Firma auswählen.")
        return
    df = lade_daten(firma)
    if df.empty:
        return

    file_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Dateien", "*.png")])
    if file_path:
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(df["date"], df["close"], marker="o", linestyle="-", label="Close")
        ax.set_title(f"Kursverlauf von {firma}")
        ax.set_xlabel("Datum")
        ax.set_ylabel("Kurs (€)")
        ax.legend()
        ax.grid(True)
        fig.savefig(file_path, dpi=300)
        messagebox.showinfo("Export", f"Diagramm gespeichert unter:\n{file_path}")

def export_csv():
    firma = combo.get()
    if not firma:
        messagebox.showwarning("Fehler", "Bitte zuerst eine Firma auswählen.")
        return
    df = lade_daten(firma)
    if df.empty:
        return

    file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Dateien", "*.csv")])
    if file_path:
        df.to_csv(file_path, index=False)
        messagebox.showinfo("Export", f"Daten gespeichert unter:\n{file_path}")

def export_excel():
    firma = combo.get()
    if not firma:
        messagebox.showwarning("Fehler", "Bitte zuerst eine Firma auswählen.")
        return
    df = lade_daten(firma)
    if df.empty:
        return

    file_path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel Dateien", "*.xlsx")])
    if file_path:
        df.to_excel(file_path, index=False)
        messagebox.showinfo("Export", f"Daten gespeichert unter:\n{file_path}")

# -----------------------------
# Haupt-GUI
# -----------------------------
root = tk.Tk()
root.title("📊 Aktien-Dashboard")
root.geometry("1200x700")

check_and_import()  # Prüfen, ob Datenbank leer ist

# Dropdown
frame_top = tk.Frame(root)
frame_top.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)

tk.Label(frame_top, text="Firma auswählen:", font=("Arial", 12)).pack(side=tk.LEFT, padx=5)

firmenliste = lade_firmen()
combo = ttk.Combobox(frame_top, values=firmenliste, state="readonly", font=("Arial", 12), width=30)
combo.pack(side=tk.LEFT, padx=5)
combo.bind("<<ComboboxSelected>>", firma_ausgewaehlt)

# Export Buttons
btn_frame = tk.Frame(root)
btn_frame.pack(side=tk.TOP, fill=tk.X, pady=10)

tk.Button(btn_frame, text="📷 Export PNG", command=export_png, bg="#d1e7dd").pack(side=tk.LEFT, padx=5)
tk.Button(btn_frame, text="📑 Export CSV", command=export_csv, bg="#f8d7da").pack(side=tk.LEFT, padx=5)
tk.Button(btn_frame, text="📊 Export Excel", command=export_excel, bg="#cff4fc").pack(side=tk.LEFT, padx=5)

# Plot Bereich
plot_frame = tk.Frame(root, height=300)
plot_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# Tabelle Bereich
table_frame = tk.Frame(root, height=300)
table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

root.mainloop()
