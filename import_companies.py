import pandas as pd
import sqlite3

DB_FILE = "companies.db"
EXCEL_FILE = "companies_list.xlsx"

print("📂 Lade Firmen aus Excel-Datei ...")

# Excel-Datei einlesen
xls = pd.ExcelFile(EXCEL_FILE)

all_firms = []

for sheet in xls.sheet_names:
    print(f"📊 Verarbeite Tabellenblatt: {sheet}")
    df = pd.read_excel(xls, sheet_name=sheet, header=None)

    # Prüfen, ob gültiger Datenbereich vorhanden
    if df.shape[0] < 9:
        print(f"⚠️ Kein gültiger Datenbereich in {sheet}")
        continue

    # Leere Zeilen entfernen und Name + ISIN auswählen
    try:
        df = df.iloc[8:, [2, 0]]  # Spalte 2 = Name, Spalte 0 = ISIN
        df.columns = ['name', 'isin']
        df = df.dropna(subset=['name', 'isin'])
        firms = [(row['name'].strip(), row['isin'].strip()) for _, row in df.iterrows()]
        all_firms.extend(firms)
    except Exception as e:
        print(f"⚠️ Fehler in Blatt {sheet}: {e}")

print(f"✅ Insgesamt {len(all_firms)} Firmen in Excel gefunden.")

# In SQLite schreiben
conn = sqlite3.connect(DB_FILE)
c = conn.cursor()
c.execute("""
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    isin TEXT
)
""")

# Alte Firmen löschen
c.execute("DELETE FROM companies")

c.executemany("INSERT INTO companies (name, isin) VALUES (?, ?)", all_firms)
conn.commit()
conn.close()
print(f"💾 {len(all_firms)} Firmen erfolgreich in die Datenbank geschrieben.")
print("✅ Fertig!")
