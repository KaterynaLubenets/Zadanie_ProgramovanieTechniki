import datetime
import os
import random
import tkinter as tk
from tkinter import font as tkfont, ttk

import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# ---------------- Konštanty ----------------
DEFAULT_Z1 = 20
POCET_HODNOT = 60
MIN_Z2 = 15
MAX_Z2 = 90
ETA_0 = 0.98
K_STRAT = 0.005
FONT_SIZE = 13  # veľkosť písma v aplikácii


# ---------------- Výpočty ----------------
def generate_teeth_array():
    return [random.randint(MIN_Z2, MAX_Z2) for _ in range(POCET_HODNOT)]


def calculate_single_gear(z1, z2):
    i_value = z2 / z1
    eta_value = ETA_0 - K_STRAT * abs(i_value - 1.0)
    eta_value = min(1.0, max(0.0, eta_value))

    if z2 > z1:
        gear_type = "Spomaľujúci"
    elif z2 < z1:
        gear_type = "Zrýchľujúci"
    else:
        gear_type = "Priamy (1:1)"

    return {
        "z1": z1,
        "z2": z2,
        "i": round(i_value, 2),
        "eta_percent": round(eta_value * 100, 2),
        "gear_type": gear_type,
    }


def calculate_array(sorted_z2, z1):
    i_np = np.array(sorted_z2, dtype=float) / z1
    eta_np = np.clip(ETA_0 - K_STRAT * np.abs(i_np - 1.0), 0.0, 1.0)
    return i_np, eta_np * 100.0


# ---------------- Graf ----------------
def draw_chart(fig, sorted_z2, i_values, eta_values, z1, metric, custom_point):
    fig.clear()
    ax1 = fig.add_subplot(111)
    ax1.tick_params(labelsize=11)
    ax2 = ax1.twinx()
    ax2.tick_params(labelsize=11)
    x = np.arange(1, len(sorted_z2) + 1)

    ax1.bar(x, sorted_z2, color="#cbd5e1", edgecolor="#94a3b8",
            linewidth=0.6, label="Vstup: zuby z₂")
    ax1.set_xlabel("Poradie v poli (1–60)", fontsize=12)
    ax1.set_ylabel("Počet zubov z₂", fontsize=12)
    ax1.set_ylim(0, max(sorted_z2) * 1.6)
    ax1.grid(axis="y", linestyle=":", alpha=0.7)

    if metric == "i":
        ax2.plot(x, i_values, color="#0f172a", linewidth=2, marker="o",
                 markersize=3, label="Výpočet: pomer i")
        ax2.set_ylabel("Prevodový pomer i", fontsize=12)
        y_max = float(np.max(i_values))
        if custom_point:
            y_max = max(y_max, custom_point["i"])
        ax2.set_ylim(0, y_max + 0.6)
        title = f"Porovnanie z₂ a pomeru i (z₁ = {z1})"
    else:
        ax2.plot(x, eta_values, color="#1d4ed8", linewidth=2, marker="o",
                 markersize=3, label="Výpočet: η [%]")
        ax2.set_ylabel("Účinnosť η [%]", fontsize=12)
        y_min = float(np.min(eta_values))
        if custom_point:
            y_min = min(y_min, custom_point["eta_percent"])
        ax2.set_ylim(max(0.0, y_min - 0.6), 98.6)
        title = f"Porovnanie z₂ a účinnosti η (z₁ = {z1})"

    # Červený bod pre vlastný vstup používateľa
    if custom_point:
        idx = int(np.searchsorted(sorted_z2, custom_point["z2"]))
        x_pos = min(len(sorted_z2), max(1, idx + 1))
        y_val = custom_point["i"] if metric == "i" else custom_point["eta_percent"]
        ax1.axvline(x_pos, color="#dc2626", linestyle="--", linewidth=1.2)
        ax2.scatter([x_pos], [y_val], color="#dc2626", s=56, zorder=5,
                    label=f"Váš vstup: z₁={custom_point['z1']}, z₂={custom_point['z2']}")

    ax1.set_title(title, fontsize=14, fontweight="bold")
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=11)
    fig.tight_layout()


# ---------------- Aplikácia ----------------
class GearApp:
    def __init__(self, root):
        self.root = root
        root.title("Účinnosť ozubeného prevodu")
        root.geometry("1450x900")
        root.minsize(1200, 760)
        self.setup_fonts()

        # Dáta
        self.current_z1 = DEFAULT_Z1
        self.sorted_z2 = []
        self.i_values = None
        self.eta_values = None
        self.metric = tk.StringVar(value="eta")
        self.custom_point = None
        self.last_result = None
        self.saved_rows = []

        self.build_ui()
        self.refresh_dataset(regenerate=True)

    # ----- Veľkosť písma (zmeňte FONT_SIZE podľa potreby) -----
    def setup_fonts(self):
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            tkfont.nametofont(name).configure(size=FONT_SIZE)
        style = ttk.Style()
        style.configure("TLabelframe.Label", font=("Segoe UI", FONT_SIZE + 1, "bold"))
        style.configure("TButton", padding=(10, 5))
        style.configure("Toolbutton", padding=(10, 5))
        style.configure("Treeview", rowheight=FONT_SIZE * 2 + 6)
        style.configure("Treeview.Heading", font=("Segoe UI", FONT_SIZE, "bold"))

    # ----- Rozloženie okna -----
    def build_ui(self):
        tk.Label(self.root, text="Účinnosť ozubeného prevodu", bg="#2c3e50", fg="white",
                 font=("Segoe UI", FONT_SIZE + 5, "bold"), anchor="w", padx=12, pady=10
                 ).pack(fill="x")

        tk.Label(self.root, justify="left", anchor="w", padx=12, pady=6,
                 font=("Segoe UI", FONT_SIZE + 1),
                 text="i = z₂ / z₁  — prevodový pomer\n"
                      "η = 0,98 − 0,005 · |i − 1|  — účinnosť prevodu"
                 ).pack(fill="x")

        body = ttk.Frame(self.root)
        body.pack(fill="both", expand=True, padx=10, pady=6)
        left = ttk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 10))
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        self.build_calc_panel(left)
        self.build_stats_panel(left)
        self.build_chart_panel(right)
        self.build_history_panel(right)

    def build_calc_panel(self, parent):
        box = ttk.LabelFrame(parent, text="Výpočet", padding=8)
        box.pack(fill="x", pady=(0, 8))

        ttk.Label(box, text="z₁ — počet zubov 1. kolesa").grid(row=0, column=0, sticky="w")
        ttk.Label(box, text="z₂ — počet zubov 2. kolesa").grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.z1_entry = ttk.Entry(box, width=12, font=("Segoe UI", FONT_SIZE + 2))
        self.z2_entry = ttk.Entry(box, width=12, font=("Segoe UI", FONT_SIZE + 2))
        self.z1_entry.grid(row=1, column=0, sticky="w")
        self.z2_entry.grid(row=1, column=1, sticky="w", padx=(10, 0))
        self.z1_entry.bind("<Return>", lambda e: self.calculate())
        self.z2_entry.bind("<Return>", lambda e: self.calculate())

        buttons = ttk.Frame(box)
        buttons.grid(row=2, column=0, columnspan=2, sticky="w", pady=8)
        ttk.Button(buttons, text="Vypočítať", command=self.calculate).pack(side="left")
        self.save_btn = ttk.Button(buttons, text="Uložiť výsledok",
                                   command=self.save_result, state="disabled")
        self.save_btn.pack(side="left", padx=6)

        self.error_label = ttk.Label(box, text="", foreground="#b91c1c")
        self.error_label.grid(row=3, column=0, columnspan=2, sticky="w")

        self.res_i = tk.StringVar(value="—")
        self.res_eta = tk.StringVar(value="—")
        self.res_type = tk.StringVar(value="—")
        for r, (text, var) in enumerate([("Prevodový pomer (i)", self.res_i),
                                         ("Účinnosť (η)", self.res_eta),
                                         ("Typ prevodu", self.res_type)], start=4):
            ttk.Label(box, text=text).grid(row=r, column=0, sticky="w", pady=2)
            ttk.Label(box, textvariable=var, font=("Segoe UI", FONT_SIZE, "bold")
                      ).grid(row=r, column=1, sticky="w", padx=(10, 0))

    def build_stats_panel(self, parent):
        box = ttk.LabelFrame(parent, text="Vygenerované pole z₂ (60 hodnôt, rozsah 15–90)",
                             padding=8)
        box.pack(fill="both", expand=True)

        ttk.Button(box, text="Nové náhodné dáta", command=self.regenerate
                   ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        self.stat_min = tk.StringVar(value="—")
        self.stat_max = tk.StringVar(value="—")
        self.stat_avg = tk.StringVar(value="—")
        self.stat_eta = tk.StringVar(value="—")
        for r, (text, var) in enumerate([("Minimum z₂", self.stat_min),
                                         ("Maximum z₂", self.stat_max),
                                         ("Priemer z₂", self.stat_avg),
                                         ("Účinnosť η (rozsah)", self.stat_eta)], start=1):
            ttk.Label(box, text=text).grid(row=r, column=0, sticky="w", pady=1)
            ttk.Label(box, textvariable=var, font=("Segoe UI", FONT_SIZE, "bold")
                      ).grid(row=r, column=1, sticky="w", padx=(10, 0))

        ttk.Label(box, text="Hodnoty z₂ (zoradené od najmenšej):").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(8, 2))
        self.array_label = ttk.Label(box, text="—", wraplength=420, justify="left")
        self.array_label.grid(row=6, column=0, columnspan=2, sticky="w")

    def build_chart_panel(self, parent):
        box = ttk.LabelFrame(parent, text="Graf — porovnanie z₂ a výpočtu", padding=6)
        box.pack(fill="both", expand=True)

        tabs = ttk.Frame(box)
        tabs.pack(anchor="e")
        for text, value in [("Účinnosť η", "eta"), ("Pomer i", "i")]:
            ttk.Radiobutton(tabs, text=text, value=value, variable=self.metric,
                            command=self.redraw_chart, style="Toolbutton"
                            ).pack(side="left", padx=2)

        self.fig = Figure(figsize=(7, 4.2), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=box)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def build_history_panel(self, parent):
        box = ttk.LabelFrame(parent, text="Uložené výsledky", padding=6)
        box.pack(fill="both", expand=True, pady=(8, 0))

        top = ttk.Frame(box)
        top.pack(fill="x")
        self.export_btn = ttk.Button(top, text="Exportovať do Excelu",
                                     command=self.export_excel, state="disabled")
        self.export_btn.pack(side="left")
        self.clear_btn = ttk.Button(top, text="Vymazať všetko",
                                    command=self.clear_history, state="disabled")
        self.clear_btn.pack(side="left", padx=6)

        cols = ("num", "z1", "z2", "i", "eta", "typ")
        self.table = ttk.Treeview(box, columns=cols, show="headings", height=6)
        for col, title, width in [("num", "#", 50), ("z1", "z₁", 70), ("z2", "z₂", 70),
                                  ("i", "Pomer (i)", 110), ("eta", "Účinnosť (η)", 140),
                                  ("typ", "Typ prevodu", 170)]:
            self.table.heading(col, text=title)
            self.table.column(col, width=width, anchor="center")
        self.table.pack(fill="both", expand=True, pady=4)

        self.history_msg = ttk.Label(box, text="Zatiaľ žiadne uložené výsledky.")
        self.history_msg.pack(anchor="w")

    # ----- Dáta a graf -----
    def refresh_dataset(self, regenerate=False):
        if regenerate or not self.sorted_z2:
            self.sorted_z2 = sorted(generate_teeth_array())
        self.i_values, self.eta_values = calculate_array(self.sorted_z2, self.current_z1)
        self.update_stats()
        self.redraw_chart()

    def update_stats(self):
        self.stat_min.set(min(self.sorted_z2))
        self.stat_max.set(max(self.sorted_z2))
        self.stat_avg.set(round(float(np.mean(self.sorted_z2)), 2))
        self.stat_eta.set(f"{round(float(np.min(self.eta_values)), 2)}% – "
                          f"{round(float(np.max(self.eta_values)), 2)}%")
        self.array_label.config(text=", ".join(str(v) for v in self.sorted_z2))

    def redraw_chart(self):
        draw_chart(self.fig, self.sorted_z2, self.i_values, self.eta_values,
                   self.current_z1, self.metric.get(), self.custom_point)
        self.canvas.draw()

    def regenerate(self):
        self.refresh_dataset(regenerate=True)

    # ----- Tlačidlá -----
    def show_error(self, text):
        self.error_label.config(text=text)
        self.save_btn.config(state="disabled")
        self.last_result = None

    def calculate(self):
        z1_text = self.z1_entry.get().strip()
        z2_text = self.z2_entry.get().strip()

        if not z1_text or not z2_text:
            return self.show_error("Zadajte z₁ aj z₂.")
        try:
            z1 = int(z1_text)
            z2 = int(z2_text)
        except ValueError:
            return self.show_error("Zadajte celé čísla.")
        if z1 <= 0 or z2 <= 0:
            return self.show_error("Hodnoty musia byť > 0.")
        if z1 > 1000 or z2 > 1000:
            return self.show_error("Rozsah je 1 – 1000.")

        self.error_label.config(text="")
        self.current_z1 = z1
        result = calculate_single_gear(z1, z2)
        self.custom_point = result
        self.last_result = result

        self.res_i.set(f"{result['i']:.2f}")
        self.res_eta.set(f"{result['eta_percent']:.2f} %")
        self.res_type.set(result["gear_type"])

        self.refresh_dataset(regenerate=False)
        self.save_btn.config(state="normal")

    def save_result(self):
        if not self.last_result:
            return
        r = self.last_result
        row = {
            "num": len(self.saved_rows) + 1,
            "z1": r["z1"],
            "z2": r["z2"],
            "i": f"{r['i']:.2f}",
            "eta": f"{r['eta_percent']:.2f} %",
            "typ": r["gear_type"],
        }
        self.saved_rows.append(row)
        self.table.insert("", "end", values=list(row.values()))
        self.update_history_state()

    def clear_history(self):
        self.saved_rows = []
        self.table.delete(*self.table.get_children())
        self.update_history_state()

    def update_history_state(self):
        has_rows = len(self.saved_rows) > 0
        state = "normal" if has_rows else "disabled"
        self.export_btn.config(state=state)
        self.clear_btn.config(state=state)
        self.history_msg.config(
            text="" if has_rows else "Zatiaľ žiadne uložené výsledky.",
            foreground="black")

    def export_excel(self):
        if not self.saved_rows:
            return
        try:
            import openpyxl
            from openpyxl.styles import Alignment, Font, PatternFill

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Výsledky"

            headers = ["#", "z₁", "z₂", "Pomer (i)", "Účinnosť (η)", "Typ prevodu"]
            for col, header in enumerate(headers, start=1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.fill = PatternFill("solid", fgColor="2C3E50")
                cell.font = Font(bold=True, color="FFFFFF")
                cell.alignment = Alignment(horizontal="center")

            for row in self.saved_rows:
                ws.append(list(row.values()))

            for col in ws.columns:
                max_len = max((len(str(c.value)) for c in col if c.value), default=8)
                ws.column_dimensions[col[0].column_letter].width = max_len + 4

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            folder = os.path.join(os.path.expanduser("~"), "Desktop")
            if not os.path.isdir(folder):
                folder = os.path.expanduser("~")
            path = os.path.join(folder, f"vysledky_prevod_{timestamp}.xlsx")
            wb.save(path)
            self.history_msg.config(text="✔ Súbor uložený: " + path, foreground="#166534")

        except ImportError:
            self.history_msg.config(
                text="✖ Chyba: Knižnica openpyxl nie je nainštalovaná. "
                     "Spustite: pip install openpyxl", foreground="#b91c1c")
        except Exception as e:
            self.history_msg.config(text="✖ Chyba: " + str(e), foreground="#b91c1c")

def main():
    root = tk.Tk()
    GearApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
