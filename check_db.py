import sqlite3

conn = sqlite3.connect("companies.db")
c = conn.cursor()
c.execute("SELECT COUNT(*) FROM companies")
print(c.fetchone())

c.execute("SELECT name, ticker FROM companies LIMIT 10")
print(c.fetchall())

conn.close()
