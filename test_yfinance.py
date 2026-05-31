import yfinance as yf

# Beispiel: Siemens AG (XETRA, Frankfurt Börse)
ticker = "SIE.DE"

print(f"⏳ Lade Daten für {ticker}...")

try:
    # letzte 5 Tage
    data = yf.download(ticker, period="5d")
    print("✅ Daten erfolgreich geladen!\n")

    print("📊 Rohdaten:")
    print(data)

    print("\n🔎 Nur Schlusskurse:")
    print(data["Close"])

except Exception as e:
    print("❌ Fehler beim Abrufen:", e)
