import sqlite3

firms = [
    ("Allianz", "ALV.DE"),
    ("BMW", "BMW.DE"),
    ("Siemens", "SIE.DE"),
    ("Volkswagen", "VOW3.DE"),
    ("Deutsche Bank", "DBK.DE"),
    ("SAP", "SAP.DE"),
    # weitere Firmen hier hinzufügen...
]

conn = sqlite3.connect("companies.db")
c = conn.cursor()

# Tabelle anlegen, falls sie noch nicht existiert
c.execute("""
    CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        ticker TEXT NOT NULL
    )
""")

# Firmen einfügen
c.executemany("INSERT INTO companies (name, ticker) VALUES (?, ?)", firms)

conn.commit()
conn.close()

print("✅ Firmenliste gespeichert in companies.db!")
