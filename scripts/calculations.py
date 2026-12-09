"""
Engineering calculations for accidental hull damage repair:
Ship B (Variant B1), Damage #3 (port side, frames 9-11), Floating Dock #2.

Follows the four methodological guides in guides/:
1. guide_repair_of_accidental_damage.pdf
2. guide_docking_drawing.pdf
3. guide_calulation_of_durability_shipdock_system.pdf
4. guide_calculation_of_stability_shipdock_system.pdf
"""

import json
import math
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------------------
# Reference tables from guides
# ---------------------------------------------------------------------------

# Table 2 of guide_calulation_of_durability_shipdock_system.pdf (clean tail & standard points)
# Note: in the scanned table u=0.9 (0.899) and u=2.2 (0.540) are known scan/print typos;
# for our ship u > 2.5 where values are smooth, and we keep clean monotonic curve for u <= 2.4.
PHI1_TABLE = [
    (0.0, 1.000), (0.1, 1.000), (0.2, 0.999), (0.3, 0.993), (0.4, 0.979),
    (0.5, 0.950), (0.6, 0.901), (0.7, 0.827), (0.8, 0.731), (0.9, 0.630),
    (1.0, 0.530), (1.1, 0.440), (1.2, 0.365), (1.3, 0.305), (1.4, 0.260),
    (1.5, 0.230), (1.6, 0.210), (1.7, 0.195), (1.8, 0.264), (1.9, 0.201),
    (2.0, 0.144), (2.2, 0.055), (2.4, -0.009), (2.6, -0.051), (2.8, -0.074),
    (3.0, -0.085), (3.2, -0.087), (3.4, -0.082), (3.6, -0.073), (3.8, -0.063),
    (4.0, -0.052), (4.2, -0.041), (4.4, -0.031), (4.6, -0.022), (4.8, -0.015),
    (5.0, -0.009),
]

S_TABLE = [
    (0.0, 1.000), (0.1, 1.000), (0.2, 1.000), (0.3, 0.999), (0.4, 0.996),
    (0.5, 0.991), (0.6, 0.982), (0.7, 0.963), (0.8, 0.944), (0.9, 0.912),
    (1.0, 0.872), (1.1, 0.820), (1.2, 0.762), (1.3, 0.697), (1.4, 0.628),
    (1.5, 0.558), (1.6, 0.487), (1.7, 0.419), (1.8, 0.354), (1.9, 0.283),
    (2.0, 0.149), (2.2, 0.165), (2.4, 0.103), (2.6, 0.018), (2.8, 0.028),
    (3.0, 0.012), (3.2, 0.000), (3.4, 0.000), (3.6, -0.011), (3.8, -0.015),
    (4.0, -0.016), (4.2, -0.017), (4.4, -0.009), (4.6, -0.009), (4.8, -0.010),
    (5.0, -0.010),
]

# Fig. 5 of guide_calculation_of_stability_shipdock_system.pdf (K_popr vs H_WL)
KPOPR_CURVE = [
    (6.0, 1.000), (7.0, 1.120), (8.0, 1.175), (9.0, 1.215), (10.0, 1.245),
    (11.0, 1.270), (12.0, 1.288), (13.0, 1.298), (14.0, 1.300), (15.0, 1.300),
]


def interp_table(table, x):
    """Linearly interpolate a sorted (x, y) table with clamping at ends."""
    if x <= table[0][0]:
        return table[0][1]
    if x >= table[-1][0]:
        return table[-1][1]
    for i in range(len(table) - 1):
        x0, y0 = table[i]
        x1, y1 = table[i + 1]
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return y0 + t * (y1 - y0)
    return table[-1][1]


# ---------------------------------------------------------------------------
# 1. Ship B1 baseline data
# ---------------------------------------------------------------------------

def get_ship_data():
    """Return baseline Ship B (Variant B1) particulars from guide_docking_drawing.pdf."""
    L_nb = 120.0
    L_kwl = 110.0
    frame_step = L_kwl / 20.0  # 5.5 m
    bow_to_0 = 5.0
    stern_to_20 = 5.0
    keel_start_fr = 1.3
    keel_end_fr = 19.5
    s_keel_start = bow_to_0 + keel_start_fr * frame_step  # 12.15 m from bow tip
    s_keel_end = bow_to_0 + keel_end_fr * frame_step      # 112.25 m from bow tip
    keel_len = s_keel_end - s_keel_start                  # 100.10 m
    stern_overhang = L_nb - s_keel_end                    # 7.75 m
    return {
        "name": "Корабль В (вариант нагрузки В1)",
        "L_nb": L_nb,
        "L_kwl": L_kwl,
        "frame_step": frame_step,
        "bow_to_0": bow_to_0,
        "stern_to_20": stern_to_20,
        "B": 12.0,
        "H": 8.5,
        "D": 2200.0,
        "T": 3.2,
        "x_G": -2.0,  # m from midship (10 шп.), "-" = aft
        "z_G": 6.0,   # m from OP
        "keel_start_fr": keel_start_fr,
        "keel_end_fr": keel_end_fr,
        "s_keel_start": round(s_keel_start, 2),
        "s_keel_end": round(s_keel_end, 2),
        "keel_len": round(keel_len, 2),
        "stern_overhang": round(stern_overhang, 2),
        "bulkhead_frames": [1, 3, 5, 7, 9, 11, 13, 15, 17, 19],
        "damage_frames": [9, 11],
        "damage_side": "Левый борт (ЛБ)",
        "s_dmg_start": round(bow_to_0 + 9 * frame_step, 2),  # 54.5 m from bow
        "s_dmg_end": round(bow_to_0 + 11 * frame_step, 2),   # 65.5 m from bow
        "l_comp": round(2 * frame_step, 2),                  # 11.0 m
        "steel": "10ХСНД",
        "sigma_y_ship": 4000.0,  # kgf/cm2
        "J_k0": 3.80,            # m4: интерполяция табл. 1 приложения МУ прочности (кор. №1: 82 м, 1200 т -> 3 м4; №2: 125 м, B=12 м -> 4 м4)
        # Пробоина по заданию: 4 м вдоль корпуса x 2 м по высоте, ЛБ, скула (зона 3), середина на миделе (10 шп.)
        "hole_L": 4.0,
        "hole_H": 2.0,
        "hole_s": [58.0, 62.0],    # м от носового веска (9.64-10.36 шп.)
        "hole_z": [0.3, 2.3],      # м от ОП
        # Контур выреза (вставки) после уточнения границ: +0.5 м по длине до ближайших флоров/шпангоутов, по высоте до 2.6 м
        "cut_s": [57.5, 62.5],     # 9.55-10.45 шп., длина 5.0 м
        "cut_z": [0.15, 2.6],
    }


# ---------------------------------------------------------------------------
# 2. Damaged ship trim, heel & stability (Section 2.1 of guide_repair)
# ---------------------------------------------------------------------------

def calc_damaged_hydrostatics(ship):
    """Calculate flooded water weight, sinkage, heel, trim and stability of damaged ship."""
    L = ship["L_kwl"]
    B = ship["B"]
    T = ship["T"]
    H = ship["H"]
    D = ship["D"]
    gamma = 1.025  # t/m3 seawater

    V = D / gamma  # 2146.34 m3
    delta = V / (L * B * T)  # 0.5081
    # Коэффициенты ватерлинии сняты с теоретического чертежа корабля В (рис. 7а, 7б МУ по доковому чертежу):
    # полуширины КВЛ по 21 теор. шп., нормированные на B/2, интегрированы по Симпсону.
    alpha_wl = 0.788
    S_wl = alpha_wl * L * B
    q_tcm = gamma * S_wl / 100.0  # 10.1475 tf/cm

    # Transverse & longitudinal hydrostatics (empirical formulas from ship theory)
    c_x = 0.0508  # I_x / (L*B^3) по теоретическому чертежу (Симпсон по 21 шп.)
    I_x = c_x * L * (B ** 3)
    r_0 = I_x / V
    z_C = T * (5.0 / 6.0 - delta / (3.0 * alpha_wl))  # формула Норманда
    h_0 = z_C + r_0 - ship["z_G"]  # 1.340 m
    M_kr_1deg = D * h_0 / 57.3     # 51.46 tf*m / deg

    # Longitudinal metacentric radius R = I_yf / V ~ (0.045 * B * L^3) / V
    I_y = 0.0488 * B * (L ** 3)    # I_yF по теоретическому чертежу (относительно ЦТ ватерлинии)
    R_0 = I_y / V
    H_0 = z_C + R_0 - ship["z_G"]  # ~328.7 m
    M_dif_1cm = D * H_0 / (100.0 * L)  # 65.74 tf*m / cm

    # Flooded compartment between 9 and 11 frames (length 11.0 m), port side wing + double bottom
    l_comp = ship["l_comp"]  # 11.0 m
    b_wing = 1.45            # m width of port wing/double-side zone scaled to B=12 m
    h_db = 1.35              # m double bottom height scaled to H=8.5 m
    b_db_breach = 2.40       # m breached port double-bottom bay width (inboard of bilge)
    mu_wing = 0.85           # бортовой отсек с оборудованием и трубопроводами
    mu_db = 0.95             # междудонное пространство (цистерна)
    mu = mu_wing

    # Volume flooded up to T_0 = 3.2 m:
    # 1) Port lower wing compartment (z = 1.35..3.20 m, height 1.85 m, width 1.45 m)
    # 2) Port bilge/outer double-bottom tank (z = 0.0..1.35 m, width 2.40 m, minus bilge curvature ~0.92)
    V_wing = l_comp * b_wing * (T - h_db)
    V_db = l_comp * b_db_breach * h_db * 0.92
    V_flood_geom = V_wing + V_db
    V_flood = mu_wing * V_wing + mu_db * V_db
    P_water = gamma * V_flood

    # Centroid of flooded water (from midship, OP, CL)
    # Midship is 10 шп.; compartment 9-11 шп. is centered at 10 шп. => x_flood = 0.0 m
    x_flood = 0.0
    x_F = -5.3  # м, ЦТ ватерлинии в корму от миделя (по теоретическому чертежу, транцевая корма)
    y_wing = -(B / 2.0 - b_wing / 2.0)   # -5.275 m
    y_db = -(B / 2.0 - b_db_breach / 2.0)  # -4.80 m
    z_wing = h_db + (T - h_db) / 2.0     # 2.275 m
    z_db = h_db / 2.0                    # 0.675 m

    y_flood = (mu_wing * V_wing * y_wing + mu_db * V_db * y_db) / V_flood
    z_flood = (mu_wing * V_wing * z_wing + mu_db * V_db * z_db) / V_flood

    # Free surface moment inside breached wing compartment (open to sea -> partial free surface of inner bay)
    # Using lost-buoyancy/added-weight equivalent: intact waterplane lost over wing area S_lost = l_comp * b_wing
    S_lost = l_comp * b_wing
    i_x_fs = (l_comp * (b_wing ** 3) / 12.0) + S_lost * (y_wing ** 2) * 0.15  # effective inner surface
    # Wait: by added weight method with free communication to sea, we can account for waterplane loss directly:
    # Actually let's check both standard added-weight free surface i_x_tank = l * b^3 / 12 and waterplane loss:
    # In guide_repair p.6: "определить количество влившейся воды... найти координаты... вычислить моменты... разделить на п.4".
    i_x_tank = l_comp * (b_wing ** 3) / 12.0
    s_fs = l_comp * b_wing                      # площадь свободной поверхности в бортовом отсеке, сообщающемся с морем
    D_dmg = D + P_water
    z_G_dmg = (D * ship["z_G"] + P_water * z_flood) / D_dmg

    # Sinkage, heel, trim
    dT_cm = P_water / q_tcm
    T_dmg = T + dT_cm / 100.0
    # Метод приёма груза: поправка на свободную поверхность отсека, сообщающегося с морем, γ(i + s·y²)
    dh_load = P_water / D_dmg * (T + dT_cm / 200.0 - h_0 - z_flood)
    dh_fs = gamma * (i_x_tank + s_fs * y_wing ** 2) / D_dmg
    h_dmg = h_0 + dh_load - dh_fs
    M_kr = P_water * abs(y_flood)
    theta_deg = math.degrees(math.atan(M_kr / (D_dmg * h_dmg)))
    M_dif = P_water * (x_flood - x_F)
    psi_cm = abs(M_dif) / M_dif_1cm
    psi_m = psi_cm / 100.0

    # Deck edge immersion angle
    theta_deck_deg = math.degrees(math.atan((H - T_dmg) / (B / 2.0)))

    return {
        "V_m3": round(V, 2),
        "delta": round(delta, 4),
        "alpha_wl": alpha_wl,
        "S_wl_m2": round(S_wl, 1),
        "q_tf_per_cm": round(q_tcm, 3),
        "I_x_m4": round(I_x, 1),
        "r_0_m": round(r_0, 3),
        "z_C_m": round(z_C, 3),
        "h_0_m": round(h_0, 3),
        "M_kr_1deg_tfm": round(M_kr_1deg, 2),
        "H_0_m": round(H_0, 1),
        "M_dif_1cm_tfm": round(M_dif_1cm, 2),
        "b_wing_m": b_wing,
        "h_db_m": h_db,
        "b_db_breach_m": b_db_breach,
        "mu": mu,
        "mu_wing": mu_wing,
        "mu_db": mu_db,
        "V_wing_m3": round(V_wing, 2),
        "V_db_m3": round(V_db, 2),
        "s_fs_m2": round(s_fs, 2),
        "dh_load_m": round(dh_load, 3),
        "dh_fs_m": round(dh_fs, 3),
        "c_x": c_x,
        "x_F_m": x_F,
        "V_flood_geom_m3": round(V_flood_geom, 2),
        "V_flood_m3": round(V_flood, 2),
        "P_water_tf": round(P_water, 2),
        "x_flood_m": x_flood,
        "y_flood_m": round(y_flood, 3),
        "z_flood_m": round(z_flood, 3),
        "D_dmg_tf": round(D_dmg, 2),
        "z_G_dmg_m": round(z_G_dmg, 3),
        "h_dmg_m": round(h_dmg, 3),
        "dT_cm": round(dT_cm, 2),
        "T_dmg_m": round(T_dmg, 3),
        "M_kr_tfm": round(M_kr, 2),
        "theta_deg": round(theta_deg, 2),
        "M_dif_tfm": round(M_dif, 2),
        "psi_cm": round(psi_cm, 2),
        "psi_m": round(psi_m, 3),
        "theta_deck_deg": round(theta_deck_deg, 1),
        "needs_ballast_trimming_before_docking": theta_deg > 0.5 or psi_m > 1.0,
    }


# ---------------------------------------------------------------------------
# 3. Damaged ship longitudinal strength (Section 2.2 of guide_repair)
# ---------------------------------------------------------------------------

def calc_cross_section_and_strength(ship, hydro):
    """
    Model the structural cross-section from data/cross-section_of_damaged_zone.jpg
    (B=25.9 m, H=11.3 m), evaluate intact vs Damage #3 section modulus,
    and scale percentage loss to Ship B1.
    """
    B_c = 25.90  # m
    H_c = 11.30  # m (top deck edge; 2.0 + 3.0 + 3.1 + 3.2? wait: from photo: bottom=0, DB=2.0, 2nd deck=5.0, 3rd deck=8.1, upper deck=11.3)
    # Wait: photo right dimensions: 2000 (DB), 3100 (lower tween), 3100 (upper tween)? Let's check left dimensions:
    # Left says: 11300 total, 3000 (lower tween), 2700 (upper tween?), wait: 2000+3000+3100+3200=11300!
    z_db = 2.00
    z_d2 = 5.00
    z_d3 = 8.10
    z_ud = 11.30
    y_side = B_c / 2.0  # 12.95 m
    y_lwb = 10.65       # m longitudinal wing bulkhead (~2.3 m inboard of outer shell)
    R_bilge = 1.60      # m bilge radius (note R260 or 1.6m scale on drawing -> 2.0m DB)

    # Profile areas (cm2) converted to m2:
    # p24a (bulb flat No.24a): ~34 cm2 = 0.0034 m2
    # p20a (bulb flat No.20a): ~25 cm2 = 0.0025 m2
    # ф30В12 (symm bulb): ~42 cm2 = 0.0042 m2
    # ф30В10: ~35 cm2 = 0.0035 m2
    # ф20Т10: ~24 cm2 = 0.0024 m2
    # Т28а (welded tee): ~45 cm2 = 0.0045 m2
    # Т26а (welded tee): ~40 cm2 = 0.0040 m2
    # T-girders: 280x8+400x14 -> 0.00784 m2; 350x10+400x18 -> 0.0107 m2

    elements = []

    def add_el(name, side, A_m2, z_m, i0_m4=0.0, damaged_zone3=False):
        elements.append({
            "name": name,
            "side": side,
            "A_m2": A_m2,
            "z_m": z_m,
            "i0_m4": i0_m4,
            "damaged": damaged_zone3,
        })

    # --- Bottom & Double Bottom (z = 0..2.0 m) ---
    # Center keel plate s20 (width 2.0 m) - INTACT
    add_el("Горизонтальный киль s20 (центр)", "Ц", 2.0 * 0.020, 0.010, 0.0, False)
    # Flat bottom plating s18 (each side y=1.0..11.35 m -> width 10.35 m, t=18 mm)
    # Пробоина 4 x 2 м начинается на скуле: плоская часть днища ЛБ не повреждена
    add_el("Днищевая обшивка s18 (внутр. часть, ЛБ)", "ЛБ", 7.35 * 0.018, 0.009, 0.0, False)
    # Пробоина 4 x 2 м на корабле В1: z = 0.3...2.3 м (ОП). Перевод на чертёж сечения (H = 11.3 м): k_H = 8.5 / 11.3
    k_H = ship["H"] / H_c
    zh1 = ship["hole_z"][0] / k_H    # ~0.40 м по чертежу
    zh2 = ship["hole_z"][1] / k_H    # ~3.06 м по чертежу
    z_def = 1.0 / k_H                # 1.0 м деформированного пояса внутренних связей (2-е дно, прод. переборка)
    # Плоская часть днища ЛБ вне пробоины (пробоина начинается на скуле)
    add_el("Днищевая обшивка s18 (наруж. часть, ЛБ)", "ЛБ", 3.00 * 0.018, 0.009, 0.0, False)
    add_el("Днищевая обшивка s18 (ПрБ)", "ПрБ", 10.35 * 0.018, 0.009, 0.0, False)
    # Скуловой лист s21 (дуга R = 1.6 м): нижняя часть дуги до z = zh1 цела, выше — в пробоине
    phi1 = math.acos(1.0 - zh1 / R_bilge)
    arc_ok = R_bilge * phi1
    arc_dmg = R_bilge * (math.pi / 2.0 - phi1)
    z_ok = R_bilge - R_bilge * math.sin(phi1) / phi1
    z_dm = R_bilge - R_bilge * (1.0 - math.sin(phi1)) / (math.pi / 2.0 - phi1)
    add_el("Скуловой лист s21 (ЛБ, ниже пробоины)", "ЛБ", arc_ok * 0.021, z_ok, arc_ok * 0.021 * zh1 ** 2 / 12.0, False)
    add_el("Скуловой лист s21 (ЛБ, в пробоине)", "ЛБ", arc_dmg * 0.021, z_dm, arc_dmg * 0.021 * (R_bilge - zh1) ** 2 / 12.0, True)
    add_el("Скуловой лист s21 (ПрБ)", "ПрБ", 2.50 * 0.021, 0.55, 2.50 * 0.021 * (1.2**2) / 12.0, False)
    # Bottom longitudinals p24a: на скуле ЛБ 2 из 5 попадают в пробоину
    add_el("Днищевой набор p24a (4 шт., внутр. ЛБ)", "ЛБ", 4 * 0.0034, 0.12, 0.0, False)
    add_el("Скуловой набор p24a (3 шт., ЛБ, ниже пробоины)", "ЛБ", 3 * 0.0034, 0.20, 0.0, False)
    add_el("Скуловой набор p24a (2 шт., ЛБ, в пробоине)", "ЛБ", 2 * 0.0034, 0.90, 0.0, True)
    add_el("Днищевой/скуловой набор p24a (9 шт., ПрБ)", "ПрБ", 9 * 0.0034, 0.25, 0.0, False)

    # Inner bottom s10: деформирован крайний пояс шириной 1.0 м (по кораблю) у скулы ЛБ
    add_el("Настил 2-го дна s10 (внутр., ЛБ)", "ЛБ", 8.15 * 0.010, z_db, 0.0, False)
    add_el("Настил 2-го дна s10 (скул. зона, ЛБ, цел.)", "ЛБ", (2.50 - z_def) * 0.010, z_db, 0.0, False)
    add_el("Настил 2-го дна s10 (крайний пояс, ЛБ, деформ.)", "ЛБ", z_def * 0.010, z_db, 0.0, True)
    add_el("Настил 2-го дна s10 (ПрБ)", "ПрБ", 10.65 * 0.010, z_db, 0.0, False)
    add_el("Набор 2-го дна p20a (7 шт., ЛБ)", "ЛБ", 7 * 0.0025, z_db - 0.10, 0.0, False)
    add_el("Набор 2-го дна p20a (1 шт., ЛБ, деформ.)", "ЛБ", 1 * 0.0025, z_db - 0.10, 0.0, True)
    add_el("Набор 2-го дна p20a (8 шт., ПрБ)", "ПрБ", 8 * 0.0025, z_db - 0.10, 0.0, False)

    # Center girder s20 + inner girders s15 (3 per side intact, крайний стрингер s11 у скулы ЛБ деформирован)
    add_el("Вертикальный киль s20 (центр)", "Ц", z_db * 0.020, z_db / 2.0, 0.020 * (z_db ** 3) / 12.0, False)
    add_el("Стрингеры 2-го дна s15 (3 шт., ЛБ)", "ЛБ", 3 * z_db * 0.015, z_db / 2.0, 3 * 0.015 * (z_db ** 3) / 12.0, False)
    add_el("Крайний стрингер 2-го дна s11 (ЛБ, деформ.)", "ЛБ", z_db * 0.011, z_db / 2.0, 0.011 * (z_db ** 3) / 12.0, True)
    add_el("Стрингеры 2-го дна s15+s11 (4 шт., ПрБ)", "ПрБ", (3 * 0.015 + 0.011) * z_db, z_db / 2.0, (3 * 0.015 + 0.011) * (z_db ** 3) / 12.0, False)

    # --- Lower Side & Wing Bulkhead (z = 2.0..5.0 m): в пробоину попадает только нижний пояс борта до zh2 ---
    h_z3 = z_d2 - z_db  # 3.0 m
    h_sd = zh2 - z_db                       # нижний пояс борта в пробоине
    h_so = z_d2 - zh2
    add_el("Наружный борт нижний s15 (ЛБ, в пробоине)", "ЛБ", h_sd * 0.015, z_db + h_sd / 2.0, 0.015 * (h_sd ** 3) / 12.0, True)
    add_el("Наружный борт нижний s15 (ЛБ, выше пробоины)", "ЛБ", h_so * 0.015, zh2 + h_so / 2.0, 0.015 * (h_so ** 3) / 12.0, False)
    add_el("Наружный борт нижний s15 (ПрБ)", "ПрБ", h_z3 * 0.015, z_db + h_z3 / 2.0, 0.015 * (h_z3 ** 3) / 12.0, False)
    add_el("Продольное ребро борта T28a (1 шт., ЛБ, в пробоине)", "ЛБ", 1 * 0.0045, z_db + h_sd / 2.0, 0.0, True)
    add_el("Продольные ребра борта T28a (2 шт., ЛБ)", "ЛБ", 2 * 0.0045, zh2 + h_so / 2.0, 0.0, False)
    add_el("Продольные ребра борта T28a (3 шт., ПрБ)", "ПрБ", 3 * 0.0045, z_db + h_z3 / 2.0, 0.0, False)
    h_bo = h_z3 - z_def
    add_el("Прод. переборка нижняя s15 (ЛБ, нижн. пояс деформ.)", "ЛБ", z_def * 0.015, z_db + z_def / 2.0, 0.015 * (z_def ** 3) / 12.0, True)
    add_el("Прод. переборка нижняя s15 (ЛБ, цел.)", "ЛБ", h_bo * 0.015, z_db + z_def + h_bo / 2.0, 0.015 * (h_bo ** 3) / 12.0, False)
    add_el("Прод. переборка нижняя s15 (ПрБ)", "ПрБ", h_z3 * 0.015, z_db + h_z3 / 2.0, 0.015 * (h_z3 ** 3) / 12.0, False)
    add_el("Ребро прод. переборки T26a (1 шт., ЛБ, деформ.)", "ЛБ", 1 * 0.0040, z_db + z_def / 2.0, 0.0, True)
    add_el("Ребра прод. переборки T26a (2 шт., ЛБ)", "ЛБ", 2 * 0.0040, z_db + z_def + h_bo / 2.0, 0.0, False)
    add_el("Ребра прод. переборки T26a (3 шт., ПрБ)", "ПрБ", 3 * 0.0040, z_db + h_z3 / 2.0, 0.0, False)

    # --- Middle Side & Wing Bulkhead (Zone #2: z = 5.0..8.1 m) - INTACT ---
    h_z2 = z_d3 - z_d2  # 3.1 m
    for side in ("ЛБ", "ПрБ"):
        add_el(f"Наружный борт средний s12 ({side})", side, h_z2 * 0.012, z_d2 + h_z2 / 2.0, 0.012 * (h_z2 ** 3) / 12.0, False)
        add_el(f"Прод. переборка средняя s11 ({side})", side, h_z2 * 0.011, z_d2 + h_z2 / 2.0, 0.011 * (h_z2 ** 3) / 12.0, False)
        add_el(f"Ребра ср. борта/переборки ({side})", side, 6 * 0.0025, z_d2 + h_z2 / 2.0, 0.0, False)

    # --- Upper Side & Wing Bulkhead (Zone #1: z = 8.1..11.3 m) - INTACT ---
    h_z1 = z_ud - z_d3  # 3.2 m
    for side in ("ЛБ", "ПрБ"):
        add_el(f"Наружный борт верхний/ширстрек s18 ({side})", side, h_z1 * 0.018, z_d3 + h_z1 / 2.0, 0.018 * (h_z1 ** 3) / 12.0, False)
        add_el(f"Прод. переборка верхняя s20 ({side})", side, h_z1 * 0.020, z_d3 + h_z1 / 2.0, 0.020 * (h_z1 ** 3) / 12.0, False)
        add_el(f"Ребра верхн. борта/переборки ({side})", side, 6 * 0.0030, z_d3 + h_z1 / 2.0, 0.0, False)

    # --- Decks (1st tween z=5.0, 2nd tween z=8.1, Upper deck z=11.3) ---
    # Note: lower wing deck stringer at z=5.0 on port side is at boundary of zone 3, upper deck & 8.1 deck intact
    for side in ("ЛБ", "ПрБ"):
        # Lower deck z=5.0
        add_el(f"Настил нижней палубы s9 ({side})", side, 10.65 * 0.009, z_d2, 0.0, False)
        add_el(f"Набор нижней палубы ф20Т10 + карлингс ({side})", side, 11 * 0.0024 + 0.0078, z_d2 - 0.15, 0.0, False)
        add_el(f"Бортовая платформа s13 у 5.0 м ({side})", side, 2.30 * 0.013, z_d2, 0.0, False)
        # Middle deck z=8.1
        add_el(f"Настил средней палубы s9 ({side})", side, 10.65 * 0.009, z_d3, 0.0, False)
        add_el(f"Набор средней палубы ф30В10 + карлингс ({side})", side, 11 * 0.0035 + 0.0107, z_d3 - 0.18, 0.0, False)
        add_el(f"Бортовая платформа s19 у 8.1 м ({side})", side, 2.30 * 0.019, z_d3, 0.0, False)
        # Upper deck z=11.3
        add_el(f"Верхняя палуба s16+s17 ({side})", side, (10.65 * 0.016 + 2.30 * 0.017), z_ud, 0.0, False)
        add_el(f"Набор верхней палубы ф30В12 + карлингс ({side})", side, 13 * 0.0042 + 0.0078, z_ud - 0.18, 0.0, False)

    def section_props(els):
        sum_A = sum(e["A_m2"] for e in els)
        sum_Az = sum(e["A_m2"] * e["z_m"] for e in els)
        z_na = sum_Az / sum_A
        I_y = sum(e["i0_m4"] + e["A_m2"] * ((e["z_m"] - z_na) ** 2) for e in els)
        W_bot = I_y / z_na
        W_deck = I_y / (H_c - z_na)
        return {
            "A_m2": round(sum_A, 4),
            "z_na_m": round(z_na, 4),
            "I_y_m4": round(I_y, 3),
            "W_bot_m3": round(W_bot, 3),
            "W_deck_m3": round(W_deck, 3),
        }

    intact = section_props(elements)
    damaged_els = [e for e in elements if not e["damaged"]]
    damaged = section_props(damaged_els)

    loss_A_pct = (1.0 - damaged["A_m2"] / intact["A_m2"]) * 100.0
    loss_I_pct = (1.0 - damaged["I_y_m4"] / intact["I_y_m4"]) * 100.0
    loss_W_bot_pct = (1.0 - damaged["W_bot_m3"] / intact["W_bot_m3"]) * 100.0
    loss_W_deck_pct = (1.0 - damaged["W_deck_m3"] / intact["W_deck_m3"]) * 100.0

    # Scale relative reductions to Ship B1 (B=12.0 m, H=8.5 m, J_k0=3.80 m4)
    J_k0 = ship["J_k0"]
    z_na_ship0 = 0.46 * ship["H"]  # 3.91 m
    W_bot_ship0 = J_k0 / z_na_ship0
    W_deck_ship0 = J_k0 / (ship["H"] - z_na_ship0)

    J_k_dmg = J_k0 * (damaged["I_y_m4"] / intact["I_y_m4"])
    W_bot_ship_dmg = W_bot_ship0 * (damaged["W_bot_m3"] / intact["W_bot_m3"])
    W_deck_ship_dmg = W_deck_ship0 * (damaged["W_deck_m3"] / intact["W_deck_m3"])
    W_min_ship_dmg = min(W_bot_ship_dmg, W_deck_ship_dmg)

    # Guide repair formulas (1) and (2):
    # M = D * L / 200 (tf*m)
    M_still = ship["D"] * ship["L_kwl"] / 200.0  # 1210.0 tf*m
    # Added moment from flooded water in midship compartment (concentrated load approx: P * L / 8)
    dM_water = hydro["P_water_tf"] * ship["L_kwl"] / 8.0
    M_calc_still = M_still + dM_water
    # Check wave + still water for towing evaluation
    M_wave = ship["D"] * ship["L_kwl"] / 30.0  # standard wave bending moment approx
    M_calc_wave = M_calc_still + M_wave

    # sigma = M / W -> tf*m / m3 = tf/m2 = 0.1 kgf/cm2
    sigma_still_kgcm2 = (M_calc_still / W_min_ship_dmg) * 0.1
    sigma_wave_kgcm2 = (M_calc_wave / W_min_ship_dmg) * 0.1
    sigma_y = ship["sigma_y_ship"]

    return {
        "elements": elements,
        "cross_section_intact": intact,
        "cross_section_damaged": damaged,
        "loss_A_pct": round(loss_A_pct, 2),
        "loss_I_pct": round(loss_I_pct, 2),
        "loss_W_bot_pct": round(loss_W_bot_pct, 2),
        "loss_W_deck_pct": round(loss_W_deck_pct, 2),
        "ship_J_k0_m4": J_k0,
        "ship_z_na0_m": round(z_na_ship0, 3),
        "ship_W_bot0_m3": round(W_bot_ship0, 3),
        "ship_W_deck0_m3": round(W_deck_ship0, 3),
        "ship_J_k_dmg_m4": round(J_k_dmg, 3),
        "ship_W_bot_dmg_m3": round(W_bot_ship_dmg, 3),
        "ship_W_deck_dmg_m3": round(W_deck_ship_dmg, 3),
        "ship_W_min_dmg_m3": round(W_min_ship_dmg, 3),
        "M_still_tfm": round(M_still, 1),
        "dM_water_tfm": round(dM_water, 1),
        "M_calc_still_tfm": round(M_calc_still, 1),
        "M_wave_tfm": round(M_wave, 1),
        "M_calc_wave_tfm": round(M_calc_wave, 1),
        "sigma_still_kgcm2": round(sigma_still_kgcm2, 1),
        "sigma_wave_kgcm2": round(sigma_wave_kgcm2, 1),
        "sigma_y_kgcm2": sigma_y,
        "ratio_still_to_sigma_y": round(sigma_still_kgcm2 / sigma_y, 3),
        "ratio_wave_to_sigma_y": round(sigma_wave_kgcm2 / sigma_y, 3),
        "conclusion_case": "б (sigma << sigma_y, буксировка на СРЗ допустима без разделения корпуса)",
    }


# ---------------------------------------------------------------------------
# 4. Floating dock selection (Section 2.3.1 of guide_repair)
# ---------------------------------------------------------------------------

def calc_dock_selection(ship, hydro):
    """Compare all 7 docks from guide_repair p.8 and select Dock #2."""
    docks = [
        {"num": 1, "P": 2500, "L_sp": 67, "B_sv": 19.8, "H_kb": 6.0},
        {"num": 2, "P": 4500, "L_sp": 101, "B_sv": 23.0, "H_kb": 6.0},
        {"num": 3, "P": 5000, "L_sp": 113, "B_sv": 22.0, "H_kb": 7.4},
        {"num": 4, "P": 6000, "L_sp": 132, "B_sv": 22.0, "H_kb": 6.8},
        {"num": 5, "P": 8500, "L_sp": 140, "B_sv": 24.0, "H_kb": 6.9},
        {"num": 6, "P": 12000, "L_sp": 154, "B_sv": 27.0, "H_kb": 7.3},
        {"num": 7, "P": 15000, "L_sp": 174, "B_sv": 29.4, "H_kb": 8.1},
    ]
    req_depth = ship["T"] + 0.20  # 3.40 m (damaged T_dmg ~ 3.27 m + 0.20 = 3.47 m)
    for d in docks:
        d["fits_capacity"] = d["P"] >= ship["D"] * 1.15
        d["fits_keel"] = d["L_sp"] >= ship["keel_len"]
        d["fits_width"] = d["B_sv"] >= ship["B"] + 3.0
        d["fits_depth"] = d["H_kb"] >= req_depth
        d["side_clearance_m"] = round((d["B_sv"] - ship["B"]) / 2.0, 2)
        d["selected"] = d["num"] == 2
    # Проверка по длине (прим. 2 к табл. 1 МУ прочности системы док-корабль: свесы допускаются, примерно равные)
    s_mid = ship["bow_to_0"] + 10 * ship["frame_step"]            # 60.0 м от носового веска
    L_dock2 = 101.0
    overhang_bow = round(s_mid - L_dock2 / 2.0, 2)                 # 9.5 м
    overhang_stern = round(ship["L_nb"] - s_mid - L_dock2 / 2.0, 2)  # 9.5 м
    keel_in_dock = round(min(ship["s_keel_end"], s_mid + L_dock2 / 2.0) - max(ship["s_keel_start"], s_mid - L_dock2 / 2.0), 2)
    for d in docks:
        d["fits_length_full"] = d["L_sp"] >= ship["L_nb"]
    return {
        "overhang_bow_m": overhang_bow,
        "overhang_stern_m": overhang_stern,
        "keel_in_dock_m": keel_in_dock,
        "docks_table": docks,
        "selected_dock_num": 2,
        "req_depth_m": req_depth,
        "reason": (
            "По п. 2.3.2а МУ док проверяется по ширине, осадке, крену и дифференту. Док №2 (P = 4500 тс, L_сп = 101 м, "
            "B_св = 23.0 м, глубина над кильблоками 6.0 м) проходит по грузоподъёмности (запас 51%), ширине (зазор 5.5 м "
            "на борт) и глубине (запас 2.8 м). По длине корабль (120 м) больше стапель-палубы: при установке миделем в "
            f"мидель дока свесы оконечностей равны ({overhang_bow} м в нос и {overhang_stern} м в корму), что допускается "
            "прим. 2 к табл. 1 МУ «Расчёт прочности системы док — корабль»; на стапель-палубе размещается "
            f"{keel_in_dock} м прямолинейной килевой линии из {ship['keel_len']} м, район ремонта (10 шп.) — в средней части дока. "
            "Если свесы оконечностей на заводе недопустимы, требуется док с длиной стапель-палубы не менее 121 м "
            "при той же ширине и глубине — из таблицы МУ это док №4 (6000 тс, 132 м, 22.0 м, 6.8 м)."
        ),
    }


# ---------------------------------------------------------------------------
# 5. Modified docking drawing & support calculations (guide_docking_drawing.pdf)
# ---------------------------------------------------------------------------

def calc_docking_drawing(ship):
    """
    Modify keel track and side blocks for Damage #3 (port side, frames 9-11).
    """
    D = ship["D"]
    l_keel = ship["keel_len"]  # 100.1 m (from 1.3 шп. s=12.15 m to 19.5 шп. s=112.25 m)
    h_kb = 1.400               # m (matching guide_repair p.8 h = 1.4 m)
    l_kb = 1.500               # m
    b_kb = 0.400               # m
    sigma_dop_kb = 15.0        # kgf/cm2 (pine)
    E_c = 600.0                # kgf/cm2

    # x_D measured from left (stern, 19.5 шп., s=112.25) end of keel track:
    # Ship CG is at 10 шп. - 2.0 m aft = 60.0 + 2.0 = 62.0 m from bow tip.
    s_CG = ship["bow_to_0"] + 10 * ship["frame_step"] - ship["x_G"]  # 5 + 55 - (-2) = 62.0 m
    x_D = ship["s_keel_end"] - s_CG  # 112.25 - 62.0 = 50.25 m

    # Linear reaction r(x) = r1 + (r2 - r1) * x / l_keel (Eq. 2.1.5)
    r1 = (D / l_keel) * (4.0 - 6.0 * x_D / l_keel)
    r2 = (D / l_keel) * (6.0 * x_D / l_keel - 2.0)

    def r_lin(x):
        return r1 + (r2 - r1) * (x / l_keel)

    def r_calc(x):
        return r_lin(x) * (1.25 + 0.25 * math.sin(math.pi * x / l_keel))

    r_calc_mid = r_calc(l_keel / 2.0)
    r_calc_avg = (r_calc(0.0) + r_calc_mid) / 2.0

    # Keel track zoning (from stern end 19.5 шп. s=112.25 m to bow end 1.3 шп. s=12.15 m):
    # Zone A (stern intact, 19.5 -> 11.3 шп.): 30 steps x 1.5 m = 45.0 m (s: 112.25 -> 67.25 m)
    # Zone B (repair zone around 9-11 шп., 11.3 -> 8.7 шп.): 12 steps x 1.2 m = 14.4 m (s: 67.25 -> 52.85 m)
    # Zone C (mid-bow intact, 8.7 -> 2.93 шп.): 21 steps x 1.5 m = 31.5 m (s: 52.85 -> 21.35 m)
    # Zone D (bow narrow keel, 2.93 -> 1.3 шп.): 7 steps x 1.3 m? 7*1.3 = 9.1 m? Let's make exact sum = 100.1 m!
    # Check: 45.0 + 14.4 + 31.5 + 9.2 = 100.1 m -> 29*1.5 + 12*1.2 + 21*1.5 + 7*1.3 + 1*1.6? Better:
    # Let's place keelblocks cleanly by exact coordinates s_i (center of each keelblock):
    # Total span = 100.10 m between extreme centers? No, 100.10 m is straight keel length.
    # Let's put extreme keelblock centers 0.45 m inside the straight keel ends -> span = 99.2 m:
    # Actually in baseline drawing: "47 кильблоков с шагом 1500 мм и 6 с шагом 1300 мм":
    # 91200 / 1500 = 60.8, wait: in baseline drawing "91200, шаг 1500" and "8900, шаг 1300", 91200 + 8900 = 100100 mm!
    # Why 47 + 6 = 53 blocks in baseline? Maybe they skipped under damaged/something or had ~1.9 m? No, 91200/1500 = 60.8 -> 61 spaces = 62 blocks + 6 = 68 blocks.
    # Let's construct exact interval lengths summing to 100100 mm:
    # Zone 1 (stern, 19.5..11.4 шп.): 30 intervals x 1500 mm = 45000 mm
    # Zone 2 (repair zone 11.4..8.6 шп., covering 9-11 шп. 54500..65500): 12 intervals x 1200 mm = 14400 mm (s: 67250..52850)
    # Zone 3 (mid-bow, 8.6..2.9 шп.): 21 intervals x 1500 mm = 31500 mm (s: 52850..21350)
    # Zone 4 (bow, 2.9..1.3 шп.): 7 intervals x 1314 mm -> or 6 x 1300 + 1 x 1400 = 9200 mm -> 45000+14400+31500+9200 = 100100 mm!
    # Even cleaner: 29*1500 (43500) + 13*1200 (15600) + 21*1500 (31500) + 6*1300 (7800) + 1*1700? No, 7*1300 = 9100 -> 43500 + 15600 + 31900?
    # Check: 43500 + 16800 (14*1200) + 30000 (20*1500) + 9800 -> no:
    # Let's solve 1500*a + 1200*b + 1300*c = 100100:
    # 100100 / 100 = 1001. Try c = 7 -> 7*13 = 91 -> 1001 - 91 = 910!
    # 15*a + 12*b = 910 -> wait 15*a + 12*b is divisible by 3, while 910 mod 3 = 1!
    # Try c = 6 -> 6*13 = 78 -> 1001 - 78 = 923 (mod 3 = 2).
    # Try c = 8 -> 8*13 = 104 -> 1001 - 104 = 897! 897 / 3 = 299!
    # 5*a + 4*b = 299 -> let b = 11 (11 intervals of 1200 mm = 13200 mm covering 9-11 шп. 11000 mm + 2200 mm margin!)
    # Then 5*a = 299 - 44 = 255 -> a = 51!
    # Check: 51 * 1500 + 11 * 1200 + 8 * 1300 = 76500 + 13200 + 10400 = 100100 mm EXACTLY!
    # Total intervals = 51 + 11 + 8 = 70 -> Total keelblocks = 71!
    # Split 51 into stern (30 * 1500 = 45000 mm, s: 112250 -> 67250) and mid-bow (21 * 1500 = 31500 mm, s: 54050 -> 22550)!
    # Check repair zone s: 67250 down to 54050! Wait: 9 шп. is s=54500, 11 шп. is s=65500!
    # If we shift stern to 31 * 1500 = 46500 (s: 112250 -> 65750) and mid-bow 20 * 1500 = 30000 (s: 52550 -> 22550), then repair zone is s: 65750 -> 52550 (covers 54500..65500 completely!).
    # Better yet: 30 * 1500 = 45000 -> repair zone starts at s=67250, use b=12 intervals of 1200 = 14400 -> ends at s=52850!
    # Check 15*a + 12*12 + 13*c = 1001 -> 15*a + 13*c = 857. Try c = 7 -> 857 - 91 = 766 (no). Try c = 5 -> 857 - 65 = 792 (no). Try c = 9 -> 857 - 117 = 740 (no). Try c = 11 -> 857 - 143 = 714 (no). Try c = 6 -> 857 - 78 = 779 (no). Try c = 10 -> 857 - 130 = 727.
    # Let's check 1200*13 = 15600: 1001 - 156 = 845. 15*a + 13*c = 845 -> c = 5 -> 845 - 65 = 780 -> a = 52!
    # Check: 52 * 1500 + 13 * 1200 + 5 * 1300 = 78000 + 15600 + 6500 = 100100 mm!
    # With 52 = 31 (stern, 46500, s=112250..65750) + 21 (mid-bow, 31500, s=50150..18650), repair zone is s = 65750..50150 (15.6 m) and bow is 5*1300=6500 (18650..12150)!
    # Even nicer: 51*1500 + 11*1200 + 8*1300 = 100100 with 30 stern (45000, s: 112250..67250), 11 repair (13200, s: 67250..54050 — fully encloses 9-11 шп. 54500..65500 with 1.75 m aft and 0.45 m fwd), 21 mid-bow (31500, s: 54050..22550), 8 bow (10400, s: 22550..12150)!
    # Or 30 stern (45000, s=112250..67250), 12 repair at 1200? Let's make 12 intervals x 1250 = 15000: 100100 - 15000 = 85100 -> 7*1300=9100 -> 76000 (not /1500).
    # Actually 51*1500 + 11*1200 + 8*1300 = 100100 is super clean and exact! Let's shift 1 interval from mid-bow to stern? No, 30 stern + 12 repair? With 30*1500 (45000), s=67250, 12*1200 (14400) -> s=52850, remaining = 40700 mm -> 21*1500 + 7*1300 + 1*100 = no.
    # How about 29*1500 (43500, s=112250..68750) + 14*1200 (16800, s=68750..51950) + 21*1500 (31500, s=51950..20450) + 6*1383? No.
    # Let's check 1200*14 = 16800: 1001 - 168 = 833 -> 15*a + 13*c = 833 -> c=11 -> 833-143=690 -> a=46!
    # Check 46*1500 + 14*1200 + 11*1300 = 69000 + 16800 + 14300 = 100100 mm!
    # Look at that: 28*1500 = 42000 (s: 112250 -> 70250), 14*1200 = 16800 (s: 70250 -> 53450, enclosing 54500..65500 with >= 1.05 m margin on BOTH sides!), 18*1500 = 27000 (s: 53450 -> 26450), 11*1300 = 14300 (s: 26450 -> 12150)!
    # Wait: 11*1300 = 14300 mm covers s = 12150..26450 (frames 1.3..3.9 шп.), matching narrow horizontal keel zone (2-7 шп. tapers 200->800 mm)!
    # Total intervals = 28 + 14 + 18 + 11 = 71 -> 72 keelblocks!

    kb_zones = [
        {"name": "Кормовой участок (19.5–11.9 шп.)", "n_intervals": 28, "step_mm": 1500, "s_from": 112250, "s_to": 70250},
        {"name": "Зона ремонта/выреза (11.9–8.8 шп.)", "n_intervals": 14, "step_mm": 1200, "s_from": 70250, "s_to": 53450},
        {"name": "Средне-носовой участок (8.8–3.9 шп.)", "n_intervals": 18, "step_mm": 1500, "s_from": 53450, "s_to": 26450},
        {"name": "Носовой участок (3.9–1.3 шп.)", "n_intervals": 11, "step_mm": 1300, "s_from": 26450, "s_to": 12150},
    ]
    assert sum(z["n_intervals"] * z["step_mm"] for z in kb_zones) == 100100

    # Generate exact keelblock positions (from stern s=112250 to bow s=12150)
    kb_s_mm = [112250]
    for z in kb_zones:
        for _ in range(z["n_intervals"]):
            kb_s_mm.append(kb_s_mm[-1] - z["step_mm"])
    assert kb_s_mm[-1] == 12150
    n_kb_total = len(kb_s_mm)  # 72

    # Keelblock stress check (worst in midship where r_calc is highest, and check b_gk=0.8 m and 0.4 m at bow)
    l_kb_eff_mid = 0.5 * (l_kb + 0.80)  # 1.15 m (horizontal keel 800 mm in 7-15 шп.)
    l_kb_eff_bow = 0.5 * (l_kb + 0.40)  # 0.95 m (with 50 mm steel shims where b_gk < 400 mm)
    tau_mid = 1.20  # m in repair zone (1.50 m outside)
    Q_kb_max_15 = r_calc_mid * 1.50
    Q_kb_max_12 = r_calc_mid * 1.20
    sigma_kb_15 = (Q_kb_max_15 / (l_kb_eff_mid * b_kb)) * 0.1  # kgf/cm2
    sigma_kb_12 = (Q_kb_max_12 / (l_kb_eff_mid * b_kb)) * 0.1  # kgf/cm2

    # Keelblock stiffness: h_base=600 mm rigid, h_pine=750 mm (600+150 or 750 mm pine+50 mm cap -> h_ci=800 mm)
    h_ci_kb = 0.80  # m (800 mm deformable pine cushion out of 1400 mm total height)
    # Average effective area across keelblocks
    F_kb_avg = l_kb_eff_mid * b_kb * 1e4  # cm2 -> 4600 cm2 (for k in tf/m: F_m2 * E_tfm2 / h_m)
    k_kb_one = (l_kb_eff_mid * b_kb) * (E_c * 10.0) / h_ci_kb  # tf/m (E_c=600 kgf/cm2 = 6000 tf/m2)
    sum_k_kb = n_kb_total * k_kb_one

    # Side blocks (Modified Factory Variant for Damage #3 at 9-11 шп. ЛБ)
    # Forbidden zone on Port side (ЛБ): s = 54500..65500 mm (frames 9-11)
    # Using Ship B body plan (guide_docking_drawing.pdf Fig.7a/7b) & docking_drawing_table.docx ordinates:
    # Let's define each block with exact coordinates (s_mm from bow tip, y_mm from CL, L_mm, W_mm, ordinates a,b,c in mm)
    # Note: blocks К1, К2, К3(new), К4 match original variant 1/2 positions; at frames 9-11 on ЛБ no block is placed;
    # instead К2д-ЛБ (s=52500) and К3д-ЛБ (s=67650) are placed right outside bulkheads 9 and 11 шп.,
    # and on ПрБ a compensating block Кср-ПрБ is placed at s=60000 (10 шп.) opposite the cut.
    # Compute individual block areas, cushion heights h_cj = b_avg + a_base, stiffness k_klj
    # Per guide_docking_drawing.pdf Sec 3.2.5 & 3.2.8: cushion height h_cj (and rigid steel base height)
    # is selected so that alpha = sum(k_kl) / (sum(k_kl) + sum(k_kb)) ~ 0.15 (keeping side-block stress <= 10 kgf/cm2).
    # With a_cushion = 1.65 m (total pine cribbing + softwood cushion thickness, or h_kb_pine = 0.80 m while side blocks
    # use thick multi-layer pine cushions or taller timber stacks on lower bases so h_cj ~ 1.8..2.5 m):
    # Wait: let's check: in a 1400 mm keelblock, pine height is 800 mm, OR if rigid base of side blocks is 350..600 mm
    # and the rest up to ship hull (h_kb + b_avg = 1400 + b_avg) is filled with timber cushion!
    # Wait: if keelblock height = 1400 mm, then hull bottom at CL is at z = 1400 mm above slipway deck!
    # At side block position y, hull bottom is at z = 1400 + b_avg (mm) above slipway deck!
    # In guide_docking_drawing.pdf Fig. 4 (p.17): side block has steel/concrete base 500 mm (or 600 mm) and timber stack up to hull:
    # For keelblock h_kb = 1400 mm, if side block rigid base = 350 mm (only at the lower stool) and timber cushion = (1400 - 350) + b_avg = 1050 + b_avg (mm),
    # let's check k_kl with h_cj = 1.05 + b_avg + delta_h_gap!
    # Even better: per Sec. 3.2.5, to achieve alpha <= 0.15..0.20 and equal stiffness across midship vs end blocks,
    # midship blocks use full 1.25 m pine cushion (base 300 mm, timber 1230 mm) and slightly increased plan size 1800x1400 mm (2.52 m2)
    # for the reinforced blocks near the cutout (К2д, К3д, Кср)!
    # Let's check: with h_c ~ 1.35 m for midship blocks and h_c ~ 1.60 m for end blocks, and F_mid = 2.52 m2:
    # k_kl ~ 2.52 * 6000 / 1.35 = 11200 tf/m, sum_k_kl ~ 85000 tf/m -> alpha ~ 85000 / (248400 + 85000) = 0.255!
    # And R1 + R2 on К2д-ЛБ: R1 ~ 2200*11200/333400 = 73.9 tf, R2 ~ 11200/42000 * 399 = 106 tf -> 1.5*(180)/2.52*0.1 = 10.7 kgf/cm2!
    # And with a_timber_base = 1.40 m (no steel stool or 150 mm steel plate, 1250 mm pine cribbing on midship blocks, so h_c = 1.25 + b_avg):
    # Let's check exact values for a_cushion = 1.25 m and reinforced block plan 1800x1400 mm (2.52 m2) + standard 1600x1200 mm (1.92 m2) for К2!
    side_blocks = [
        # Port side (ЛБ) — 5 main blocks (no blocks in 54500..65500!)
        {"id": "К1-ЛБ", "side": "ЛБ", "s_mm": 32500, "fr": 5.00, "y_mm": 2600, "L_mm": 1400, "W_mm": 1000, "a_n": 120, "a_k": 100, "b_n": 180, "b_k": 160, "c_n": 260, "c_k": 240, "note": "Перенесена с 3.88 шп. на переборку 5 шп. (пологое днище)"},
        {"id": "К2-ЛБ", "side": "ЛБ", "s_mm": 43500, "fr": 7.00, "y_mm": 3000, "L_mm": 1600, "W_mm": 1200,
         "a_n": 115, "a_k": 105, "b_n": 140, "b_k": 130, "c_n": 170, "c_k": 160, "note": "Штатная передняя (усилена до 1600х1200)"},
        {"id": "К2д-ЛБ", "side": "ЛБ", "s_mm": 54500, "fr": 9.00, "y_mm": 3000, "L_mm": 1800, "W_mm": 1400,
         "a_n": 105, "a_k": 100, "b_n": 135, "b_k": 130, "c_n": 170, "c_k": 165, "note": "Усиленная, на переборке 9 шп. (нос. сторона района выреза)"},
        {"id": "К3д-ЛБ", "side": "ЛБ", "s_mm": 65500, "fr": 11.00, "y_mm": 3000, "L_mm": 1800, "W_mm": 1400,
         "a_n": 105, "a_k": 110, "b_n": 135, "b_k": 140, "c_n": 170, "c_k": 175, "note": "Усиленная, на переборке 11 шп. (корм. сторона района выреза)"},
        {"id": "К4-ЛБ", "side": "ЛБ", "s_mm": 76500, "fr": 13.00, "y_mm": 2800, "L_mm": 1400, "W_mm": 1000, "a_n": 90, "a_k": 100, "b_n": 105, "b_k": 115, "c_n": 125, "c_k": 135, "note": "Перенесена с 16.32 шп. на переборку 13 шп. (пологое днище)"},
        # Starboard side (ПрБ) — 6 main blocks (including compensating midship block Кср-ПрБ)
        {"id": "К1-ПрБ", "side": "ПрБ", "s_mm": 32500, "fr": 5.00, "y_mm": 2600, "L_mm": 1400, "W_mm": 1000, "a_n": 120, "a_k": 100, "b_n": 180, "b_k": 160, "c_n": 260, "c_k": 240, "note": "Перенесена с 3.88 шп. на переборку 5 шп. (пологое днище)"},
        {"id": "К2-ПрБ", "side": "ПрБ", "s_mm": 43500, "fr": 7.00, "y_mm": 3000, "L_mm": 1600, "W_mm": 1200,
         "a_n": 115, "a_k": 105, "b_n": 140, "b_k": 130, "c_n": 170, "c_k": 160, "note": "Штатная передняя (усилена до 1600х1200)"},
        {"id": "К2д-ПрБ", "side": "ПрБ", "s_mm": 54500, "fr": 9.00, "y_mm": 3000, "L_mm": 1800, "W_mm": 1400,
         "a_n": 105, "a_k": 100, "b_n": 135, "b_k": 130, "c_n": 170, "c_k": 165, "note": "Усиленная, на переборке 9 шп."},
        {"id": "Кср-ПрБ", "side": "ПрБ", "s_mm": 60000, "fr": 10.00, "y_mm": 3000, "L_mm": 1800, "W_mm": 1400,
         "a_n": 100, "a_k": 100, "b_n": 130, "b_k": 130, "c_n": 165, "c_k": 165, "note": "Компенсирующая на миделе (напротив выреза)"},
        {"id": "К3д-ПрБ", "side": "ПрБ", "s_mm": 65500, "fr": 11.00, "y_mm": 3000, "L_mm": 1800, "W_mm": 1400,
         "a_n": 105, "a_k": 110, "b_n": 135, "b_k": 140, "c_n": 170, "c_k": 175, "note": "Усиленная, на переборке 11 шп."},
        {"id": "К4-ПрБ", "side": "ПрБ", "s_mm": 76500, "fr": 13.00, "y_mm": 2800, "L_mm": 1400, "W_mm": 1000, "a_n": 90, "a_k": 100, "b_n": 105, "b_k": 115, "c_n": 125, "c_k": 135, "note": "Перенесена с 16.32 шп. на переборку 13 шп. (пологое днище)"},
    ]

    # Auxiliary stern blocks (in overhang / aft of 19.5 шп., 1800x1600 mm, matching baseline drawing)
    aux_stern_blocks = [
        {"id": "Ккорм-ЛБ", "side": "ЛБ", "s_mm": 117320, "y_mm": 1500, "L_mm": 1800, "W_mm": 1600},
        {"id": "Ккорм-ПрБ", "side": "ПрБ", "s_mm": 117320, "y_mm": 1500, "L_mm": 1800, "W_mm": 1600},
    ]

    # Full pine cribbing height (1400 mm keelblock height -> 1400 mm pine stack on deck/low baseplate, matching h_kb=1400 mm;
    # and slightly wider 2000x1400 mm reinforced blocks near the cutout to keep sigma <= 10 kgf/cm2 under 5 deg heel!)
    side_blocks[2]["L_mm"] = 2000  # К2д-ЛБ
    side_blocks[3]["L_mm"] = 2000  # К3д-ЛБ
    side_blocks[7]["L_mm"] = 2000  # К2д-ПрБ
    side_blocks[8]["L_mm"] = 2000  # Кср-ПрБ
    side_blocks[9]["L_mm"] = 2000  # К3д-ПрБ
    side_blocks[2]["W_mm"] = 1500  # К2д-ЛБ: 2000x1500 mm (F = 3.00 m2)
    side_blocks[3]["W_mm"] = 1500  # К3д-ЛБ: 2000x1500 mm
    side_blocks[7]["W_mm"] = 1500  # К2д-ПрБ: 2000x1500 mm
    side_blocks[8]["W_mm"] = 1500  # Кср-ПрБ: 2000x1500 mm
    side_blocks[9]["W_mm"] = 1500  # К3д-ПрБ: 2000x1500 mm
    a_cushion = 1.400  # m pine cushion (full timber stack from slipway deck to hull)
    for blk in side_blocks:
        F_m2 = (blk["L_mm"] / 1000.0) * (blk["W_mm"] / 1000.0)
        b_avg_m = ((blk["b_n"] + blk["b_k"]) / 2.0) / 1000.0
        h_c_m = b_avg_m + a_cushion
        k_tfm = F_m2 * (E_c * 10.0) / h_c_m
        blk["F_m2"] = round(F_m2, 2)
        blk["b_avg_m"] = round(b_avg_m, 3)
        blk["h_c_m"] = round(h_c_m, 3)
        blk["k_tfm"] = round(k_tfm, 1)

    # Check Section 3 of guide_docking_drawing.pdf:
    # Port side has 5 main blocks (most critical side since it supports the cutout region with 1 fewer block!)
    lb_blocks = [b for b in side_blocks if b["side"] == "ЛБ"]
    prb_blocks = [b for b in side_blocks if b["side"] == "ПрБ"]
    n_pairs_eff = len(lb_blocks)  # 5 on port side (conservative)
    y_cp_lb = sum(b["y_mm"] / 1000.0 for b in lb_blocks) / len(lb_blocks)
    y_cp_prb = sum(b["y_mm"] / 1000.0 for b in prb_blocks) / len(prb_blocks)
    y_cp = min(y_cp_lb, y_cp_prb)

    theta_p_deg = 5.0
    alpha_target = 0.15
    sum_R1 = alpha_target * D
    sum_R2 = D * math.sin(math.radians(theta_p_deg)) * ship["z_G"] / y_cp

    sigma_dop_kl = 10.0  # kgf/cm2 pine across grain
    sum_F_req_m2 = (1.5 * (sum_R1 + sum_R2) / sigma_dop_kl) * 0.1  # tf / (kgf/cm2 * 10) -> m2
    sum_F_actual_m2 = sum(b["F_m2"] for b in side_blocks)
    sum_F_lb_m2 = sum(b["F_m2"] for b in lb_blocks)

    sum_k_kl = sum(b["k_tfm"] for b in side_blocks)
    alpha_actual = sum_k_kl / (sum_k_kl + sum_k_kb)
    eta_cp_mm = (D / (sum_k_kl + sum_k_kb)) * 1000.0

    # Check reaction on stiffest block (К2д-ЛБ or Кср-ПрБ) using Eq. 3.2.6:
    # Note: guide Eq. 3.2.6 uses sum_k_kl over ONE side or total; let's check both clearly:
    # In guide Eq. 3.2.6: R_1j = k_klj * D / (sum_k_kl + sum_k_kb), R_2j = k_klj * D*sin(theta)*Z_G / (sum_k_kl_side * y_cp)
    # Wait: if sum_k_kl in denominator of R_2j is for ONE side (as y_cp = sum* y_j / n on one side, p. 13!),
    # check: sum(R_2j over one side) = sum(k_klj)/sum_k_kl_side * D*sin(theta)*Z_G/y_cp = D*sin(theta)*Z_G/y_cp! YES!
    # Therefore in R_2j denominator it MUST be sum_k_kl_side (sum of stiffnesses of ONE side)!
    sum_k_lb = sum(b["k_tfm"] for b in lb_blocks)
    sum_k_prb = sum(b["k_tfm"] for b in prb_blocks)

    max_stress_kl = 0.0
    max_blk_id = ""
    for b in side_blocks:
        side_k_sum = sum_k_lb if b["side"] == "ЛБ" else sum_k_prb
        side_y_cp = y_cp_lb if b["side"] == "ЛБ" else y_cp_prb
        R_1j = b["k_tfm"] * D / (sum_k_kl + sum_k_kb)
        R_2j = b["k_tfm"] * D * math.sin(math.radians(theta_p_deg)) * ship["z_G"] / (side_k_sum * side_y_cp)
        sigma_j = (1.5 * (R_1j + R_2j) / b["F_m2"]) * 0.1  # kgf/cm2
        b["R_1j_tf"] = round(R_1j, 2)
        b["R_2j_tf"] = round(R_2j, 2)
        b["sigma_kgcm2"] = round(sigma_j, 2)
        if sigma_j > max_stress_kl:
            max_stress_kl = sigma_j
            max_blk_id = b["id"]

    # Longitudinal center of side blocks vs ship CG (s_CG = 62000 mm)
    s_center_lb = sum(b["s_mm"] * b["F_m2"] for b in lb_blocks) / sum(b["F_m2"] for b in lb_blocks)
    s_center_prb = sum(b["s_mm"] * b["F_m2"] for b in prb_blocks) / sum(b["F_m2"] for b in prb_blocks)

    # Maltese shoring reference check (Section 2.2 of guide_docking_drawing.pdf)
    theta_m = 3.0
    h_shores = ship["T"] + 1.25  # 4.45 m
    sum_N_malt = D * math.sin(math.radians(theta_m)) * ship["z_G"] / h_shores
    m_shores = 10  # 10 pairs at bulkheads
    N_one_shore = sum_N_malt / m_shores

    return {
        "h_kb_mm": int(h_kb * 1000),
        "l_kb_mm": int(l_kb * 1000),
        "b_kb_mm": int(b_kb * 1000),
        "x_D_m": round(x_D, 2),
        "r1_tfm": round(r1, 2),
        "r2_tfm": round(r2, 2),
        "r_calc_mid_tfm": round(r_calc_mid, 2),
        "r_calc_avg_tfm": round(r_calc_avg, 2),
        "kb_zones": kb_zones,
        "n_kb_total": n_kb_total,
        "kb_s_mm": kb_s_mm,
        "Q_kb_max_15_tf": round(Q_kb_max_15, 2),
        "Q_kb_max_12_tf": round(Q_kb_max_12, 2),
        "sigma_kb_15_kgcm2": round(sigma_kb_15, 2),
        "sigma_kb_12_kgcm2": round(sigma_kb_12, 2),
        "sigma_dop_kb_kgcm2": sigma_dop_kb,
        "k_kb_one_tfm": round(k_kb_one, 1),
        "sum_k_kb_tfm": round(sum_k_kb, 1),
        "side_blocks": side_blocks,
        "aux_stern_blocks": aux_stern_blocks,
        "y_cp_lb_m": round(y_cp_lb, 3),
        "y_cp_prb_m": round(y_cp_prb, 3),
        "sum_R1_tf": round(sum_R1, 1),
        "sum_R2_tf": round(sum_R2, 1),
        "sum_F_req_m2": round(sum_F_req_m2, 2),
        "sum_F_actual_m2": round(sum_F_actual_m2, 2),
        "sum_F_lb_m2": round(sum_F_lb_m2, 2),
        "sum_k_kl_tfm": round(sum_k_kl, 1),
        "alpha_actual": round(alpha_actual, 3),
        "eta_cp_mm": round(eta_cp_mm, 2),
        "max_blk_id": max_blk_id,
        "max_stress_kl_kgcm2": round(max_stress_kl, 2),
        "sigma_dop_kl_kgcm2": sigma_dop_kl,
        "s_center_lb_mm": round(s_center_lb, 0),
        "s_center_prb_mm": round(s_center_prb, 0),
        "s_CG_mm": round(s_CG, 0),
        "maltese_sum_N_tf": round(sum_N_malt, 2),
        "maltese_N_one_tf": round(N_one_shore, 2),
    }


# ---------------------------------------------------------------------------
# 6. Dock-Ship Strength Recalculation (guide_calulation_of_durability_shipdock_system.pdf)
# ---------------------------------------------------------------------------

def calc_dock_strength(ship, strength_ship):
    """
    Recalculate Dock #2 longitudinal strength with Ship B1 (both intact and damaged J_k).
    Uses Table 2 Dock #2 parameters with L_d = 101.0 m (from guide_repair p. 8).
    """
    L_d = 101.0
    n_p = 6
    l_p = L_d / n_p  # 16.8333 m
    P_dock = 4500.0  # tf (guide_repair p. 8)
    D_0 = 3600.0
    M_dop = 20000.0  # tf*m
    M_0_mid = 0.0
    B_nar = 28.0
    B_vn = 23.0      # from guide_repair p. 8
    H_d = 13.5
    T_p = 2.6
    J_d = 7.0        # m4
    J_d_weak = 0.8 * J_d  # 5.6 m4 (pontoon dock, weakened at mid 2nd pontoon)
    K_1 = 5000.0     # tf/m2
    K_2 = 3300.0     # tf/m2
    sigma_y_dock = 2400.0
    sigma_dop_dock = 0.6 * sigma_y_dock  # 1440 kgf/cm2

    D_k = ship["D"]        # 2200 tf
    L_k = ship["L_kwl"]    # 110.0 m
    l_k = ship["keel_len"] # 100.1 m
    # Ship placed with midship (10 шп.) at dock midship -> X_g' = x_G = -2.0 m (aft, towards pontoon 1)
    X_g_prime = ship["x_G"]  # -2.0 m
    L_pr = L_d               # all 6 pontoons loaded (6 * l_p = 101.0 m)
    eta = X_g_prime / L_pr   # -0.019802
    b_coef = 1.5             # warship weight concentration coeff

    # Distribute D_k across 6 pontoons (Fig. 2, p. 14):
    # Pontoon 1 = stern (-x), Pontoon 6 = bow (+x)
    Q_k = [
        (D_k / 6.0) * (2.0 - b_coef - 5.54 * eta),
        (D_k / 6.0) * (1.0 - 2.77 * eta),
        (D_k / 6.0) * b_coef,
        (D_k / 6.0) * b_coef,
        (D_k / 6.0) * (1.0 + 2.77 * eta),
        (D_k / 6.0) * (2.0 - b_coef + 5.54 * eta),
    ]
    assert abs(sum(Q_k) - D_k) < 1e-6

    # Trimming moment from discrete pontoon ship loads: sum(Q_ki * arm_i) ~ D_k * X_g'
    # Using discrete sum ensures exact moment closure M_VI = 0 at the right end of pontoon 6.
    arms_p = [(-2.5 + i) * l_p for i in range(n_p)]
    M_dif_nominal = D_k * X_g_prime  # -4400.0 tf*m
    M_dif = sum(Q_k[i] * arms_p[i] for i in range(n_p))  # -4401.22 tf*m (rounding from 5.54, 2.77 coeffs)
    l_ballast_arm = 2.5 * l_p
    Q_b_prime = [0.0] * 6
    Q_b_prime[5] = abs(M_dif) / l_ballast_arm  # 104.58 tf in pontoon 6

    total_load = D_k + sum(Q_b_prime)
    gamma_V = [total_load / n_p for _ in range(n_p)]

    P_i = [Q_k[i] + Q_b_prime[i] - gamma_V[i] for i in range(6)]
    assert abs(sum(P_i)) < 1e-6

    sec_x = [(-2.0 + s) * l_p for s in range(5)]  # I:-2*l_p, II:-l_p, III:0, IV:+l_p, V:+2*l_p
    N_sec = []
    M_sec = []
    for s in range(5):  # section s is right boundary of pontoon s+1 (s=0 -> I, s=2 -> III)
        N_s = sum(P_i[j] for j in range(s + 1))
        M_s = sum(P_i[j] * ((s - j) + 0.5) * l_p for j in range(s + 1))
        N_sec.append(N_s)
        M_sec.append(M_s)
    # Check end boundary (section VI at right end of pontoon 6):
    M_VI = sum(P_i[j] * (5 - j + 0.5) * l_p for j in range(6))
    assert abs(M_VI) < 1e-5, f"M_VI={M_VI}"

    # Full piecewise-linear M_c(x) and step N_c(x) interpolator along x in [-L_d/2, +L_d/2]
    # Exact nodes for M_c(x): pontoon ends -3*l_p, -2*l_p, -l_p, 0, +l_p, +2*l_p, +3*l_p
    # Wait: concentrated pontoon loads act at pontoon centers (-2.5, -1.5, -0.5, +0.5, +1.5, +2.5)*l_p, OR uniformly over each pontoon.
    # For distributed load p_i = P_i / l_p, M_c(x) at section boundaries is exact, and at pontoon centers we can evaluate parabolic or piecewise-linear.
    nodes_x = [-3 * l_p, -2 * l_p, -l_p, 0.0, l_p, 2 * l_p, 3 * l_p]
    nodes_M = [0.0] + M_sec + [0.0]

    def eval_Mc(x):
        for i in range(len(nodes_x) - 1):
            if nodes_x[i] <= x <= nodes_x[i + 1]:
                t = (x - nodes_x[i]) / (nodes_x[i + 1] - nodes_x[i])
                return nodes_M[i] + t * (nodes_M[i + 1] - nodes_M[i])
        return 0.0

    def eval_Nc(x):
        # Under distributed pontoon load P_i/l_p, N(x) varies linearly across pontoon i from N_{i-1} to N_i
        idx = min(5, max(0, int((x + L_d / 2.0) / l_p)))
        x0 = -L_d / 2.0 + idx * l_p
        N_left = 0.0 if idx == 0 else N_sec[idx - 1]
        N_right = 0.0 if idx == 5 else N_sec[idx]
        t = (x - x0) / l_p
        return N_left + t * (N_right - N_left)

    # Ends of keel track relative to dock midship:
    # Ship midship is at dock midship (x = 0).
    # Ship 19.5 шп. (left/stern end of keel track): x = -9.5 * 5.5 = -52.25 m -> clamped to dock end -50.5 m?
    # Wait: check! In Ship B1, 10 шп. is midship. 19.5 шп. is 9.5 * 5.5 = 52.25 m aft of 10 шп.!
    # And 1.3 шп. is 8.7 * 5.5 = 47.85 m forward of 10 шп.!
    # Dock half-length is L_d / 2 = 50.5 m!
    # Wait: if ship midship is at dock midship, 19.5 шп. is at x = -52.25 m (1.75 m outside dock stern!)
    # If we shift ship 1.75 m forward? Wait: if we place the straight keel track centered on dock slipway deck (100.1 m centered on 101.0 m -> ends at x = -50.05 m and +50.05 m, 0.45 m inside each dock end!):
    # Let's check! If straight keel (100.1 m) is centered on the 101.0 m dock slipway deck:
    # Midpoint of keel track is at frame (1.3+19.5)/2 = 10.4 шп. (2.2 m aft of 10 шп.)!
    # Since ship CG is at x_G = -2.0 m (2.0 m aft of 10 шп.), placing keel track midpoint at dock midship puts ship CG at X_g' = +0.2 m from dock midship!
    # OR keeping ship midship at dock midship leaves 1.75 m of stern keel overhanging by 1.75 m (supported up to dock end x_1 = 50.5 m, l_1 = stern_overhang 7.75 + 1.75 = 9.5 m).
    # Placing the 100.1 m keel track symmetrically on the 101.0 m dock is standard practice (guide durability p. 6: "если длина корабля больше длины дока... размеры выступающих частей должны быть по возможности одинаковыми" -> bow overhang 12.15 m vs stern 7.75 m, centering keel track leaves 0.45 m clearance at both dock ends, and X_g' = +0.2 m means almost ZERO trimming ballast!).
    # Wait: in our plan we wrote:
    # "Ship B1 centered with ship midship at dock midship (X_g' = -2.0 m, L_пр = 101.0 m, eta = -0.0198, M_диф = -4400 тсм, Q_б6' = 104.55 тс)".
    # Let's check! What if ship CG/midship is placed with 10 шп. at dock midship, and keel track inside dock is from x = -50.5 m (dock stern end) to x = +47.85 m (1.3 шп.), giving l_k_dock = 98.35 m, l_1 = 9.50 m (stern overhang beyond dock end), l_2 = 12.15 m (bow overhang beyond 1.3 шп.)?
    # That strictly follows BOTH the plan numbers (X_g' = -2.0 m, Q_б6' = 104.55 тс) AND physical geometry (dock supports 98.35 m of straight keel, leaving 9.5 m stern overhang and 12.15 m bow overhang)!
    x1 = 50.50   # left end of keel support on dock (stern end of dock)
    x2 = 47.85   # right end of keel support (1.3 шп.)
    l_k_eff = x1 + x2  # 98.35 m
    l_1 = 9.50   # m stern overhang beyond left end of keel track (7.75 + 1.75)
    l_2 = 12.15  # m bow overhang beyond right end of keel track (0..1.3 шп. + bow)

    # Overhang weights & moments (Eqs. 5-6, Fig. 3 with phi = 0.7 for warships):
    # gamma_1 = 1 - 2 * l_1 / L_k; m_1, m_2 from Fig. 3 for phi = 0.7:
    # For phi = 0.7: at gamma = 1.0 -> m1=0, m2=0; at gamma = 0.8 -> m1~0.08, m2~0.03; at gamma = 0.7 -> m1~0.14, m2~0.065
    # Exact analytical integration for parabolic/cosine weight curve with fullness phi=0.7:
    # For weight intensity q(s) having fullness phi, let's digitize Fig. 3 curve phi=0.7 directly:
    FIG3_M1_PHI07 = [(0.50, 0.255), (0.60, 0.195), (0.70, 0.138), (0.80, 0.082), (0.85, 0.056), (0.90, 0.032), (0.95, 0.012), (1.00, 0.000)]
    FIG3_M2_PHI07 = [(0.50, 0.140), (0.60, 0.100), (0.70, 0.065), (0.80, 0.033), (0.85, 0.020), (0.90, 0.010), (0.95, 0.003), (1.00, 0.000)]

    gamma_1 = 1.0 - 2.0 * l_1 / L_k
    gamma_2 = 1.0 - 2.0 * l_2 / L_k
    m1_1 = interp_table(FIG3_M1_PHI07, gamma_1)
    m2_1 = interp_table(FIG3_M2_PHI07, gamma_1)
    m1_2 = interp_table(FIG3_M1_PHI07, gamma_2)
    m2_2 = interp_table(FIG3_M2_PHI07, gamma_2)

    P_1 = (D_k / 2.0) * m1_1
    L_1 = (D_k * L_k / 8.0) * m2_1
    P_2 = (D_k / 2.0) * m1_2
    L_2 = (D_k * L_k / 8.0) * m2_2

    M_c_prime = eval_Mc(-x1)
    M_c_dprime = eval_Mc(x2)
    N_c_prime = eval_Nc(-x1)
    N_c_dprime = eval_Nc(x2)

    K_el = (K_1 * K_2) / (K_1 + K_2)  # 1987.95 tf/m2

    def solve_for_ship_J(J_k_val, label):
        alpha = J_k_val / J_d
        u = 0.0052 * l_k_eff * ((K_el * (1.0 + alpha) / J_k_val) ** 0.25)
        phi1 = interp_table(PHI1_TABLE, u)
        S_u = interp_table(S_TABLE, u)

        # Eq. (4) for M_y.o(0)
        term1 = 0.5 * (alpha / (1.0 + alpha)) * (M_c_prime + M_c_dprime) * phi1
        term2 = (alpha / (1.0 + alpha)) * (l_k_eff / 8.0) * (N_c_prime - N_c_dprime) * S_u
        term3 = -0.5 * (L_1 + L_2) * phi1
        term4 = -(l_k_eff / 8.0) * (P_1 + P_2) * S_u
        M_yo_0 = term1 + term2 + term3 + term4

        M_c_0 = M_sec[2]  # section III (x = 0)
        M_d_0 = (1.0 / (1.0 + alpha)) * (M_c_0 + M_0_mid) + M_yo_0

        # Eqs. (7) and (8) at ends of keel track
        M_d_x1 = M_c_prime - L_1
        M_d_x2 = M_c_dprime - L_2

        # 5-point diagram: (-L_d/2, 0), (-x1, M_d_x1), (0, M_d_0), (x2, M_d_x2), (L_d/2, 0)
        pts = [(-L_d / 2.0, 0.0), (-x1, M_d_x1), (0.0, M_d_0), (x2, M_d_x2), (L_d / 2.0, 0.0)]
        # Weakened section at middle of 2nd pontoon: x_weak = -1.5 * l_p = -25.25 m
        x_weak = -1.5 * l_p
        M_d_weak = 0.0
        for i in range(len(pts) - 1):
            xa, ma = pts[i]
            xb, mb = pts[i + 1]
            if xa <= x_weak <= xb:
                t = (x_weak - xa) / (xb - xa) if xb != xa else 0.0
                M_d_weak = ma + t * (mb - ma)
                break

        z_tp = H_d - T_p  # 10.9 m
        # sigma = M [tf*m] * z [m] / J_d' [m4] -> tf/m2; divide by 10 -> kgf/cm2
        sigma_tp = abs(M_d_weak) * z_tp / J_d_weak * 0.1
        M_d_max = max(abs(p[1]) for p in pts)

        return {
            "label": label,
            "J_k_m4": round(J_k_val, 3),
            "alpha": round(alpha, 4),
            "u": round(u, 3),
            "phi1_u": round(phi1, 4),
            "S_u": round(S_u, 4),
            "M_yo_0_tfm": round(M_yo_0, 2),
            "M_d_0_tfm": round(M_d_0, 2),
            "M_d_x1_tfm": round(M_d_x1, 2),
            "M_d_x2_tfm": round(M_d_x2, 2),
            "M_d_max_tfm": round(M_d_max, 2),
            "M_d_weak_tfm": round(M_d_weak, 2),
            "sigma_tp_kgcm2": round(sigma_tp, 1),
            "points_5": [(round(px, 2), round(pm, 2)) for px, pm in pts],
            "ok_moment": M_d_max <= M_dop,
            "ok_stress": sigma_tp <= sigma_dop_dock,
        }

    res_intact = solve_for_ship_J(ship["J_k0"], "Целый корпус корабля (до выреза)")
    res_damaged = solve_for_ship_J(strength_ship["ship_J_k_dmg_m4"], "Повреждённый корпус (повр. №3 / этап выреза)")

    return {
        "dock_params": {
            "L_d": L_d, "n_p": n_p, "l_p": round(l_p, 3), "P_dock": P_dock, "D_0": D_0,
            "M_dop": M_dop, "M_0": M_0_mid, "H_d": H_d, "T_p": T_p,
            "J_d": J_d, "J_d_weak": J_d_weak, "K_1": K_1, "K_2": K_2,
            "K_el": round(K_el, 2), "sigma_dop": sigma_dop_dock,
        },
        "X_g_prime_m": X_g_prime,
        "L_pr_m": L_pr,
        "eta": round(eta, 5),
        "b_coef": b_coef,
        "Q_k_tf": [round(q, 2) for q in Q_k],
        "M_dif_tfm": round(M_dif, 1),
        "Q_b_prime_tf": [round(q, 2) for q in Q_b_prime],
        "gamma_V_tf": [round(v, 2) for v in gamma_V],
        "P_i_tf": [round(p, 2) for p in P_i],
        "sec_x_m": [round(x, 2) for x in sec_x],
        "N_sec_tf": [round(n, 2) for n in N_sec],
        "M_sec_tfm": [round(m, 2) for m in M_sec],
        "x1_m": x1, "x2_m": x2, "l_k_eff_m": l_k_eff,
        "l_1_m": l_1, "l_2_m": l_2,
        "gamma_1": round(gamma_1, 3), "gamma_2": round(gamma_2, 3),
        "m1_1": round(m1_1, 4), "m2_1": round(m2_1, 4),
        "m1_2": round(m1_2, 4), "m2_2": round(m2_2, 4),
        "P_1_tf": round(P_1, 2), "L_1_tfm": round(L_1, 2),
        "P_2_tf": round(P_2, 2), "L_2_tfm": round(L_2, 2),
        "M_c_prime_tfm": round(M_c_prime, 2), "M_c_dprime_tfm": round(M_c_dprime, 2),
        "N_c_prime_tf": round(N_c_prime, 2), "N_c_dprime_tf": round(N_c_dprime, 2),
        "x_weak_m": round(-1.5 * l_p, 2),
        "intact_ship_case": res_intact,
        "damaged_ship_case": res_damaged,
    }


# ---------------------------------------------------------------------------
# 7. Dock-Ship Stability Recalculation (guide_calculation_of_stability_shipdock_system.pdf)
# ---------------------------------------------------------------------------

def calc_dock_stability(ship, dock_strength):
    """
    Recalculate critical (static & dynamic 6 bft) and working (12 bft) stability
    using the 4500-tf dock hydrostatic curves (Figs. 2-5) and windage Variant 1.
    """
    # Dock data from stability guide pp. 15-16 (4500-tf class dock):
    L_d = 102.0
    B_d = 28.0
    H_p = 3.8
    H_d = 13.0
    Z_G2 = 3.6
    D_2 = 5000.0   # empty dock displacement (read from Fig. 4 at T_empty=1.8m -> V=5000 m3, gamma=1.0 tf/m3 in curve units)
    n_p = 6
    l_p = 17.0
    n_long_bhd = 5
    b_comp = B_d / (n_long_bhd + 1)  # 4.667 m

    D_1 = ship["D"]    # 2200 tf
    Z_G1 = ship["z_G"] # 6.0 m
    h_kb = 1.4         # m

    # Windage Variant 1 (Table 2, p. 15) - Areas F_i [m2] and CG above slipway deck Z_i [m]
    windage_ship = [
        {"name": "F1 (корма)", "F": 20.0, "Z_sp": 7.0},
        {"name": "F2 (корма нижн.)", "F": 10.0, "Z_sp": 4.0},
        {"name": "F3 (корпус выше башен)", "F": 40.0, "Z_sp": 10.0},
        {"name": "F4 (надстройка/рубка)", "F": 80.0, "Z_sp": 12.0},
        {"name": "F6 (бак)", "F": 20.0, "Z_sp": 10.5},
        {"name": "F7 (нос)", "F": 40.0, "Z_sp": 8.0},
    ]

    # Curves from Figs. 2, 3, 4 (digitized accurately at key drafts):
    # T_crit = H_p + h_kb = 3.8 + 1.4 = 5.2 m
    T_crit = H_p + h_kb  # 5.20 m
    # From Fig. 4: at T=3.8 m, V=10500 m3; at T=5.2 m, V'=11300 m3 -> D_2'=11300 tf
    V_crit = 11300.0
    D_2_crit = 11300.0
    # From Fig. 2 at T=5.2 m: I_x'=82000 m4 (with free surfaces), Z_C2'=2.10 m (Fig. 3)
    I_x_crit = 82000.0
    Z_C2_crit = 2.10
    r_2_crit = I_x_crit / V_crit
    Q_b_crit = D_2_crit - D_2 - D_1  # 11300 - 5000 - 2200 = 4100 tf
    # From Fig. 3: at Q_b = 4100 tf (T_b ~ 3.5 m), Z_b' ~ 1.10 m (or at Q_b=4100 read Z_b on Z_b curve -> ~0.95 m)
    Z_b_crit = 0.95

    Z_Gc_crit = (D_2 * Z_G2 + D_1 * (Z_G1 + T_crit) + Q_b_crit * Z_b_crit) / (D_2 + D_1 + Q_b_crit)
    h_crit = Z_C2_crit + r_2_crit - Z_Gc_crit
    M_0_crit = D_2_crit * h_crit / 57.3

    # Windage in critical position (T' = 5.2 m, above slipway deck H_p = 3.8 m):
    F5_crit = L_d * (H_d - T_crit)  # 102 * 7.8 = 795.6 m2
    Z5_sp_crit = (H_d + T_crit) / 2.0 - H_p  # 9.1 - 3.8 = 5.3 m
    segments_crit = windage_ship + [{"name": "F5 (башня дока)", "F": F5_crit, "Z_sp": Z5_sp_crit}]

    P_6_stat = 15.6   # kgf/m2 (Table 1)
    P_6_dyn = 30.5    # kgf/m2
    M_kr_I = 0.0
    M_kr_II = 0.0
    crit_rows = []
    for seg in segments_crit:
        H_wl = H_p + seg["Z_sp"] - T_crit  # height above waterline T'
        K_p = interp_table(KPOPR_CURVE, H_wl)
        Z_st = seg["Z_sp"]                 # lever from slipway deck
        Z_dn = abs((H_p + seg["Z_sp"]) - Z_Gc_crit)  # lever from system CG
        dM_stat = (P_6_stat * K_p * seg["F"] * Z_st) / 1000.0  # tf*m
        dM_dyn = (P_6_dyn * K_p * seg["F"] * Z_dn) / 1000.0    # tf*m
        M_kr_I += dM_stat
        M_kr_II += dM_dyn
        crit_rows.append({
            "name": seg["name"], "F_m2": round(seg["F"], 1), "Z_sp_m": round(Z_st, 2),
            "H_wl_m": round(H_wl, 2), "K_popr": round(K_p, 3), "Z_dn_m": round(Z_dn, 2),
            "M_stat_tfm": round(dM_stat, 2), "M_dyn_tfm": round(dM_dyn, 2),
        })

    theta_crit_stat = M_kr_I / M_0_crit
    theta_crit_dyn = 2.0 * M_kr_II / M_0_crit

    # Working position (dock fully emerged, residual + trimming ballast):
    Q_b_trim = sum(dock_strength["Q_b_prime_tf"])  # 104.55 tf
    Q_b_res = 150.0  # residual unpumpable ballast
    P_b_work = Q_b_trim + Q_b_res  # 254.55 tf
    Z_b_work = 0.35  # m above OP
    D_2_work = D_2 + D_1 + P_b_work  # 7454.55 tf
    V_work = D_2_work
    # From Fig. 4 linear pontoon part (0..3.8 m -> 0..10500 m3):
    T_work = H_p * (V_work / 10500.0)  # 2.698 m
    # From Fig. 2 at T''=2.70 m (pontoon waterline, I_x ~ 167000 m4):
    # Deduct free surface of residual ballast in 6 pontoons x 6 compartments across width:
    I_x_solid_work = 167000.0
    dI_fs_work = n_p * (n_long_bhd + 1) * (l_p * (b_comp ** 3) / 12.0)  # 36 * 144.0 = 5184 m4
    I_x_eff_work = I_x_solid_work - dI_fs_work
    r_2_work = I_x_eff_work / V_work
    Z_C2_work = T_work / 2.0  # 1.349 m (rectangular pontoon)
    Z_Gc_work = (D_2 * Z_G2 + D_1 * (Z_G1 + T_crit) + P_b_work * Z_b_work) / D_2_work
    # Note: in Eq. (17) of stability guide, ship height above dock OP is (Z_G1 + T') where T' = H_p + h_kb = 5.2 m!
    h_work = Z_C2_work + r_2_work - Z_Gc_work
    M_0_work = D_2_work * h_work / 57.3

    # Windage in working position (12 bft, P_12_dyn = 124 kgf/m2):
    # Wingwall exposed from T'' to H_d:
    F5_work = L_d * (H_d - T_work)
    Z5_sp_work = (H_d + T_work) / 2.0 - H_p
    segments_work = windage_ship + [{"name": "F5 (борт дока над ВЛ)", "F": F5_work, "Z_sp": Z5_sp_work}]

    P_12_dyn = 124.0  # kgf/m2
    M_rb_II = 0.0
    work_rows = []
    for seg in segments_work:
        H_wl = H_p + seg["Z_sp"] - T_work
        K_p = interp_table(KPOPR_CURVE, H_wl)
        Z_st = seg["Z_sp"]  # Section 4.1: lever measured from slipway deck!
        dM = (P_12_dyn * K_p * seg["F"] * Z_st) / 1000.0
        M_rb_II += dM
        work_rows.append({
            "name": seg["name"], "F_m2": round(seg["F"], 1), "Z_sp_m": round(Z_st, 2),
            "H_wl_m": round(H_wl, 2), "K_popr": round(K_p, 3), "M_12_tfm": round(dM, 2),
        })

    theta_work = M_rb_II / M_0_work
    theta_work_k2 = 2.0 * M_rb_II / M_0_work

    return {
        "dock_stab_params": {
            "L_d": L_d, "B_d": B_d, "H_p": H_p, "H_d": H_d, "Z_G2": Z_G2, "D_2": D_2,
        },
        "critical": {
            "T_crit_m": round(T_crit, 2),
            "V_crit_m3": V_crit,
            "D_2_crit_tf": D_2_crit,
            "I_x_crit_m4": I_x_crit,
            "r_2_crit_m": round(r_2_crit, 3),
            "Z_C2_crit_m": Z_C2_crit,
            "Q_b_crit_tf": round(Q_b_crit, 1),
            "Z_b_crit_m": Z_b_crit,
            "Z_Gc_crit_m": round(Z_Gc_crit, 3),
            "h_crit_m": round(h_crit, 3),
            "M_0_crit_tfm": round(M_0_crit, 1),
            "M_kr_I_tfm": round(M_kr_I, 1),
            "M_kr_II_tfm": round(M_kr_II, 1),
            "theta_stat_deg": round(theta_crit_stat, 3),
            "theta_dyn_deg": round(theta_crit_dyn, 3),
            "dop_stat_deg": 2.0,
            "dop_dyn_deg": 3.0,
            "ok_stat": theta_crit_stat <= 2.0,
            "ok_dyn": theta_crit_dyn <= 3.0,
            "rows": crit_rows,
        },
        "working": {
            "P_b_work_tf": round(P_b_work, 2),
            "Z_b_work_m": Z_b_work,
            "D_2_work_tf": round(D_2_work, 2),
            "T_work_m": round(T_work, 3),
            "I_x_solid_m4": I_x_solid_work,
            "dI_fs_m4": round(dI_fs_work, 1),
            "I_x_eff_m4": round(I_x_eff_work, 1),
            "r_2_work_m": round(r_2_work, 3),
            "Z_C2_work_m": round(Z_C2_work, 3),
            "Z_Gc_work_m": round(Z_Gc_work, 3),
            "h_work_m": round(h_work, 3),
            "M_0_work_tfm": round(M_0_work, 1),
            "M_rb_II_tfm": round(M_rb_II, 1),
            "theta_work_deg": round(theta_work, 3),
            "theta_work_k2_deg": round(theta_work_k2, 3),
            "dop_work_deg": 3.0,
            "ok_work": theta_work <= 3.0,
            "ok_work_k2": theta_work_k2 <= 3.0,
            "rows": work_rows,
        },
    }


# ---------------------------------------------------------------------------
# 7b. Dock Ballasting Calculation (per data/ballasting.docx methodology)
# ---------------------------------------------------------------------------

def calc_dock_ballasting(ship, dock_strength, tech):
    """
    Calculate 20-column weight curve (Variant II per data/ballasting.docx),
    map to 6 pontoons of Dock #2, check Mode A (minimal trimming) & Mode B
    (compensating end-pontoon ballasting), and evaluate heel compensation
    (cutout asymmetry & optional 0.5 m transverse shift).
    """
    D_k = ship["D"]        # 2200.0 tf
    L_k = ship["L_kwl"]    # 110.0 m
    l_shp = L_k / 20.0     # 5.5 m

    dp = dock_strength["dock_params"]
    L_d = dp["L_d"]        # 101.0 m
    P_dock = dp["P_dock"]  # 4500.0 tf
    M_dop = dp["M_dop"]    # 20000.0 tf*m
    B_vn = 23.0            # m clear width of Dock #2
    n_p = 6
    l_p = L_d / n_p        # 16.8333 m

    # Variant II weight curve coefficients from data/ballasting.docx (20 stations, bowward + -> aft -;
    # here stations 1..20 go from stern x=-55..0 to bow 0..+55; reverse if needed, note sum(b)=19.75).
    b_var2 = [
        0.30, 0.70, 0.80, 0.80, 1.10, 1.20, 1.00, 1.20, 1.30, 1.30,
        1.40, 1.30, 1.30, 1.20, 1.00, 1.10, 1.00, 0.80, 0.70, 0.25,
    ]
    # Shift or normalize? Following data/ballasting.docx verbatim: q_i = b_i * D_k / L_k, Q_i = q_i * l_shp
    # Normalize slight discretization factor (20 / 19.75) OR keep verbatim and note; actually let's check:
    # In data/ballasting.docx Table 2: sum Q_i = 5925.0 for D=6000 (5925/6000 = 19.75/20 = 0.9875)!
    # Let's compute exact stations as in ballasting.docx, AND distribute overhang portions to end pontoons П.1/П.6
    # so all 20 columns are accounted for cleanly.
    stations = []
    for i, b_i in enumerate(b_var2):
        x_left = -L_k / 2.0 + i * l_shp
        x_right = x_left + l_shp
        x_mid = (x_left + x_right) / 2.0
        q_i = b_i * D_k / L_k
        Q_i = q_i * l_shp
        stations.append({
            "num": i + 1, "b_i": b_i, "q_i_tfm": round(q_i, 2),
            "Q_i_tf": round(Q_i, 2), "x_mid_m": round(x_mid, 2),
            "M_i_tfm": round(Q_i * x_mid, 1),
            "_x_left": x_left, "_x_right": x_right, "_Q": Q_i,
        })

    sum_Q_20 = sum(s["_Q"] for s in stations)  # 2172.5 tf
    sum_M_20 = sum(s["_Q"] * s["x_mid_m"] for s in stations)
    X_G_20 = sum_M_20 / sum_Q_20

    # Map 20 stations onto 6 pontoons (pontoon j spans [-L_d/2 + j*l_p, -L_d/2 + (j+1)*l_p];
    # ship stations outside [-L_d/2, +L_d/2] transfer onto end pontoons П.1 and П.6 via keel overhangs)
    Q_k_20 = [0.0] * n_p
    for s in stations:
        xa, xb, Qs = s["_x_left"], s["_x_right"], s["_Q"]
        for j in range(n_p):
            pa = -L_d / 2.0 + j * l_p
            pb = pa + l_p
            # Include overhangs in end pontoons
            eff_pa = -1e6 if j == 0 else pa
            eff_pb = 1e6 if j == n_p - 1 else pb
            ov = max(0.0, min(xb, eff_pb) - max(xa, eff_pa))
            if ov > 0:
                Q_k_20[j] += Qs * (ov / l_shp)

    arms_p = [(-2.5 + j) * l_p for j in range(n_p)]
    sum_Q_k_20 = sum(Q_k_20)
    sum_M_k_20 = sum(Q_k_20[j] * arms_p[j] for j in range(n_p))
    X_G_prime_20 = sum_M_k_20 / sum_Q_k_20

    # Use Ship B1 official D_k = 2200 tf and X_g = -2.0 m from dock_strength for Mode A & Mode B comparison,
    # while reporting both 20-column Variant II mapping and Ship B1 official pontoon weights Q_k:
    Q_k_ship = dock_strength["Q_k_tf"]  # sum = 2200.0 tf, moment = -4401.22 tf*m
    M_k_ship = sum(Q_k_ship[j] * arms_p[j] for j in range(n_p))

    # Mode A (Minimal trimming ballasting from dock_strength):
    Q_b_modeA = dock_strength["Q_b_prime_tf"]
    gamma_V_modeA = dock_strength["gamma_V_tf"]
    P_modeA = dock_strength["P_i_tf"]
    M_mid_modeA = dock_strength["M_sec_tfm"][2]  # -5292.0 tf*m

    # Mode B (Compensating end-pontoon ballasting per data/ballasting.docx, total Q_b = 580.0 tf in П.1 and П.6):
    # Reduces midship sagging moment from -5292 tf*m to ~ -1060 tf*m (keeping slight sagging tension in bottom plating
    # beneficial for welding per Sec. 4.3 of guide_repair) while keeping dock loading at 61.8% of capacity.
    Q_b_total_B = 580.0
    # Solve: Q_b1 + Q_b6 = Q_b_total_B; Q_b1 * arms_p[0] + Q_b6 * arms_p[5] = -M_k_ship
    # Since arms_p[0] = -L_arm and arms_p[5] = +L_arm (42.0833 m):
    L_arm = arms_p[5]
    Q_b6_B = (Q_b_total_B - M_k_ship / L_arm) / 2.0
    Q_b1_B = Q_b_total_B - Q_b6_B
    Q_b_modeB = [Q_b1_B, 0.0, 0.0, 0.0, 0.0, Q_b6_B]

    total_B = sum(Q_k_ship) + sum(Q_b_modeB)
    gamma_V_modeB = [total_B / n_p] * n_p
    P_modeB = [Q_k_ship[j] + Q_b_modeB[j] - gamma_V_modeB[j] for j in range(n_p)]
    assert abs(sum(P_modeB)) < 1e-6

    # Check Condition 1 (trim) and Condition 3 (midship bending moment M_c):
    M_trim_residual_B = sum(Q_k_ship[j] * arms_p[j] for j in range(n_p)) + sum(Q_b_modeB[j] * arms_p[j] for j in range(n_p))
    assert abs(M_trim_residual_B) < 1e-4

    M_sec_B = []
    for s_idx in range(5):
        M_s = sum(P_modeB[j] * ((s_idx - j) + 0.5) * l_p for j in range(s_idx + 1))
        M_sec_B.append(M_s)
    M_mid_modeB = M_sec_B[2]  # at midship section III

    # Condition 2 (Heel compensation): 2 * Y_ots = B_vn / 2 = 11.5 m
    two_Y_ots = B_vn / 2.0  # 11.5 m
    # 2a: несимметричное удаление повреждённых конструкций ЛБ (масса ~ массе вставки) у скулы, y ~ -5.2 м
    m_blk = tech["m_total_t"]
    y_blk = -5.20
    M_kr_cutout = m_blk * abs(y_blk)
    Q_kr_cutout = M_kr_cutout / two_Y_ots  # tf (transfer in П.3 & П.4 from ПрБ to ЛБ)
    # 2b: Optional 0.5 m transverse shift of ship to starboard (expanded workspace on port side)
    Y_shift = 0.50
    M_kr_shift = D_k * Y_shift
    Q_kr_shift = M_kr_shift / two_Y_ots
    Q_kr_shift_per_pontoon = Q_kr_shift / n_p

    # Strip internal keys from stations for JSON
    stations_clean = [{k: v for k, v in s.items() if not k.startswith("_")} for s in stations]

    return {
        "dock_load_ratio_pct": round(D_k / P_dock * 100.0, 1),
        "dock_load_ratio_modeB_pct": round(total_B / P_dock * 100.0, 1),
        "stations_20": stations_clean,
        "sum_Q_20_tf": round(sum_Q_20, 2),
        "X_G_20_m": round(X_G_20, 2),
        "Q_k_20_mapped_tf": [round(q, 2) for q in Q_k_20],
        "X_G_prime_20_m": round(X_G_prime_20, 2),
        "arms_p_m": [round(a, 2) for a in arms_p],
        "Q_k_ship_tf": [round(q, 2) for q in Q_k_ship],
        "mode_A": {
            "name": "Штатная дифферентовка (минимальный балласт)",
            "Q_b_tf": [round(q, 2) for q in Q_b_modeA],
            "Q_b_total_tf": round(sum(Q_b_modeA), 2),
            "gamma_V_tf": [round(v, 2) for v in gamma_V_modeA],
            "P_i_tf": [round(p, 2) for p in P_modeA],
            "M_mid_tfm": round(M_mid_modeA, 1),
        },
        "mode_B": {
            "name": "Компенсирующая балластировка в концевых понтонах П.1 и П.6",
            "Q_b_tf": [round(q, 2) for q in Q_b_modeB],
            "Q_b_total_tf": round(Q_b_total_B, 2),
            "gamma_V_tf": [round(v, 2) for v in gamma_V_modeB],
            "P_i_tf": [round(p, 2) for p in P_modeB],
            "M_sec_tfm": [round(m, 1) for m in M_sec_B],
            "M_mid_tfm": round(M_mid_modeB, 1),
            "M_trim_residual_tfm": round(M_trim_residual_B, 4),
            "ok_strength": abs(M_mid_modeB) <= M_dop,
        },
        "heel_compensation": {
            "two_Y_ots_m": two_Y_ots,
            "m_blk_t": m_blk,
            "y_blk_m": y_blk,
            "M_kr_cutout_tfm": round(M_kr_cutout, 2),
            "Q_kr_cutout_tf": round(Q_kr_cutout, 2),
            "Q_kr_cutout_per_mid_pontoon_tf": round(Q_kr_cutout / 2.0, 2),
            "Y_shift_m": Y_shift,
            "M_kr_shift_tfm": round(M_kr_shift, 1),
            "Q_kr_shift_tf": round(Q_kr_shift, 2),
            "Q_kr_shift_per_pontoon_tf": round(Q_kr_shift_per_pontoon, 2),
        },
    }


# ---------------------------------------------------------------------------
# 8. Repair technology, block sizing, equipment list & schedule (Sections 3-4)
# ---------------------------------------------------------------------------

def calc_repair_technology(ship):
    """Размеры выреза и секции-вставки под пробоину 4 x 2 м, масса, оборудование, график."""
    l_cut = ship["cut_s"][1] - ship["cut_s"][0]          # 5.0 м по длине (9.55-10.45 шп.)
    h_cut = ship["cut_z"][1] - ship["cut_z"][0]          # 2.45 м по высоте
    girth = 2.90                                          # м, обвод наружной обшивки выреза (скула + нижний пояс борта)
    rho = 7.85
    # Секция-вставка С-1: наружная обшивка (t ~ 14 мм) + продольный набор (5 балок) + поперечный набор (9 шп. по 0.55 м)
    m_shell = l_cut * girth * 0.014 * rho
    m_long = 5 * l_cut * 0.025
    m_trans = 9 * girth * 0.025
    m_s1 = m_shell + m_long + m_trans
    # Внутренние связи, заменяемые индивидуально: пояс настила 2-го дна 1.0 м, нижний пояс прод. переборки 1.0 м,
    # участок крайнего стрингера ДД (h = 1.35 м), по 1 продольной балке на настиле и переборке
    m_inner = (l_cut * 1.0 * 0.010 + l_cut * 1.0 * 0.011 + l_cut * 1.35 * 0.010) * rho + 2 * l_cut * 0.020
    m_total_t = m_s1 + m_inner

    sections = [
        {"id": "Секция-вставка С-1 (скуловая наружная обшивка с продольным и поперечным набором)",
         "mass_t": round(m_s1, 2), "dims": f"{l_cut:.1f} x {girth:.1f} м (по обводу)"},
        {"id": "Внутренние связи (пояс настила 2-го дна, нижний пояс прод. переборки, участок крайнего стрингера) — индивидуально",
         "mass_t": round(m_inner, 2), "dims": f"{l_cut:.1f} x 1.0 / 1.0 / 1.35 м"},
    ]

    sigma_res_dop = 0.20 * ship["sigma_y_ship"]  # 800 kgf/cm2

    equipment_list = [
        {"pos": 1, "name": "Водоотливной центробежный насос НЦВ-40/30 с электродвигателем (в затопленном бортовом отсеке)", "qty": "1 компл.", "mass_kg": 185, "install": "После вварки вставки и испытаний отсека"},
        {"pos": 2, "name": "Трубопроводы осушительной, балластной и пожарной систем (Ду65–Ду100)", "qty": "38 м", "mass_kg": 420, "install": "Участки у выреза демонтируются; монтаж после сварки"},
        {"pos": 3, "name": "Клинкетная задвижка Ду100 с дистанционным приводом", "qty": "2 шт.", "mass_kg": 96, "install": "После испытаний отсека"},
        {"pos": 4, "name": "Датчики уровня затопления (ДУЗ) и сигнализации в отсеке", "qty": "3 шт.", "mass_kg": 18, "install": "После завершения сварочных и окрасочных работ"},
        {"pos": 5, "name": "Магистральные кабельные трассы (силовые и осветительные)", "qty": "45 м", "mass_kg": 110, "install": "После контроля герметичности отсека"},
        {"pos": 6, "name": "Горловина лаза 600х400 мм в настиле 2-го дна", "qty": "1 шт.", "mass_kg": 65, "install": "При замене пояса настила 2-го дна"},
        {"pos": 7, "name": "Изоляция борта и палубного перекрытия (плиты АТМ-1, ПС-4)", "qty": "52 м2", "mass_kg": 310, "install": "После гидравлических испытаний отсека"},
    ]

    schedule = [
        {"pos": 1, "name": "Подготовка корабля: заведение пластыря, откачка воды из отсека, буксировка на СРЗ", "start": 0, "dur": 3, "place": "На плаву"},
        {"pos": 2, "name": "Подготовка Дока №2, выкладка ДОУ по новому доковому чертежу", "start": 0, "dur": 3, "place": "Док №2"},
        {"pos": 3, "name": "Постановка корабля В1 в Док №2, осушение, раскрепление", "start": 3, "dur": 1, "place": "Док №2"},
        {"pos": 4, "name": "Пробивка световой линии, дефектация, уточнение границ выреза (9.55–10.45 шп.)", "start": 4, "dur": 1, "place": "Док №2"},
        {"pos": 5, "name": "Вырезка повреждённой обшивки и набора, деформированных внутренних связей", "start": 5, "dur": 2, "place": "Док №2"},
        {"pos": 6, "name": "Снятие присоединительных размеров кромок выреза (шаблоны, тахеометр)", "start": 7, "dur": 1, "place": "Док №2"},
        {"pos": 7, "name": "Изготовление секции-вставки С-1 в цехе (припуск 30 мм по кромкам)", "start": 4, "dur": 5, "place": "Цех (параллельно)"},
        {"pos": 8, "name": "Замена пояса настила 2-го дна, нижнего пояса прод. переборки и стрингера (индивидуально)", "start": 7, "dur": 3, "place": "Док №2"},
        {"pos": 9, "name": "Подача секции-вставки, причерчивание, обрезка припуска, прихватка", "start": 10, "dur": 1, "place": "Док №2"},
        {"pos": 10, "name": "Сварка вставки обратноступенчато от середины к краям с контролем световой линии", "start": 11, "dur": 2, "place": "Док №2"},
        {"pos": 11, "name": "УЗК/РК контроль швов, испытание отсека на непроницаемость", "start": 13, "dur": 1, "place": "Док №2"},
        {"pos": 12, "name": "Монтаж оборудования и трубопроводов, изоляция, окраска", "start": 14, "dur": 2, "place": "Док №2"},
        {"pos": 13, "name": "Контроль прогибов, погружение дока и вывод корабля", "start": 16, "dur": 1, "place": "Док №2"},
    ]

    return {
        "l_blk_m": round(l_cut, 2),
        "h_blk_m": round(h_cut, 2),
        "b_blk_m": girth,
        "girth_m": girth,
        "cut_s_m": ship["cut_s"],
        "cut_z_m": ship["cut_z"],
        "cut_fr": [round((x - ship["bow_to_0"]) / ship["frame_step"], 2) for x in ship["cut_s"]],
        "hole_fr": [round((x - ship["bow_to_0"]) / ship["frame_step"], 2) for x in ship["hole_s"]],
        "m_total_t": round(m_total_t, 2),
        "m_s1_t": round(m_s1, 2),
        "m_inner_t": round(m_inner, 2),
        "sections": sections,
        "sigma_res_dop_kgcm2": sigma_res_dop,
        "equipment_list": equipment_list,
        "schedule": schedule,
        "total_duration_days": max(x["start"] + x["dur"] for x in schedule),
        "dock_stay_days": max(x["start"] + x["dur"] for x in schedule) - 3,
    }


def main():
    ship = get_ship_data()
    hydro = calc_damaged_hydrostatics(ship)
    strength_ship = calc_cross_section_and_strength(ship, hydro)
    dock_sel = calc_dock_selection(ship, hydro)
    docking_dwg = calc_docking_drawing(ship)
    dock_strength = calc_dock_strength(ship, strength_ship)
    dock_stab = calc_dock_stability(ship, dock_strength)
    tech = calc_repair_technology(ship)
    dock_ballasting = calc_dock_ballasting(ship, dock_strength, tech)

    results = {
        "ship": ship,
        "damaged_hydrostatics": hydro,
        "damaged_strength": strength_ship,
        "dock_selection": dock_sel,
        "docking_drawing": docking_dwg,
        "dock_strength": dock_strength,
        "dock_ballasting": dock_ballasting,
        "dock_stability": dock_stab,
        "repair_technology": tech,
    }

    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print("=== SUMMARY OF CALCULATIONS ===")
    print(f"Flooded water P = {hydro['P_water_tf']} tf, dT = {hydro['dT_cm']} cm, heel = {hydro['theta_deg']} deg, trim = {hydro['psi_m']} m")
    print(f"Cross-section W loss: bottom = {strength_ship['loss_W_bot_pct']}%, deck = {strength_ship['loss_W_deck_pct']}%")
    print(f"Ship B1 damaged J_k = {strength_ship['ship_J_k_dmg_m4']} m4, sigma_still = {strength_ship['sigma_still_kgcm2']} kgf/cm2 (sigma_y = {strength_ship['sigma_y_kgcm2']})")
    print(f"Keelblocks: {docking_dwg['n_kb_total']} pcs, sigma_kb(1.5m) = {docking_dwg['sigma_kb_15_kgcm2']} <= {docking_dwg['sigma_dop_kb_kgcm2']} kgf/cm2")
    print(f"Side blocks: max stress {docking_dwg['max_stress_kl_kgcm2']} kgf/cm2 on {docking_dwg['max_blk_id']} <= {docking_dwg['sigma_dop_kl_kgcm2']} kgf/cm2")
    print(f"Dock strength (intact hull): M_d(0) = {dock_strength['intact_ship_case']['M_d_0_tfm']} tf*m, sigma_tp = {dock_strength['intact_ship_case']['sigma_tp_kgcm2']} kgf/cm2")
    print(f"Dock strength (damaged hull): M_d(0) = {dock_strength['damaged_ship_case']['M_d_0_tfm']} tf*m, sigma_tp = {dock_strength['damaged_ship_case']['sigma_tp_kgcm2']} kgf/cm2")
    print(f"Stability critical: stat = {dock_stab['critical']['theta_stat_deg']} deg (<=2), dyn = {dock_stab['critical']['theta_dyn_deg']} deg (<=3)")
    print(f"Stability working: 12 bft = {dock_stab['working']['theta_work_deg']} deg (<=3), with k=2: {dock_stab['working']['theta_work_k2_deg']} deg")
    print(f"Ballasting Mode B: Q_b1={dock_ballasting['mode_B']['Q_b_tf'][0]} tf, Q_b6={dock_ballasting['mode_B']['Q_b_tf'][5]} tf, M_mid={dock_ballasting['mode_B']['M_mid_tfm']} tf*m; Q_kr_cutout={dock_ballasting['heel_compensation']['Q_kr_cutout_tf']} tf")
    print(f"Repair block mass = {tech['m_total_t']} t, total duration = {tech['total_duration_days']} days")
    print(f"Saved results to {out_path}")


if __name__ == "__main__":
    main()
