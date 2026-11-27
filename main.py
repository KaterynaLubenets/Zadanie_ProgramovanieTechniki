import base64
import io
import os
import random
import sys
import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import webview

DEFAULT_Z1 = 20
POCET_HODNOT = 60
MIN_Z2 = 15
MAX_Z2 = 90
ETA_0 = 0.98
K_STRAT = 0.005


def get_resource_path(relative_path):
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def generate_teeth_array(count=POCET_HODNOT, min_val=MIN_Z2, max_val=MAX_Z2):
    teeth_list = []
    for _ in range(count):
        teeth_list.append(random.randint(min_val, max_val))
    return teeth_list


def analyze_array(z2_list):
    sorted_z2 = sorted(z2_list)
    np_array = np.array(sorted_z2, dtype=int)
    stats = {
        "count": int(len(np_array)),
        "min_z2": int(np.min(np_array)),
        "max_z2": int(np.max(np_array)),
        "avg_z2": round(float(np.mean(np_array)), 2),
    }
    return sorted_z2, stats


def calculate_single_gear(z1, z2):
    i_value = z2 / z1
    eta_value = ETA_0 - K_STRAT * abs(i_value - 1.0)
    if eta_value < 0.0:
        eta_value = 0.0
    elif eta_value > 1.0:
        eta_value = 1.0

    eta_percent = eta_value * 100.0

    if z2 > z1:
        gear_type = "Spomaľujúci"
    elif z2 < z1:
        gear_type = "Zrýchľujúci"
    else:
        gear_type = "Priamy (1:1)"

    return {
        "z1": int(z1),
        "z2": int(z2),
        "i": round(float(i_value), 2),
        "eta": round(float(eta_value), 4),
        "eta_percent": round(float(eta_percent), 2),
        "gear_type": gear_type,
    }


def calculate_array_results(sorted_z2, z1):
    z2_np = np.array(sorted_z2, dtype=float)
    i_np = z2_np / z1
    eta_np = ETA_0 - K_STRAT * np.abs(i_np - 1.0)
    eta_np = np.clip(eta_np, 0.0, 1.0)
    eta_percent_np = eta_np * 100.0
    return i_np, eta_percent_np


def create_comparison_chart(sorted_z2, i_values, eta_percent_values, z1, metric="eta", custom_point=None):
    x = np.arange(1, len(sorted_z2) + 1)

    fig, ax1 = plt.subplots(figsize=(10.0, 3.8), dpi=130)
    fig.patch.set_facecolor("#f8fafc")
    ax1.set_facecolor("#ffffff")

    ax1.bar(
        x,
        sorted_z2,
        color="#cbd5e1",
        edgecolor="#94a3b8",
        linewidth=0.6,
        label="Vstup: zuby z₂",
    )
    ax1.set_xlabel("Poradie v poli (1–60)", fontsize=9.5, color="#334155", labelpad=6)
    ax1.set_ylabel("Počet zubov z₂", fontsize=9.5, color="#334155")
    ax1.tick_params(axis="both", colors="#475569", labelsize=8.5)
    ax1.set_ylim(0, max(sorted_z2) + 14)
    ax1.grid(axis="y", linestyle=":", alpha=0.7, color="#cbd5e1")

    ax2 = ax1.twinx()

    if metric == "i":
        ax2.plot(
            x,
            i_values,
            color="#0f172a",
            linewidth=2.0,
            marker="o",
            markersize=3.0,
            label="Výpočet: pomer i",
        )
        ax2.set_ylabel("Prevodový pomer i", fontsize=9.5, color="#0f172a")
        ax2.tick_params(axis="y", colors="#0f172a", labelsize=8.5)
        y_max = float(np.max(i_values))
        if custom_point is not None:
            y_max = max(y_max, custom_point["i"])
        ax2.set_ylim(0, y_max + 0.6)
        title_text = f"Porovnanie z₂ a pomeru i (z₁ = {z1})"
    else:
        ax2.plot(
            x,
            eta_percent_values,
            color="#1d4ed8",
            linewidth=2.0,
            marker="o",
            markersize=3.0,
            label="Výpočet: η [%]",
        )
        ax2.set_ylabel("Účinnosť η [%]", fontsize=9.5, color="#1d4ed8")
        ax2.tick_params(axis="y", colors="#1d4ed8", labelsize=8.5)
        y_min = float(np.min(eta_percent_values))
        if custom_point is not None:
            y_min = min(y_min, custom_point["eta_percent"])
        ax2.set_ylim(max(0.0, y_min - 0.6), 98.6)
        title_text = f"Porovnanie z₂ a účinnosti η (z₁ = {z1})"

    if custom_point is not None:
        idx = int(np.searchsorted(sorted_z2, custom_point["z2"]))
        x_pos = min(len(sorted_z2), max(1, idx + 1))
        y_val = custom_point["i"] if metric == "i" else custom_point["eta_percent"]

        ax1.axvline(x_pos, color="#dc2626", linestyle="--", linewidth=1.2, alpha=0.85)
        ax2.scatter(
            [x_pos],
            [y_val],
            color="#dc2626",
            s=56,
            zorder=5,
            label=f"Váš vstup: z₁={custom_point['z1']}, z₂={custom_point['z2']}",
        )

    ax1.set_title(title_text, fontsize=10.5, fontweight="bold", color="#0f172a", pad=10)

    handles_1, labels_1 = ax1.get_legend_handles_labels()
    handles_2, labels_2 = ax2.get_legend_handles_labels()
    ax1.legend(
        handles_1 + handles_2,
        labels_1 + labels_2,
        loc="upper left",
        frameon=True,
        facecolor="#ffffff",
        edgecolor="#cbd5e1",
        fontsize=8.5,
    )

    ax1.spines["top"].set_visible(False)
    ax2.spines["top"].set_visible(False)
    ax1.spines["left"].set_color("#cbd5e1")
    ax1.spines["bottom"].set_color("#cbd5e1")
    ax2.spines["right"].set_color("#cbd5e1")

    plt.tight_layout()

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    buffer.seek(0)

    img_base64 = base64.b64encode(buffer.read()).decode("utf-8")
    return f"data:image/png;base64,{img_base64}"


class GearApi:
    def __init__(self):
        self.current_z1 = DEFAULT_Z1
        self.sorted_z2 = []
        self.stats = {}
        self.i_values = np.array([])
        self.eta_percent_values = np.array([])
        self.current_metric = "eta"
        self.custom_point = None
        self._refresh_dataset(regenerate_z2=True)

    def _refresh_dataset(self, regenerate_z2=False):
        if regenerate_z2 or not self.sorted_z2:
            raw_z2 = generate_teeth_array()
            self.sorted_z2, self.stats = analyze_array(raw_z2)

        self.i_values, self.eta_percent_values = calculate_array_results(
            self.sorted_z2, self.current_z1
        )

    def _build_payload(self):
        chart_src = create_comparison_chart(
            self.sorted_z2,
            self.i_values,
            self.eta_percent_values,
            z1=self.current_z1,
            metric=self.current_metric,
            custom_point=self.custom_point,
        )
        max_eta = round(float(np.max(self.eta_percent_values)), 2)
        min_eta = round(float(np.min(self.eta_percent_values)), 2)

        return {
            "z1": self.current_z1,
            "stats": self.stats,
            "max_eta": max_eta,
            "min_eta": min_eta,
            "chart_src": chart_src,
            "metric": self.current_metric,
            "sorted_z2": self.sorted_z2,
        }

    def get_initial_data(self):
        return self._build_payload()

    def generate_new_data(self):
        self._refresh_dataset(regenerate_z2=True)
        return self._build_payload()

    def switch_chart_metric(self, metric):
        if metric in ("eta", "i"):
            self.current_metric = metric
        return self._build_payload()

    def calculate_custom_gear(self, z1_input, z2_input):
        z1_text = str(z1_input).strip()
        z2_text = str(z2_input).strip()

        if not z1_text or not z2_text:
            return {"ok": False, "error": "Zadajte z₁ aj z₂."}

        try:
            z1_val = int(z1_text)
            z2_val = int(z2_text)
        except ValueError:
            return {"ok": False, "error": "Zadajte celé čísla."}

        if z1_val <= 0 or z2_val <= 0:
            return {"ok": False, "error": "Hodnoty musia byť > 0."}

        if z1_val > 1000 or z2_val > 1000:
            return {"ok": False, "error": "Rozsah je 1 – 1000."}

        self.current_z1 = z1_val
        self._refresh_dataset(regenerate_z2=False)

        result = calculate_single_gear(z1_val, z2_val)
        self.custom_point = result

        payload = self._build_payload()
        payload["ok"] = True
        payload["custom"] = result
        return payload

    def save_to_excel(self, rows):
        # rows — zoznam slovníkov poslaných z JS:
        # [{num, z1, z2, i, eta, typ}, ...]
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Výsledky"

            # Hlavička
            headers = ["#", "z₁", "z₂", "Pomer (i)", "Účinnosť (η)", "Typ prevodu"]
            header_fill = PatternFill("solid", fgColor="2C3E50")
            header_font = Font(bold=True, color="FFFFFF")

            for col, header in enumerate(headers, start=1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

            # Dáta
            for row_data in rows:
                ws.append([
                    row_data.get("num", ""),
                    row_data.get("z1", ""),
                    row_data.get("z2", ""),
                    row_data.get("i", ""),
                    row_data.get("eta", ""),
                    row_data.get("typ", ""),
                ])

            # Automatická šírka stĺpcov
            for col in ws.columns:
                max_len = max((len(str(c.value)) for c in col if c.value), default=8)
                ws.column_dimensions[col[0].column_letter].width = max_len + 4

            # Uložiť na plochu (alebo do priečinka projektu)
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"vysledky_prevod_{timestamp}.xlsx"
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            filepath = os.path.join(desktop, filename)
            wb.save(filepath)

            return {"ok": True, "path": filepath}

        except ImportError:
            return {"ok": False, "error": "Knižnica openpyxl nie je nainštalovaná. Spustite: pip install openpyxl"}
        except Exception as e:
            return {"ok": False, "error": str(e)}


def main():
    api = GearApi()
    html_path = get_resource_path(os.path.join("web", "index.html"))

    webview.create_window(
        title="Účinnosť ozubeného prevodu",
        url=html_path,
        js_api=api,
        width=1040,
        height=760,
        min_size=(860, 640),
        background_color="#dde3ea",
    )
    webview.start()


if __name__ == "__main__":
    main()
