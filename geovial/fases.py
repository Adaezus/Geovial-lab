"""Relaciones volumétricas y gravimétricas, y volumen de recipientes cilíndricos."""
import math

import numpy as np

from .validacion import ADVERTENCIA, ERROR, Alerta

MOD = "Relaciones de fases"
DISPERSION_MAX_MM = 1.0


def relaciones(Wt, Vt, Ws, Ss, gamma_w=1.0):
    """Wt y Ws en g, Vt en cm³. Devuelve todas las relaciones y alertas."""
    alertas = []
    Ww = Wt - Ws
    if Ww < 0:
        alertas.append(Alerta(ERROR, MOD, "El peso seco es mayor que el húmedo."))
    Vs = Ws / (Ss * gamma_w)
    Vw = Ww / gamma_w
    Va = Vt - Vs - Vw
    Vv = Vw + Va
    S = 100 * Vw / Vv if Vv > 0 else float("nan")
    if Va < 0:
        ss_sat = Ws / (Vt - Vw) if Vt > Vw else float("nan")
        alertas.append(Alerta(ADVERTENCIA, MOD,
                              f"El volumen de aire sale negativo ({Va:.2f} cm³) y la saturación es de {S:.1f} %. "
                              f"Revisa el volumen total o la densidad de sólidos: con Ss = {ss_sat:.2f} el suelo quedaría saturado."))
    return {
        "Ww": Ww, "Vs": Vs, "Vw": Vw, "Va": Va, "Vv": Vv,
        "w": 100 * Ww / Ws, "e": Vv / Vs, "n": 100 * Vv / Vt, "S": S,
        "gamma_m": Wt / Vt, "gamma_d": Ws / Vt, "alertas": alertas,
    }


def volumen_cilindro(diametros_mm, alturas_mm, nombre=""):
    """Volumen interior (cm³) a partir de varias mediciones: V = π·D²/4·h."""
    alertas = []
    D = float(np.mean(diametros_mm))
    h = float(np.mean(alturas_mm))
    for etiqueta, vals in (("altura", alturas_mm), ("diámetro", diametros_mm)):
        if len(vals) > 1 and max(vals) - min(vals) > DISPERSION_MAX_MM:
            alertas.append(Alerta(ADVERTENCIA, MOD,
                                  f"{nombre}: las mediciones de {etiqueta} varían {max(vals) - min(vals):.2f} mm. "
                                  "Conviene medir en más puntos o calibrar el volumen con agua."))
    V = math.pi * D ** 2 / 4 * h / 1000
    return {"D": D, "h": h, "V": V, "alertas": alertas}
