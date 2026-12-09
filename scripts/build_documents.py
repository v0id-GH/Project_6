"""
Builds final deliverables from output/results.json and generated figures/drawings:
1. output/docking_drawing_table_modified.docx & .pdf
2. output/explanatory_note.docx
3. output/explanatory_note.pdf
4. output/explanatory_note.md
5. README.md
"""

import json
import os
import sys

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table as RLTable,
    TableStyle,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE_DIR, "output")
FIG_DIR = os.path.join(OUT_DIR, "figures")
DWG_DIR = os.path.join(OUT_DIR, "drawings")


def load_results():
    with open(os.path.join(OUT_DIR, "results.json"), encoding="utf-8") as f:
        return json.load(f)


def register_cyrillic_fonts():
    """Register Times New Roman (or DejaVu Serif fallback) for ReportLab PDF output."""
    win_fonts = r"C:\Windows\Fonts"
    candidates = [
        ("TimesCyr", os.path.join(win_fonts, "times.ttf"),
         "TimesCyr-Bold", os.path.join(win_fonts, "timesbd.ttf"),
         "TimesCyr-Italic", os.path.join(win_fonts, "timesi.ttf")),
        ("ArialCyr", os.path.join(win_fonts, "arial.ttf"),
         "ArialCyr-Bold", os.path.join(win_fonts, "arialbd.ttf"),
         "ArialCyr-Italic", os.path.join(win_fonts, "ariali.ttf")),
    ]
    for reg_n, reg_p, bold_n, bold_p, it_n, it_p in candidates:
        if os.path.exists(reg_p) and os.path.exists(bold_p):
            pdfmetrics.registerFont(TTFont(reg_n, reg_p))
            pdfmetrics.registerFont(TTFont(bold_n, bold_p))
            if os.path.exists(it_p):
                pdfmetrics.registerFont(TTFont(it_n, it_p))
            else:
                pdfmetrics.registerFont(TTFont(it_n, reg_p))
            pdfmetrics.registerFontFamily(reg_n, normal=reg_n, bold=bold_n, italic=it_n)
            return reg_n, bold_n, it_n

    # Fallback to matplotlib bundled DejaVuSerif
    import matplotlib
    ttf_dir = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
    pdfmetrics.registerFont(TTFont("DejaVuSer", os.path.join(ttf_dir, "DejaVuSerif.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVuSer-Bold", os.path.join(ttf_dir, "DejaVuSerif-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVuSer-Italic", os.path.join(ttf_dir, "DejaVuSerif-Italic.ttf")))
    return "DejaVuSer", "DejaVuSer-Bold", "DejaVuSer-Italic"


# ---------------------------------------------------------------------------
# DOCX Helpers
# ---------------------------------------------------------------------------

def set_cell_shading(cell, fill_hex):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="334155"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="334155"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="334155"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="334155"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def add_styled_table(doc, headers, rows, col_widths_cm=None, font_size=9.5):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)

    # Header row
    hdr_cells = table.rows[0].cells
    for j, h in enumerate(headers):
        hdr_cells[j].text = h
        set_cell_shading(hdr_cells[j], "E2E8F0")
        hdr_cells[j].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for p in hdr_cells[j].paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(font_size)
                r.font.bold = True

    for i, row in enumerate(rows):
        cells = table.rows[i + 1].cells
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cells[j].text = str(val)
            set_cell_shading(cells[j], bg)
            cells[j].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cells[j].paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 and len(str(val)) > 16 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(1.5)
                p.paragraph_format.space_after = Pt(1.5)
                for r in p.runs:
                    r.font.name = "Times New Roman"
                    r.font.size = Pt(font_size)

    if col_widths_cm:
        for row_obj in table.rows:
            for j, w_cm in enumerate(col_widths_cm):
                row_obj.cells[j].width = Cm(w_cm)
    doc.add_paragraph()
    return table


def add_p(doc, text, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, space_after=4):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    return p


def add_h(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(14 if level == 1 else 12.5)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    return p


def add_img(doc, img_path, caption, width_cm=16.5):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.add_run().add_picture(img_path, width=Cm(width_cm))
    add_p(doc, caption, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5, space_after=6)


# ---------------------------------------------------------------------------
# 1. Modified Docking Drawing Ordinates Table (DOCX + PDF)
# ---------------------------------------------------------------------------

def build_ordinate_table_files(res, font_reg, font_bold):
    blks = res["docking_drawing"]["side_blocks"]
    headers = [
        "Борт", "Клетка №", "Шп.", "s от носа, мм", "y от ДП, мм", "Габарит, мм",
        "a_н / a_к", "b_н / b_к", "c_н / c_к", "Назначение"
    ]
    rows = []
    for b in blks:
        rows.append([
            b["side"], b["id"], f"{b['fr']:.2f}", f"{b['s_mm']}", f"{b['y_mm']}",
            f"{b['L_mm']}x{b['W_mm']}",
            f"{b['a_n']} / {b['a_k']}", f"{b['b_n']} / {b['b_k']}", f"{b['c_n']} / {b['c_k']}",
            b["note"],
        ])

    # DOCX
    doc = docx.Document()
    sec = doc.sections[0]
    sec.orientation = docx.enum.section.WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(1.5)
    sec.top_margin = sec.bottom_margin = Cm(1.5)

    add_p(doc, "Таблица 1. Ординаты клеток от ОП, мм (доковый чертёж под ремонт пробоины 4×2 м, ЛБ, 10 шп.)",
          bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, space_after=8)
    add_styled_table(doc, headers, rows, col_widths_cm=[1.3, 2.1, 1.4, 2.4, 2.0, 2.5, 2.2, 2.2, 2.2, 6.2], font_size=9.5)
    add_p(doc, "Примечания: 1) На ЛБ между переборками 9 и 11 шп. клетки не устанавливаются (вырез 9.55–10.45 шп., s = 57500–62500 мм от носового веска). "
               "2) Усиленные клетки К2д и К3д (2000х1500 мм) стоят на переборках 9 и 11 шп., на ПрБ на миделе — компенсирующая клетка Кср-ПрБ (2000х1500 мм). "
               "3) К1 и К4 перенесены на переборки 5 и 13 шп. (пологое днище); ординаты на 5 и 13 шп. — оценка по теоретическому чертежу, уточнить по месту. "
               "4) Дополнительные кормовые клетки Ккорм-ЛБ, Ккорм-ПрБ (1800х1600 мм, s=117320 мм, y=1500 мм) подбираются по месту.",
          size=10)
    docx_out = os.path.join(OUT_DIR, "docking_drawing_table_modified.docx")
    doc.save(docx_out)

    # PDF (Landscape A4)
    pdf_out = os.path.join(OUT_DIR, "docking_drawing_table_modified.pdf")
    rl_doc = SimpleDocTemplate(pdf_out, pagesize=landscape(A4), leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
    st_title = ParagraphStyle("T", fontName=font_bold, fontSize=12, leading=15, alignment=TA_CENTER, spaceAfter=8)
    st_cell = ParagraphStyle("C", fontName=font_reg, fontSize=8.5, leading=10.5, alignment=TA_CENTER)
    st_hdr = ParagraphStyle("H", fontName=font_bold, fontSize=8.5, leading=10.5, alignment=TA_CENTER)
    st_note = ParagraphStyle("N", fontName=font_reg, fontSize=9.5, leading=13, alignment=TA_JUSTIFY, spaceBefore=8)

    data = [[Paragraph(h, st_hdr) for h in headers]]
    for r in rows:
        data.append([Paragraph(str(c), st_cell) for c in r])

    col_w = [12*mm, 21*mm, 13*mm, 24*mm, 20*mm, 25*mm, 22*mm, 22*mm, 22*mm, 64*mm]
    t = RLTable(data, colWidths=col_w, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#64748B")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story = [
        Paragraph("Таблица 1. Ординаты клеток от ОП, мм (доковый чертёж под ремонт пробоины 4×2 м, ЛБ, 10 шп.)", st_title),
        t,
        Paragraph("Примечания: 1) На ЛБ между переборками 9 и 11 шп. клетки не устанавливаются (вырез 9.55–10.45 шп., s = 57500–62500 мм от носа). "
                  "2) Усиленные клетки К2д и К3д (2000х1500 мм) стоят на переборках 9 и 11 шп., на ПрБ на миделе — компенсирующая клетка Кср-ПрБ (2000х1500 мм). "
                  "3) К1 и К4 перенесены на переборки 5 и 13 шп. (пологое днище); ординаты на 5 и 13 шп. — оценка, уточнить по месту. "
                  "4) Кормовые дополнительные клетки Ккорм-ЛБ, Ккорм-ПрБ (1800х1600 мм, s = 117320 мм, y = 1500 мм) подгоняются по месту.", st_note),
    ]
    rl_doc.build(story)
    print(f"Generated {docx_out} and {pdf_out}")


# ---------------------------------------------------------------------------
# 2. Structured Report Content Generator (shared by DOCX, PDF, MD)
# ---------------------------------------------------------------------------

def build_report_blocks(res):
    ship = res["ship"]
    h = res["damaged_hydrostatics"]
    s = res["damaged_strength"]
    dsel = res["dock_selection"]
    dd = res["docking_drawing"]
    dstr = res["dock_strength"]
    dbal = res["dock_ballasting"]
    dstab = res["dock_stability"]
    tech = res["repair_technology"]

    blocks = []

    def sec(title, level=1):
        blocks.append(("heading", level, title))

    def para(text, bold=False):
        blocks.append(("para", text, bold))

    def tbl(caption, headers, rows, widths_cm=None):
        blocks.append(("table", caption, headers, rows, widths_cm))

    def fig(path, caption, width_cm=16.2):
        blocks.append(("fig", path, caption, width_cm))

    # --- SECTION 1 ---
    hs, hz, cs, cz = ship["hole_s"], ship["hole_z"], ship["cut_s"], ship["cut_z"]
    sec("1. Основные положения и исходные данные", 1)
    para(
        f"Целью работы является разработка расчётно-технологического проекта восстановления аварийного повреждения "
        f"корпуса надводного корабля (проект В, вариант нагрузки В1). Повреждение №3 по заданию — пробоина размером "
        f"{ship['hole_L']:.0f} м по длине корпуса и {ship['hole_H']:.0f} м по высоте на левом борту (ЛБ) в районе скулы "
        f"(зона 3 конструктивного сечения). Согласно указанию преподавателя пробоина расположена в районе мидель-шпангоута: "
        f"s = {hs[0]}–{hs[1]} м от носового веска ({tech['hole_fr'][0]}–{tech['hole_fr'][1]} шп.), z = {hz[0]}–{hz[1]} м от ОП. "
        f"Пробоина вскрывает отсек между водонепроницаемыми поперечными переборками 9 и 11 шп. (l_отс = {ship['l_comp']} м): "
        f"бортовой отсек ЛБ и скуловое междудонное пространство."
    )
    tbl("Таблица 1.1. Основные характеристики корабля В1",
        ["Параметр", "Обозначение", "Значение", "Источник"],
        [
            ["Длина наибольшая", "L_нб", f"{ship['L_nb']} м", "МУ по доковому чертежу, с. 19"],
            ["Длина по КВЛ", "L_КВЛ", f"{ship['L_kwl']} м", "Там же (20 теор. шп., шаг 5.5 м)"],
            ["Ширина на миделе", "B", f"{ship['B']} м", "Там же"],
            ["Высота борта на миделе", "H", f"{ship['H']} м", "Там же"],
            ["Водоизмещение при доковании", "D", f"{ship['D']} тс", "Табл. 4, вар. В1"],
            ["Максимальная осадка", "T", f"{ship['T']} м", "Табл. 4, вар. В1"],
            ["Абсцисса ЦТ (от миделя)", "x_G", f"{ship['x_G']} м (в корму)", "Табл. 4, вар. В1"],
            ["Аппликата ЦТ (от ОП)", "z_G", f"{ship['z_G']} м", "Табл. 4, вар. В1"],
            ["Прямолинейная килевая линия", "l_КД", f"{ship['keel_len']} м (1.3–19.5 шп.)", "Прим. 2, табл. 4"],
            ["Момент инерции миделя (целый корпус)", "J_к0", f"{ship['J_k0']} м⁴", "Табл. 1 прил. МУ прочности (интерполяция)"],
            ["Пробоина (длина × высота)", "—", f"{ship['hole_L']:.0f} × {ship['hole_H']:.0f} м, ЛБ, скула, 10 шп.", "Задание преподавателя"],
            ["Материал корпуса", "Сталь", f"{ship['steel']} (σ_т = {ship['sigma_y_ship']:.0f} кгс/см²)", "Основное МУ, с. 7"],
        ], [6.5, 2.5, 4.0, 4.0])
    para(
        "Пробоина, перенесённая на конструктивный чертёж сечения (k_H = 8.5/11.3 = 0.752; по чертежу z = 0.40…3.06 м), "
        "выводит из работы верхнюю часть скулового пояса s21 (1.36 м дуги из 2.5 м), две скуловые продольные балки p24a "
        "и нижний пояс наружного борта s15 до z = 3.06 м с одним ребром T28a. Как деформированные исключены также крайний "
        "пояс настила второго дна шириной 1.0 м (по кораблю) с одной балкой p20a, крайний стрингер второго дна s11 и нижний "
        "пояс продольной бортовой переборки высотой 1.0 м с одним ребром T26a. Плоская часть днища, горизонтальный и "
        "вертикальный кили, бортовая платформа и палубы не повреждены."
    )
    fig(os.path.join(FIG_DIR, "01_cross_section_damage3.png"),
        "Рис. 1. Конструктивное сечение: связи, выключенные пробоиной 4×2 м, и сечение корабля В1 по 10 шп. с контуром выреза")
    fig(os.path.join(FIG_DIR, "02_longitudinal_section.png"),
        "Рис. 2. Продольный разрез корабля В1 по ЛБ в районе повреждения (6–13 шп.): пробоина, вырез, затопленные помещения, клетки")

    # --- SECTION 2.1 ---
    sec("2. Подготовка к постановке в док", 1)
    sec("2.1. Расчёт посадки и остойчивости повреждённого судна", 2)
    para(
        f"Элементы ватерлинии корабля В сняты с теоретического чертежа (рис. 7а, 7б МУ по доковому чертежу): полуширины "
        f"по 21 теоретическому шпангоуту, отнесённые к B/2, проинтегрированы по правилу Симпсона. Получено: коэффициент "
        f"полноты ватерлинии α_WL = {h['alpha_wl']}, коэффициент момента инерции I_x/(L·B³) = {h['c_x']}, абсцисса ЦТ "
        f"ватерлинии x_F = {h['x_F_m']} м (в корму, транцевая корма). При V = {h['V_m3']} м³ (γ = 1.025 тс/м³) δ = {h['delta']}, "
        f"S_WL = {h['S_wl_m2']} м², q = {h['q_tf_per_cm']} тс/см. Аппликата ЦВ по формуле Норманда "
        f"z_C = T·(5/6 − δ/(3α)) = {h['z_C_m']} м, r₀ = I_x/V = {h['r_0_m']} м; начальная метацентрическая высота в доковом "
        f"состоянии h₀ = z_C + r₀ − z_G = {h['z_C_m']} + {h['r_0_m']} − {ship['z_G']} = {h['h_0_m']} м, "
        f"M_кр/1° = {h['M_kr_1deg_tfm']} тсм/град, момент, дифферентующий на 1 см, M_диф/1см = {h['M_dif_1cm_tfm']} тсм/см."
    )
    para(
        f"Затапливаются помещения ЛБ между переборками 9 и 11 шп. (l = {ship['l_comp']} м): бортовой отсек шириной "
        f"{h['b_wing_m']} м (вода до уровня забортной ватерлинии, V = {h['V_wing_m3']} м³, μ = {h['mu_wing']} — отсек с "
        f"оборудованием и трубопроводами) и скуловое междудонное пространство шириной {h['b_db_breach_m']} м высотой "
        f"{h['h_db_m']} м (V = {h['V_db_m3']} м³, μ = {h['mu_db']} — цистерна). Масса влившейся воды P_в = {h['P_water_tf']} тс, "
        f"координаты её ЦТ: x = {h['x_flood_m']} м, y = {h['y_flood_m']} м (ЛБ), z = {h['z_flood_m']} м. Посадка и "
        f"остойчивость определены методом приёма груза; бортовой отсек сообщается с морем, поэтому в поправку на свободную "
        f"поверхность входит не только собственный момент инерции i_x, но и член s·y² (s = {h['s_fs_m2']} м²): "
        f"h₁ = h₀ + P/(D+P)·(T + ΔT/2 − h₀ − z_P) − γ(i_x + s·y²)/(D+P) = {h['h_0_m']} + {h['dh_load_m']} − {h['dh_fs_m']} = {h['h_dmg_m']} м."
    )
    tbl("Таблица 2.1. Параметры посадки и остойчивости повреждённого корабля В1",
        ["Показатель", "Значение", "Допускаемое / критерий", "Вывод"],
        [
            ["Масса влившейся воды P_в", f"{h['P_water_tf']} тс", "—", "Затоплены бортовой отсек и ДД у скулы"],
            ["Приращение осадки ΔT / аварийная осадка T_ав", f"+{h['dT_cm']} см / {h['T_dmg_m']} м", "—", "Запас надводного борта достаточен"],
            ["Поправка на свободную поверхность (отсек сообщается с морем)", f"−{h['dh_fs_m']} м", "—", "Основное снижение остойчивости"],
            ["Метацентрическая высота после затопления h₁", f"{h['h_dmg_m']} м", "> 0", "Остойчивость положительная, но малая"],
            ["Аварийный крен θ_ав (на ЛБ), оценочно", f"{h['theta_deg']} град", f"θ_пал = {h['theta_deck_deg']}°; в док ≤ 0.5°", "Палуба не входит в воду; крен опасен для буксировки и докования"],
            ["Дифферент от затопления ψ_ав", f"{h['psi_m']} м ({h['psi_cm']} см) на нос", "≤ 1.0 м (в док)", "Незначительный"],
        ], [6.0, 3.3, 3.7, 4.0])
    para(
        f"Вывод по п. 2.1: корабль В1 после получения пробоины остаётся на плаву: метацентрическая высота положительна "
        f"(h₁ = {h['h_dmg_m']} м), кромка верхней палубы при расчётном крене ≈ {h['theta_deg']:.0f}° в воду не входит "
        f"(θ_пал = {h['theta_deck_deg']}°), дифферент незначителен. При таком угле метацентрическая формула даёт лишь оценку; "
        f"по МУ (практическая оценка по входу кромки палубы) состояние не критическое, но крен опасен для буксировки и "
        f"многократно превышает 0.5° для ввода в док. Мероприятия: немедленное спрямление контрзатоплением симметричных "
        f"цистерн ПрБ (или перекачкой жидких грузов на ПрБ), затем заведение пластыря на пробоину, осушение затопленных "
        f"помещений и откачка воды контрзатопления."
    )

    # --- SECTION 2.2 ---
    sec("2.2. Расчёт прочности повреждённого судна", 2)
    ci_ = s["cross_section_intact"]; cd_ = s["cross_section_damaged"]
    W_min0 = min(s["ship_W_bot0_m3"], s["ship_W_deck0_m3"])
    para(
        "Выполнен поэлементный расчёт геометрических характеристик эквивалентного бруса конструктивного мидель-шпангоута "
        "(по чертежу B = 25.9 м, H = 11.3 м) в исходном состоянии и после выключения из работы связей, попавших в пробоину "
        "4×2 м, и смежных деформированных связей (п. 1). Относительные потери жёсткости и моментов сопротивления перенесены на "
        "корабль В1, момент инерции целого корпуса которого J_к0 = 3.8 м⁴ принят интерполяцией табл. 1 приложения МУ "
        "«Расчёт прочности системы док — корабль» (корабль №1: 82 м, 1200 тс — 3 м⁴; корабль №2: 125 м, B = 12 м — 4 м⁴)."
    )
    tbl("Таблица 2.2. Результаты расчёта прочности повреждённого сечения",
        ["Характеристика", "Целое сечение", "С пробоиной 4×2 м", "Изменение"],
        [
            ["Площадь связей чертежа A, м²", f"{ci_['A_m2']}", f"{cd_['A_m2']}", f"−{s['loss_A_pct']}%"],
            ["Отстояние нейтр. оси чертежа z_н.о, м", f"{ci_['z_na_m']}", f"{cd_['z_na_m']}", "смещение вверх"],
            ["Момент инерции чертежа I_y, м⁴", f"{ci_['I_y_m4']}", f"{cd_['I_y_m4']}", f"−{s['loss_I_pct']}%"],
            ["Момент сопротивления чертежа по днищу W_дн, м³", f"{ci_['W_bot_m3']}", f"{cd_['W_bot_m3']}", f"−{s['loss_W_bot_pct']}%"],
            ["Момент сопротивления чертежа по палубе W_п, м³", f"{ci_['W_deck_m3']}", f"{cd_['W_deck_m3']}", f"−{s['loss_W_deck_pct']}%"],
            ["Момент инерции корабля В1 J_к, м⁴", f"{s['ship_J_k0_m4']}", f"{s['ship_J_k_dmg_m4']}", f"−{s['loss_I_pct']}%"],
            ["W корабля В1 по днищу, м³", f"{s['ship_W_bot0_m3']}", f"{s['ship_W_bot_dmg_m3']}", f"−{s['loss_W_bot_pct']}%"],
            ["W корабля В1 по палубе (минимальный), м³", f"{s['ship_W_deck0_m3']}", f"{s['ship_W_deck_dmg_m3']}", f"−{s['loss_W_deck_pct']}%"],
        ], [6.5, 3.2, 3.5, 3.8])
    para(
        f"По формуле (1) основного МУ изгибающий момент на тихой воде M = D·L/200 = {s['M_still_tfm']} тсм. "
        f"Добавочный момент от массы влившейся воды в миделевом отсеке ΔM_в = P_в·L/8 = {s['dM_water_tfm']} тсм (принят в запас), "
        f"суммарный расчётный момент M_расч = {s['M_calc_still_tfm']} тсм. Действующие напряжения по формуле (2): "
        f"σ = M_расч / W_min = {s['sigma_still_kgcm2']} кгс/см² ({s['ratio_still_to_sigma_y']*100:.1f}% от σ_т = {s['sigma_y_kgcm2']:.0f} кгс/см²). "
        f"С учётом волнового момента M_волн = D·L/30 = {s['M_wave_tfm']} тсм напряжения составляют "
        f"σ_волн = {s['sigma_wave_kgcm2']} кгс/см² << σ_т (случай «б» по п. 2.2.7 основного МУ). "
        f"Вывод: пробоина 4×2 м у скулы снижает момент сопротивления по днищу на {s['loss_W_bot_pct']}%, по палубе — на "
        f"{s['loss_W_deck_pct']}%; общая продольная прочность корабля В1 обеспечена, переход (буксировка) на СРЗ допускается "
        f"своим корпусом при волнении не более 3 баллов после спрямления и постановки пластыря."
    )

    # --- SECTION 2.3.1 ---
    sec("2.3. Подготовка дока и судна к докованию", 2)
    sec("2.3.1. Анализ и выбор плавучего дока", 3)
    dock_rows = []
    for d in dsel["docks_table"]:
        ok = d["fits_capacity"] and d["fits_keel"] and d["fits_width"] and d["fits_depth"]
        verdict = ("Да" if d["fits_length_full"] else "Да, со свесами") if ok else "Нет (мал по L/P)"
        dock_rows.append([
            f"Док №{d['num']}" + (" (выбран)" if d["selected"] else ""),
            str(d["P"]), str(d["L_sp"]), str(d["B_sv"]), str(d["H_kb"]),
            f"{d['side_clearance_m']} м", verdict
        ])
    tbl("Таблица 2.3. Сравнительный анализ доков (по табл. с. 8 основного МУ)",
        ["Док", "P, тс", "L_сп, м", "B_св, м", "Глубина над КБ, м", "Зазор на борт", "Пригодность"],
        dock_rows, [3.0, 1.8, 1.8, 1.8, 2.6, 2.5, 3.5])
    para(dsel["reason"])

    # --- SECTION 2.3.2 ---
    sec("2.3.2. Модификация докового чертежа и расчёт ДОУ", 3)
    para(
        f"Согласно п. 2.3.2(б) основного МУ доковый чертёж выполнен заново в КОМПАС-3D под ремонт пробоины на ЛБ "
        f"(вырез s = {cs[0]*1000:.0f}–{cs[1]*1000:.0f} мм от носового веска, {tech['cut_fr'][0]}–{tech['cut_fr'][1]} шп.): "
        f"1) высота кильблоков h_кб = {dd['h_kb_mm']} мм (600 мм стальное основание + 750 мм сосновый брус с разборным "
        f"клиновым средним брусом + 50 мм подкладка) — для прохода рабочих и работ на днище; 2) в районе ремонта "
        f"(8.8–11.9 шп.) шаг кильблоков сгущён до 1200 мм (14 интервалов), всего {dd['n_kb_total']} кильблока; "
        f"3) на ЛБ между переборками 9 и 11 шп. клетки не устанавливаются (вырез и подход к нему); усиленные клетки "
        f"К2д-ЛБ и К3д-ЛБ 2000×1500 мм поставлены на переборки 9 и 11 шп. (п. 3.2.1 МУ: клетки совмещаются с переборками), "
        f"парные им К2д-ПрБ, К3д-ПрБ — на ПрБ, на 10 шп. ПрБ — компенсирующая клетка Кср-ПрБ; 4) концевые клетки К1 и К4 "
        f"перенесены с 3.88 и 16.32 шп., где обшивка крутая (перепад ординат по ширине клетки 210–290 мм, 12–16°), на "
        f"переборки 5 и 13 шп. в район пологого днища (перепад 40–140 мм); ординаты на 5 и 13 шп. оценены по "
        f"теоретическому чертежу и уточняются по месту; 5) клетки К2 увеличены до 1600×1200 мм."
    )
    para(
        f"Расчёт килевой дорожки (l = {ship['keel_len']} м, x_D = {dd['x_D_m']} м): концевые линейные реакции r₁ = {dd['r1_tfm']} тс/м, "
        f"r₂ = {dd['r2_tfm']} тс/м; максимальная расчётная погонная реакция с учётом упругости корпуса на миделе r_расч = {dd['r_calc_mid_tfm']} тс/м. "
        f"Наибольшая нагрузка на кильблок при шаге 1.5 м — {dd['Q_kb_max_15_tf']} тс (в сгущённой зоне при шаге 1.2 м — "
        f"{dd['Q_kb_max_12_tf']} тс), напряжения смятия в сосновой подушке σ_кб = {dd['sigma_kb_15_kgcm2']} кгс/см² "
        f"<= [σ] = {dd['sigma_dop_kb_kgcm2']} кгс/см². Суммарная жёсткость килевой дорожки Σk_кб = {dd['sum_k_kb_tfm']} тс/м."
    )
    blk_rows = []
    for b in dd["side_blocks"]:
        blk_rows.append([
            b["id"], f"{b['fr']:.2f}", f"{b['s_mm']}", f"{b['y_mm']}",
            f"{b['L_mm']}x{b['W_mm']}", f"{b['a_n']}/{b['a_k']}", f"{b['b_n']}/{b['b_k']}", f"{b['c_n']}/{b['c_k']}",
            f"{b['R_1j_tf']}", f"{b['R_2j_tf']}", f"{b['sigma_kgcm2']}"
        ])
    tbl("Таблица 2.4. Расстановка, ординаты (мм) и проверка прочности бортовых клеток",
        ["Клетка", "Шп.", "s, мм", "y, мм", "Габарит, мм", "a_н/a_к", "b_н/b_к", "c_н/c_к", "R₁, тс", "R₂, тс", "σ, кгс/см²"],
        blk_rows, [1.6, 1.1, 1.4, 1.2, 2.1, 1.5, 1.5, 1.5, 1.4, 1.4, 1.8])
    para(
        f"Проверка клеток по п. 3.2 МУ по доковому чертежу (расчётный угол крена θ_р = 5°, фактическое распределение жёсткости "
        f"α = Σk_кл/(Σk_кл + Σk_кб) = {dd['alpha_actual']}, средняя осадка опор η_ср = {dd['eta_cp_mm']} мм): "
        f"наиболее нагружена клетка {dd['max_blk_id']} с расчётным напряжением σ_max = {dd['max_stress_kl_kgcm2']} кгс/см² "
        f"<= [σ] = {dd['sigma_dop_kl_kgcm2']} кгс/см². Перенос К1 и К4 на пологое днище уменьшил высоту подушек и выровнял "
        f"нагрузку клеток; прочность ДОУ обеспечена."
    )
    prev = os.path.join(DWG_DIR, "docking_drawing_PZ6_preview.png")
    if not os.path.exists(prev):
        prev = os.path.join(DWG_DIR, "docking_drawing_modified_preview.png")
    fig(prev, "Рис. 3. Доковый чертёж корабля В1 под ремонт пробоины (КОМПАС-3D, output/drawings/docking_drawing_PZ6.cdw и .pdf)",
        width_cm=16.8)

    # --- SECTION 2.3.3 (Ballasting) ---
    sec("2.3.3. Расчёт балластировки системы «док — корабль»", 3)
    mb = dbal["mode_B"]
    hc = dbal["heel_compensation"]
    para(
        f"Расчёт балластировки выполнен по методике работы «Расчёт балластировки системы док — корабль» применительно к "
        f"кораблю В1 (D = {ship['D']:.0f} тс, {dbal['dock_load_ratio_pct']}% от грузоподъёмности Дока №2 P = 4500 тс). "
        f"Распределение весовой нагрузки задано эпюрой по 20 теоретическим столбцам (вариант II, l_шп = 5.5 м, "
        f"ΣQ_i = {dbal['sum_Q_20_tf']} тс). Рассмотрены два режима: Режим А (минимальный дифферентовочный балласт "
        f"Q'б6 = {dbal['mode_A']['Q_b_total_tf']} тс в носовом понтоне №6) и Режим Б (компенсирующая балластировка концевых "
        f"понтонов П.1 и П.6 суммарной массой Q_б = {mb['Q_b_total_tf']:.0f} тс, загрузка дока {dbal['dock_load_ratio_modeB_pct']}%) "
        f"для уменьшения прогиба дока и управления напряжённым состоянием днища при вварке вставки (п. 4.3 основного МУ)."
    )
    bal_rows = []
    for j in range(6):
        bal_rows.append([
            f"Понтон {j+1}", f"{dbal['arms_p_m'][j]:+.2f}", f"{dbal['Q_k_ship_tf'][j]:.2f}",
            f"{dbal['mode_A']['Q_b_tf'][j]:.2f}", f"{dbal['mode_A']['P_i_tf'][j]:+.2f}",
            f"{mb['Q_b_tf'][j]:.2f}", f"{mb['gamma_V_tf'][j]:.2f}", f"{mb['P_i_tf'][j]:+.2f}",
        ])
    tbl("Таблица 2.5. Ведомость расчёта балластировки Дока №2 (сравнение Режима А и Режима Б)",
        ["Понтон", "Плечо X_j, м", "Вес корабля Q_кj, тс", "Режим А Q_бj, тс", "Режим А P_j, тс", "Режим Б Q_бj, тс", "Режим Б γV_пj, тс", "Режим Б P_j, тс"],
        bal_rows, [1.8, 1.8, 2.3, 2.2, 2.1, 2.2, 2.3, 2.3])
    para(
        f"Проверка трёх условий балластировки для Режима Б (П.1: {mb['Q_b_tf'][0]:.2f} тс, П.6: {mb['Q_b_tf'][5]:.2f} тс): "
        f"1) условие отсутствия дифферента: ΣQ_кj·X_кj + ΣQ_бj·X_бj = {mb['M_trim_residual_tfm']:.3f} тсм ≈ 0 (выполнено); "
        f"2) условие отсутствия крена (плечо между центрами бортовых балластных отсеков 2Y_отс = B_вн/2 = {hc['two_Y_ots_m']} м): "
        f"при вырезке повреждённых конструкций массой {hc['m_blk_t']} т на ЛБ (y = {hc['y_blk_m']} м) возникает кренящий момент "
        f"M_кр.выр = {hc['M_kr_cutout_tfm']} тсм, который компенсируется перекачкой {hc['Q_kr_cutout_tf']} тс балласта на ПрБ "
        f"(по {hc['Q_kr_cutout_per_mid_pontoon_tf']} тс в П.3 и П.4); при поперечном смещении корабля от ДП на 0.5 м к ПрБ "
        f"(для расширения рабочего фронта у ЛБ) кренящий момент {hc['M_kr_shift_tfm']} тсм уравновешивается перемещением "
        f"{hc['Q_kr_shift_tf']} тс балласта ({hc['Q_kr_shift_per_pontoon_tf']} тс на каждый понтон); "
        f"3) условие прочности: изгибающий момент системы на миделе снижается с {dbal['mode_A']['M_mid_tfm']} тсм до "
        f"M_c = {mb['M_mid_tfm']} тсм (|M_c| << M_доп = 20000 тсм), сохраняется небольшой прогиб дока при сварке."
    )
    fig(os.path.join(FIG_DIR, "03b_dock_ballasting.png"),
        "Рис. 4. Эпюра весовой нагрузки корабля В1 (20 столбцов) и баланс нагрузок по 6 понтонам Дока №2 (Режим Б)")

    # --- SECTION 2.3.4 (Strength) ---
    sec("2.3.4. Перерасчёт прочности системы «док — корабль»", 3)
    dp = dstr["dock_params"]
    para(
        f"Расчёт выполнен по методическим указаниям «Расчёт прочности системы док — корабль» применительно к Доку №2 "
        f"(L_д = {dp['L_d']} м, n = {dp['n_p']} понтонов длиной l_п = {dp['l_p']} м, P = {dp['P_dock']} тс, "
        f"M_доп = {dp['M_dop']:.0f} тсм, J_д = {dp['J_d']} м⁴, ослабленное сечение лацпортом на середине 2-го понтона "
        f"x_осл = {dstr['x_weak_m']} м, J'_д = 0.8·J_д = {dp['J_d_weak']:.2f} м⁴, [σ] = {dp['sigma_dop']:.0f} кгс/см²). "
        f"Корабль установлен миделем в мидель дока (X_g' = {dstr['X_g_prime_m']} м, η = {dstr['eta']}, b = {dstr['b_coef']}); "
        f"свесы оконечностей одинаковы, на стапель-палубе 98.35 м килевой линии. Для устранения дифферента "
        f"(M_диф = {dstr['M_dif_tfm']} тсм) в носовой крайний понтон №6 принят балласт Q'б6 = {dstr['Q_b_prime_tf'][5]} тс."
    )
    p_rows = []
    for i in range(6):
        n_val = f"{dstr['N_sec_tf'][i]:.2f}" if i < 5 else "0.00"
        m_val = f"{dstr['M_sec_tfm'][i]:.1f}" if i < 5 else "0.0"
        p_rows.append([
            f"Понтон {i+1}", f"{dstr['Q_k_tf'][i]:.2f}", f"{dstr['Q_b_prime_tf'][i]:.2f}",
            f"{dstr['gamma_V_tf'][i]:.2f}", f"{dstr['P_i_tf'][i]:.2f}", n_val, m_val
        ])
    tbl("Таблица 2.6. Нагрузки на понтоны, перерезывающие силы и изгибающие моменты системы M_c(x) (Режим А)",
        ["Понтон / сеч.", "Вес корабля Q_кi, тс", "Балласт Q'бi, тс", "Поддержание γV_i, тс", "Нагрузка P_i, тс", "N_c (справа), тс", "M_c (справа), тсм"],
        p_rows, [2.4, 2.5, 2.3, 2.5, 2.3, 2.5, 2.5])
    ci = dstr["intact_ship_case"]
    cd = dstr["damaged_ship_case"]
    tbl("Таблица 2.7. Прочность Дока №2 при целом корпусе и на этапе выреза",
        ["Показатель", "Целый корпус (до выреза)", "Этап выреза (связи пробоины удалены)", "Допускаемое значение"],
        [
            ["Момент инерции корабля J_к, м⁴", f"{ci['J_k_m4']}", f"{cd['J_k_m4']}", "—"],
            ["Отношение жёсткостей α = J_к / J_д", f"{ci['alpha']}", f"{cd['alpha']}", "—"],
            ["Параметр упругого основания u", f"{ci['u']}", f"{cd['u']}", "—"],
            ["Момент от упругого основания M_у.о(0), тсм", f"{ci['M_yo_0_tfm']}", f"{cd['M_yo_0_tfm']}", "—"],
            ["Изгибающий момент дока на миделе M_д(0), тсм", f"{ci['M_d_0_tfm']}", f"{cd['M_d_0_tfm']}", f"|M| ≤ {dp['M_dop']:.0f} тсм"],
            ["Момент в ослабленном сечении (x = −25.25 м), тсм", f"{ci['M_d_weak_tfm']}", f"{cd['M_d_weak_tfm']}", f"|M| ≤ {dp['M_dop']:.0f} тсм"],
            ["Напряжения в топ-палубе σ_т.п, кгс/см²", f"{ci['sigma_tp_kgcm2']}", f"{cd['sigma_tp_kgcm2']}", f"≤ {dp['sigma_dop']:.0f} кгс/см²"],
        ], [6.5, 3.5, 3.8, 3.2])
    dM_pct = (abs(cd['M_d_0_tfm']) / abs(ci['M_d_0_tfm']) - 1.0) * 100.0
    para(
        f"Вывод по п. 2.3.4: удаление связей в районе пробоины снижает жёсткость корпуса (α уменьшается с {ci['alpha']} до "
        f"{cd['alpha']}), и доля изгибающего момента, воспринимаемая доком, растёт на {dM_pct:.1f}% (с {ci['M_d_0_tfm']} до "
        f"{cd['M_d_0_tfm']} тсм). Действующий момент составляет {abs(cd['M_d_0_tfm'])/dp['M_dop']*100:.1f}% от M_доп, напряжения "
        f"в ослабленном лацпортом сечении ({cd['sigma_tp_kgcm2']} кгс/см²) в {dp['sigma_dop']/cd['sigma_tp_kgcm2']:.1f} раза ниже "
        f"допускаемых. С компенсирующей балластировкой (Режим Б, п. 2.3.3) изгибающий момент системы снижается дополнительно."
    )
    fig(os.path.join(FIG_DIR, "03_dock_strength_diagrams.png"),
        "Рис. 5. Схема нагружения Дока №2, эпюры перерезывающих сил N_c(x) и изгибающих моментов M_c(x), M_д(x)")

    # --- SECTION 2.3.5 (Stability) ---
    sec("2.3.5. Перерасчёт остойчивости системы «док — корабль»", 3)
    cr = dstab["critical"]
    wk = dstab["working"]
    para(
        f"Расчёт остойчивости выполнен по методическим указаниям «Расчёты остойчивости системы док — корабль» "
        f"для дока грузоподъёмностью 4500 тс (L_д = 102 м, B = 28 м, H_п = 3.8 м, H_д = 13.0 м, D₂ = 5000 тс, Z_G2 = 3.6 м, "
        f"6 понтонов с 5 продольными переборками) при высоте кильблоков h_кб = 1.4 м и парусности по варианту 1 "
        f"с учётом поправочного коэффициента K_попр(H_WL) по рис. 5 МУ. Корабль ставится в док после осушения "
        f"затопленных помещений, поэтому весовые данные системы соответствуют доковому водоизмещению D = {ship['D']:.0f} тс."
    )
    stab_crit_rows = []
    for r_c in cr["rows"]:
        stab_crit_rows.append([
            r_c["name"], f"{r_c['F_m2']}", f"{r_c['Z_sp_m']}", f"{r_c['H_wl_m']}",
            f"{r_c['K_popr']}", f"{r_c['M_stat_tfm']}", f"{r_c['Z_dn_m']}", f"{r_c['M_dyn_tfm']}",
        ])
    tbl("Таблица 2.8. Расчёт парусности и кренящих моментов в критическом положении (T' = 5.2 м, ветер 6 баллов)",
        ["Участок", "F_i, м²", "Z_ст, м", "H_WL, м", "K_попр", "M_ст, тсм", "Z_дн, м", "M_дн, тсм"],
        stab_crit_rows, [3.4, 1.5, 1.6, 1.6, 1.5, 2.2, 1.8, 2.4])
    stab_work_rows = []
    for r_w in wk["rows"]:
        stab_work_rows.append([
            r_w["name"], f"{r_w['F_m2']}", f"{r_w['Z_sp_m']}", f"{r_w['H_wl_m']}",
            f"{r_w['K_popr']}", f"{r_w['M_12_tfm']}",
        ])
    tbl("Таблица 2.9. Расчёт парусности и кренящего момента в рабочем положении (T'' = 2.70 м, ураган 12 баллов)",
        ["Участок", "F_рб, м²", "Z_ст (от СП), м", "H_WL, м", "K_попр", "M_рб, тсм"],
        stab_work_rows, [4.5, 2.2, 2.7, 2.2, 2.2, 3.2])
    tbl("Таблица 2.10. Сводные результаты расчёта остойчивости системы «док — корабль»",
        ["Расчётный случай", "Осадка T, м", "h, м", "M₀, тсм/град", "M_кр, тсм", "Расчётный крен θ, град", "Допуск [θ], град"],
        [
            ["Критическое положение, статика (6 баллов)", f"{cr['T_crit_m']}", f"{cr['h_crit_m']}", f"{cr['M_0_crit_tfm']}", f"{cr['M_kr_I_tfm']}", f"{cr['theta_stat_deg']}°", "≤ 2.0°"],
            ["Критическое положение, шквал (6 баллов, К_дин=2)", f"{cr['T_crit_m']}", f"{cr['h_crit_m']}", f"{cr['M_0_crit_tfm']}", f"{cr['M_kr_II_tfm']}", f"{cr['theta_dyn_deg']}°", "≤ 3.0°"],
            ["Рабочее положение, ураган (12 баллов, норм.)", f"{wk['T_work_m']}", f"{wk['h_work_m']}", f"{wk['M_0_work_tfm']}", f"{wk['M_rb_II_tfm']}", f"{wk['theta_work_deg']}°", "≤ 3.0°"],
            ["Рабочее положение, ураган (с запасом К_дин=2)", f"{wk['T_work_m']}", f"{wk['h_work_m']}", f"{wk['M_0_work_tfm']}", f"{wk['M_rb_II_tfm']}", f"{wk['theta_work_k2_deg']}°", "≤ 3.0°"],
        ], [5.2, 1.8, 1.5, 2.2, 2.0, 2.3, 2.0])
    para(
        "Вывод по п. 2.3.5: с учётом поправки на свободные поверхности остаточного балласта и высотного коэффициента ветра "
        "остойчивость системы «Док №2 — корабль В1» во всех расчётных случаях обеспечена с большим запасом. Постановку "
        "проводить при ветре не более 6 баллов с постоянным контролем балластировки."
    )
    fig(os.path.join(FIG_DIR, "04_dock_stability_scheme.png"),
        "Рис. 6. Схема расчётных положений системы «док — корабль» и диаграмма углов крена")

    # --- SECTION 2.3.6 ---
    sec("2.3.6. Мероприятия по подготовке судна к докованию", 3)
    para(
        f"1) Спрямление корабля контрзатоплением симметричных цистерн ПрБ или перекачкой жидких грузов на ПрБ. "
        f"2) Заведение мягкого пластыря на пробоину (ЛБ, {tech['hole_fr'][0]}–{tech['hole_fr'][1]} шп., z = {hz[0]}–{hz[1]} м) "
        f"и осушение затопленных помещений ({h['P_water_tf']} тс воды) с последующей откачкой воды контрзатопления — крен ≤ 0.5°, "
        f"дифферент ≤ 1.0 м. 3) Контроль состояния переборок 9 и 11 шп. и настила второго дна в смежных отсеках. "
        f"4) Сдача переменных грузов, дегазация и зачистка цистерн в районе 9–11 шп. перед огневыми работами. "
        f"5) Выкладка ДОУ в Доке №2 по новому доковому чертежу: 72 кильблока, клетки ЛБ на 5, 7, 9, 11 и 13 шп., ПрБ — "
        f"дополнительно на 10 шп.; 50-мм стальные прокладки в оконечностях."
    )

    # --- SECTION 3 ---
    sec("3. Ремонт в доке, изготовление вставки", 1)
    para(
        f"3.1. Размеры выреза и вставки. После уточнения границ повреждения вырез принимается прямоугольным со скруглёнными "
        f"углами (R ≥ 100 мм): по длине {tech['l_blk_m']} м — от пробоины 4 м до ближайших шпангоутов (флоров) за её пределами "
        f"({tech['cut_fr'][0]}–{tech['cut_fr'][1]} шп.), по высоте от z = {cz[0]} до {cz[1]} м ({tech['girth_m']} м по обводу "
        f"наружной обшивки). Новая конструкция — секция-вставка С-1 (скуловая наружная обшивка с 5 продольными балками и "
        f"поперечным набором) массой {tech['m_s1_t']} т; деформированные внутренние связи ({tech['m_inner_t']} т) заменяются "
        f"индивидуально. Общая масса заменяемых конструкций {tech['m_total_t']} т; вставка подаётся доковым краном "
        f"(г/п 10–15 тс) без разбивки на части."
    )
    tbl("Таблица 3.1. Состав заменяемых конструкций",
        ["Элемент", "Размеры", "Масса, т"],
        [[x["id"], x["dims"], str(x["mass_t"])] for x in tech["sections"]],
        [9.5, 4.5, 3.0])
    para(
        "3.2. Технология демонтажа: перед началом резки по неповреждённому корпусу пробивается световая линия для фиксации "
        "упругой линии корпуса. Вырезка ведётся от середины пробоины к кромкам выреза: сначала наружная обшивка, затем "
        "продольный и поперечный набор; деформированные пояса настила второго дна и продольной переборки удаляются после "
        "установки временных подкреплений. Переборки 9 и 11 шп. не затрагиваются, общая прочность корпуса при демонтаже "
        "обеспечивается (потеря W по днищу не более 6%)."
    )
    para(
        "3.3. Снятие присоединительных размеров: выполняется после зачистки кромок выреза с помощью шаблонов по шпангоутам "
        "и лазерного тахеометра относительно базовых линий (ОП, ДП, световая линия); фактическая геометрия кромок передаётся "
        "в корпусной цех для окончательной обрезки вставки."
    )
    para(
        f"3.4. Обоснование метода восстановления: выбран секционный метод (замена повреждённого участка заранее "
        f"изготовленной секцией-вставкой) с индивидуально-последовательной заменой внутренних связей. Секционно-блочный "
        f"метод при пробоине 4×2 м избыточен (объём замены около {tech['m_total_t']:.1f} т), а полностью "
        f"индивидуально-последовательный удлиняет стоянку в доке. Изготовление вставки в цехе параллельно демонтажу "
        f"сокращает пребывание корабля в доке до {tech['dock_stay_days']} сут."
    )

    # --- SECTION 4 ---
    sec("4. Окончательное восстановление", 1)
    para(
        "4.1. Стыкование и сращивание: выполняется в Доке №2 за одну доковую операцию. Свободный проход между левым "
        "бортом корабля В1 и башней дока 5.5 м позволяет подать вставку на судовозной тележке или краном и "
        "спозиционировать её гидравлическими домкратами и талрепами."
    )
    para(
        "4.2. Компенсация погрешностей: вставка изготавливается с технологическим припуском 30 мм по кромкам, который "
        "причерчивается и обрезается по месту; стыки продольных балок выполняются со смещением относительно стыков "
        "обшивки, в труднодоступных узлах набора предусмотрены забойные вставки (~300 мм)."
    )
    para(
        f"4.3. Оценка остаточных напряжений: согласно п. 4.3 основного МУ напряжения от сварки не должны превышать "
        f"0.2·σ_т = {tech['sigma_res_dop_kgcm2']:.0f} кгс/см². Вварка ведётся обратноступенчатым способом от середины "
        f"к краям, сначала поперечные стыки, затем продольные пазы, под контролем световой линии; при прогибе дока "
        f"(M_д = {cd['M_d_0_tfm']} тсм) днищевые связи корпуса растянуты, что снижает риск потери устойчивости вваренных листов."
    )
    tbl("Таблица 4.1. Перечень заменяемого и демонтируемого оборудования (затопленные помещения 9–11 шп. ЛБ)",
        ["№", "Наименование оборудования / систем", "Кол-во", "Масса, кг", "Этап монтажа"],
        [[str(e["pos"]), e["name"], e["qty"], str(e["mass_kg"]), e["install"]] for e in tech["equipment_list"]],
        [1.0, 6.2, 2.0, 2.0, 5.8])
    fig(os.path.join(FIG_DIR, "05_block_and_fitting_schemes.png"),
        "Рис. 7. Секция-вставка С-1, схема снятия присоединительных размеров и подачи вставки в Доке №2")

    sec("4.5. Линейный график восстановления и состав графической части", 2)
    tbl("Таблица 4.2. Ведомость операций графика восстановления",
        ["Поз.", "Наименование технологической операции", "Начало, сут.", "Длит., сут.", "Место выполнения"],
        [[str(x["pos"]), x["name"], str(x["start"]), str(x["dur"]), x["place"]] for x in tech["schedule"]],
        [1.2, 8.8, 2.0, 2.0, 3.0])
    fig(os.path.join(FIG_DIR, "06_repair_schedule.png"),
        "Рис. 8. Линейный график работ по восстановлению корабля В1 в Доке №2")
    para(
        "Графическая часть: новый доковый чертёж (КОМПАС-3D, А3, output/drawings/docking_drawing_PZ6.cdw) с видами "
        "«Мальтийский способ постановки» и «Постановка на килевую дорожку и клетки» (72 кильблока, зона сгущения КБ, "
        "клетки на переборках 5–13 шп., пробоина и вырез ЛБ), узлами «Кильблок» и «Клетка» М 1:50, сечением по 10 шп. "
        "М 1:200, условными обозначениями и техническими требованиями; рис. 1–2 (поперечное сечение и продольный разрез "
        "в районе повреждения), рис. 7 (вставка, снятие присоединительных размеров, стыкование), рис. 8 (линейный график)."
    )
    para(
        f"Заключение: пробоина 4×2 м у скулы ЛБ на миделе приводит к затоплению бортового отсека и скулового междудонного "
        f"пространства ({h['P_water_tf']} тс воды) и крену около {h['theta_deg']:.0f}° при положительной остойчивости; общая "
        f"прочность корпуса снижается незначительно (σ = {s['sigma_still_kgcm2']} кгс/см² << σ_т), буксировка допустима после "
        f"спрямления и постановки пластыря. Ремонт выполняется в Доке №2 (свесы оконечностей по 9.5 м) по новому доковому "
        f"чертежу с клетками на переборках и пологом днище; замена конструкций — секцией-вставкой {tech['l_blk_m']} × "
        f"{tech['girth_m']} м ({tech['m_total_t']} т), общая продолжительность {tech['total_duration_days']} сут., в доке — "
        f"{tech['dock_stay_days']} сут. Все проверяемые критерии прочности и остойчивости выполняются."
    )

    return blocks


# ---------------------------------------------------------------------------
# 3. Build Explanatory Note (DOCX, PDF, MD)
# ---------------------------------------------------------------------------

def write_docx_report(res, blocks):
    doc = docx.Document()
    for sec in doc.sections:
        sec.left_margin = Cm(2.5)
        sec.right_margin = Cm(1.5)
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)

    # Title page
    add_p(doc, "МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ",
          bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, space_after=2)
    add_p(doc, "Федеральное государственное бюджетное образовательное учреждение высшего образования\n"
               "«Санкт-Петербургский государственный морской технический университет»",
          bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, space_after=4)
    add_p(doc, "Военный учебный центр", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, space_after=36)
    add_p(doc, "ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=16, space_after=10)
    add_p(doc, "к практической работе по курсу «Технология ремонта корпусов судов»",
          align=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=8)
    add_p(doc, "Тема: «Восстановление аварийного повреждения корпуса корабля В (вариант В1) с повреждением №3 (пробоина 4×2 м, ЛБ, 10 шп.) в плавучем Доке №2»",
          bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=65)
    add_p(doc, "Выполнил: студент взвода Л-21\nПроценко К.С.\nПроверил: преподаватель Рудаков Н.В.",
          align=WD_ALIGN_PARAGRAPH.RIGHT, size=12, space_after=80)
    add_p(doc, "Санкт-Петербург\n2026", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
    doc.add_page_break()

    for blk in blocks:
        kind = blk[0]
        if kind == "heading":
            add_h(doc, blk[2], level=blk[1])
        elif kind == "para":
            add_p(doc, blk[1], bold=blk[2])
        elif kind == "table":
            add_p(doc, blk[1], bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, size=11, space_after=3)
            add_styled_table(doc, blk[2], blk[3], col_widths_cm=blk[4], font_size=9.5)
        elif kind == "fig":
            add_img(doc, blk[1], blk[2], width_cm=blk[3])

    out_path = os.path.join(OUT_DIR, "explanatory_note.docx")
    doc.save(out_path)
    print(f"Generated {out_path}")


def write_pdf_report(res, blocks, font_reg, font_bold, font_it):
    out_path = os.path.join(OUT_DIR, "explanatory_note.pdf")
    rl_doc = SimpleDocTemplate(out_path, pagesize=A4, leftMargin=22*mm, rightMargin=15*mm, topMargin=18*mm, bottomMargin=18*mm)

    st_title_org = ParagraphStyle("Org", fontName=font_bold, fontSize=12, leading=16, alignment=TA_CENTER, spaceAfter=6)
    st_title_main = ParagraphStyle("Main", fontName=font_bold, fontSize=15, leading=20, alignment=TA_CENTER, spaceBefore=35, spaceAfter=12)
    st_title_sub = ParagraphStyle("Sub", fontName=font_reg, fontSize=12, leading=16, alignment=TA_CENTER, spaceAfter=16)
    st_h1 = ParagraphStyle("H1", fontName=font_bold, fontSize=13, leading=17, spaceBefore=12, spaceAfter=5, keepWithNext=True)
    st_h2 = ParagraphStyle("H2", fontName=font_bold, fontSize=11.5, leading=15, spaceBefore=9, spaceAfter=4, keepWithNext=True)
    st_p = ParagraphStyle("P", fontName=font_reg, fontSize=10.5, leading=14.5, alignment=TA_JUSTIFY, spaceAfter=5)
    st_cap = ParagraphStyle("Cap", fontName=font_it, fontSize=9.5, leading=12.5, alignment=TA_CENTER, spaceBefore=2, spaceAfter=8)
    st_tcap = ParagraphStyle("TCap", fontName=font_bold, fontSize=10, leading=13, alignment=TA_LEFT, spaceBefore=6, spaceAfter=3, keepWithNext=True)
    st_th = ParagraphStyle("TH", fontName=font_bold, fontSize=8.2, leading=10, alignment=TA_CENTER)
    st_tc = ParagraphStyle("TC", fontName=font_reg, fontSize=8.0, leading=10, alignment=TA_CENTER)
    st_tl = ParagraphStyle("TL", fontName=font_reg, fontSize=8.0, leading=10, alignment=TA_LEFT)

    story = [
        Paragraph("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ", st_title_org),
        Paragraph("ФГБОУ ВО «Санкт-Петербургский государственный морской технический университет»", st_title_org),
        Paragraph("Военный учебный центр", st_title_org),
        Paragraph("ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", st_title_main),
        Paragraph("к практической работе по курсу «Технология ремонта корпусов судов»", st_title_sub),
        Paragraph("Тема: «Восстановление аварийного повреждения корпуса корабля В (вариант В1) с повреждением №3 (пробоина 4×2 м, ЛБ, 10 шп.) в плавучем Доке №2»",
                  ParagraphStyle("SubB", parent=st_title_sub, fontName=font_bold)),
        Spacer(1, 50 * mm),
        Paragraph("Выполнил: студент взвода Л-21<br/>Проценко К.С.<br/>Проверил: преподаватель Рудаков Н.В.",
                  ParagraphStyle("R", fontName=font_reg, fontSize=11, leading=16, alignment=2)),
        Spacer(1, 45 * mm),
        Paragraph("Санкт-Петербург — 2026", st_title_sub),
        PageBreak(),
    ]

    avail_w = 173 * mm  # 210 - 22 - 15
    for blk in blocks:
        kind = blk[0]
        if kind == "heading":
            story.append(Paragraph(blk[2], st_h1 if blk[1] == 1 else st_h2))
        elif kind == "para":
            story.append(Paragraph(blk[1], st_p))
        elif kind == "table":
            story.append(Paragraph(blk[1], st_tcap))
            headers, rows, w_cm = blk[2], blk[3], blk[4]
            data = [[Paragraph(h, st_th) for h in headers]]
            for r in rows:
                data.append([Paragraph(str(c), st_tl if (j == 0 and len(str(c)) > 16) else st_tc) for j, c in enumerate(r)])
            if w_cm:
                s_w = sum(w_cm)
                col_w = [avail_w * (w / s_w) for w in w_cm]
            else:
                col_w = [avail_w / len(headers)] * len(headers)
            t = RLTable(data, colWidths=col_w, repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#64748B")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ]))
            story.append(t)
            story.append(Spacer(1, 4 * mm))
        elif kind == "fig":
            img_path, caption, w_cm = blk[1], blk[2], blk[3]
            from PIL import Image as PILImage
            with PILImage.open(img_path) as im:
                iw, ih = im.size
            w_pt = min(avail_w, w_cm * 10 * mm)
            h_pt = w_pt * (ih / iw)
            if h_pt > 215 * mm:
                h_pt = 215 * mm
                w_pt = h_pt * (iw / ih)
            story.append(RLImage(img_path, width=w_pt, height=h_pt))
            story.append(Paragraph(caption, st_cap))

    rl_doc.build(story)
    print(f"Generated {out_path}")


def write_md_report(res, blocks):
    lines = [
        "# Пояснительная записка: Восстановление аварийного повреждения №3 корабля В1 в Доке №2\n",
    ]
    for blk in blocks:
        kind = blk[0]
        if kind == "heading":
            lines.append(f"\n{'#' * blk[1]} {blk[2]}\n")
        elif kind == "para":
            lines.append(f"{blk[1]}\n")
        elif kind == "table":
            lines.append(f"\n**{blk[1]}**\n")
            headers, rows = blk[2], blk[3]
            lines.append("| " + " | ".join(headers) + " |")
            lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
            for r in rows:
                lines.append("| " + " | ".join(str(c) for c in r) + " |")
            lines.append("")
        elif kind == "fig":
            rel = os.path.relpath(blk[1], OUT_DIR).replace("\\", "/")
            lines.append(f"\n![{blk[2]}]({rel})\n*{blk[2]}*\n")

    out_path = os.path.join(OUT_DIR, "explanatory_note.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Generated {out_path}")


def write_readme(res):
    h = res["damaged_hydrostatics"]
    s = res["damaged_strength"]
    dd = res["docking_drawing"]
    dbal = res["dock_ballasting"]
    dstr = res["dock_strength"]
    dstab = res["dock_stability"]
    tech = res["repair_technology"]

    content = f"""# Расчётно-технологический проект восстановления аварийного повреждения корпуса судна (Корабль В1, пробоина 4×2 м, Док №2)

Выполнил: **студент взвода Л-21 Проценко К.С.** (СПбГМТУ, Военный учебный центр).  
Проект выполнен строго в соответствии с методическими указаниями из папки `guides/` и исходными данными (включая выполненные расчёты `ballasting.docx`, `durability.mcdx`, `stability.docx`) из `data/`.

## Основные результаты
- **Повреждение №3**: пробоина **4 × 2 м** на левом борту (ЛБ) у скулы, середина на миделе (9.64–10.36 шп., z = 0.3–2.3 м); затоплены бортовой отсек и скуловое междудонное пространство между переборками 9 и 11 шп.
- **Посадка и остойчивость повреждённого корабля** (ватерлиния по теоретическому чертежу, α_WL = {h['alpha_wl']}): вода **{h['P_water_tf']} тс**, осадка +{h['dT_cm']} см, h₀ = {h['h_0_m']} м → h₁ = **{h['h_dmg_m']} м** (с учётом отсека, сообщающегося с морем), крен **≈{h['theta_deg']}°** (вход кромки палубы в воду {h['theta_deck_deg']}°), дифферент **{h['psi_m']} м**. Перед доком: спрямление, пластырь, осушение (крен ≤ 0.5°).
- **Прочность повреждённого корабля**: потеря момента сопротивления по днищу **{s['loss_W_bot_pct']}%**, по палубе **{s['loss_W_deck_pct']}%**; напряжения на тихой воде **{s['sigma_still_kgcm2']} кгс/см²** (на волне {s['sigma_wave_kgcm2']} кгс/см²) << σ_т = 4000 кгс/см². Буксировка на СРЗ допустима.
- **Док**: **Док №2** ($P = 4500$ тс, $L_{{СП}} = 101$ м, $B_{{св}} = 23.0$ м, 6.0 м над кильблоками) — проходит по ширине, осадке, крену и дифференту; свесы оконечностей по **9.5 м** (прим. 2 к табл. 1 МУ прочности), на стапель-палубе 98.35 м килевой линии. Без свесов нужен док с L_сп ≥ 121 м (док №4).
- **Доковый чертёж (новый, КОМПАС-3D)** `output/drawings/docking_drawing_PZ6.cdw`:
  - **72 кильблока** h = **1400 мм** (шаг **1200 мм** в зоне ремонта 8.8–11.9 шп.), $\\sigma_{{кб}} = {dd['sigma_kb_15_kgcm2']} \\le 15.0$ кгс/см².
  - **Клетки на переборках и пологом днище**: ЛБ — 5, 7, 9, 11, 13 шп. (между 9 и 11 шп. клеток нет), ПрБ — то же + Кср на 10 шп.; К2д/К3д/Кср 2000×1500 мм; $\\sigma_{{кл,max}} = {dd['max_stress_kl_kgcm2']} \\le 10.0$ кгс/см², α = {dd['alpha_actual']}.
- **Балластировка**: Режим А — $Q'_{{б6}} = {dbal['mode_A']['Q_b_total_tf']}$ тс; Режим Б — $Q_{{б1}} = {dbal['mode_B']['Q_b_tf'][0]}$ тс, $Q_{{б6}} = {dbal['mode_B']['Q_b_tf'][5]}$ тс, $M_c = {dbal['mode_B']['M_mid_tfm']}$ тсм; крен от выреза ({tech['m_total_t']} т на ЛБ) — перекачка **{dbal['heel_compensation']['Q_kr_cutout_tf']} тс**.
- **Прочность системы «док — корабль»**: целый корпус $M_д(0) = {dstr['intact_ship_case']['M_d_0_tfm']}$ тсм ($\\sigma_{{т.п}} = {dstr['intact_ship_case']['sigma_tp_kgcm2']}$ кгс/см²); этап выреза $M_д(0) = {dstr['damaged_ship_case']['M_d_0_tfm']}$ тсм ($\\sigma_{{т.п}} = {dstr['damaged_ship_case']['sigma_tp_kgcm2']}$ кгс/см² $\\le 1440$).
- **Остойчивость системы «док — корабль»**: статика **{dstab['critical']['theta_stat_deg']}°** ($\\le 2^\\circ$), шквал **{dstab['critical']['theta_dyn_deg']}°** ($\\le 3^\\circ$); рабочее положение **{dstab['working']['theta_work_deg']}°** ($\\le 3^\\circ$).
- **Технология и график**: секционный метод — вставка С-1 {tech['l_blk_m']} × {tech['girth_m']} м ({tech['m_s1_t']} т) + индивидуальная замена внутренних связей ({tech['m_inner_t']} т); всего **{tech['total_duration_days']} сут.**, в доке **{tech['dock_stay_days']} сут.**

## Структура выходных файлов
- `scripts/calculations.py` — расчётное ядро (сохраняет `output/results.json`)
- `scripts/kompas_docking_drawing.py` — построение нового докового чертежа в КОМПАС-3D v23 через API (лист А3, виды, клетки, ТТ, штамп) и экспорт PDF
- `scripts/modify_kompas_drawing.py` — прежний скрипт правки копии исходного чертежа (v25), оставлен для истории
- `scripts/generate_drawings.py` — генерация расчётных графиков и схем в `output/figures/`
- `scripts/build_documents.py` — генерация отчётов и таблиц
- `output/drawings/docking_drawing_PZ6.cdw`, `.pdf` — новый доковый чертёж (КОМПАС-3D v23) и его PDF
- `output/drawings/docking_drawing_modified.cdw`, `.pdf` — прежний вариант (v25, с ошибкой привязки ДП на виде сверху)
- `output/docking_drawing_table_modified.docx`, `.pdf` — таблица 1 ординат клеток
- `output/explanatory_note.docx`, `.pdf`, `.md` — полная пояснительная записка
- `output/figures/01..06_*.png` (включая `03b_dock_ballasting.png`) — расчётные эпюры, сечения, схемы стыкования и линейный график

## Воспроизведение расчётов
```powershell
python scripts/calculations.py
python scripts/generate_drawings.py
python scripts/kompas_docking_drawing.py   # нужен КОМПАС-3D и pywin32
python scripts/build_documents.py
```
"""
    with open(os.path.join(BASE_DIR, "README.md"), "w", encoding="utf-8") as f:
        f.write(content)
    print("Generated README.md")


def main():
    res = load_results()
    font_reg, font_bold, font_it = register_cyrillic_fonts()
    build_ordinate_table_files(res, font_reg, font_bold)
    blocks = build_report_blocks(res)
    write_docx_report(res, blocks)
    write_pdf_report(res, blocks, font_reg, font_bold, font_it)
    write_md_report(res, blocks)
    write_readme(res)
    print("All final documents built successfully.")


if __name__ == "__main__":
    main()
