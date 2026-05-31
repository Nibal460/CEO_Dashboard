import sqlite3

conn = sqlite3.connect("companies.db")
c = conn.cursor()
c.execute("DROP TABLE IF EXISTS stock_data")
conn.commit()
conn.close()

print("✅ Tabelle stock_data wurde gelöscht.")
