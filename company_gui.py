import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import sqlite3
import yfinance as yf
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import sys
import os

# --- Pfad korrekt setzen für EXE ---
def resource_path(relative_path):
    """Gibt den absoluten Pfad zur Ressource, auch in PyInstaller --onefile."""
    try:
        # Temp-Ordner von PyInstaller
        base_path = sys._MEIPASS
    except Exception:
        # Normaler Start
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

DB_FILE = resource_path("Daten/companies.db")  # bleibt companies.db
CENTER_WIDTH = 900
SEARCH_HEIGHT = 260
INFO_HEIGHT = 180
TABS_HEIGHT = 450
MAX_AUTOCOMPLETE = 80

def get_all_company_names():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("SELECT name FROM companies")
        rows = c.fetchall()
    except Exception:
        rows = []
    conn.close()
    return [r[0] for r in rows if r and r[0]]

def clean_company_name(raw_name: str) -> str:
    if not raw_name:
        return "Unbekannt"
    s = str(raw_name).strip()
    suffixes = [" NA O.N.", " NA O.N", " O.N.", " O.N", " N", " I", " L", " P", " A", " B", " NA O.N", " N.A.", "O.N."]
    for suf in suffixes:
        if s.endswith(suf):
            s = s[:-len(suf)].strip()
    s = " ".join(s.split())
    if s.endswith("."):
        s = s[:-1].strip()
    return s

def format_number(v):
    if v is None:
        return "Nicht offiziell veröffentlicht"
    try:
        if isinstance(v, (int, float)):
            return f"{v:,.2f}"
    except Exception:
        pass
    return str(v)

class CompanyApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("📊 Firmen Infos mit Nibal")
        self.geometry("1400x1200")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.company_names = get_all_company_names()
        self.last_fig = None

        # Scroll Canvas
        self.main_canvas = tk.Canvas(self, bg="#2b1238", highlightthickness=0)
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self.main_canvas.yview)
        self.main_canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)
        self.scroll_frame = ctk.CTkFrame(self.main_canvas, fg_color="transparent")
        self.scroll_window = self.main_canvas.create_window((0,0), window=self.scroll_frame, anchor="nw")
        self.scroll_frame.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.main_canvas.bind("<Configure>", lambda e: self.main_canvas.itemconfig(self.scroll_window, width=e.width))

        # Gradient Background
        self.gradient_bg = tk.Canvas(self.scroll_frame, width=1400, height=1200, highlightthickness=0)
        self.gradient_bg.pack(fill="both", expand=True)
        self.draw_gradient(self.gradient_bg, "#2b1238", "#5e3a7d", "#b88fe5")

         # Box oben mit abgerundeten Ecken und Titel
        self.top_box = ctk.CTkFrame(self.scroll_frame, corner_radius=15, fg_color="#f0e5ff", width=CENTER_WIDTH, height=80)
        self.top_box.place(relx=0.5, y=20, anchor="n")  # Oben zentriert
        self.top_box.pack_propagate(False)  # Größe fixieren

        # Titel in der Box
        self.top_box_title = ctk.CTkLabel(self.top_box, text="Firmen Infos mit Nibal", font=("Helvetica", 20, "bold"), text_color="black")
        self.top_box_title.pack(pady=20)

        # Search Box
        self.search_frame = ctk.CTkFrame(self.scroll_frame, corner_radius=12, fg_color="white", width=CENTER_WIDTH, height=SEARCH_HEIGHT)
        self.search_frame.place(relx=0.5, y=130, anchor="n")
        self.search_frame.pack_propagate(False)
        ctk.CTkLabel(self.search_frame, text="🔎 Firma suchen", font=("Arial", 20, "bold"), text_color="#1a1a1a").pack(pady=(12,6))
        self.search_var = tk.StringVar()
        self.search_entry = ctk.CTkEntry(self.search_frame, textvariable=self.search_var, placeholder_text="Gib den Anfang des Firmennamens ein...", width=CENTER_WIDTH-60, height=45, font=("Arial",16))
        self.search_entry.pack(pady=(0,8))
        self.search_entry.bind("<KeyRelease>", self.on_keyrelease)
        list_frame = ctk.CTkFrame(self.search_frame, fg_color="#e0d6f5", corner_radius=10)
        list_frame.pack(fill="both", expand=True, padx=10, pady=6)
        self.listbox = tk.Listbox(list_frame, font=("Arial",16), height=8, bd=0, highlightthickness=0, activestyle="none")
        self.listbox.pack(side="left", fill="both", expand=True, padx=(8,0), pady=8)
        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        sb = tk.Scrollbar(list_frame, command=self.listbox.yview, width=16)
        sb.pack(side="right", fill="y", pady=8)
        self.listbox.config(yscrollcommand=sb.set)

        # Info Box
        self.info_frame = ctk.CTkFrame(self.scroll_frame, corner_radius=12, fg_color="#f0e5ff", width=CENTER_WIDTH, height=INFO_HEIGHT)
        self.info_frame.place(relx=0.5, y=430, anchor="n")
        self.info_title = ctk.CTkLabel(self.info_frame, text="Bitte Firma auswählen", font=("Arial", 20, "bold"), text_color="black")
        self.info_title.pack(pady=(10,5))
        self.info_sub = ctk.CTkLabel(self.info_frame, text="", font=("Arial",16), text_color="black")
        self.info_sub.pack(pady=(5,10))
        self.fin_text = tk.Text(self.info_frame, height=5, bg="#f0e5ff", fg="black", font=("Arial",14))
        self.fin_text.pack(fill="x", padx=12, pady=5)
        self.fin_text.config(state="disabled")

        # Tabs
        self.tabs_frame = ctk.CTkFrame(self.scroll_frame, fg_color="white", width=CENTER_WIDTH+80, height=TABS_HEIGHT)
        self.tabs_frame.place(relx=0.5, y=INFO_HEIGHT+480, anchor="n")
        self.tabs_frame.pack_propagate(False)
        self.tabs = ctk.CTkTabview(self.tabs_frame, width=CENTER_WIDTH+40, height=TABS_HEIGHT, corner_radius=12)
        self.tabs.pack(pady=(20,0))
        self.tab_3m = self.tabs.add("3 Monate")
        self.tab_12m = self.tabs.add("12 Monate")
        self.tab_fin = self.tabs.add("Finanzübersicht")
        self.chart_frames = {}
        for tn, tf in zip(["3 Monate","12 Monate","Finanzübersicht"], [self.tab_3m, self.tab_12m, self.tab_fin]):
            frame = ctk.CTkFrame(tf, fg_color="white")
            frame.pack(fill="both", expand=True, padx=6, pady=6)
            self.chart_frames[tn] = frame

        # 1️⃣ Footer-Box erstellen
        self.bottom_box = ctk.CTkFrame(
            self,
            corner_radius=15,
            fg_color="#f0e5ff",  # helle lila Farbe
            width=CENTER_WIDTH,
            height=70
        )
        self.bottom_box.place(relx=0.5, rely=1.0, anchor="s")  # unten zentriert
        self.bottom_box.pack_propagate(False)

        # 2️⃣ Innerer Frame für Text + Bild
        footer_content = ctk.CTkFrame(self.bottom_box, fg_color="transparent")
        footer_content.pack(expand=True, fill="both", padx=12, pady=5)

        # 3️⃣ Bild laden und skalieren
        from PIL import Image, ImageTk

        image_path = resource_path("Bilder/Nibal-image.jpg")
        img = Image.open(image_path).resize((50, 50))
        self.photo = ImageTk.PhotoImage(img)

        # 4️⃣ Text links
        text_label = ctk.CTkLabel(
            footer_content,
            text="Designed by: Nibal Tinawi",
            font=("Segoe UI", 18, "bold"),
            text_color="#333333"
        )
        text_label.pack(side="left", padx=(10, 5))

        # 5️⃣ Bild rechts
        img_label = ctk.CTkLabel(footer_content, image=self.photo, text="")
        img_label.pack(side="right", padx=(5, 10))

    # Gradient
    def draw_gradient(self, canvas, color1, color2, color3):
        width, height = 1400, 1200
        for i in range(height):
            r1,g1,b1 = canvas.winfo_rgb(color1)
            r2,g2,b2 = canvas.winfo_rgb(color2)
            r3,g3,b3 = canvas.winfo_rgb(color3)
            if i < height//2:
                r = int(r1 + (r2-r1)*(i/(height//2)))//256
                g = int(g1 + (g2-g1)*(i/(height//2)))//256
                b = int(b1 + (b2-b1)*(i/(height//2)))//256
            else:
                r = int(r2 + (r3-r2)*((i-height//2)/(height//2)))//256
                g = int(g2 + (g3-g2)*((i-height//2)/(height//2)))//256
                b = int(b2 + (b3-b2)*((i-height//2)/(height//2)))//256
            color = f"#{r:02x}{g:02x}{b:02x}"
            canvas.create_line(0,i,width,i,fill=color)

    # Search
    def on_keyrelease(self, event):
        q = (self.search_var.get() or "").strip().lower()
        self.listbox.delete(0, tk.END)
        if not q: return
        matches = [n for n in self.company_names if n and n.lower().startswith(q)]
        for name in matches[:MAX_AUTOCOMPLETE]:
            self.listbox.insert(tk.END, name)

    def on_select(self, event):
        if not self.listbox.curselection(): return
        idx = self.listbox.curselection()[0]
        name = self.listbox.get(idx)
        self.search_var.set(name)
        self.listbox.delete(0, tk.END)
        self.show_company(name)

    # Show Company
    def show_company(self, company_name):
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        try:
            c.execute("SELECT isin FROM companies WHERE name = ?", (company_name,))
            r = c.fetchone()
        except Exception:
            r = None
        conn.close()
        if not r:
            messagebox.showerror("Fehler", "Firma nicht in der Datenbank.")
            return
        isin = r[0]
        try:
            ticker_obj = yf.Ticker(isin)
            info = ticker_obj.info or {}
        except Exception:
            ticker_obj = None
            info = {}

        short = clean_company_name(info.get("shortName") or company_name)
        symbol_text = info.get("symbol") or isin
        price = info.get("regularMarketPrice") or "N/A"
        currency = info.get("currency", "N/A")
        mcap = info.get("marketCap")

        self.info_title.configure(text=short)
        self.info_sub.configure(text=f"{symbol_text}  •  {currency}  •  {price}")

        self.fin_text.config(state="normal")
        self.fin_text.delete("1.0","end")
        self.fin_text.insert("end", f"Name: {short}\nSymbol: {symbol_text}\nWährung: {currency}\nPreis: {price}\nMarktkapitalisierung: {format_number(mcap)}\n")
        self.fin_text.config(state="disabled")

        self.update_tabs(ticker_obj, short, symbol_text, info)

    # Export Period Popup
    def choose_period_popup(self, title="Wähle Zeitraum"):
        popup = tk.Toplevel()
        popup.title(title)
        popup.geometry("300x150")
        popup.resizable(False, False)
        var = tk.StringVar(value="3 Monate")
        tk.Label(popup, text="Wähle einen Zeitraum:", font=("Arial", 12, "bold")).pack(pady=10)
        tk.Radiobutton(popup, text="3 Monate", variable=var, value="3 Monate", font=("Arial", 12)).pack(anchor="w", padx=20)
        tk.Radiobutton(popup, text="12 Monate", variable=var, value="12 Monate", font=("Arial", 12)).pack(anchor="w", padx=20)
        result = {"selection": None}
        def on_confirm():
            result["selection"] = var.get()
            popup.destroy()
        tk.Button(popup, text="OK", command=on_confirm, font=("Arial", 12)).pack(pady=10)
        popup.grab_set()
        popup.wait_window()
        return result["selection"]

    # Update Tabs
    def update_tabs(self, ticker_obj, name, symbol_text, info):
        for fr in self.chart_frames.values():
            for w in fr.winfo_children():
                w.destroy()
        periods = {"3 Monate":"3mo","12 Monate":"1y"}

        def export_png():
            tab_choice = self.choose_period_popup("Export PNG")
            if tab_choice not in periods: return
            hist = ticker_obj.history(period=periods[tab_choice], auto_adjust=True)
            if hist.empty:
                messagebox.showinfo("Info", "Keine Daten verfügbar für diesen Zeitraum!")
                return
            fig, ax = plt.subplots(figsize=(10,4))
            ax.plot(hist.index, hist["Close"], color="purple", linewidth=2)
            ax.set_title(f"{name} — {tab_choice}")
            filename = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Dateien","*.png")])
            if filename:
                fig.savefig(filename)
                messagebox.showinfo("Erfolg", f"{filename} gespeichert!")
            plt.close(fig)

        def export_csv():
            tab_choice = self.choose_period_popup("Export CSV")
            if tab_choice not in periods: return
            hist = ticker_obj.history(period=periods[tab_choice], auto_adjust=True)
            if hist.empty:
                messagebox.showinfo("Info", "Keine Daten verfügbar für diesen Zeitraum!")
                return
            filename = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Dateien","*.csv")])
            if filename:
                hist.to_csv(filename)
                messagebox.showinfo("Erfolg", f"{filename} gespeichert!")

        for tab_name, p in periods.items():
            frame = self.chart_frames[tab_name]
            btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
            btn_frame.pack(pady=5)
            ctk.CTkButton(btn_frame, text="Export PNG", command=export_png).pack(side="left", padx=10)
            ctk.CTkButton(btn_frame, text="Export CSV", command=export_csv).pack(side="left", padx=10)
            try:
                hist = ticker_obj.history(period=p, auto_adjust=True) if ticker_obj else None
            except Exception:
                hist = None
            fig, ax = plt.subplots(figsize=(10,4))
            ax.set_facecolor("white")
            fig.patch.set_facecolor("white")
            ax.grid(True, linestyle="--", alpha=0.4)
            if hist is not None and not hist.empty:
                ax.plot(hist.index, hist["Close"], linewidth=2, color="purple", label="Schlusskurs")
                ax.set_title(f"{name} — {tab_name}", fontsize=14, fontweight="bold", color="black")
                ax.set_xlabel("Datum", fontsize=12, fontweight="bold", color="black")
                ax.set_ylabel(f"Preis ({info.get('currency','EUR')})", fontsize=12, fontweight="bold", color="black")
                ax.legend()
            else:
                ax.text(0.5,0.5,"Keine Daten verfügbar",ha="center",va="center", fontsize=14, color="black")
                ax.axis("off")
            fig.tight_layout()
            canvas = FigureCanvasTkAgg(fig, master=frame)
            canvas.get_tk_widget().pack(fill="both", expand=True)
            canvas.draw()
            self.last_fig = fig

        # Finanzübersicht Tab
        fin_frame = self.chart_frames["Finanzübersicht"]
        if not info:
            ctk.CTkLabel(fin_frame, text="Keine Finanzdaten verfügbar", font=("Arial", 14), text_color="black").pack(pady=20)
            return
        metrics = {
            "Umsatz": info.get("totalRevenue"),
            "EPS": info.get("trailingEps"),
            "KGV": info.get("trailingPE"),
            "Free Cashflow": info.get("freeCashflow"),
            "Debt/Equity": info.get("debtToEquity"),
        }
        grid = ctk.CTkFrame(fin_frame, fg_color="white")
        grid.pack(fill="both", expand=True, padx=12, pady=12)
        row = 0
        col = 0
        for k, v in metrics.items():
            card = ctk.CTkFrame(grid, corner_radius=10, fg_color="#f7fafc")
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(card, text=k, font=("Arial", 14, "bold"), text_color="black").pack(pady=(8, 2))
            ctk.CTkLabel(card, text=format_number(v), font=("Arial", 13), text_color="black").pack(pady=(0, 8))
            col += 1
            if col >= 2:
                col = 0
                row += 1
        for i in range(2):
            grid.columnconfigure(i, weight=1)

if __name__=="__main__":
    app = CompanyApp()
    app.mainloop()
