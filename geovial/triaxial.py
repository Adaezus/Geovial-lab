"""Ensaye triaxial no consolidado no drenado (UU)."""
import math

import numpy as np

from .validacion import ADVERTENCIA, ERROR, INFO, Alerta

MOD = "Triaxial UU"
PSI_A_KGCM2 = 0.0703


def ensaye(H0_mm, D0_mm, sigma3, lect_def, lect_carga, k_anillo, resol_micrometro=0.01, nombre="", sigma3_en_psi=True):
    """Calcula la curva esfuerzo-deformación de una probeta.

    lect_def: lecturas del micrómetro (divisiones); lect_carga: lecturas del anillo.
    k_anillo: kg por división. Devuelve deformación, área corregida y desviador (kg/cm²).
    """
    alertas = []
    s3 = sigma3 * PSI_A_KGCM2 if sigma3_en_psi else sigma3
    A0 = math.pi * (D0_mm / 10) ** 2 / 4
    def_mm = np.asarray(lect_def, float) * resol_micrometro
    eps = def_mm / H0_mm
    A = A0 / (1 - eps)
    P = np.asarray(lect_carga, float) * k_anillo
    dev = P / A

    i = int(np.argmax(dev))
    dmax = float(dev[i])
    if i >= len(dev) - 2:
        alertas.append(Alerta(ADVERTENCIA, MOD, f"{nombre}: el máximo está en las últimas lecturas ({100 * eps[i]:.2f} %). La carga seguía subiendo; continúa la prueba hasta que baje o hasta 15 % de deformación."))
    if dmax < 0.1:
        alertas.append(Alerta(ERROR, MOD, f"{nombre}: el esfuerzo desviador máximo es casi nulo ({dmax:.3f} kg/cm²). Probable ensayo fallido o probeta dañada."))
    if np.any(np.diff(lect_def) < 0):
        alertas.append(Alerta(ADVERTENCIA, MOD, f"{nombre}: hay lecturas de deformación que disminuyen; revisa la captura."))
    caidas = np.where(np.diff(dev) < -0.4 * dmax)[0]
    if len(caidas):
        alertas.append(Alerta(INFO, MOD, f"{nombre}: hay {len(caidas)} caída(s) brusca(s) de carga entre lecturas consecutivas; puede ser un error de anotación."))
    return {
        "nombre": nombre, "sigma3": s3, "A0": A0, "eps_pct": 100 * eps, "area": A, "desviador": dev,
        "desv_max": dmax, "eps_falla_pct": float(100 * eps[i]), "sigma1": s3 + dmax, "cu": dmax / 2,
        "alertas": alertas,
    }


def envolvente(ensayes):
    """Ajuste de Mohr-Coulomb con el diagrama p-q (mínimos cuadrados).

    ensayes: lista de resultados de `ensaye`. Devuelve c, φ y cu promedio.
    """
    alertas = []
    s3 = np.array([e["sigma3"] for e in ensayes])
    dv = np.array([e["desv_max"] for e in ensayes])
    cu = float(np.mean(dv / 2))
    out = {"cu_prom": cu, "c": None, "phi": None, "alertas": alertas}
    if len(ensayes) < 2:
        alertas.append(Alerta(INFO, MOD, "Con una sola probeta solo se reporta cu."))
        return out
    p = s3 + dv / 2
    q = dv / 2
    if (s3.max() - s3.min()) < 0.25 * dv.mean():
        alertas.append(Alerta(ADVERTENCIA, MOD, "El rango de presiones de confinamiento es muy pequeño comparado con el esfuerzo desviador; los círculos de Mohr casi se enciman y c y φ no se pueden separar. Se reporta cu (envolvente horizontal, φu ≈ 0). Usa presiones de confinamiento mayores si necesitas c y φ."))
        return out
    b, a = np.polyfit(p, q, 1)
    if not 0 <= b < 1:
        alertas.append(Alerta(ADVERTENCIA, MOD, "El ajuste p-q no da un ángulo de fricción físicamente válido."))
        return out
    phi = math.degrees(math.asin(b))
    out["phi"] = phi
    out["c"] = a / math.cos(math.radians(phi))
    if out["c"] < 0:
        alertas.append(Alerta(ADVERTENCIA, MOD, "La cohesión del ajuste sale negativa."))
    return out
