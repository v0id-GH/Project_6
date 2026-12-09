# -*- coding: utf-8 -*-
"""
Диагностика COM API КОМПАС-3D на конкретной машине (вспомогательный скрипт к kompas_docking_drawing.py).
Записывает в output/drawings/_probe/:
  probe.txt        — версии, константы, ячейки основной надписи и размеры исходного чертежа-примера;
  kompas_api7.py   — копия сгенерированной pywin32-обёртки API7 (для сверки имён свойств).
Запуск:  python scripts/kompas_probe.py
"""
import glob
import os
import shutil
import sys
import traceback

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE_DIR, "output", "drawings", "_probe")
EXAMPLE = os.path.join(BASE_DIR, "data", "docking_drawing", "docking_drawing_example.cdw")
API7 = "{69AC2981-37C0-4379-84FD-5DD2F3C0A520}"
os.makedirs(OUT, exist_ok=True)
LINES = []


def w(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s)


def main():
    import win32com
    import win32com.client
    from win32com.client import gencache
    w("python", sys.version)
    mod7 = gencache.EnsureModule(API7, 0, 1, 0)
    w("gen_py:", getattr(win32com, "__gen_path__", "?"), "module:", getattr(mod7, "__file__", "?"))
    try:
        src = mod7.__file__
        if src.endswith(".pyc"):
            cand = glob.glob(os.path.join(os.path.dirname(os.path.dirname(src)), "*.py"))
            src = cand[0] if cand else src
        shutil.copy(src, os.path.join(OUT, "kompas_api7.py"))
    except Exception as e:
        w("copy gen_py failed:", e)
    from win32com.client import constants
    for n in ("ksFormatA3", "ksLinDHorizontal", "ksLinDVertical", "ksLinDParallel", "ksDocumentDrawing",
              "ksHideMessageYes", "vt_Arbitrary", "ksAlignLeft", "ksAlignCenter"):
        try:
            w("const", n, "=", getattr(constants, n))
        except Exception as e:
            w("const", n, "— нет")
    for n in ("IDrawingContainer", "ISymbols2DContainer", "ILineDimension", "IDimensionText", "IPolyLine2D",
              "IDrawingText", "ISheetFormat", "IStamp", "IView", "IViews"):
        cls = getattr(mod7, n, None)
        if cls is None:
            w("iface", n, "— нет")
            continue
        props = sorted(set(list(getattr(cls, "_prop_map_get_", {}).keys()) +
                           list(getattr(cls, "_prop_map_put_", {}).keys())))
        meths = sorted(k for k in dir(cls) if not k.startswith("_") and k not in props)
        w("iface", n, "props:", ", ".join(props))
        w("      ", n, "methods:", ", ".join(meths))

    app7 = None
    try:
        app7 = win32com.client.GetActiveObject("Kompas.Application.7")
    except Exception:
        app7 = win32com.client.Dispatch("Kompas.Application.7")
    app7 = mod7.IApplication(app7)
    try:
        w("KOMPAS:", app7.ApplicationName(True) if callable(app7.ApplicationName) else app7.ApplicationName)
    except Exception:
        pass
    app7.HideMessage = 1
    if os.path.exists(EXAMPLE):
        doc = app7.Documents.Open(EXAMPLE, False, True)
        doc = mod7.IKompasDocument(doc)
        st = doc.LayoutSheets.Item(0).Stamp
        for n in range(1, 260):
            try:
                t = st.Text(n).Str
                if t:
                    w("stamp", n, "=", repr(t))
            except Exception:
                pass
        doc2d = mod7.IKompasDocument2D(doc)
        views = doc2d.ViewsAndLayersManager.Views
        w("views:", views.Count)
        for i in range(views.Count):
            v = views.View(i)
            info = []
            for p in ("Name", "Number", "Scale", "X", "Y"):
                try:
                    info.append("%s=%r" % (p, getattr(v, p)))
                except Exception:
                    pass
            dc = mod7.IDrawingContainer(v)
            cnt = []
            for c in ("LineSegments", "Rectangles", "Circles", "Arcs", "PolyLines2D", "Beziers", "DrawingTexts"):
                try:
                    cnt.append("%s=%d" % (c, getattr(dc, c).Count))
                except Exception:
                    cnt.append("%s=?" % c)
            w(" view", i, " ".join(info), "|", " ".join(cnt))
            try:
                sc = mod7.ISymbols2DContainer(v)
                ld = sc.LineDimensions
                w("  LineDimensions:", ld.Count)
                for j in range(min(ld.Count, 6)):
                    d = ld.LineDimension(j) if hasattr(ld, "LineDimension") else ld.Item(j)
                    t = mod7.IDimensionText(d)
                    vals = []
                    for p in ("X1", "Y1", "X2", "Y2", "X3", "Y3", "Orientation"):
                        try:
                            vals.append("%s=%.2f" % (p, float(getattr(d, p))))
                        except Exception:
                            pass
                    for p in ("AutoNominalValue", "NominalValue"):
                        try:
                            vals.append("%s=%r" % (p, getattr(t, p)))
                        except Exception:
                            pass
                    for p in ("NominalText", "TextUnder", "Suffix", "Prefix"):
                        try:
                            vals.append("%s=%r" % (p, getattr(t, p).Str))
                        except Exception:
                            pass
                    w("   dim", j, " ".join(vals))
            except Exception as e:
                w("  dims: ошибка", e)
        doc.Close(0)
    else:
        w("нет файла примера:", EXAMPLE)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        w(traceback.format_exc())
    finally:
        with open(os.path.join(OUT, "probe.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(LINES))
