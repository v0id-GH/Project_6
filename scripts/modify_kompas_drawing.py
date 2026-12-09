"""
Modifies a copy of data/docking_drawing/docking_drawing_example.cdw natively
in KOMPAS-3D v25 Study via COM API (Kompas.Application.7):
  - Copies original .cdw -> output/drawings/docking_drawing_modified.cdw
  - Adds red hatched Damage #3 zone (9-11 шп. ЛБ) in side and plan views
  - Adds blue densified keelblock zone (1200 mm step) in side view
  - Crosses out conflicting Var II block and adds reinforced blocks К2д, К3д, Кср-ПрБ (2000x1500)
  - Adds supplementary Technical Requirements box in open space above title block
  - Updates title block (Вариант В1 (Повр. №3), Проценко К.С.)
  - Saves modified .cdw, exports PDF via KOMPAS-3D, renders preview PNG via pymupdf.

Note: Run outside the terminal sandbox (BypassSandbox=true) because KOMPAS-3D COM requires desktop/app activation.
"""

import os
import shutil
import subprocess
import sys
import time

import pymupdf
import win32com.client
from win32com.client import gencache

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_CDW = os.path.join(BASE_DIR, "data", "docking_drawing", "docking_drawing_example.cdw")
DWG_DIR = os.path.join(BASE_DIR, "output", "drawings")
OUT_CDW = os.path.join(DWG_DIR, "docking_drawing_modified.cdw")
OUT_PDF = os.path.join(DWG_DIR, "docking_drawing_modified.pdf")
OUT_PNG = os.path.join(DWG_DIR, "docking_drawing_modified_preview.png")
OLD_DXF = os.path.join(DWG_DIR, "docking_drawing_modified.dxf")
# Путь к КОМПАСу можно задать переменной окружения KOMPAS_EXE (по умолчанию — как у автора).
KOMPAS_EXE = os.environ.get("KOMPAS_EXE", r"D:\Ascon\Bin\kStudy.Exe")
PDF2D_DLL = os.path.join(os.path.dirname(KOMPAS_EXE), "Pdf2d.dll")


def add_line(dc, x1, y1, x2, y2, style=1, layer_num=0):
    ls = dc.LineSegments.Add()
    ls.X1 = float(x1)
    ls.Y1 = float(y1)
    ls.X2 = float(x2)
    ls.Y2 = float(y2)
    ls.Style = int(style)
    if layer_num:
        ls.LayerNumber = int(layer_num)
    ls.Update()
    return ls


def add_rect(dc, x, y, w, h, style=1, layer_num=0):
    rc = dc.Rectangles.Add()
    rc.X = float(x)
    rc.Y = float(y)
    rc.Width = float(w)
    rc.Height = float(h)
    rc.Style = int(style)
    if layer_num:
        rc.LayerNumber = int(layer_num)
    rc.Update()
    return rc


def add_text(dc, mod7, x, y, text_str, height=2.6, color_bgr=0, bold=False, layer_num=0):
    dt = dc.DrawingTexts.Add()
    dt.X = float(x)
    dt.Y = float(y)
    if layer_num:
        dt.LayerNumber = int(layer_num)
    itxt = mod7.IText(dt)
    itxt.Clear()
    for line in text_str.split("\n"):
        tl = itxt.Add()
        item = tl.Add()
        item.Str = line
        tf = mod7.ITextFont(item)
        tf.FontName = "GOST type A"
        tf.Height = float(height)
        tf.Bold = bool(bold)
        tf.Color = int(color_bgr)
        item.Update()
    dt.Update()
    return dt


def add_diag_hatch_lines(dc, x, y, w, h, step=2.4, style=2, layer_num=0):
    """Draw clipped 45-degree hatch lines inside rectangle (x, y, w, h)."""
    # Line family: Y - y = (X - x) + c, where c spans from -w to +h
    c = -w + step * 0.5
    while c < h:
        # Intersections with [0, w] x [0, h] in local coords:
        pts = []
        # lx = 0 -> ly = c
        if 0 <= c <= h:
            pts.append((0.0, c))
        # lx = w -> ly = w + c
        if 0 <= w + c <= h:
            pts.append((w, w + c))
        # ly = 0 -> lx = -c
        if 0 < -c < w:
            pts.append((-c, 0.0))
        # ly = h -> lx = h - c
        if 0 < h - c < w:
            pts.append((h - c, h))
        if len(pts) >= 2:
            add_line(dc, x + pts[0][0], y + pts[0][1], x + pts[1][0], y + pts[1][1], style=style, layer_num=layer_num)
        c += step


def add_reinforced_block(dc, mod7, cx, cy, w=4.0, h=3.0, label="", lbl_dx=-2.0, lbl_dy=2.2, layer_num=0):
    """Draw reinforced 2000x1500 mm side block (4.0x3.0 mm at M 1:500) with center crosshairs."""
    add_rect(dc, cx - w / 2.0, cy - h / 2.0, w, h, style=1, layer_num=layer_num)
    add_line(dc, cx - w / 2.0, cy, cx + w / 2.0, cy, style=2, layer_num=layer_num)
    add_line(dc, cx, cy - h / 2.0, cx, cy + h / 2.0, style=2, layer_num=layer_num)
    if label:
        add_text(dc, mod7, cx + lbl_dx, cy + lbl_dy, label, height=2.2, color_bgr=0xAA2200, bold=True, layer_num=layer_num)


def main():
    os.makedirs(DWG_DIR, exist_ok=True)
    if os.path.exists(OLD_DXF):
        os.remove(OLD_DXF)
        print("Removed obsolete DXF:", OLD_DXF)

    shutil.copy2(SRC_CDW, OUT_CDW)
    print("Copied original CDW ->", OUT_CDW)

    mod7 = gencache.EnsureModule("{69AC2981-37C0-4379-84FD-5DD2F3C0A520}", 0, 1, 0)

    proc = subprocess.Popen([KOMPAS_EXE])
    app7 = None
    for _ in range(25):
        time.sleep(1.2)
        try:
            app7 = win32com.client.GetActiveObject("Kompas.Application.7")
            break
        except Exception:
            pass
    if app7 is None:
        raise RuntimeError("Не удалось подключиться к КОМПАС-3D через COM API.")

    try:
        app7.Visible = False
        app7.HideMessage = 1  # ksHideMessageYes: suppress non-critical popups
        doc = app7.Documents.Open(OUT_CDW, False, False)
        doc2d = mod7.IKompasDocument2D(doc)
        v = doc2d.ViewsAndLayersManager.Views.View(0)
        dc = mod7.IDrawingContainer(v)

        # Create clean colored layers for repair modifications
        layers = v.Layers
        lay_dmg = layers.Add()
        lay_dmg.LayerNumber = 10
        lay_dmg.Name = "Повреждение_3"
        lay_dmg.Color = 0x0000CC  # Red in BGR
        lay_dmg.Printable = True
        lay_dmg.Visible = True
        lay_dmg.Update()

        lay_sup = layers.Add()
        lay_sup.LayerNumber = 11
        lay_sup.Name = "Доп_опоры_ремонт"
        lay_sup.Color = 0xAA2200  # Blue in BGR
        lay_sup.Printable = True
        lay_sup.Visible = True
        lay_sup.Update()

        # Coordinates verified on docking_drawing_example.cdw:
        # Bow plumb = 275.23, Stern plumb = 35.23, scale = 2.0 mm/m (1:500)
        # Damage #3 (9-11 шп., s = 54.5..65.5 m from bow): x_11 = 144.23 .. x_9 = 166.23
        x_11, x_9, x_10 = 144.23, 166.23, 155.23

        # ------------------------------------------------------------------
        # 1. Side View modifications (hull slipway=240.0, OP=241.9)
        # ------------------------------------------------------------------
        y_slip_true = 240.0
        y_op_true = 241.9
        add_rect(dc, x_11, y_op_true, x_9 - x_11, 7.6, style=1, layer_num=10)
        add_diag_hatch_lines(dc, x_11, y_op_true, x_9 - x_11, 7.6, step=2.1, style=2, layer_num=10)
        add_text(dc, mod7, x_11 - 1.0, y_op_true + 14.5, "Повр. №3 (9-11 шп. ЛБ)", height=2.3, color_bgr=0x0000CC, bold=True, layer_num=10)

        # Densified keelblocks in repair zone (8.8-11.9 шп., 14 intervals x 1200 mm -> 2.4 mm step)
        kb_x = 135.43
        while kb_x <= 169.1:
            add_rect(dc, kb_x - 0.4, y_slip_true, 0.8, 1.9, style=1, layer_num=11)
            kb_x += 2.4
        add_text(dc, mod7, 128.0, 226.5, "Участок сгущения КБ (шаг 1200, h=1400)", height=2.1, color_bgr=0xAA2200, layer_num=11)

        # ------------------------------------------------------------------
        # 2. Plan View modifications (CL y_true = 175.8 mm)
        # ------------------------------------------------------------------
        # ДП на виде сверху лежит на y = 169.28 мм (снято с векторного PDF исходного чертежа:
        # штриховая осевая и клетки варианта I/II на ±2.7…3.0 м = ±5.4…6.0 мм от неё).
        # Раньше стояло 175.8 — из-за этого все добавленные элементы плана были сдвинуты на +6.5 мм (3.25 м):
        # клетки «ЛБ» оказывались в 6.25 м от ДП (за бортом), а «ПрБ» — на килевой дорожке.
        y_cl_true = 169.28
        # Red hatched forbidden zone on Port side (9-11 шп. ЛБ: y = 177.2..186.8)
        add_rect(dc, x_11, y_cl_true + 1.4, x_9 - x_11, 9.6, style=1, layer_num=10)
        add_diag_hatch_lines(dc, x_11, y_cl_true + 1.4, x_9 - x_11, 9.6, step=2.2, style=2, layer_num=10)
        add_text(dc, mod7, x_11 - 5.0, y_cl_true + 12.2, "ВЫРЕЗ №3 (9-11 шп. ЛБ) - клетки не ставить!", height=2.2, color_bgr=0x0000CC, bold=True, layer_num=10)

        def cross_out(x1, y1, x2, y2):
            add_line(dc, x1, y1, x2, y2, style=1, layer_num=10)
            add_line(dc, x1, y2, x2, y1, style=1, layer_num=10)

        # Зачеркнуть клетку варианта II на 10.9 шп. (конфликт с вырезом); габарит снят с PDF исходного чертежа
        cross_out(143.65, 162.28, 146.44, 164.30)

        # Перенос концевых клеток К1 и К4 с крутой обшивки (3.9/4.2 и 15.9/16.3 шп., ординаты до 1045 мм)
        # на переборки 5 и 13 шп. в район пологого днища. Старые места зачёркнуты.
        cross_out(221.01, 173.67, 223.79, 175.69)   # вар. I, 3.89 шп.
        cross_out(84.68, 173.83, 87.47, 175.86)     # вар. I, 16.29 шп.
        cross_out(217.21, 162.87, 220.00, 164.89)   # вар. II, 4.24 шп.
        cross_out(88.48, 162.70, 91.26, 164.72)     # вар. II, 15.94 шп.

        def x_frame(fr):  # абсцисса шпангоута на листе: носовой весок 275.23, 0 шп. в 5 м от него, М 1:500
            return 275.23 - 2.0 * (5.0 + 5.5 * fr)

        for lbl, fr, y_m, sgn, dy in (("К1-ЛБ", 5, 2.6, +1, 2.3), ("К4-ЛБ", 13, 2.8, +1, 2.3),
                                      ("К1-ПрБ", 5, 2.6, -1, -4.4), ("К4-ПрБ", 13, 2.8, -1, -4.4)):
            add_reinforced_block(dc, mod7, x_frame(fr), y_cl_true + sgn * 2.0 * y_m, w=2.8, h=2.0,
                                 label=lbl, lbl_dx=-3.0, lbl_dy=dy, layer_num=11)

        # Add reinforced 2000x1500 mm blocks (4.0 x 3.0 mm) around cutout and compensating midship block on ПрБ
        add_reinforced_block(dc, mod7, 170.63, y_cl_true + 6.0, label="К2д-ЛБ", lbl_dx=-3.0, lbl_dy=2.4, layer_num=11)
        add_reinforced_block(dc, mod7, 139.83, y_cl_true + 6.0, label="К3д-ЛБ", lbl_dx=-5.5, lbl_dy=2.4, layer_num=11)
        add_reinforced_block(dc, mod7, 170.63, y_cl_true - 6.0, label="К2д-ПрБ", lbl_dx=-2.5, lbl_dy=-4.5, layer_num=11)
        add_reinforced_block(dc, mod7, 155.23, y_cl_true - 6.0, label="Кср-ПрБ", lbl_dx=-4.5, lbl_dy=-4.5, layer_num=11)
        add_reinforced_block(dc, mod7, 139.83, y_cl_true - 6.0, label="К3д-ПрБ", lbl_dx=-6.5, lbl_dy=-4.5, layer_num=11)

        # ------------------------------------------------------------------
        # 3. Supplementary Technical Requirements Box (above title block: y=62..83.5, x=231..412)
        # Note: in KOMPAS IDrawingText, dt.Y is baseline of line 1, and multiline text steps down by ~5 mm!
        # Let's add each line explicitly with controlled step 4.2 mm so all 4 lines stay cleanly inside box [62.0..83.5]!
        # ------------------------------------------------------------------
        add_rect(dc, 231.0, 62.0, 181.5, 22.0, style=1, layer_num=11)
        tr_lines = [
            ("Дополнения к ТТ (повр. №3, 9-11 шп. ЛБ, Док №2):", True),
            ("9. В пределах 9-11 шп. ЛБ клетки не ставить; шаг КБ сгустить до 1200 мм (h=1400 мм).", False),
            ("10. Усилить ДОУ клетками 2000х1500: К2д (8.6 шп.), К3д (11.4 шп.), Кср-ПрБ (10 шп.).", False),
            ("11. К1 и К4 перенести на переборки 5 и 13 шп. (пологое днище); старые места зачёркнуты.", False),
            ("12. Ординаты и балластировку дока см. модиф. таблицу 1 и пояснительную записку.", False),
        ]
        for idx_l, (txt_l, is_b) in enumerate(tr_lines):
            add_text(dc, mod7, 232.8, 80.2 - idx_l * 4.0, txt_l, height=2.0, color_bgr=0xAA2200, bold=is_b, layer_num=11)

        # ------------------------------------------------------------------
        # 4. Update Title Block (IStamp)
        # ------------------------------------------------------------------
        sh = doc.LayoutSheets.Item(0)
        st = sh.Stamp
        t2 = st.Text(2)
        t2.Str = "Вариант В1 (Повр. №3)"
        t110 = st.Text(110)
        t110.Str = "Проценко К.С."
        st.Update()

        # Save modified .cdw
        ok_save = doc.Save()
        print("Saved modified CDW:", OUT_CDW, "status=", ok_save)

        # Export PDF directly via KOMPAS-3D Pdf2d.dll converter
        if os.path.exists(OUT_PDF):
            os.remove(OUT_PDF)
        doc.Close(0)

        conv = app7.Converter(PDF2D_DLL)
        res_conv = conv.Convert(OUT_CDW, OUT_PDF, 0, False)
        print("Exported PDF via Pdf2d.dll:", OUT_PDF, "res=", res_conv)

    finally:
        try:
            app7.Quit()
        except Exception:
            pass
        time.sleep(1.0)
        if proc.poll() is None:
            proc.terminate()

    # Render PNG preview from native KOMPAS PDF
    pdf_doc = pymupdf.open(OUT_PDF)
    pix = pdf_doc[0].get_pixmap(dpi=220)
    pix.save(OUT_PNG)
    pdf_doc.close()
    print(f"Rendered preview PNG: {OUT_PNG} ({pix.width}x{pix.height})")


if __name__ == "__main__":
    main()
