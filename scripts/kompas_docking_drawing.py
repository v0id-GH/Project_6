# -*- coding: utf-8 -*-
"""
Новый доковый чертёж к ПЗ-6 (корабль В, вариант нагрузки В1,
пробоина ЛБ 4×2 м в районе 10 шп.) — строится С НУЛЯ в КОМПАС-3D через COM API7.

Что делает скрипт
-----------------
1. Читает результаты расчёта  output/results.json  (кильблоки, клетки, пробоина, вырез, вставка С-1).
2. Читает векторную геометрию исходного чертежа-примера
   data/docking_drawing/original_geometry.json  (обводы корабля на виде сбоку и сверху,
   узел распоров, узел клетки) — она перенесена 1:1 с исходного листа.
3. Создаёт новый лист A3 (горизонтальный) и рисует:
   • вид сбоку «Мальтийский способ постановки» — 72 кильблока h=1400 мм, зона сгущения
     КБ (шаг 1200) в районе ремонта, стапель-палуба, кормовая клетка, пробоина и вырез;
   • вид сверху «Постановка на килевую дорожку и клетки» — КБ, клетки ЛБ/ПрБ
     (К1, К2, К2д, К3д, К4, Кср, кормовые), вырез, размерные цепи;
   • узлы «Кильблок» (h=1400) и «Клетка» М 1:50, узел распоров;
   • новое сечение по 10 шп. М 1:200 (пробоина, вырез, КБ, клетки);
   • условные обозначения, технические требования, основную надпись.
4. Сохраняет  output/drawings/docking_drawing_PZ6.cdw, экспортирует PDF,
   по возможности — PNG-превью (если установлен pymupdf).

Запуск (Windows, установлен КОМПАС-3D v23+ и Python с pywin32):
    python scripts/kompas_docking_drawing.py
    python scripts/kompas_docking_drawing.py --kompas "C:\\Program Files\\ASCON\\KOMPAS-3D v23 Study\\Bin\\kStudy.Exe"
    python scripts/kompas_docking_drawing.py --show        # оставить КОМПАС открытым с чертежом
Путь к КОМПАСу можно задать и переменной окружения KOMPAS_EXE.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
import traceback

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_JSON = os.path.join(BASE_DIR, "output", "results.json")
GEO_JSON = os.path.join(BASE_DIR, "data", "docking_drawing", "original_geometry.json")
DWG_DIR = os.path.join(BASE_DIR, "output", "drawings")
OUT_CDW = os.path.join(DWG_DIR, "docking_drawing_PZ6.cdw")
OUT_PDF = os.path.join(DWG_DIR, "docking_drawing_PZ6.pdf")
OUT_PNG = os.path.join(DWG_DIR, "docking_drawing_PZ6_preview.png")
OUT_LOG = os.path.join(DWG_DIR, "docking_drawing_PZ6.log")

KOMPAS_CANDIDATES = [
    r"C:\Program Files\ASCON\KOMPAS-3D v23 Study\Bin\kStudy.Exe",
    r"C:\Program Files\ASCON\KOMPAS-3D v24 Study\Bin\kStudy.Exe",
    r"C:\Program Files\ASCON\KOMPAS-3D v25 Study\Bin\kStudy.Exe",
    r"C:\Program Files\ASCON\KOMPAS-3D v23\Bin\Kompas.Exe",
    r"C:\Program Files\ASCON\KOMPAS-3D v24\Bin\Kompas.Exe",
    r"D:\Ascon\Bin\kStudy.Exe",
]

API7_TLB = "{69AC2981-37C0-4379-84FD-5DD2F3C0A520}"
CONST_TLB = "{75C9F5D0-B5B8-4526-8681-9903C567D2ED}"      # Kompas6Constants (перечисления ks...)
CONSTS = None

# ----------------------------------------------------------------------------------------------
# Геометрия листа (мм листа A3). Привязки сняты с векторного PDF исходного чертежа (вариант В1).
# ----------------------------------------------------------------------------------------------
SC = 0.002            # М 1:500 — мм листа на 1 мм натуры
X_BOW = 275.29        # носовой перпендикуляр (вид сбоку и вид сверху)
Y_OP = 242.90         # основная плоскость (верх кильблоков) на виде сбоку
Y_CL = 169.33         # ДП на виде сверху
SC50 = 0.02           # М 1:50 (узлы)
SC200 = 0.005         # М 1:200 (сечение)

# Чертёжные стили линий КОМПАС (системные)
ST_MAIN, ST_THIN, ST_AXIS, ST_DASH = 1, 2, 3, 4

LOG_LINES = []


def log(*args):
    msg = " ".join(str(a) for a in args)
    LOG_LINES.append(msg)
    try:
        print(msg)
    except Exception:
        pass


def xs(s_mm):
    """Абсцисса на листе для отстояния s (мм) от носового перпендикуляра (М 1:500)."""
    return X_BOW - s_mm * SC


def ysd(z_mm):
    """Ордината на виде сбоку для высоты z (мм) от ОП."""
    return Y_OP + z_mm * SC


def ypl(y_mm):
    """Ордината на виде сверху для полуширины y (мм): + ЛБ (вверх), − ПрБ."""
    return Y_CL + y_mm * SC


def text_width(s, h):
    """Оценка ширины строки шрифтом GOST type A (наклонный), мм; веса символов откалиброваны
    по исходному чертежу (строка ТТ из 101 знака при h=3,5 мм занимает 189,6 мм)."""
    w = 0.0
    for c in s or "":
        if c.isdigit():
            k = 0.66
        elif c == " ":
            k = 0.40
        elif c in ".,:;'":
            k = 0.30
        elif c in "()-–/":
            k = 0.40
        elif c.isupper():
            k = 0.70
        else:
            k = 0.55
        w += k
    return 1.02 * w * h


def wrap(text, width_mm, h):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if text_width(cand, h) <= width_mm or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ----------------------------------------------------------------------------------------------
# Обёртка над API7: примитивы, тексты, размеры (с запасными вариантами на случай ошибок COM)
# ----------------------------------------------------------------------------------------------
class Sheet:
    def __init__(self, mod7, app7, doc, view):
        self.mod7, self.app7, self.doc, self.view = mod7, app7, doc, view
        self.dc = Q(mod7.IDrawingContainer, view)
        try:
            self.sc = Q(mod7.ISymbols2DContainer, view)
        except Exception as e:
            self.sc = None
            log("ISymbols2DContainer недоступен:", e)
        self.layer = 0
        self.stat = {}
        self.err = {}
        self.native_dims = True
        self.polylines_ok = True
        self.dim_style = None
        self.text_angle_ok = True
        self._const = None

    # ---- стиль текста размеров (3,5 мм, как на исходном чертеже) ----
    def make_dim_style(self, h=3.5):
        for owner in (self.doc, getattr(self.doc, "_oleobj_", None), self.app7):
            if owner is None:
                continue
            try:
                sm = Q(self.mod7.IStylesManager, owner)
                ts = sm.TextsStyles
                st = ts.Add()
                tst = Q(self.mod7.ITextStyle, st)
                tst.Name = "Размерные надписи 3,5 (ПЗ-6)"
                tst.Height1 = float(h)
                try:
                    f = tst.Font
                    f.FontName = "GOST type A"
                    f.Height = float(h)
                    f.Italic = True
                except Exception as e:
                    log("  стиль размеров: шрифт не задан:", e)
                st.Update()
                self.dim_style = int(st.ApiStyleId)
                log("  стиль текста размеров создан: id =", self.dim_style)
                return
            except Exception as e:
                log("  стиль размеров через", type(owner).__name__, "не создан:", repr(e)[:200])

    # ---- служебное ----
    def _count(self, key, ok=True):
        d = self.stat if ok else self.err
        d[key] = d.get(key, 0) + 1

    def _fail(self, key, e):
        self._count(key, ok=False)
        if self.err[key] <= 3:
            log("  ! ошибка", key, ":", repr(e)[:300])

    def const(self, name, default):
        return kconst(name, default)

    def set_layer(self, obj):
        if self.layer:
            try:
                obj.LayerNumber = int(self.layer)
            except Exception:
                pass

    def make_layer(self, num, name):
        try:
            lay = self.view.Layers.Add()
            lay.LayerNumber = int(num)
            lay.Name = name
            try:
                lay.Printable = True
                lay.Visible = True
            except Exception:
                pass
            lay.Update()
            return True
        except Exception as e:
            self._fail("layer", e)
            return False

    # ---- геометрия ----
    def line(self, x1, y1, x2, y2, st=ST_MAIN):
        try:
            o = self.dc.LineSegments.Add()
            o.X1, o.Y1, o.X2, o.Y2 = float(x1), float(y1), float(x2), float(y2)
            o.Style = int(st)
            self.set_layer(o)
            o.Update()
            self._count("line")
            return o
        except Exception as e:
            self._fail("line", e)

    def poly(self, pts, st=ST_THIN, closed=False):
        """pts — плоский список [x0, y0, x1, y1, ...]."""
        n = len(pts) // 2
        if n < 2:
            return
        if n == 2:
            self.line(pts[0], pts[1], pts[2], pts[3], st)
            return
        if self.polylines_ok:
            try:
                o = self.dc.PolyLines2D.Add()
                for i in range(n):
                    o.AddPoint(i, float(pts[2 * i]), float(pts[2 * i + 1]))
                try:
                    o.Closed = bool(closed)
                except Exception:
                    pass
                o.Style = int(st)
                self.set_layer(o)
                if o.Update() is False:
                    raise RuntimeError("PolyLine2D.Update() = False")
                self._count("polyline")
                return o
            except Exception as e:
                self._fail("polyline", e)
                self.polylines_ok = False
                log("  -> ломаные будут построены отрезками")
        for i in range(n - 1):
            self.line(pts[2 * i], pts[2 * i + 1], pts[2 * i + 2], pts[2 * i + 3], st)
        if closed:
            self.line(pts[-2], pts[-1], pts[0], pts[1], st)

    def rect(self, x, y, w, h, st=ST_MAIN):
        try:
            o = self.dc.Rectangles.Add()
            o.X, o.Y, o.Width, o.Height = float(x), float(y), float(w), float(h)
            o.Style = int(st)
            self.set_layer(o)
            o.Update()
            self._count("rect")
            return o
        except Exception as e:
            self._fail("rect", e)
            self.poly([x, y, x + w, y, x + w, y + h, x, y + h], st, closed=True)

    def rect_c(self, cx, cy, w, h, st=ST_MAIN):
        return self.rect(cx - w / 2.0, cy - h / 2.0, w, h, st)

    def arc_pts(self, cx, cy, r, a0, a1, n=16):
        pts = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
        return pts

    def hatch_rect(self, x0, y0, x1, y1, step=1.0, st=ST_THIN, ang=45):
        """Штриховка прямоугольника отрезками под 45° (ang=45) или 135° (ang=135)."""
        w, h = x1 - x0, y1 - y0
        c = -w + step * 0.5
        while c < h:
            lx_a, lx_b = max(0.0, -c), min(w, h - c)     # локальная прямая ly = lx + c
            if lx_b > lx_a:
                ya, yb = y0 + lx_a + c, y0 + lx_b + c
                if ang == 45:
                    self.line(x0 + lx_a, ya, x0 + lx_b, yb, st)
                else:
                    self.line(x1 - lx_a, ya, x1 - lx_b, yb, st)
            c += step

    def arrow(self, xt, yt, dx, dy, L=2.5, W=0.45, st=ST_THIN):
        """Зачернённая стрелка: остриё (xt, yt), направление (dx, dy) — от хвоста к острию."""
        d = math.hypot(dx, dy) or 1.0
        ux, uy = dx / d, dy / d
        bx, by = xt - ux * L, yt - uy * L
        px, py = -uy * W, ux * W
        self.poly([xt, yt, bx + px, by + py, bx - px, by - py], st, closed=True)
        for k in (-0.5, 0.0, 0.5):           # «заливка» веером тонких линий
            self.line(xt, yt, bx + px * k, by + py * k, st)

    # ---- тексты ----
    def text(self, x, y, s, h=3.5, ang=0.0, align=0, bold=False, italic=True, sub=None, parts=None):
        """Текст: (x, y) — начало базовой линии; align 0 — влево, 1 — по центру, 2 — вправо.
        sub — вторая часть строки меньшим шрифтом (индекс);
        parts — явный список [(строка, высота, шрифт), ...] (например, знак диаметра шрифтом Symbol type A)."""
        if parts is None:
            parts = [(s, h, "GOST type A")] + ([(sub, h * 0.7, "GOST type A")] if sub else [])
        if align and not ang:
            wdt = sum(text_width(p[0], p[1]) for p in parts)
            x = x - (wdt / 2.0 if align == 1 else wdt)
        try:
            dt = self.dc.DrawingTexts.Add()
            dt.X, dt.Y = float(x), float(y)
            if ang and self.text_angle_ok:
                try:
                    dt.Angle = float(ang)
                except Exception as e:
                    self._fail("text_angle", e)
                    self.text_angle_ok = False
            self.set_layer(dt)
            itxt = Q(self.mod7.IText, dt)
            itxt.Clear()
            tl = itxt.Add()
            for str_, hh, font in parts:
                item = tl.Add()
                item.Str = str_
                tf = Q(self.mod7.ITextFont, item)
                tf.FontName = font
                tf.Height = float(hh)
                try:
                    tf.Bold = bool(bold)
                    tf.Italic = bool(italic)
                except Exception:
                    pass
                item.Update()
            dt.Update()
            self._count("text")
            return dt
        except Exception as e:
            self._fail("text", e)

    def _text_items(self, t):
        """Компоненты (ITextItem) текста: t может быть ITextLine (номинал размера) или IText."""
        if hasattr(t, "TextItem"):
            return [t.TextItem(j) for j in range(int(t.Count))]
        items = []
        for i in range(int(t.Count)):
            ln = t.TextLine(i)
            items += [ln.TextItem(j) for j in range(int(ln.Count))]
        return items

    def _set_text_height(self, t, s, h=3.5):
        """Высота шрифта у части размерной надписи (номинал — ITextLine, текст под линией — IText)."""
        try:
            try:
                t.Str = s
            except Exception:
                pass
            items = self._text_items(t)
            if not items:
                obj = t.Add()
                if hasattr(obj, "Add"):            # IText.Add() -> ITextLine
                    obj = obj.Add()
                obj.Str = s
                items = [obj]
            for it in items:
                f = Q(self.mod7.ITextFont, it)
                f.Height = float(h)
                it.Update()
            return True
        except Exception as e:
            self._fail("dim_text_height", e)
            return False

    # ---- размеры ----
    def dim(self, p1, p2, p3, orient, value, under=None, prim=False, text_at=None, th=3.5):
        """Линейный размер. p1, p2 — точки привязки; p3 — точка на размерной линии;
        orient: 'h' — горизонтальный, 'v' — вертикальный; value — значение в мм натуры.
        Короткие размеры (текст не помещается между стрелками) строятся примитивами,
        чтобы надпись стояла рядом с размерной линией, как на исходном чертеже."""
        span = abs(p2[0] - p1[0]) if orient == "h" else abs(p2[1] - p1[1])
        if span < text_width("%d" % round(value), 3.5) + 3.0 or th != 3.5:
            prim = True
        if self.native_dims and not prim and self.sc is not None:
            try:
                d = self.sc.LineDimensions.Add()
                d.X1, d.Y1 = float(p1[0]), float(p1[1])
                d.X2, d.Y2 = float(p2[0]), float(p2[1])
                d.X3, d.Y3 = float(p3[0]), float(p3[1])
                d.Orientation = (self.const("ksLinDHorizontal", 1) if orient == "h"
                                 else self.const("ksLinDVertical", 2))
                self.set_layer(d)
                t = Q(self.mod7.IDimensionText, d)
                if self.dim_style:
                    try:
                        t.Style = self.dim_style
                    except Exception as e:
                        self._fail("dim_style", e)
                t.AutoNominalValue = False
                t.NominalValue = float(value)
                self._set_text_height(t.NominalText, "%d" % round(value))
                if under:
                    try:
                        self._set_text_height(t.TextUnder, under)
                    except Exception as e:
                        self._fail("dim_under", e)
                        under = ("TEXT", under)
                if d.Update() is False:
                    raise RuntimeError("LineDimension.Update() = False")
                self._count("dim")
                if self.stat["dim"] == 1:
                    try:
                        nt = Q(self.mod7.IDimensionText, d).NominalText
                        it = self._text_items(nt)[0]
                        log("  контроль 1-го размера: текст=%r, высота=%s" % (
                            nt.Str, Q(self.mod7.ITextFont, it).Height))
                    except Exception as e:
                        log("  контроль 1-го размера не удался:", e)
                if isinstance(under, tuple):
                    self._under_text(p1, p2, p3, orient, under[1])
                return d
            except Exception as e:
                self._fail("dim", e)
                self.native_dims = False
                log("  -> размеры будут построены примитивами")
        self._dim_prim(p1, p2, p3, orient, value, under, text_at, th)

    def _under_text(self, p1, p2, p3, orient, s):
        if orient == "h":
            self.text((p1[0] + p2[0]) / 2.0, p3[1] - 4.2, s, 3.5, align=1)
        else:
            self.text(p3[0] + 4.2, (p1[1] + p2[1]) / 2.0 - text_width(s, 3.5) / 2.0, s, 3.5, ang=90)

    def _dim_prim(self, p1, p2, p3, orient, value, under=None, text_at=None, th=3.5):
        txt = "%d" % round(value)
        ov = 2.0
        if orient == "h":
            y = p3[1]
            for (x0, y0) in (p1, p2):
                self.line(x0, y0, x0, y + (ov if y >= y0 else -ov), ST_THIN)
            xa, xb = sorted((p1[0], p2[0]))
            if xb - xa > 7.0:
                self.line(xa, y, xb, y, ST_THIN)
                self.arrow(xa, y, -1, 0)
                self.arrow(xb, y, 1, 0)
            else:
                self.line(xa - 5, y, xb + 5, y, ST_THIN)
                self.arrow(xa, y, 1, 0)
                self.arrow(xb, y, -1, 0)
            if text_at:
                self.text(text_at[0], text_at[1], txt, th)
            else:
                self.text((xa + xb) / 2.0, y + 0.8, txt, th, align=1)
        else:
            x = p3[0]
            for (x0, y0) in (p1, p2):
                self.line(x0, y0, x + (ov if x >= x0 else -ov), y0, ST_THIN)
            ya, yb = sorted((p1[1], p2[1]))
            if yb - ya > 7.0:
                self.line(x, ya, x, yb, ST_THIN)
                self.arrow(x, ya, 0, -1)
                self.arrow(x, yb, 0, 1)
            else:
                self.line(x, ya - 5, x, yb + 5, ST_THIN)
                self.arrow(x, ya, 0, 1)
                self.arrow(x, yb, 0, -1)
            if text_at:
                self.text(text_at[0], text_at[1], txt, th, ang=90)
            else:
                self.text(x - 0.8, (ya + yb) / 2.0 - text_width(txt, th) / 2.0, txt, th, ang=90)
        if under:
            self._under_text(p1, p2, p3, orient, under)


# ----------------------------------------------------------------------------------------------
# Вспомогательная геометрия из исходного чертежа
# ----------------------------------------------------------------------------------------------
def interp_y(polys, x, pick=max, ymin=-1e9, ymax=1e9):
    vals = []
    for _, pts in polys:
        for i in range(len(pts) // 2 - 1):
            xa, ya, xb, yb = pts[2 * i], pts[2 * i + 1], pts[2 * i + 2], pts[2 * i + 3]
            if (xa - x) * (xb - x) <= 0 and xa != xb:
                yv = ya + (yb - ya) * (x - xa) / (xb - xa)
                if ymin <= yv <= ymax:
                    vals.append(yv)
    return pick(vals) if vals else None


def map_bands(y, old, new):
    """Кусочно-линейное отображение ординат (растяжение слоёв узла кильблока)."""
    for i in range(len(old) - 1):
        if old[i] - 1e-6 <= y <= old[i + 1] + 1e-6:
            t = (y - old[i]) / (old[i + 1] - old[i])
            return new[i] + t * (new[i + 1] - new[i])
    return y


# ----------------------------------------------------------------------------------------------
# Разделы чертежа
# ----------------------------------------------------------------------------------------------
def draw_side_view(K, G, R):
    ship, dd = R["ship"], R["docking_drawing"]
    h_kb = dd["h_kb_mm"]
    y_st = ysd(-h_kb)                      # стапель-палуба
    K.layer = 1
    for st, pts in G["side"]:
        K.poly(pts, st)
    for _, pts in G["side_fill"]:
        K.poly(pts, ST_THIN)
    deck = [p for p in G["side"] if max(p[1][1::2]) > 255]

    def deck_y(x):
        return interp_y(deck, x, max, 255.0, 262.0) or 259.91

    # стапель-палуба
    K.layer = 2
    K.line(37.78, y_st, 273.0, y_st, ST_THIN)
    # кильблоки 1500x400, h=1400
    for s in dd["kb_s_mm"]:
        K.rect(xs(s) - dd["b_kb_mm"] * SC / 2.0, y_st, dd["b_kb_mm"] * SC, h_kb * SC, ST_MAIN)
    # кормовая клетка (вид сбоку): от стапель-палубы до днища кормового подзора
    x0, x1, ytop = 38.71, 42.44, 249.92
    hh = (ytop - y_st) / 3.0
    for i in range(3):
        ya, yb = y_st + i * hh, y_st + (i + 1) * hh
        K.rect(x0, ya, x1 - x0, yb - ya, ST_MAIN)
        K.line(x0, ya, x1, yb, ST_THIN)
        K.line(x0, yb, x1, ya, ST_THIN)
    # ряды распоров (3200 и 4700 от ОП) и станции распоров
    K.layer = 1
    K.line(59.8, ysd(3200), 271.39, ysd(3200), ST_AXIS)
    K.line(60.47, ysd(4700), 273.26, ysd(4700), ST_AXIS)
    stations = [94950, 80150, 66850, 53450, 39850, 26550]
    for s in stations + [12150]:
        K.line(xs(s), Y_OP, xs(s), deck_y(xs(s)), ST_DASH)
    # пробоина и вырез (ЛБ — невидимый контур)
    K.layer = 4
    hs, hz = ship["hole_s"], ship["hole_z"]
    cs, cz = ship["cut_s"], ship["cut_z"]
    xa, xb = xs(cs[1] * 1000), xs(cs[0] * 1000)
    K.rect(xa, ysd(cz[0] * 1000), xb - xa, (cz[1] - cz[0]) * 1000 * SC, ST_DASH)
    xa, xb = xs(hs[1] * 1000), xs(hs[0] * 1000)
    ya, yb = ysd(hz[0] * 1000), ysd(hz[1] * 1000)
    K.rect(xa, ya, xb - xa, yb - ya, ST_DASH)
    K.hatch_rect(xa, ya, xb, yb, step=0.9)
    K.line(xb, (ya + yb) / 2.0 + 0.6, 170.6, 245.4, ST_THIN)
    K.text(171.0, 244.6, "пробоина ЛБ 4х2 м", 2.2)
    # размеры: станции распоров (верхняя цепь)
    K.layer = 5
    pts = stations + [7000, 0]
    for a, b in zip(pts[:-1], pts[1:]):
        K.dim((xs(a), deck_y(xs(a))), (xs(b), deck_y(xs(b))), ((xs(a) + xs(b)) / 2.0, 264.32), "h", a - b)
    # размеры: килевая дорожка (нижняя цепь)
    zones = dd["kb_zones"]
    chain = [(120000, None)]
    chain.append((zones[0]["s_from"], None))
    for z in zones:
        chain.append((z["s_to"], "шаг %d" % z["step_mm"]))
    chain.append((0, None))
    for (a, _), (b, under) in zip(chain[:-1], chain[1:]):
        xa_ = 35.24 if a == 120000 else xs(a)
        K.dim((xa_, y_st), (xs(b), y_st), ((xa_ + xs(b)) / 2.0, 232.14), "h", a - b,
              under=under if b != 0 else None)
    # высоты рядов распоров
    K.dim((xs(80150), Y_OP), (xs(80150), ysd(3200)), (112.38, (Y_OP + ysd(3200)) / 2), "v", 3200,
          text_at=(112.38 - 0.8, Y_OP + 0.8))
    K.dim((xs(66850), Y_OP), (xs(66850), ysd(4700)), (138.97, (Y_OP + ysd(4700)) / 2), "v", 4700,
          text_at=(138.97 - 0.8, Y_OP + 0.8))
    # надписи
    K.layer = 6
    K.text(43.0, 243.8, "ОП", 1.8)
    K.text(259.2, y_st + 0.9, "стапель-палуба", 1.8)
    K.text(32.52, 228.94, "Кормовой весок", 3.5, ang=90)
    K.text(282.12, 226.72, "Носовой весок", 3.5, ang=90)
    K.text(103.91, 278.2, "Мальтийский способ постановки", 7.0)


def draw_plan_view(K, G, R):
    ship, dd = R["ship"], R["docking_drawing"]
    K.layer = 1
    hull = sorted(G["plan_hull"], key=lambda p: -sum(p[1][1::2]) / len(p[1][1::2]))   # [ЛБ, ПрБ]
    for st, pts in hull:
        K.poly(pts, st)
    # скругления оконечностей (замыкание контура у ДП)
    top, bot = hull[0][1], hull[1][1]
    K.poly([top[0], top[1], 35.27, 170.1, 35.24, Y_CL, 35.27, 168.56, bot[0], bot[1]], ST_THIN)
    K.poly([top[-2], top[-1], 275.2, 170.2, 275.29, Y_CL, 275.2, 168.46, bot[-2], bot[-1]], ST_THIN)
    K.line(28.7, Y_CL, 291.7, Y_CL, ST_AXIS)                      # ДП
    for s in (112250, 94950, 80150, 66850, 53450, 39850, 26550, 12150):
        x = xs(s)
        yt = interp_y(hull[:1], x, max) or ypl(6000)
        yb = interp_y(hull[1:], x, min) or ypl(-6000)
        K.line(x, yb, x, yt, ST_DASH)
    # кильблоки
    K.layer = 2
    for s in dd["kb_s_mm"]:
        K.rect_c(xs(s), Y_CL, dd["b_kb_mm"] * SC, dd["l_kb_mm"] * SC, ST_MAIN)
    # клетки
    K.layer = 3
    blocks = dd["side_blocks"] + dd["aux_stern_blocks"]
    for b in blocks:
        sgn = 1 if b["side"] == "ЛБ" else -1
        cx, cy = xs(b["s_mm"]), ypl(sgn * b["y_mm"])
        L, W = b["L_mm"] * SC, b["W_mm"] * SC
        K.rect_c(cx, cy, L, W, ST_MAIN)
        K.line(cx - L / 2 - 1.3, cy, cx + L / 2 + 1.3, cy, ST_THIN)
        K.line(cx, cy - W / 2 - 0.6, cx, cy + W / 2 + 0.6, ST_THIN)
        name = b["id"].split("-")[0]
        stern = name == "Ккорм"
        name = "Кк" if stern else name
        # подпись — сбоку от клетки (ЛБ — слева, ПрБ и кормовые — справа), выше/ниже осевой линии клетки,
        # чтобы «подложка» текста в PDF не закрывала контур клетки, КБ и обвод
        yb = cy + 1.0 if sgn > 0 else cy - 3.0
        if sgn > 0 and not stern:
            K.text(cx - L / 2 - 2.0, yb, name, 2.5, align=2)
        else:
            K.text(cx + L / 2 + 2.0, yb, name, 2.5)
    for sgn in (1, -1):                                           # клетки на 3000 от ДП
        K.line(xs(65500), ypl(sgn * 3000), xs(43500), ypl(sgn * 3000), ST_AXIS)
    # вырез на ЛБ (проекция скулового пояса z=0.15…2.6 м: y = 5.53…6.0 м)
    K.layer = 4
    cs, cz = ship["cut_s"], ship["cut_z"]
    R_b = 1.0
    y_in = (ship["B"] / 2 - R_b) + math.sqrt(max(0.0, R_b ** 2 - (R_b - cz[0]) ** 2))
    xa, xb = xs(cs[1] * 1000), xs(cs[0] * 1000)
    ya, yb = ypl(y_in * 1000), ypl(ship["B"] / 2 * 1000)
    K.rect(xa, ya, xb - xa, yb - ya, ST_MAIN)
    K.hatch_rect(xa, ya, xb, yb, step=0.7)
    K.text(151.5, 182.4, "вырез ЛБ", 2.0)
    # размерные цепи
    K.layer = 5
    by_id = {b["id"]: b for b in blocks}

    def edge(bid, sgn):
        b = by_id[bid]
        return (xs(b["s_mm"]), ypl(sgn * (b["y_mm"] + b["W_mm"] / 2.0)))

    kb_first, kb_last = dd["kb_s_mm"][0], dd["kb_s_mm"][-1]
    for sgn, side, ydim, ids in (
            (1, "ЛБ", 190.15, ["Ккорм-ЛБ", "К4-ЛБ", "К3д-ЛБ", "К2д-ЛБ", "К2-ЛБ", "К1-ЛБ"]),
            (-1, "ПрБ", 146.30, ["Ккорм-ПрБ", "К4-ПрБ", "К3д-ПрБ", "Кср-ПрБ", "К2д-ПрБ", "К2-ПрБ", "К1-ПрБ"])):
        pts = [(120000, (35.24, Y_CL))]
        pts.append((by_id[ids[0]]["s_mm"], edge(ids[0], sgn)))
        pts.append((kb_first, (xs(kb_first), ypl(sgn * dd["l_kb_mm"] / 2.0))))
        for bid in ids[1:]:
            pts.append((by_id[bid]["s_mm"], edge(bid, sgn)))
        pts.append((kb_last, (xs(kb_last), ypl(sgn * dd["l_kb_mm"] / 2.0))))
        pts.append((0, (X_BOW, Y_CL)))
        for (sa, pa), (sb, pb) in zip(pts[:-1], pts[1:]):
            ta = None
            if sa == 120000:                     # «2680» и «5070» — рядом, как в исходном чертеже
                ta = (40.0 - text_width("%d" % (sa - sb), 3.5), ydim + 0.8)
            elif sb == kb_first:
                ta = (41.2, ydim + 0.8)
            K.dim(pa, pb, ((pa[0] + pb[0]) / 2.0, ydim), "h", sa - sb, text_at=ta)
        # поперечные размеры от ДП до центров клеток (по одному на каждое значение):
        # ЛБ — справа от клетки, ПрБ — слева, кормовые — слева от кормы; надпись — с внешней стороны
        done = set()
        for bid in ids:
            b = by_id[bid]
            if b["y_mm"] in done:
                continue
            done.add(b["y_mm"])
            cx = xs(b["s_mm"])
            off = b["L_mm"] * SC / 2.0 + 2.2
            if bid.startswith("Ккорм"):
                xd = 31.6
            else:
                xd = cx + off if sgn > 0 else cx - off
            th = 2.5                       # надпись должна уместиться между рядом КБ и обводом корпуса
            tl = text_width("%d" % b["y_mm"], th)
            ta = (xd + th + 0.8 if xd > cx else xd - 0.8,
                  Y_CL + 2.3 if sgn > 0 else Y_CL - 2.3 - tl)
            K.dim((cx, Y_CL), (cx, ypl(sgn * b["y_mm"])), (xd, ypl(sgn * b["y_mm"] / 2.0)), "v", b["y_mm"],
                  text_at=ta, th=th)
    # надписи
    K.layer = 6
    K.text(75.78, 208.4, "Постановка на килевую дорожку и клетки", 7.0)
    K.text(286.0, 170.35, "ДП", 1.8)
    K.text(283.0, 174.2, "ЛБ", 3.5)
    K.text(281.5, 161.6, "ПрБ", 3.5)


def draw_kb_detail(K, G):
    """Узел «Кильблок» М 1:50, высота 1400 мм (основание 600, брусья 3×250, подушка 50)."""
    K.layer = 7
    x0, x1 = 340.57, 340.57 + 1500 * SC50
    e0, e1 = 390.61, 390.61 + 400 * SC50
    yb = 227.0
    lv = [yb, yb + 600 * SC50, yb + 850 * SC50, yb + 1100 * SC50, yb + 1350 * SC50, yb + 1400 * SC50]
    for (a, b) in ((x0, x1), (e0, e1)):
        K.rect(a, lv[0], b - a, lv[-1] - lv[0], ST_THIN)
        for y in lv[1:-1]:
            K.line(a, y, b, y, ST_THIN)
    K.line(x0, lv[0], x1, lv[1], ST_DASH)
    K.line(x0, lv[1], x1, lv[0], ST_DASH)
    K.line(x0, lv[3], x1, lv[2], ST_THIN)                       # клинья
    K.line(e0, lv[0], e1, lv[1], ST_THIN)
    K.line(e0, lv[1], e1, lv[0], ST_THIN)
    old = [241.54, 245.61, 249.58, 253.56]
    for st, pts in G["kb_end_arcs"]:
        np_ = []
        for i in range(0, len(pts), 2):
            np_ += [pts[i] + (e0 - 390.61), map_bands(pts[i + 1], old, lv[1:5])]
        K.poly(np_, ST_THIN)
    K.layer = 5
    K.dim((x0, lv[-1]), (x1, lv[-1]), ((x0 + x1) / 2, 258.4), "h", 1500)
    K.dim((e0, lv[-1]), (e1, lv[-1]), ((e0 + e1) / 2, 258.4), "h", 400)
    K.dim((x0, lv[0]), (x0, lv[1]), (336.6, (lv[0] + lv[1]) / 2), "v", 600)
    K.dim((x0, lv[1]), (x0, lv[4]), (336.6, (lv[1] + lv[4]) / 2), "v", 750)
    K.dim((x0, lv[0]), (x0, lv[5]), (331.2, (lv[0] + lv[5]) / 2), "v", 1400)
    K.dim((x1, lv[4]), (x1, lv[5]), (377.7, (lv[4] + lv[5]) / 2), "v", 50, prim=True,
          text_at=(376.9, 243.0))
    K.layer = 6
    K.text(355.08, 276.2, "Кильблок", 7.0)
    K.text(359.53, 269.2, "(масштаб 1:50)", 3.5)


def draw_cell_detail(K, G):
    K.layer = 7
    for st, pts in G["cell"]:
        K.poly(pts, st)
    for _, pts in G["cell_fill"]:
        K.poly(pts, ST_THIN)
    K.layer = 6
    K.text(349.55, 209.8, "Клетка", 7.0)
    K.text(351.67, 202.0, "см. в нос", 5.0)
    K.text(339.17, 195.0, "(носовая ПрБ, масштаб 1:50)", 3.5)
    for s, x, y in (("350", 356.58, 156.54), ("600", 356.58, 143.94)):
        K.text(x - 1.24, y, s, 3.5, ang=90)
    for s, x in (("500", 328.82), ("500", 338.83), ("1400", 383.95)):
        K.text(x, 136.1, s, 3.5)
    for a, b, x1, y0 in (("a", "н", 319.46, 163.44), ("a", "к", 325.47, 163.19),
                         ("b", "н", 329.32, 179.32), ("b", "к", 335.31, 178.82),
                         ("c", "к", 343.32, 180.92), ("c", "н", 349.49, 181.43)):
        K.text(x1 - 1.24, y0, a, 3.5, ang=90, sub=b)


def draw_shores_detail(K, G):
    K.layer = 7
    for st, pts in G["shores"]:
        K.poly(pts, st)
    K.layer = 6
    for x, y, v in ((304.16, 266.6, "200"), (306.02, 226.5, "180")):
        K.text(x, y, None, parts=[("\u00c7", 3.5, "Symbol type A"), (v, 3.5, "GOST type A")])


def draw_section(K, R):
    """Сечение по 10 шп. (вид в нос), М 1:200: пробоина и вырез ЛБ, КБ, клетки К2д-ЛБ и Кср-ПрБ."""
    ship, dd = R["ship"], R["docking_drawing"]
    CX, YK = 352.0, 73.0
    k = SC200 * 1000.0                           # мм листа на 1 м

    def P(y, z):
        return (CX + y * k, YK + z * k)

    B2, H, Rb = ship["B"] / 2.0, ship["H"], 1.0
    cz0, cz1 = ship["cut_z"]
    hz0, hz1 = ship["hole_z"]

    def plating(z):           # точка обшивки ЛБ на высоте z (скула R=1 м + вертикальный борт)
        if z >= Rb:
            return P(-B2, z)
        dy = math.sqrt(max(0.0, Rb ** 2 - (Rb - z) ** 2))
        return P(-(B2 - Rb) - dy, z)

    def plating_path(z0, z1, n=14, off=0.0):
        pts = []
        for i in range(n + 1):
            z = z0 + (z1 - z0) * i / n
            x, y = plating(z)
            if off:
                if z >= Rb:
                    x -= off
                else:
                    cx_, cy_ = P(-(B2 - Rb), Rb)
                    dx, dy = x - cx_, y - cy_
                    d = math.hypot(dx, dy) or 1.0
                    x, y = x + dx / d * off, y + dy / d * off
            pts += [x, y]
        return pts

    K.layer = 1
    # обшивка: ЛБ (с разрывом в районе пробоины), днище, ПрБ, палуба
    K.poly(plating_path(0.0, hz0, 6), ST_MAIN)
    K.poly(plating_path(hz1, H, 4), ST_MAIN)
    zz = []                                        # «рваная» кромка пробоины — зигзаг
    n = 10
    for i in range(n + 1):
        z = hz0 + (hz1 - hz0) * i / n
        x, y = plating(z)
        zz += [x + (0.9 if i % 2 else 0.0), y]
    K.poly(zz, ST_THIN)
    K.line(*P(-(B2 - Rb), 0), *P(B2 - Rb, 0), ST_MAIN)
    K.poly(K.arc_pts(*P(B2 - Rb, Rb), Rb * k, 270, 360, 12), ST_MAIN)
    K.line(*P(B2, Rb), *P(B2, H), ST_MAIN)
    K.line(*P(-B2, H), *P(B2, H), ST_MAIN)
    for z in (1.35, 3.80, 6.15):                   # второе дно, платформы
        K.line(*P(-B2, z), *P(B2, z), ST_THIN)
    for y in (-4.55, 4.55):                        # продольные переборки
        K.line(*P(y, 1.35), *P(y, H), ST_THIN)
    K.line(*P(0, -1.4 - 0.3), *P(0, H + 0.3), ST_AXIS)
    # вырез / вставка С-1 — штриховая линия снаружи обшивки
    K.layer = 4
    K.poly(plating_path(cz0, cz1, 14, off=1.0), ST_DASH)
    for z in (cz0, cz1):
        xa, ya = plating(z)
        xb, yb = plating_path(z, z, 1, off=2.0)[:2]
        K.line(xa, ya, xb, yb, ST_THIN)
    # стапель-палуба, КБ, клетки
    K.layer = 2
    K.line(*P(-7.0, -1.4), *P(7.0, -1.4), ST_MAIN)
    for i in range(15):
        xa, ya = P(-7.0 + i, -1.4)
        K.line(xa, ya, xa - 1.2, ya - 1.2, ST_THIN)
    K.rect(*P(-0.75, -1.4), 1.5 * k, 1.4 * k, ST_MAIN)
    K.layer = 3
    K.rect(*P(-3.75, -1.4), 1.5 * k, 1.4 * k, ST_MAIN)                 # К2д-ЛБ (9 шп., за сечением)
    K.rect(*P(2.25, -1.4), 1.5 * k, 1.4 * k, ST_MAIN)                  # Кср-ПрБ (в сечении)
    # размеры
    K.layer = 5
    K.dim(P(-B2, H), P(B2, H), (CX, P(0, H)[1] + 2.0), "h", ship["B"] * 1000)
    K.dim(P(B2 - Rb, 0), P(B2, H), (P(B2, 0)[0] + 6.0, P(0, H / 2)[1]), "v", H * 1000)
    K.dim(plating(cz0), plating(cz1), (P(-B2, 0)[0] - 7.0, P(0, (cz0 + cz1) / 2)[1]), "v",
          (cz1 - cz0) * 1000)
    # надписи
    K.layer = 6
    K.text(CX, 124.6, "Сечение по 10 шп. (вид в нос), М 1:200", 3.5, align=1)
    K.text(P(-B2, 0)[0] - 1.0, 61.4, "ЛБ", 2.5, align=2)
    K.text(P(B2, 0)[0] + 1.0, 61.4, "ПрБ", 2.5)
    x, y = plating((hz0 + hz1) / 2)
    K.line(x + 0.9, y, x + 9.0, y + 8.7, ST_THIN)
    K.text(x + 9.3, y + 9.1, "пробоина", 2.5)
    x, y = plating_path(cz1, cz1, 1, off=1.0)[:2]
    K.line(x, y, x - 3.0, y + 6.0, ST_THIN)
    K.text(x - 3.2, y + 6.4, "вставка С-1", 2.5, align=2)
    yl = P(0, -0.7)[1] - 1.25
    K.text(P(-3.0, 0)[0], yl, "К2д", 2.5, align=1)
    K.text(P(3.0, 0)[0], yl, "Кср", 2.5, align=1)
    K.text(P(0, 0)[0], yl, "КБ", 2.5, align=1)


def draw_legend(K):
    K.layer = 6
    K.text(233.0, 120.0, "Условные обозначения", 3.5)
    rows = [
        ("kb", "кильблок 1500х400, h=1400 мм"),
        ("c1", "клетка 1400х1000 (К1, К4), 1600х1200 (К2)"),
        ("c2", "клетка усиленная 2000х1500 (К2д, К3д, Кср)"),
        ("c3", "клетка кормовая 1800х1600 (Кк)"),
        ("cut", "вырез под вставку С-1 (ЛБ, 9,5-10,5 шп.)"),
        ("sta", "станция распоров"),
    ]
    y = 112.0
    for key, s in rows:
        cx, cy = 238.0, y + 1.0
        K.layer = 3
        if key == "kb":
            K.rect_c(cx, cy, 0.8, 3.0, ST_MAIN)
        elif key in ("c1", "c2", "c3"):
            w, h = {"c1": (2.8, 2.0), "c2": (4.0, 3.0), "c3": (3.6, 3.2)}[key]
            K.rect_c(cx, cy, w, h, ST_MAIN)
            K.line(cx - w / 2 - 1.3, cy, cx + w / 2 + 1.3, cy, ST_THIN)
            K.line(cx, cy - h / 2 - 0.6, cx, cy + h / 2 + 0.6, ST_THIN)
        elif key == "cut":
            K.rect(cx - 3.0, cy - 0.8, 6.0, 1.6, ST_MAIN)
            K.hatch_rect(cx - 3.0, cy - 0.8, cx + 3.0, cy + 0.8, step=0.7)
        elif key == "sta":
            K.line(cx, cy - 2.0, cx, cy + 2.0, ST_DASH)
        K.layer = 6
        K.text(246.0, y, s, 2.5)
        y -= 7.0


def tt_items(R):
    dd = R["docking_drawing"]
    zones = dd["kb_zones"]
    n15 = sum(z["n_intervals"] + (1 if i == 0 else 0) for i, z in enumerate(zones) if z["step_mm"] == 1500)
    n12 = sum(z["n_intervals"] for z in zones if z["step_mm"] == 1200)
    n13 = sum(z["n_intervals"] for z in zones if z["step_mm"] == 1300)
    return [
        "Для наборной части клеток и кильблоков применять сосновый брус сечением 200х200 мм и 100х100 мм.",
        "Распоры нижнего ряда изготовить из сосновых бревен диаметром 180 мм при длине 4 м и 230 мм при "
        "длине 6 м, верхнего ряда - диаметром 200 мм при длине 4 м и 250 мм при длине 6 м.",
        "Килевую дорожку набрать из %d кильблоков высотой %d мм: %d с шагом 1500 мм, %d с шагом 1200 мм "
        "в районе ремонта (8,8-11,9 шп.) и %d с шагом 1300 мм в носовой части (1,3-3,9 шп.)."
        % (dd["n_kb_total"], dd["h_kb_mm"], n15, n12, n13),
        "Клетки ставить под поперечными переборками 5, 7, 9, 11 и 13 шп. в районе плоского днища. "
        "Размеры клеток в плане: К1, К4 - 1400х1000 мм, К2 - 1600х1200 мм, К2д, К3д, Кср - 2000х1500 мм, "
        "кормовых - 1800х1600 мм.",
        "На ЛБ между 9 и 11 шп. (район выреза) клетки не ставить; на ПрБ под 10 шп. установить "
        "компенсирующую клетку Кср.",
        "Ординаты дополнительных носовых подпор и кормовых клеток подобрать по месту.",
        "Предельные отклонения размеров клеток и кильблоков 5 мм, предельные отклонения в размещении клеток "
        "и кильблоков и в центровке корабля: по ширине 20 мм, по длине 40 мм.",
        "Предельный крен корабля 0,5°, предельный дифферент - 1 м.",
        "В районе между 2 и 7 шп., 15 и 17 шп. установить металлические прокладки толщиной 50 мм, "
        "заменяющие горизонтальный киль.",
        "Пробоину ЛБ 4000х2000 мм (10 шп., 300-2300 мм от ОП) вырезать по контуру 5000х2450 мм "
        "(по обводу 2900 мм) и заменить секцией-вставкой С-1.",
        "Ординаты клеток от ОП - см. таблицу 1.",
    ]


def draw_tt(K, R):
    K.layer = 6
    K.text(72.31, 126.8, "Технические требования", 7.0)
    lines = []
    for i, item in enumerate(tt_items(R), 1):
        for j, ln in enumerate(wrap("%d. %s" % (i, item), 192.0, 3.5)):
            lines.append(ln)
    y_top, y_bot = 117.0, 8.5
    pitch = min(8.8, (y_top - y_bot) / max(1, len(lines) - 1))
    for i, ln in enumerate(lines):
        K.text(26.0, y_top - i * pitch, ln, 3.5)
    log("  ТТ: %d строк, шаг %.2f мм" % (len(lines), pitch))


def fill_stamp(K, doc):
    cells = {
        1: "Расчет ДОУ",
        2: "Вариант В1 (повр. №3)",
        3: "Доковый чертеж",
        6: "1:500",
        8: "1",
        9: "СПбГМТУ, ВУЦ",
        110: "Проценко К.С.",
        111: "Рудаков Н.В.",
    }
    try:
        sheet = doc.LayoutSheets.Item(0)
        st = sheet.Stamp
        for n, s in cells.items():
            try:
                st.Text(n).Str = s
            except Exception as e:
                K._fail("stamp_cell", e)
        try:
            st.Text(41).Str = "У"          # литера (ячейка 41, как в исходном чертеже)
        except Exception as e:
            K._fail("stamp_cell", e)
        st.Update()
        log("  основная надпись заполнена")
    except Exception as e:
        K._fail("stamp", e)


# ----------------------------------------------------------------------------------------------
# КОМПАС: подключение, документ, сохранение, PDF
# ----------------------------------------------------------------------------------------------
def Q(cls, obj):
    """Приведение COM-объекта к интерфейсу API7 (QueryInterface), как для типизированных,
    так и для «динамических» обёрток pywin32."""
    try:
        from win32com.client import DispatchBaseClass
        if isinstance(obj, DispatchBaseClass):
            return cls(obj)
    except Exception:
        pass
    ole = getattr(obj, "_oleobj_", obj)
    try:
        import pythoncom
        return cls(ole.QueryInterface(cls.CLSID, pythoncom.IID_IDispatch))
    except Exception:
        return cls(ole)


def kconst(name, default):
    """Значение перечисления КОМПАС (из библиотеки типов Kompas6Constants) или запасное значение."""
    try:
        return int(getattr(CONSTS, name))
    except Exception:
        return default


def find_kompas_exe(cli):
    for p in [cli, os.environ.get("KOMPAS_EXE")] + KOMPAS_CANDIDATES:
        if p and os.path.exists(p):
            return p
    return cli or os.environ.get("KOMPAS_EXE") or KOMPAS_CANDIDATES[0]


def connect(exe):
    import win32com.client
    from win32com.client import gencache
    global CONSTS
    mod7 = gencache.EnsureModule(API7_TLB, 0, 1, 0)
    try:
        CONSTS = gencache.EnsureModule(CONST_TLB, 0, 1, 0).constants
    except Exception as e:
        log("Kompas6Constants недоступны (%s) — используются числовые значения по умолчанию" % e)
    log("константы: ksFormatA3=%s ksLinDHorizontal=%s ksLinDVertical=%s" % (
        kconst("ksFormatA3", "?"), kconst("ksLinDHorizontal", "?"), kconst("ksLinDVertical", "?")))
    app7, proc = None, None
    try:
        app7 = win32com.client.GetActiveObject("Kompas.Application.7")
        log("Подключено к запущенному КОМПАС-3D")
    except Exception:
        try:
            app7 = win32com.client.Dispatch("Kompas.Application.7")
            log("КОМПАС-3D запущен через COM")
        except Exception:
            log("Запуск", exe)
            proc = subprocess.Popen([exe])
            for _ in range(60):
                time.sleep(1.5)
                try:
                    app7 = win32com.client.GetActiveObject("Kompas.Application.7")
                    break
                except Exception:
                    pass
    if app7 is None:
        raise RuntimeError("Не удалось подключиться к КОМПАС-3D (Kompas.Application.7)")
    try:
        app7 = Q(mod7.IApplication, app7)
    except Exception as e:
        log("IApplication: приведение не удалось (%s), работаю через динамический интерфейс" % e)
    return mod7, app7, proc


def new_a3_drawing(mod7, app7):
    docs = app7.Documents
    doc = docs.Add(1, True)                      # ksDocumentDrawing
    try:
        doc = Q(mod7.IKompasDocument, doc)
    except Exception as e:
        log("IKompasDocument: приведение не удалось:", e)
    sheet = doc.LayoutSheets.Item(0)
    try:
        fmt = sheet.Format
        fmt.Format = kconst("ksFormatA3", 3)
        fmt.VerticalOrientation = False
        sheet.Update()
        log("  формат A3, горизонтальный")
    except Exception as e:
        log("  ! не удалось задать формат A3:", e)
    doc2d = Q(mod7.IKompasDocument2D, doc)
    views = doc2d.ViewsAndLayersManager.Views
    try:
        view = views.View(0)
    except Exception:
        view = views.ActiveView
    return doc, doc2d, view


def export_pdf(app7, exe):
    dll = os.path.join(os.path.dirname(exe), "Pdf2d.dll")
    if os.path.exists(OUT_PDF):
        os.remove(OUT_PDF)
    try:
        conv = app7.Converter(dll)
        res = conv.Convert(OUT_CDW, OUT_PDF, 0, False)
        log("PDF (Pdf2d.dll):", OUT_PDF, "res =", res)
    except Exception as e:
        log("! экспорт PDF через Pdf2d.dll не удался:", e)
    return os.path.exists(OUT_PDF)


def render_png():
    try:
        import pymupdf
    except Exception:
        try:
            import fitz as pymupdf
        except Exception:
            log("pymupdf не установлен — PNG-превью пропущено")
            return
    d = pymupdf.open(OUT_PDF)
    pix = d[0].get_pixmap(dpi=220)
    pix.save(OUT_PNG)
    d.close()
    log("PNG-превью:", OUT_PNG)


def build(mod7, app7, R, G):
    doc, doc2d, view = new_a3_drawing(mod7, app7)
    K = Sheet(mod7, app7, doc, view)
    K.make_dim_style(3.5)
    for num, name in ((1, "Корпус (по исходному чертежу)"), (2, "Кильблоки, стапель-палуба"),
                      (3, "Клетки"), (4, "Пробоина и вырез"), (5, "Размеры"),
                      (6, "Надписи и ТТ"), (7, "Узлы")):
        K.make_layer(num, name)
    t0 = time.time()
    for title, fn in (("вид сбоку", lambda: draw_side_view(K, G, R)),
                      ("вид сверху", lambda: draw_plan_view(K, G, R)),
                      ("узел кильблока", lambda: draw_kb_detail(K, G)),
                      ("узел клетки", lambda: draw_cell_detail(K, G)),
                      ("узел распоров", lambda: draw_shores_detail(K, G)),
                      ("сечение по 10 шп.", lambda: draw_section(K, R)),
                      ("условные обозначения", lambda: draw_legend(K)),
                      ("технические требования", lambda: draw_tt(K, R))):
        log("Рисую:", title)
        try:
            fn()
        except Exception as e:
            log("! раздел «%s» прерван:" % title, repr(e))
            log(traceback.format_exc())
    K.layer = 0
    fill_stamp(K, doc)
    log("Создано объектов:", K.stat, " ошибок:", K.err, " за %.1f с" % (time.time() - t0))
    return doc, K


def main():
    ap = argparse.ArgumentParser(description="Новый доковый чертёж ПЗ-6 (корабль В1) в КОМПАС-3D")
    ap.add_argument("--kompas", default=None, help="путь к kStudy.exe / Kompas.exe")
    ap.add_argument("--show", action="store_true", help="оставить КОМПАС открытым с чертежом")
    ap.add_argument("--no-pdf", action="store_true", help="не экспортировать PDF")
    args = ap.parse_args()

    os.makedirs(DWG_DIR, exist_ok=True)
    R = json.load(open(RES_JSON, encoding="utf-8"))
    G = json.load(open(GEO_JSON, encoding="utf-8"))
    exe = find_kompas_exe(args.kompas)
    mod7, app7, proc = connect(exe)
    try:
        try:
            app7.Visible = bool(args.show)
            app7.HideMessage = 1                 # ksHideMessageYes
        except Exception:
            pass
        doc, K = build(mod7, app7, R, G)
        if os.path.exists(OUT_CDW):
            os.remove(OUT_CDW)
        ok = doc.SaveAs(OUT_CDW)
        log("Сохранено:", OUT_CDW, "status =", ok)
        if not args.show:
            doc.Close(0)
        if not args.no_pdf and export_pdf(app7, exe):
            render_png()
    finally:
        with open(OUT_LOG, "w", encoding="utf-8") as f:
            f.write("\n".join(LOG_LINES))
        if not args.show:
            try:
                app7.Quit()
            except Exception:
                pass
            if proc is not None and proc.poll() is None:
                time.sleep(1.0)
                proc.terminate()


if __name__ == "__main__":
    main()
