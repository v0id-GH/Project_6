"""
Generates engineering figures (300 DPI PNG) in output/figures/:
  01_cross_section_damage3.png
  02_longitudinal_section.png
  03_dock_strength_diagrams.png
  03b_dock_ballasting.png
  04_dock_stability_scheme.png
  05_block_and_fitting_schemes.png
  06_repair_schedule.png

Note: The modified docking drawing itself is edited natively in KOMPAS-3D by
scripts/modify_kompas_drawing.py -> output/drawings/docking_drawing_modified.cdw & .pdf.
"""

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE_DIR, "output")
FIG_DIR = os.path.join(OUT_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def load_results():
    with open(os.path.join(OUT_DIR, "results.json"), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 2. Figure 01: Cross-Section Damage #3 (both reference & scaled Ship B1)
# ---------------------------------------------------------------------------

def plot_fig01(res):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.8), dpi=300)

    # Panel A: Reference cross-section (25.9 x 11.3 m) with Damage #3
    B_c, H_c = 25.9, 11.3
    y_lwb = 10.65
    ax1.set_title("а) Конструктивный мидель-шпангоут с зоной повреждения №3\n(по исходному чертежу, B=25.9 м, H=11.3 м)", fontsize=9.5, fontweight="bold")

    # Intact hull outline
    ax1.plot([-B_c/2, -B_c/2, -B_c/2+1.6, B_c/2-1.6, B_c/2, B_c/2, -B_c/2],
             [H_c, 1.6, 0, 0, 1.6, H_c, H_c], lw=1.6, color="#1E293B")
    # Bilge arcs
    th_l = np.linspace(np.pi, 1.5*np.pi, 30)
    ax1.plot(-B_c/2 + 1.6 + 1.6*np.cos(th_l), 1.6 + 1.6*np.sin(th_l), lw=1.6, color="#1E293B")
    th_r = np.linspace(1.5*np.pi, 2*np.pi, 30)
    ax1.plot(B_c/2 - 1.6 + 1.6*np.cos(th_r), 1.6 + 1.6*np.sin(th_r), lw=1.6, color="#1E293B")

    # Inner bottom, decks, wing bulkheads
    for z in [2.0, 5.0, 8.1]:
        ax1.plot([-B_c/2, B_c/2], [z, z], lw=1.1, color="#334155")
    for y in [-y_lwb, y_lwb]:
        ax1.plot([y, y], [2.0, H_c], lw=1.2, color="#334155")
    for y in [0, -3.5, 3.5, -7.0, 7.0, -y_lwb, y_lwb]:
        ax1.plot([y, y], [0, 2.0], lw=0.8, color="#475569")

    # Highlight Damage Zone #3 (port side bottom/bilge/lower wing)
    dmg_poly = [(-B_c/2 - 0.5, 5.2), (-B_c/2 - 0.5, -0.3), (-7.8, -0.3), (-7.8, 2.3), (-9.8, 2.3), (-9.8, 5.2)]
    ax1.add_patch(Polygon(dmg_poly, closed=True, lw=1.6, ec="#DC2626", fc="#FCA5A5", alpha=0.45, hatch="///", zorder=4))
    ax1.text(-11.0, 3.5, "Зона\n№3", ha="center", va="center", fontsize=10, fontweight="bold", color="#991B1B",
             bbox=dict(boxstyle="circle,pad=0.3", fc="white", ec="#DC2626"))

    z0 = res["damaged_strength"]["cross_section_intact"]["z_na_m"]
    zd = res["damaged_strength"]["cross_section_damaged"]["z_na_m"]
    ax1.axhline(z0, color="#2563EB", ls="--", lw=1.1, label=f"Нейтр. ось целая z₀ = {z0:.2f} м")
    ax1.axhline(zd, color="#DC2626", ls="-.", lw=1.1, label=f"Нейтр. ось повр. z₁ = {zd:.2f} м")
    ax1.axvline(0, color="#64748B", ls=":", lw=0.8)
    ax1.set_xlim(-15.5, 15.5)
    ax1.set_ylim(-1.2, 13.0)
    ax1.set_xlabel("Поперечная координата y, м (ЛБ слева)")
    ax1.set_ylabel("Возвышение над ОП z, м")
    ax1.legend(loc="upper right", fontsize=7.5)
    ax1.grid(True, ls=":", alpha=0.4)

    # Panel B: Scaled Ship B1 midship section + repair block cut boundaries
    B_s, H_s = res["ship"]["B"], res["ship"]["H"]
    ax2.set_title("б) Приведённое сечение корабля В1 (B=12.0 м, H=8.5 м)\nи границы выреза/нового блока (9–11 шп. ЛБ)", fontsize=9.5, fontweight="bold")
    ax2.plot([-B_s/2, -B_s/2, -B_s/2+1.0, B_s/2-1.0, B_s/2, B_s/2, -B_s/2],
             [H_s, 1.0, 0, 0, 1.0, H_s, H_s], lw=1.6, color="#1E293B")
    for z in [1.35, 3.80, 6.15]:
        ax2.plot([-B_s/2, B_s/2], [z, z], lw=1.0, color="#334155")
    for y in [-4.55, 4.55]:
        ax2.plot([y, y], [1.35, H_s], lw=1.1, color="#334155")
    # Waterline T=3.2 m
    ax2.axhline(3.2, color="#0284C7", ls="--", lw=1.1, label="КВЛ (T = 3.20 м)")
    # Block cut boundary
    blk_poly = [(-6.15, 3.80), (-6.15, -0.15), (-3.60, -0.15), (-3.60, 1.50), (-4.40, 1.50), (-4.40, 3.80)]
    ax2.add_patch(Polygon(blk_poly, closed=True, lw=1.6, ec="#B91C1C", fc="#FECACA", alpha=0.55, hatch="xx", zorder=4))
    ax2.annotate("Новый блок\n(19.2 т, 3 секции)", xy=(-4.9, 1.8), xytext=(-2.5, 4.8),
                 arrowprops=dict(arrowstyle="->", color="#991B1B", lw=1.2), fontsize=8.5, fontweight="bold", color="#991B1B")
    # Keelblock under CL
    ax2.add_patch(Rectangle((-0.6, -1.4), 1.2, 1.4, fc="#475569", ec="#0F172A"))
    ax2.text(0, -0.7, "КБ", ha="center", va="center", color="white", fontsize=6.5, fontweight="bold")
    # Side block only on Starboard at 10 шп. (Кср-ПрБ)!
    ax2.add_patch(Rectangle((2.25, -1.4), 1.5, 1.55, fc="#BFDBFE", ec="#1D4ED8"))
    ax2.text(3.0, -0.65, "Кср-ПрБ", ha="center", va="center", color="#1E3A8A", fontsize=6.5, fontweight="bold")
    ax2.text(-3.0, -0.7, "На 9–11 шп. ЛБ\nклеток нет!", ha="center", va="center", color="#991B1B", fontsize=7, fontweight="bold")

    ax2.set_xlim(-7.5, 7.5)
    ax2.set_ylim(-2.0, 9.8)
    ax2.set_xlabel("Поперечная координата y, м (ЛБ слева)")
    ax2.set_ylabel("Высота z от ОП, м")
    ax2.legend(loc="upper right", fontsize=8)
    ax2.grid(True, ls=":", alpha=0.4)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "01_cross_section_damage3.png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3. Figure 02: Longitudinal Section of Damaged Compartment (6-13 шп.)
# ---------------------------------------------------------------------------

def plot_fig02(res):
    fig, ax = plt.subplots(figsize=(12, 4.8), dpi=300)
    ax.set_title("Продольный разрез корабля В1 в районе повреждения №3 (6–13 шп., левый борт)", fontsize=10.5, fontweight="bold")

    # Frame positions from s=38 m (6 шп.) to s=76.5 m (13 шп.)
    # Ship bow is right (smaller s) -> let's plot stern on LEFT (higher s) and bow on RIGHT (smaller s) to match docking drawing!
    # Wait: plotting frame number left-to-right 13 -> 6 or 6 -> 13? Standard ship drawings have stern on left, bow on right -> 13..6 шп.
    # Let's use x = 65.5 - s (distance from midship: positive = bow, negative = stern) OR simply frame number on x-axis!
    # Using s from bow reversed (x = -s_m) with frame ticks 13, 12, 11, 10, 9, 8, 7, 6:
    s_min, s_max = 38.0, 76.5
    ax.set_xlim(-s_max, -s_min)
    ax.set_ylim(-0.6, 9.5)

    # Hull decks
    for z, lbl in [(0.0, "Наружное дно"), (1.35, "Второе дно (1.35 м)"), (3.80, "Нижняя палуба (3.80 м)"),
                   (6.15, "Средняя палуба (6.15 м)"), (8.50, "Верхняя палуба (8.50 м)")]:
        ax.plot([-s_max, -s_min], [z, z], lw=1.2, color="#1E293B")
        ax.text(-s_max + 0.6, z + 0.12, lbl, fontsize=7, color="#334155")

    # Bulkheads at odd frames 7, 9, 11, 13
    for fr in [7, 9, 11, 13]:
        s_fr = 5.0 + fr * 5.5
        ax.plot([-s_fr, -s_fr], [0.0, 8.50], lw=1.8, color="#0F172A")
        ax.text(-s_fr, 8.85, f"{fr} шп. (ВНП)", ha="center", va="bottom", fontsize=8, fontweight="bold")

    # Waterline T = 3.2 m
    ax.axhline(3.2, color="#0284C7", ls="--", lw=1.2, label="КВЛ (T = 3.20 м)")
    ax.set_ylim(-0.6, 10.2)

    # Damage / cutout zone between 9 and 11 шп. (s=54.5..65.5), z=0..3.80 m
    s9, s11 = 54.5, 65.5
    ax.add_patch(Rectangle((-s11, 0.0), s11 - s9, 3.80, lw=1.8, ec="#DC2626", fc="#FEE2E2", alpha=0.6, hatch="//", zorder=3))
    ax.text(-(s9 + s11) / 2, 2.55, "ЗОНА ВЫРЕЗА И ЗАМЕНЫ БЛОКА №3\n(отсек 9–11 шп. ЛБ, L = 11.0 м)",
            ha="center", va="center", fontsize=8.5, fontweight="bold", color="#991B1B",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#DC2626"))

    # Equipment schematic inside compartment 9-11 шп.
    ax.add_patch(Rectangle((-64.0, 1.45), 2.0, 0.8, fc="#93C5FD", ec="#1D4ED8", zorder=4))
    ax.text(-63.0, 1.85, "Насос\nНЦВ", ha="center", va="center", fontsize=6.5, fontweight="bold")
    ax.add_patch(Rectangle((-58.0, 1.45), 2.2, 0.7, fc="#A7F3D0", ec="#047857", zorder=4))
    ax.text(-56.9, 1.80, "Клинкеты\nДу100", ha="center", va="center", fontsize=6.5, fontweight="bold")
    ax.plot([-64.5, -55.5], [0.65, 0.65], lw=2.0, color="#047857", zorder=4)
    ax.text(-60.0, 0.82, "Магистраль осушения/балласта", ha="center", fontsize=6.5, color="#065F46")

    # Temporary shoring in adjacent compartments 7-9 and 11-13
    for xa, xb in [(-74.0, -65.5), (-54.5, -46.0)]:
        ax.plot([xa + 1.5, xb - 1.5], [3.6, 1.5], lw=1.5, color="#B45309", ls="-.")
    ax.text(-71.0, 2.8, "Подкрепление\nсмежн. переборок", ha="center", fontsize=6.5, color="#92400E")
    ax.text(-49.0, 2.8, "Подкрепление\nсмежн. переборок", ha="center", fontsize=6.5, color="#92400E")

    # Frame axis ticks
    fr_ticks = list(range(6, 14))
    ax.set_xticks([-(5.0 + f * 5.5) for f in fr_ticks])
    ax.set_xticklabels([f"{f} шп." for f in fr_ticks])
    ax.set_ylabel("Высота от ОП z, м")
    ax.set_xlabel("Теоретические шпангоуты (корма слева, нос справа)")
    ax.legend(loc="upper right", bbox_to_anchor=(0.99, 0.96), fontsize=8)
    ax.grid(True, ls=":", alpha=0.4)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "02_longitudinal_section.png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 4. Figure 03: Dock-Ship Strength Diagrams
# ---------------------------------------------------------------------------

def plot_fig03(res):
    ds = res["dock_strength"]
    dp = ds["dock_params"]
    L_d = dp["L_d"]
    l_p = dp["l_p"]

    fig, axes = plt.subplots(3, 1, figsize=(11.5, 10.0), dpi=300, sharex=True)

    # Panel 1: Scheme of Ship B1 in 6-pontoon Dock #2 + loads
    ax = axes[0]
    ax.set_title("а) Схема постановки корабля В1 в Док №2 и распределение нагрузок по 6 понтонам", fontsize=9.5, fontweight="bold")
    for i in range(6):
        x0 = -L_d / 2 + i * l_p
        ax.add_patch(Rectangle((x0, 0), l_p, 1.4, fc="#E2E8F0", ec="#1E293B", lw=1.0))
        xc = x0 + l_p / 2
        ax.text(xc, 0.7, f"Понтон {i+1}\nQк={ds['Q_k_tf'][i]:.0f} тс", ha="center", va="center", fontsize=7.5)
        # Buoyancy arrow up
        ax.annotate("", xy=(xc, 0.0), xytext=(xc, -1.1), arrowprops=dict(arrowstyle="->", color="#0284C7", lw=1.3))
        if i == 0:
            ax.text(xc + 1.5, -0.8, f"γV={ds['gamma_V_tf'][0]:.1f} тс", fontsize=7, color="#0369A1")
        # Ballast on pontoon 6
        if ds["Q_b_prime_tf"][i] > 0:
            ax.annotate("", xy=(xc, 1.4), xytext=(xc, 2.7), arrowprops=dict(arrowstyle="->", color="#D97706", lw=1.6))
            ax.text(xc, 2.85, f"Дифф. балласт\nQ'б6={ds['Q_b_prime_tf'][i]:.1f} тс", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#B45309")

    # Ship hull over dock (midship at x=0; 10 шп. at x=0, stern 20 шп. + 5 m at x=-60, bow at x=+60)
    ship_poly = [(-60.0, 2.8), (-52.25, 1.8), (47.85, 1.8), (60.0, 3.4), (55.0, 4.2), (-60.0, 4.2)]
    ax.add_patch(Polygon(ship_poly, closed=True, fc="#CBD5E1", ec="#0F172A", lw=1.2, alpha=0.75))
    ax.text(0, 3.0, "Корабль В1 (D=2200 тс, Lквл=110 м, Xg=-2.0 м)", ha="center", va="center", fontsize=8, fontweight="bold")
    ax.axvline(ds["x_weak_m"], color="#7C3AED", ls=":", lw=1.2)
    ax.text(ds["x_weak_m"], 4.4, "Ослабленное сечение\n(лацпорт, x=-25.25 м)", ha="center", fontsize=7, color="#6D28D9")
    ax.set_ylim(-1.6, 5.2)
    ax.set_yticks([])
    ax.grid(True, axis="x", ls=":", alpha=0.4)

    # Panel 2: Shear Force N_c(x)
    ax = axes[1]
    ax.set_title("б) Эпюра перерезывающих сил Nс(x), тс", fontsize=9.5, fontweight="bold")
    xs_n = [-L_d / 2] + ds["sec_x_m"] + [L_d / 2]
    ys_n = [0.0] + ds["N_sec_tf"] + [0.0]
    ax.plot(xs_n, ys_n, lw=1.8, color="#0F766E", marker="o", ms=4)
    ax.fill_between(xs_n, ys_n, 0, alpha=0.18, color="#14B8A6")
    ax.axhline(0, color="#000", lw=0.8)
    for xv, yv in zip(ds["sec_x_m"], ds["N_sec_tf"]):
        ax.text(xv, yv + (22 if yv >= 0 else -32), f"{yv:.1f}", ha="center", fontsize=7.5)
    ax.set_ylabel("Nс, тс")
    ax.set_ylim(min(ys_n) - 70, max(ys_n) + 70)
    ax.grid(True, ls=":", alpha=0.4)

    # Panel 3: Bending Moment M_c(x) and M_d(x) (intact & damaged ship)
    ax = axes[2]
    ax.set_title("в) Эпюры изгибающих моментов системы Mс(x) и дока Mд(x) (знак «минус» — прогиб), тсм", fontsize=9.5, fontweight="bold")
    xs_mc = [-L_d / 2] + ds["sec_x_m"] + [L_d / 2]
    ys_mc = [0.0] + ds["M_sec_tfm"] + [0.0]
    ax.plot(xs_mc, ys_mc, lw=1.5, ls="--", color="#64748B", marker="s", ms=3.5, label="Mс(x) — суммарный момент системы")

    pts_int = ds["intact_ship_case"]["points_5"]
    pts_dmg = ds["damaged_ship_case"]["points_5"]
    ax.plot([p[0] for p in pts_int], [p[1] for p in pts_int], lw=1.8, color="#2563EB", marker="o", ms=4,
            label=f"Mд(x) — целый корпус (Jк=3.80 м⁴, Mд(0)={ds['intact_ship_case']['M_d_0_tfm']:.0f} тсм)")
    ax.plot([p[0] for p in pts_dmg], [p[1] for p in pts_dmg], lw=2.0, color="#DC2626", marker="^", ms=5,
            label=f"Mд(x) — поврежд./вырез (Jк={ds['damaged_ship_case']['J_k_m4']:.2f} м⁴, Mд(0)={ds['damaged_ship_case']['M_d_0_tfm']:.0f} тсм)")

    ax.axhline(0, color="#000", lw=0.8)
    ax.axhline(-dp["M_dop"], color="#991B1B", ls=":", lw=1.2, label=f"Допускаемый момент -Mдоп = -{dp['M_dop']:.0f} тсм")
    ax.axvline(ds["x_weak_m"], color="#7C3AED", ls=":", lw=1.2)
    ax.annotate(f"Осл. сечение:\nMд={ds['damaged_ship_case']['M_d_weak_tfm']:.0f} тсм\nσ={ds['damaged_ship_case']['sigma_tp_kgcm2']:.0f} <= 1440 кгс/см²",
                xy=(ds["x_weak_m"], ds["damaged_ship_case"]["M_d_weak_tfm"]),
                xytext=(ds["x_weak_m"] - 18, -11500),
                arrowprops=dict(arrowstyle="->", color="#6D28D9"), fontsize=7.5, color="#5B21B6",
                bbox=dict(boxstyle="round,pad=0.2", fc="#F5F3FF", ec="#7C3AED"))

    ax.set_xlabel("Координата по длине дока x от миделя, м (корма слева, нос справа)")
    ax.set_ylabel("M, тсм")
    ax.set_xlim(-64, 64)
    ax.set_ylim(-21500, 1800)
    ax.legend(loc="lower right", fontsize=7.5)
    ax.grid(True, ls=":", alpha=0.4)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "03_dock_strength_diagrams.png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 4b. Figure 03b: Dock Ballasting Diagrams (20-col weight curve + 6-pontoon balance)
# ---------------------------------------------------------------------------

def plot_fig03b_ballasting(res):
    bal = res["dock_ballasting"]
    st20 = bal["stations_20"]
    mb = bal["mode_B"]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 7.6), dpi=300)

    # Panel 1: 20-column weight intensity curve (Variant II from data/ballasting.docx)
    ax1.set_title("а) Эпюра весовой нагрузки корабля В1 по 20 теоретическим столбцам (вариант II)", fontsize=9.5, fontweight="bold")
    xs = [s["x_mid_m"] for s in st20]
    qs = [s["q_i_tfm"] for s in st20]
    ax1.bar(xs, qs, width=5.1, color="#5B84C4", edgecolor="#1E3A8A", alpha=0.9)
    ax1.axvline(0, color="#DC2626", ls="--", lw=1.1, label="Мидель (10 шп.)")
    ax1.set_xlabel("Расстояние от миделя корабля, м")
    ax1.set_ylabel("Интенсивность qᵢ, тс/м")
    ax1.set_xlim(-58, 58)
    ax1.set_ylim(0, max(qs) * 1.18)
    ax1.legend(loc="upper right", fontsize=8)
    ax1.grid(True, ls=":", alpha=0.4)

    # Panel 2: Combined 6-pontoon weights + compensating ballast vs buoyancy (Mode B)
    ax2.set_title("б) Совмещённая диаграмма нагрузок и сил поддержания по 6 понтонам Дока №2 (компенсирующая балластировка)", fontsize=9.5, fontweight="bold")
    idx = np.arange(6)
    w = 0.34
    qk = np.array(bal["Q_k_ship_tf"])
    qb = np.array(mb["Q_b_tf"])
    gv = np.array(mb["gamma_V_tf"])

    ax2.bar(idx - w/2, qk, w, color="#4F78BD", edgecolor="#1E3A8A", label="Вес корабля Q_кj, тс")
    ax2.bar(idx - w/2, qb, w, bottom=qk, color="#FBBF24", edgecolor="#B45309", hatch="//", label="Компенс. балласт Q_бj, тс")
    ax2.bar(idx + w/2, gv, w, color="#A7D79C", edgecolor="#15803D", label=f"Сила поддержания γV_пj = {gv[0]:.1f} тс")

    for j in range(6):
        ax2.text(idx[j] - w/2, qk[j] / 2, f"{qk[j]:.0f}", ha="center", va="center", fontsize=8, fontweight="bold", color="white")
        if qb[j] > 1.0:
            ax2.text(idx[j] - w/2, qk[j] + qb[j] / 2, f"{qb[j]:.0f}", ha="center", va="center", fontsize=8, fontweight="bold", color="#78350F")
        ax2.text(idx[j] + w/2, gv[j] / 2, f"{gv[j]:.0f}", ha="center", va="center", fontsize=8, fontweight="bold", color="#14532D")

    ax2.set_xticks(idx)
    ax2.set_xticklabels([f"Понтон {j+1}\n(x={bal['arms_p_m'][j]:+.1f} м)" for j in range(6)], fontsize=8)
    ax2.set_ylabel("Нагрузка на понтон, тс")
    ax2.set_ylim(0, max(max(qk + qb), max(gv)) * 1.25)
    ax2.legend(loc="upper right", fontsize=8)
    ax2.grid(True, axis="y", ls=":", alpha=0.4)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "03b_dock_ballasting.png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 5. Figure 04: Dock-Ship Stability Schemes & Heel Comparison
# ---------------------------------------------------------------------------

def plot_fig04(res):
    st = res["dock_stability"]
    dp = st["dock_stab_params"]
    crit = st["critical"]
    work = st["working"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.6), dpi=300)

    # Panel A: Transverse cross-sections of Critical & Working positions
    ax1.set_title("а) Схема расчётных положений системы «док — корабль»", fontsize=9.5, fontweight="bold")
    B_d, H_p, H_d = dp["B_d"], dp["H_p"], dp["H_d"]
    # Draw dock section shifted left (Critical) and right (Working)? Better: stack or two mini-diagrams inside ax1?
    # Let's draw a clean dock cross-section showing BOTH WL_кр (T'=5.2 м) and WL_рб (T''=2.70 м) with CG and force vectors!
    dock_poly = [(-B_d/2, 0), (B_d/2, 0), (B_d/2, H_d), (B_d/2 - 2.5, H_d), (B_d/2 - 2.5, H_p),
                 (-B_d/2 + 2.5, H_p), (-B_d/2 + 2.5, H_d), (-B_d/2, H_d)]
    ax1.add_patch(Polygon(dock_poly, closed=True, fc="#E2E8F0", ec="#0F172A", lw=1.4))
    # Keelblock & Ship
    ax1.add_patch(Rectangle((-0.8, H_p), 1.6, 1.4, fc="#475569", ec="#000"))
    ship_cs = [(-6.0, H_p + 1.4 + 8.5), (-6.0, H_p + 2.4), (-5.0, H_p + 1.4), (5.0, H_p + 1.4), (6.0, H_p + 2.4), (6.0, H_p + 1.4 + 8.5)]
    ax1.add_patch(Polygon(ship_cs, closed=True, fc="#CBD5E1", ec="#0F172A", lw=1.2))
    ax1.add_patch(Rectangle((-3.5, H_p + 1.4 + 8.5), 7.0, 2.5, fc="#94A3B8", ec="#0F172A"))

    # Waterlines
    ax1.axhline(crit["T_crit_m"], color="#DC2626", ls="--", lw=1.4, label=f"WLкр (T' = {crit['T_crit_m']:.2f} м)")
    ax1.axhline(work["T_work_m"], color="#0284C7", ls="-.", lw=1.4, label=f"WLрб (T'' = {work['T_work_m']:.2f} м)")

    # Centers of gravity
    ax1.plot(0, dp["Z_G2"], "ko", ms=5)
    ax1.text(0.8, dp["Z_G2"], f"G₂ (Z={dp['Z_G2']} м)", fontsize=7.5)
    ax1.plot(0, crit["Z_Gc_crit_m"], "rs", ms=5)
    ax1.text(-1.0, crit["Z_Gc_crit_m"], f"Gc'={crit['Z_Gc_crit_m']:.2f} м", ha="right", fontsize=7.5, color="#B91C1C")
    ax1.plot(0, work["Z_Gc_work_m"], "b^", ms=5)
    ax1.text(0.8, work["Z_Gc_work_m"] + 0.3, f"Gc''={work['Z_Gc_work_m']:.2f} м", fontsize=7.5, color="#1D4ED8")
    ax1.plot(0, H_p + 1.4 + 6.0, "ko", ms=5)
    ax1.text(0.8, H_p + 1.4 + 6.0, "G₁ (корабль)", fontsize=7.5)

    # Wind arrow
    ax1.annotate("P·ΣFᵢ (ветер)", xy=(-B_d/2, 11.5), xytext=(-20.0, 11.5),
                 arrowprops=dict(arrowstyle="->", color="#DC2626", lw=2.0), fontsize=8, fontweight="bold", color="#DC2626", va="center")
    ax1.annotate("Rя.ц (стапель-палуба)", xy=(-B_d/2, H_p), xytext=(-20.0, H_p - 1.5),
                 arrowprops=dict(arrowstyle="->", color="#059669", lw=1.6), fontsize=7.5, color="#047857")

    ax1.set_xlim(-21, 18)
    ax1.set_ylim(-1.0, 17.5)
    ax1.set_xlabel("Поперечная координата, м")
    ax1.set_ylabel("Высота от ОП дока, м")
    ax1.legend(loc="upper right", fontsize=8)
    ax1.grid(True, ls=":", alpha=0.4)

    # Panel B: Bar chart of calculated heel angles vs allowable limits
    ax2.set_title("б) Сопоставление расчётных углов крена с допускаемыми", fontsize=9.5, fontweight="bold")
    labels = [
        "Крит. полож.\nСтатика (6 б.)",
        "Крит. полож.\nШквал (6 б.)",
        "Рабочее полож.\nУраган (12 б.)",
        "Рабочее (консерв.\nс Кдин=2, 12 б.)",
    ]
    vals = [crit["theta_stat_deg"], crit["theta_dyn_deg"], work["theta_work_deg"], work["theta_work_k2_deg"]]
    limits = [2.0, 3.0, 3.0, 3.0]
    x_pos = np.arange(len(labels))
    w = 0.35
    bars1 = ax2.bar(x_pos - w/2, vals, w, color="#2563EB", label="Расчётный крен θ, град")
    bars2 = ax2.bar(x_pos + w/2, limits, w, color="#FCA5A5", edgecolor="#DC2626", hatch="//", label="Допускаемый крен [θ], град")

    for b in bars1:
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 0.06, f"{b.get_height():.3f}°", ha="center", va="bottom", fontsize=8, fontweight="bold")
    for b in bars2:
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 0.06, f"{b.get_height():.1f}°", ha="center", va="bottom", fontsize=8, color="#991B1B")

    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(labels, fontsize=8)
    ax2.set_ylabel("Угол крена θ, град")
    ax2.set_ylim(0, 3.7)
    ax2.legend(loc="upper left", fontsize=8)
    ax2.grid(True, axis="y", ls=":", alpha=0.4)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "04_dock_stability_scheme.png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 6. Figure 05: Block Breakdown, Mating Measurements & Joining Schemes
# ---------------------------------------------------------------------------

def plot_fig05(res):
    tech = res["repair_technology"]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.8), dpi=300)

    # Panel A: Block split into 3 sections
    ax = axes[0]
    ax.set_title("а) Разбивка блока на 3 секции\n(L=11.0 м, масса 19.2 т)", fontsize=9, fontweight="bold")
    # Section S1 (bottom-bilge), S2 (outer side), S3 (inner wing bulkhead + platform)
    s1 = [(-2.4, 1.35), (-2.4, 0.4), (-1.8, 0.0), (0.0, 0.0), (0.0, 1.35)]
    ax.add_patch(Polygon(s1, closed=True, fc="#BFDBFE", ec="#1D4ED8", lw=1.4))
    ax.text(-1.1, 0.68, f"С-1\n({tech['sections'][0]['mass_t']} т)", ha="center", va="center", fontsize=8, fontweight="bold")
    ax.add_patch(Rectangle((-2.4, 1.40), 0.7, 2.40, fc="#BBF7D0", ec="#047857", lw=1.4))
    ax.text(-2.05, 2.60, f"С-2\n({tech['sections'][1]['mass_t']} т)", ha="center", va="center", fontsize=7.5, fontweight="bold")
    ax.add_patch(Rectangle((-1.65, 1.40), 1.65, 2.40, fc="#FDE68A", ec="#B45309", lw=1.4))
    ax.text(-0.82, 2.60, f"С-3 (2-й борт\nи платформа)\n({tech['sections'][2]['mass_t']} т)", ha="center", va="center", fontsize=7.5, fontweight="bold")
    ax.set_xlim(-3.0, 0.6)
    ax.set_ylim(-0.4, 4.3)
    ax.set_xlabel("Поперечный размер от внутр. границы, м")
    ax.set_ylabel("Высота, м")
    ax.grid(True, ls=":", alpha=0.4)

    # Panel B: Taking mating dimensions (лазерный тахеометр + шаблоны)
    ax = axes[1]
    ax.set_title("б) Схема снятия присоединительных\nразмеров кромок выреза", fontsize=9, fontweight="bold")
    # Cutout frame
    ax.add_patch(Rectangle((1.0, 1.0), 8.0, 4.0, fc="#FEF2F2", ec="#DC2626", lw=1.8, ls="--"))
    ax.text(5.0, 3.0, "Контур выреза\n(9–11 шп. ЛБ)", ha="center", va="center", fontsize=8.5, color="#991B1B", fontweight="bold")
    # Laser total station + reference plane
    ax.plot(5.0, 0.2, "k^", ms=8)
    ax.text(5.0, -0.15, "Лазерный тахеометр /\nоптическая база", ha="center", va="top", fontsize=7.5, fontweight="bold")
    for px, py in [(1.0, 1.0), (1.0, 5.0), (9.0, 1.0), (9.0, 5.0), (5.0, 5.0), (5.0, 1.0)]:
        ax.plot([5.0, px], [0.2, py], ls=":", lw=1.0, color="#2563EB")
        ax.plot(px, py, "ro", ms=4)
    ax.text(2.3, 4.4, "Контр. точки\nи шаблоны", fontsize=7.5, color="#1D4ED8")
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.8, 6.0)
    ax.set_xticks([])
    ax.set_yticks([])

    # Panel C: Joining & alignment inside Dock #2
    ax = axes[2]
    ax.set_title("в) Схема заводки и стыкования\nблока в Доке №2 (зазор 5.5 м)", fontsize=9, fontweight="bold")
    # Dock side wall + ship cross section + bogie transport
    ax.add_patch(Rectangle((0.0, 0.0), 1.5, 8.0, fc="#CBD5E1", ec="#0F172A"))
    ax.text(0.75, 4.0, "Башня\nдока\n(ЛБ)", ha="center", va="center", fontsize=7.5, fontweight="bold")
    ax.add_patch(Rectangle((1.5, 0.0), 8.5, 1.2, fc="#E2E8F0", ec="#0F172A"))
    ax.text(5.75, 0.6, "Стапель-палуба (свободный проход 5.5 м)", ha="center", va="center", fontsize=7)
    # Ship body on keelblocks
    ax.add_patch(Rectangle((7.2, 1.2), 1.0, 1.4, fc="#475569", ec="#000"))
    ax.add_patch(Rectangle((5.5, 2.6), 4.2, 5.0, fc="#E2E8F0", ec="#0F172A"))
    ax.add_patch(Rectangle((5.5, 2.6), 1.6, 2.3, fc="white", ec="#DC2626", ls="--", lw=1.2))
    # Bogie + hydraulic jacks + new block
    ax.add_patch(Rectangle((2.5, 1.5), 2.2, 0.6, fc="#FDE68A", ec="#B45309"))
    ax.plot([2.9, 4.3], [1.35, 1.35], "ko", ms=5)
    ax.add_patch(Rectangle((2.7, 2.1), 1.8, 2.2, fc="#93C5FD", ec="#1D4ED8", lw=1.3))
    ax.text(3.6, 3.2, "Блок\nна тележке\n+ домкраты", ha="center", va="center", fontsize=7, fontweight="bold")
    ax.annotate("", xy=(5.5, 3.2), xytext=(4.5, 3.2), arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=2.0))
    ax.set_xlim(-0.2, 10.0)
    ax.set_ylim(-0.2, 8.2)
    ax.set_xticks([])
    ax.set_yticks([])

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "05_block_and_fitting_schemes.png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 7. Figure 06: Repair Schedule (Gantt Chart)
# ---------------------------------------------------------------------------

def plot_fig06(res):
    sched = res["repair_technology"]["schedule"]
    fig, ax = plt.subplots(figsize=(13.0, 6.2), dpi=300)
    ax.set_title(f"Линейный график восстановления корабля В1 в Доке №2\n(всего {res['repair_technology']['total_duration_days']} докосуток, в доке — {res['repair_technology']['dock_stay_days']} сут.)",
                 fontsize=10, fontweight="bold")

    y_pos = np.arange(len(sched))[::-1]
    colors = {
        "На плаву": "#0284C7",
        "Цех (параллельно)": "#16A34A",
        "Цех": "#16A34A",
        "Док №2": "#2563EB",
    }

    for idx, item in enumerate(sched):
        y = y_pos[idx]
        c = colors.get(item["place"], "#2563EB")
        ax.barh(y, item["dur"], left=item["start"], height=0.62, color=c, edgecolor="#0F172A", alpha=0.88)
        ax.text(item["start"] + item["dur"] + 0.3, y, f"{item['dur']} сут. ({item['place']})", va="center", fontsize=7.5, color="#1E293B")

    ax.set_yticks(y_pos)
    ax.set_yticklabels([f"{s['pos']}. {s['name']}" for s in sched], fontsize=7.8)
    ax.set_xlabel("Условные докосутки")
    ax.set_xlim(0, res["repair_technology"]["total_duration_days"] + 6.5)
    ax.grid(True, axis="x", ls=":", alpha=0.5)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "06_repair_schedule.png"), dpi=300)
    plt.close(fig)


def main():
    res = load_results()
    plot_fig01(res)
    plot_fig02(res)
    plot_fig03(res)
    plot_fig03b_ballasting(res)
    plot_fig04(res)
    plot_fig05(res)
    plot_fig06(res)
    print("All engineering figures generated successfully.")


if __name__ == "__main__":
    main()
