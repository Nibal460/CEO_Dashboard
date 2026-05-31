import requests
from bs4 import BeautifulSoup
import sqlite3

DB_FILE = "companies.db"

# -----------------------------
# DB erstellen, falls nicht vorhanden
# -----------------------------
conn = sqlite3.connect(DB_FILE)
c = conn.cursor()
c.execute('''
CREATE TABLE IF NOT EXISTS companies (
    name TEXT,
    ticker TEXT
)
''')
conn.commit()

# -----------------------------
# Hilfsfunktion: Firmen von Wikipedia-Seite holen
# -----------------------------
def fetch_wiki_table(url):
    print(f"📥 Lade Firmen von {url}...")
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table", {"class": "wikitable"})
    firms = []

    if not table:
        print("⚠️ Keine Tabelle gefunden!")
        return firms

    for row in table.find_all("tr")[1:]:  # erste Zeile ist Header
        cols = row.find_all("td")
        if len(cols) < 2:
            continue

        # Name und Ticker erkennen
        name = cols[0].get_text(strip=True)
        ticker = cols[1].get_text(strip=True).replace(".", "-")  # z. B. ALV.DE
        if name and ticker:
            firms.append((name, ticker))
    return firms

# -----------------------------
# URLs der Indizes
# -----------------------------
indices = {
    "DAX": "https://de.wikipedia.org/wiki/DAX",
    "MDAX": "https://de.wikipedia.org/wiki/MDAX",
    "SDAX": "https://de.wikipedia.org/wiki/SDAX",
    "TecDAX": "https://de.wikipedia.org/wiki/TecDAX"
}

all_firms = []
for name, url in indices.items():
    firms = fetch_wiki_table(url)
    print(f"➡️ {len(firms)} Firmen gefunden in {name}")
    all_firms.extend(firms)

# -----------------------------
# Firmen in die DB schreiben
# -----------------------------
c.executemany("INSERT INTO companies (name, ticker) VALUES (?, ?)", all_firms)
conn.commit()
print(f"💾 {len(all_firms)} Firmen in die Datenbank geschrieben.")
conn.close()
print("✅ Fertig! Alle Firmen wurden importiert.")
