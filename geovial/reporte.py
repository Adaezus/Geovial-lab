"""Genera reportes en Word (.docx) con portada, tablas, figuras y alertas."""
import io
from datetime import date

import matplotlib.pyplot as plt
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

from .validacion import ADVERTENCIA, ERROR

COLORES = {ERROR: RGBColor(0xC0, 0x39, 0x2B), ADVERTENCIA: RGBColor(0xB3, 0x6B, 0x00)}


def _tabla(doc, df, decimales=2):
    t = doc.add_table(rows=1, cols=len(df.columns))
    t.style = "Light Grid Accent 1"
    for i, col in enumerate(df.columns):
        t.rows[0].cells[i].text = str(col)
    for _, fila in df.iterrows():
        celdas = t.add_row().cells
        for i, v in enumerate(fila):
            if isinstance(v, float):
                v = f"{v:.{decimales}f}"
            celdas[i].text = "" if v is None else str(v)
    return t


def _figura(doc, fig, ancho=6.0):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    doc.add_picture(buf, width=Inches(ancho))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER


def generar(titulo, portada, secciones):
    """Crea el reporte y devuelve sus bytes.

    portada: dict de etiqueta -> valor (materia, alumno, docente...).
    secciones: lista de dicts con 'titulo' y opcionalmente 'texto' (str o
    lista de str), 'tabla' (DataFrame), 'figura' (matplotlib) y 'alertas'.
    """
    doc = Document()
    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(11)

    doc.add_heading(titulo, level=0)
    for k, v in portada.items():
        p = doc.add_paragraph()
        p.add_run(f"{k}: ").bold = True
        p.add_run(str(v))
    p = doc.add_paragraph()
    p.add_run("Fecha de emisión: ").bold = True
    p.add_run(date.today().strftime("%d/%m/%Y"))
    doc.add_paragraph().add_run("Reporte generado con GeoVial Lab.").italic = True

    n_tabla = n_fig = 0
    for i, s in enumerate(secciones, 1):
        doc.add_heading(f"{i}. {s['titulo']}", level=1)
        textos = s.get("texto") or []
        if isinstance(textos, str):
            textos = [textos]
        for t in textos:
            doc.add_paragraph(t)
        if s.get("tabla") is not None:
            n_tabla += 1
            cap = doc.add_paragraph()
            cap.add_run(f"Tabla {n_tabla}. ").bold = True
            cap.add_run(s.get("titulo_tabla", s["titulo"]))
            _tabla(doc, s["tabla"], s.get("decimales", 2))
        if s.get("figura") is not None:
            n_fig += 1
            _figura(doc, s["figura"])
            cap = doc.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap.add_run(f"Figura {n_fig}. ").bold = True
            cap.add_run(s.get("titulo_figura", s["titulo"]))
        alertas = [a for a in s.get("alertas", []) if a.nivel in (ERROR, ADVERTENCIA)]
        if alertas:
            doc.add_paragraph().add_run("Observaciones de la revisión automática:").bold = True
            for a in alertas:
                run = doc.add_paragraph(style="List Bullet").add_run(a.mensaje)
                run.font.color.rgb = COLORES[a.nivel]

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
