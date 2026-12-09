"""Límites de consistencia (Atterberg): líquido, plástico e índice plástico."""
import math

import numpy as np

from . import sucs
from .validacion import ADVERTENCIA, ERROR, INFO, Alerta

MOD = "Límites de consistencia"

GOLPES_MIN, GOLPES_MAX = 15, 35      # rango recomendado (ASTM D4318)
R2_MIN = 0.90                        # ajuste mínimo aceptable de la curva de fluidez
MASA_SECA_MIN_LP = 5.0               # g; por debajo, el error de pesada pesa mucho
RANGO_MAX_LP = 3.0                   # puntos; diferencia máxima razonable entre determinaciones
RESOLUCION_BALANZA = 0.1             # g


def contenido_agua(recipiente, recipiente_humedo, recipiente_seco):
    """Devuelve (w %, masa de agua, masa de suelo seco)."""
    mw = recipiente_humedo - recipiente_seco
    ms = recipiente_seco - recipiente
    if ms <= 0:
        raise ValueError("La masa de suelo seco debe ser positiva.")
    return 100 * mw / ms, mw, ms


def rango_w(mw, ms, resolucion=RESOLUCION_BALANZA):
    """Rango posible de w si cada masa tiene un error de ± resolución."""
    hi = 100 * (mw + resolucion) / max(ms - resolucion, 1e-9)
    lo = 100 * max(mw - resolucion, 0) / (ms + resolucion)
    return lo, hi


def curva_fluidez(golpes, humedades):
    """Ajusta w = a + b·log10(N) y obtiene el LL a 25 golpes (método multipunto)."""
    alertas = []
    n = np.asarray(golpes, dtype=float)
    w = np.asarray(humedades, dtype=float)
    if len(n) < 3:
        alertas.append(Alerta(ERROR, MOD, "Se necesitan al menos 3 puntos para la curva de fluidez."))
        return {"LL": None, "alertas": alertas}
    if np.nanmax(w) <= 2:
        alertas.append(Alerta(ADVERTENCIA, MOD, "Las humedades parecen estar en fracción (máximo ≤ 2). Se multiplicaron por 100."))
        w = w * 100
    x = np.log10(n)
    b, a = np.polyfit(x, w, 1)
    pred = a + b * x
    ss_res = float(((w - pred) ** 2).sum())
    ss_tot = float(((w - w.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
    ll = a + b * math.log10(25)

    fuera = int(((n < GOLPES_MIN) | (n > GOLPES_MAX)).sum())
    if fuera:
        alertas.append(Alerta(ADVERTENCIA, MOD, f"{fuera} de {len(n)} ensayes están fuera del rango de {GOLPES_MIN} a {GOLPES_MAX} golpes."))
    if b >= 0:
        alertas.append(Alerta(ERROR, MOD, "La curva de fluidez tiene pendiente positiva (a más golpes, más humedad). El LL no es válido; revisa los puntos."))
    if r2 < R2_MIN:
        alertas.append(Alerta(ADVERTENCIA, MOD, f"El ajuste es pobre (R² = {r2:.2f}, menor que {R2_MIN})."))
    if not (n.min() <= 25 <= n.max()):
        alertas.append(Alerta(ADVERTENCIA, MOD, f"Ningún ensaye queda a ambos lados de 25 golpes (rango {n.min():.0f} a {n.max():.0f}); el LL es una extrapolación."))
    return {"LL": ll, "a": a, "b": b, "indice_fluidez": -b, "R2": r2, "golpes": n, "w": w, "alertas": alertas}


def ll_un_punto(w, golpes):
    """Método de un punto: LL = w·(N/25)^0.121, válido de 20 a 30 golpes."""
    alertas = []
    if not 20 <= golpes <= 30:
        alertas.append(Alerta(ADVERTENCIA, MOD, f"El método de un punto solo es válido de 20 a 30 golpes (se usaron {golpes})."))
    return w * (golpes / 25) ** 0.121, alertas


def limite_plastico(determinaciones):
    """determinaciones: lista de dicts con recipiente, humedo y seco (g).

    Devuelve el promedio, el detalle de cada determinación y alertas.
    """
    alertas = []
    detalle = []
    for i, d in enumerate(determinaciones, 1):
        w, mw, ms = contenido_agua(d["recipiente"], d["humedo"], d["seco"])
        lo, hi = rango_w(mw, ms)
        detalle.append({"id": d.get("id", i), "w": w, "masa_agua": mw, "masa_seca": ms, "w_min": lo, "w_max": hi})
        if ms < MASA_SECA_MIN_LP:
            alertas.append(Alerta(ADVERTENCIA, MOD, f"{d.get('id', i)}: solo {ms:.1f} g de suelo seco; con la resolución de la balanza el LP puede variar de {lo:.1f} a {hi:.1f} %."))
    ws = [x["w"] for x in detalle]
    prom = float(np.mean(ws))
    if len(ws) > 1 and max(ws) - min(ws) > RANGO_MAX_LP:
        alertas.append(Alerta(ADVERTENCIA, MOD, f"Las determinaciones difieren {max(ws) - min(ws):.1f} puntos (de {min(ws):.1f} a {max(ws):.1f} %). Repite las que se alejan del resto."))
    return {"LP": prom, "desv_est": float(np.std(ws, ddof=1)) if len(ws) > 1 else 0.0, "detalle": detalle, "alertas": alertas}


def resultado(ll, lp):
    """IP, posición en la carta de plasticidad y clasificación de la fracción fina."""
    alertas = []
    ip = ll - lp
    if ip < 0:
        alertas.append(Alerta(ERROR, MOD, "El LP es mayor que el LL: revisa ambas pruebas."))
    if ip > sucs.linea_u(ll):
        alertas.append(Alerta(ADVERTENCIA, MOD, "El punto queda arriba de la línea U, lo que no ocurre en suelos naturales. Revisa LL y LP."))
    simbolo, nombre = sucs.clasificar_fino(ll, ip)
    dist = ip - sucs.linea_a(ll)
    if abs(dist) < 2:
        alertas.append(Alerta(INFO, MOD, f"El punto queda a {abs(dist):.1f} puntos de la línea A: es un caso de frontera."))
    return {"LL": ll, "LP": lp, "IP": ip, "IP_linea_A": sucs.linea_a(ll), "simbolo": simbolo, "nombre": nombre, "alertas": alertas}
