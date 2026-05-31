import pandas as pd
import matplotlib.pyplot as plt
import tkinter as tk

print("✅ Starte Test...")

# Pandas-Test
df = pd.DataFrame({"Monat": ["Jan", "Feb"], "Umsatz": [1000, 2000]})
print("Pandas Tabelle:")
print(df)

# Matplotlib-Test
print("📊 Öffne Diagramm...")
df.plot(x="Monat", y="Umsatz", kind="bar")
plt.show()

# Tkinter-Test
print("🖥️ Öffne Tkinter-Fenster...")
root = tk.Tk()
root.title("Tkinter Test")
label = tk.Label(root, text="Alles funktioniert 🎉", font=("Arial", 16))
label.pack(padx=20, pady=20)
root.mainloop()
