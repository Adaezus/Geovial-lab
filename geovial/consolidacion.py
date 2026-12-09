"""Consolidación unidimensional: esfuerzo de preconsolidación (método de Casagrande)."""
import math

import numpy as np
from scipy.interpolate import UnivariateSpline

from .validacion import ADVERTENCIA, ERROR, INFO, Alerta

MOD = "Consolidación"


def casagrande(esfuerzos, e, n_virgen=3, suavizado=None, sigma_curvatura=None):
    """Esfuerzo de preconsolidación por el método de Casagrande.

    esfuerzos: esfuerzos efectivos de cada escalón (cualquier unidad, > 0).
    e: relación de vacíos al final de cada escalón (solo la rama de carga).
    n_virgen: número de puntos finales que definen el tramo virgen.
    Devuelve σ'p, Cc y los elementos de la construcción gráfica.
    """
    alertas = []
    s = np.asarray(esfuerzos, float)
    e = np.asarray(e, float)
    if len(s) < 5:
        return {"sigma_p": None, "alertas": [Alerta(ERROR, MOD, "Se necesitan al menos 5 escalones de carga.")]}
    if np.any(np.diff(s) <= 0):
        return {"sigma_p": None, "alertas": [Alerta(ERROR, MOD, "Los esfuerzos deben ser crecientes (solo la rama de carga).")]}
    x = np.log10(s)

    # Tramo virgen: recta con los últimos puntos
    bv, av = np.polyfit(x[-n_virgen:], e[-n_virgen:], 1)
    Cc = -bv

    # Curva suavizada para localizar el punto de máxima curvatura
    sp = UnivariateSpline(x, e, k=3, s=suavizado if suavizado is not None else len(x) * 1e-6)
    xs = np.linspace(x[0], x[-n_virgen], 400)
    d1 = sp.derivative(1)(xs)
    d2 = sp.derivative(2)(xs)
    curv = np.abs(d2) / (1 + d1 ** 2) ** 1.5
    if sigma_curvatura:  # el usuario elige el punto de máxima curvatura a ojo
        j = int(np.argmin(np.abs(xs - math.log10(sigma_curvatura))))
        alertas.append(Alerta(INFO, MOD, f"Punto de máxima curvatura fijado por el usuario en {sigma_curvatura}."))
    else:
        j = int(np.argmax(curv))
        alertas.append(Alerta(INFO, MOD, "El punto de máxima curvatura se localizó automáticamente; el resultado depende de cuántos escalones tenga la curva. Compáralo con la construcción a mano."))
    xm, em, m = xs[j], float(sp(xs[j])), float(d1[j])

    # Bisectriz entre la horizontal y la tangente en el punto de máxima curvatura
    ang = math.atan(m) / 2
    mb = math.tan(ang)
    # Intersección de la bisectriz con la recta virgen: em + mb(x - xm) = av + bv x
    if abs(mb - bv) < 1e-12:
        return {"sigma_p": None, "alertas": [Alerta(ERROR, MOD, "La bisectriz es paralela al tramo virgen; revisa los datos.")]}
    xp = (av - em + mb * xm) / (mb - bv)
    sigma_p = 10 ** xp

    if not (x[0] <= xp <= x[-1]):
        alertas.append(Alerta(ADVERTENCIA, MOD, "El esfuerzo de preconsolidación queda fuera del rango ensayado."))
    if j in (0, len(xs) - 1):
        alertas.append(Alerta(ADVERTENCIA, MOD, "El punto de máxima curvatura queda en un extremo: la curva no muestra un quiebre claro."))
    alertas.append(Alerta(INFO, MOD, f"Tramo virgen definido con los últimos {n_virgen} puntos (Cc = {Cc:.3f})."))
    return {
        "sigma_p": sigma_p, "Cc": Cc, "e_p": av + bv * xp,
        "punto_curvatura": (10 ** xm, em), "pendiente_tangente": m, "pendiente_bisectriz": mb,
        "recta_virgen": (av, bv), "spline": sp, "alertas": alertas,
    }


def ocr(sigma_p, sigma_v0):
    """Relación de preconsolidación."""
    return sigma_p / sigma_v0
