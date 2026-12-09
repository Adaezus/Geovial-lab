"""Gráficas con matplotlib. Cada función devuelve una figura lista para
mostrarse en la interfaz o insertarse en el reporte de Word."""
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import sucs  # noqa: E402

AZUL = "#2a6fdb"
GRIS = "#9a9a9a"
ROJO = "#c0392b"


def _fig(ancho=7.5, alto=4.5):
    fig, ax = plt.subplots(figsize=(ancho, alto), dpi=120)
    ax.grid(True, color="#e5e5e5", linewidth=0.8)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    return fig, ax


def curva_granulometrica(tabla, comparacion=None, titulo="Curva granulométrica"):
    fig, ax = _fig()
    if comparacion is not None and not comparacion.empty:
        ax.fill_between(comparacion["abertura_mm"], comparacion["minimo"], comparacion["maximo"],
                        color=GRIS, alpha=0.2, label="Zona especificada")
    ax.plot(tabla["abertura_mm"], tabla["pasa_pct"], "o-", color=AZUL, label="Muestra")
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_xlabel("Abertura de la malla (mm)")
    ax.set_ylabel("Porcentaje que pasa (%)")
    ax.set_ylim(0, 100)
    ax.set_title(titulo, loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    return fig


def curva_fluidez(cf, titulo="Curva de fluidez"):
    fig, ax = _fig(6.5, 4)
    ax.plot(cf["golpes"], cf["w"], "o", color=AZUL, label="Ensayes")
    n = np.logspace(math.log10(min(cf["golpes"].min(), 25) * 0.9), math.log10(max(cf["golpes"].max(), 25) * 1.1), 50)
    ax.plot(n, cf["a"] + cf["b"] * np.log10(n), "-", color=AZUL, alpha=0.6, label=f"Ajuste (R² = {cf['R2']:.2f})")
    ax.axvline(25, color=GRIS, linestyle="--")
    ax.plot([25], [cf["LL"]], "o", mfc="white", mec="black", ms=8, label=f"LL = {cf['LL']:.1f} %")
    ax.axvspan(15, 35, color=GRIS, alpha=0.08)
    ax.set_xscale("log")
    ax.set_xlabel("Número de golpes (escala log.)")
    ax.set_ylabel("Contenido de agua (%)")
    ax.set_title(titulo, loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    return fig


def carta_plasticidad(puntos, titulo="Carta de plasticidad"):
    """puntos: lista de (nombre, LL, IP)."""
    fig, ax = _fig(7, 4.8)
    ll = np.linspace(0, 100, 200)
    ax.plot(ll[ll >= 20], sucs.linea_a(ll[ll >= 20]), color="black", linewidth=1.2)
    llu = ll[(ll >= 8) & (sucs.linea_u(ll) <= 60)]
    ax.plot(llu, sucs.linea_u(llu), "--", color="black", linewidth=1)
    ax.axvline(50, color=GRIS, linestyle=":")
    ax.text(92, 51, "Línea A", rotation=28, fontsize=8)
    ax.text(30, 24, "Línea U", rotation=38, fontsize=8)
    for txt, x, y in (("CL", 35, 20), ("ML", 38, 5), ("CH", 70, 52), ("MH u OH", 85, 25)):
        ax.text(x, y, txt, color=GRIS, fontsize=10)
    for nombre, LL, IP in puntos:
        ax.plot(LL, IP, "o", color=AZUL)
        ax.annotate(nombre, (LL, IP), textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.set_xlabel("Límite líquido LL (%)")
    ax.set_ylabel("Índice plástico IP (%)")
    ax.set_title(titulo, loc="left")
    fig.tight_layout()
    return fig


def contraccion(detalle, titulo="Contracción lineal por barra"):
    fig, ax = _fig()
    ids = [d["id"] for d in detalle]
    cl = [d["CL"] for d in detalle]
    ymax = max(25, max(cl) * 1.15)
    ax.axhspan(0, 5, color="#2e8b57", alpha=0.10)
    ax.axhspan(5, 8, color="#e0a800", alpha=0.15)
    ax.axhspan(8, ymax * 1.25, color=ROJO, alpha=0.06)
    ax.bar(ids, cl, color=AZUL, width=0.5)
    ax.axhline(np.mean(cl), color="black", linestyle="--", linewidth=1, label=f"Promedio {np.mean(cl):.1f} %")
    from matplotlib.patches import Patch
    handles = ax.get_legend_handles_labels()[0] + [
        Patch(color="#2e8b57", alpha=0.3, label="No crítico (< 5 %)"),
        Patch(color="#e0a800", alpha=0.35, label="Marginal (5 a 8 %)"),
        Patch(color=ROJO, alpha=0.2, label="Crítico (> 8 %)"),
    ]
    ax.set_ylim(0, ymax * 1.25)
    ax.set_ylabel("CL (%)")
    ax.set_title(titulo + " (zonas de Altmeyer, 1955)", loc="left")
    ax.legend(handles=handles, frameon=False, loc="upper left", ncol=2, fontsize=8)
    fig.tight_layout()
    return fig


def esfuerzo_deformacion(ensayes, titulo="Curvas esfuerzo-deformación"):
    fig, ax = _fig()
    for e in ensayes:
        ax.plot(e["eps_pct"], e["desviador"], "-", label=f"{e['nombre']} (σ3 = {e['sigma3']:.2f})")
        i = int(np.argmax(e["desviador"]))
        ax.plot(e["eps_pct"][i], e["desviador"][i], "o", color="black", ms=4)
    ax.set_xlabel("Deformación unitaria (%)")
    ax.set_ylabel("Esfuerzo desviador σ1 − σ3 (kg/cm²)")
    ax.set_title(titulo, loc="left")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    return fig


def mohr(ensayes, env=None, titulo="Círculos de Mohr"):
    fig, ax = _fig()
    smax = 0
    for e in ensayes:
        c = (e["sigma1"] + e["sigma3"]) / 2
        r = (e["sigma1"] - e["sigma3"]) / 2
        t = np.linspace(0, math.pi, 100)
        ax.plot(c + r * np.cos(t), r * np.sin(t), label=e["nombre"])
        smax = max(smax, e["sigma1"])
    if env:
        s = np.linspace(0, smax, 50)
        if env.get("phi") is not None:
            ax.plot(s, env["c"] + s * math.tan(math.radians(env["phi"])), "k--",
                    label=f"c = {env['c']:.2f}, φ = {env['phi']:.1f}°")
        else:
            ax.axhline(env["cu_prom"], color="black", linestyle="--", label=f"cu = {env['cu_prom']:.2f} kg/cm²")
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(0, smax * 1.05)
    ax.set_ylim(0, smax * 0.6)
    ax.set_xlabel("σ (kg/cm²)")
    ax.set_ylabel("τ (kg/cm²)")
    ax.set_title(titulo, loc="left")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    return fig


def consolidacion(esfuerzos, e, res, titulo="Curva de compresibilidad (Casagrande)"):
    fig, ax = _fig()
    s = np.asarray(esfuerzos, float)
    ax.plot(s, e, "o-", color=AZUL, label="Ensaye")
    if res.get("sigma_p"):
        sm, em = res["punto_curvatura"]
        m, mb = res["pendiente_tangente"], res["pendiente_bisectriz"]
        av, bv = res["recta_virgen"]
        xs = np.linspace(math.log10(s[0]), math.log10(s[-1]), 50)
        xm = math.log10(sm)
        ax.plot(10 ** xs, [em] * len(xs), ":", color=GRIS, label="Horizontal")
        ax.plot(10 ** xs, em + m * (xs - xm), ":", color=GRIS, label="Tangente")
        ax.plot(10 ** xs, em + mb * (xs - xm), "--", color="black", linewidth=1, label="Bisectriz")
        ax.plot(10 ** xs, av + bv * xs, "-", color=ROJO, linewidth=1, label=f"Tramo virgen (Cc = {res['Cc']:.3f})")
        ax.plot([sm], [em], "s", color="black", ms=5)
        ax.axvline(res["sigma_p"], color=ROJO, linestyle="--", linewidth=1)
        ax.plot([res["sigma_p"]], [res["e_p"]], "o", mfc="white", mec=ROJO, ms=9,
                label=f"σ'p = {res['sigma_p']:.2f}")
    ax.set_xscale("log")
    ax.set_ylim(min(e) - 0.05, max(e) + 0.05)
    ax.set_xlabel("Esfuerzo efectivo (escala log.)")
    ax.set_ylabel("Relación de vacíos e")
    ax.set_title(titulo, loc="left")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    return fig
