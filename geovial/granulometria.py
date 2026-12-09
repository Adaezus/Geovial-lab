"""Análisis granulométrico por mallas.

Soporta el procedimiento usual en México: la fracción gruesa (retenida hasta
la malla No. 4) se tamiza completa y, de lo que pasa la No. 4, se tamiza una
porción representativa cuyos porcentajes se refieren a la muestra total.
"""
import math

import pandas as pd

from .validacion import ADVERTENCIA, ERROR, INFO, Alerta

MOD = "Granulometría"

# Abertura (mm) de las mallas más usadas, para referencia
MALLAS = {
    '3"': 75.0, '2"': 50.0, '1½"': 37.5, '1"': 25.0, '¾"': 19.0, '½"': 12.5,
    '⅜"': 9.5, "No. 4": 4.75, "No. 10": 2.0, "No. 20": 0.85, "No. 40": 0.425,
    "No. 60": 0.25, "No. 100": 0.15, "No. 200": 0.075,
}

TOL_PERDIDA_GRUESA = 1.0   # % (criterio usado en la hoja del curso)
TOL_PERDIDA_FINA = 5.0     # % (criterio usado en la hoja del curso)


def _perdida(inicial, suma, tol, nombre, alertas):
    if inicial is None or inicial <= 0:
        return None
    p = 100 * (inicial - suma) / inicial
    if p < 0:
        alertas.append(Alerta(ERROR, MOD, f"En la fracción {nombre} la suma de pesos ({suma:.1f} g) es mayor que la masa inicial ({inicial:.1f} g). Revisa la captura."))
    elif p > tol:
        alertas.append(Alerta(ADVERTENCIA, MOD, f"Pérdida de material en la fracción {nombre}: {p:.2f} %, mayor que la tolerancia de {tol} %."))
    return p


def analizar(mallas, gruesa=None, fina=None, masa_inicial_gruesa=None, masa_inicial_fina=None):
    """Calcula la curva granulométrica.

    mallas: lista de (nombre, abertura_mm), de mayor a menor.
    gruesa: dict nombre -> masa retenida (g) en la fracción gruesa, más la
            clave "pasa" con lo que pasó la última malla gruesa.
    fina:   dict nombre -> masa retenida (g) en la porción fina ensayada, más
            "pasa" (lo que pasó la última malla). Opcional.
    Si no hay fracción fina, `gruesa` debe incluir todas las mallas.
    """
    alertas = []
    filas = []
    gruesa = dict(gruesa or {})
    pasa_g = gruesa.pop("pasa", 0.0)
    suma_g = sum(gruesa.values()) + pasa_g
    if suma_g <= 0:
        raise ValueError("La fracción gruesa no tiene masas.")
    perd_g = _perdida(masa_inicial_gruesa, suma_g, TOL_PERDIDA_GRUESA, "gruesa", alertas)

    for nombre, ab in mallas:
        if nombre in gruesa:
            filas.append({"malla": nombre, "abertura_mm": ab, "retenido_g": gruesa[nombre],
                          "ret_pct": 100 * gruesa[nombre] / suma_g, "fraccion": "gruesa"})

    factor_fino = 100 * pasa_g / suma_g  # % de la muestra total que pasa la última malla gruesa
    perd_f = None
    if fina:
        fina = dict(fina)
        pasa_f = fina.pop("pasa", 0.0)
        suma_f = sum(fina.values()) + pasa_f
        perd_f = _perdida(masa_inicial_fina, suma_f, TOL_PERDIDA_FINA, "fina", alertas)
        for nombre, ab in mallas:
            if nombre in fina:
                filas.append({"malla": nombre, "abertura_mm": ab, "retenido_g": fina[nombre],
                              "ret_pct": factor_fino * fina[nombre] / suma_f, "fraccion": "fina"})
        pasa_final = factor_fino * pasa_f / suma_f
    else:
        pasa_final = factor_fino

    df = pd.DataFrame(filas).sort_values("abertura_mm", ascending=False).reset_index(drop=True)
    df["ret_acum_pct"] = df["ret_pct"].cumsum()
    df["pasa_pct"] = (100 - df["ret_acum_pct"]).clip(lower=0)

    res = {"tabla": df, "pasa_fondo_pct": pasa_final, "perdida_gruesa_pct": perd_g, "perdida_fina_pct": perd_f}
    res.update(_fracciones(df, pasa_final))
    res.update(_diametros(df, alertas))
    res["alertas"] = alertas
    return res


def _pasa_en(df, abertura):
    fila = df[abs(df["abertura_mm"] - abertura) < 1e-6]
    return None if fila.empty else float(fila["pasa_pct"].iloc[0])


def _fracciones(df, pasa_fondo):
    p4 = _pasa_en(df, 4.75)
    p200 = _pasa_en(df, 0.075)
    if p200 is None:
        p200 = pasa_fondo
    out = {"finos_pct": p200}
    if p4 is not None:
        out["grava_pct"] = 100 - p4
        out["arena_pct"] = p4 - p200
    return out


def diametro(df, porcentaje):
    """Diámetro por el que pasa `porcentaje` %, interpolado en escala logarítmica."""
    puntos = list(zip(df["abertura_mm"], df["pasa_pct"]))
    for (d1, p1), (d2, p2) in zip(puntos, puntos[1:]):
        if p2 <= porcentaje <= p1 and p1 != p2:
            f = (porcentaje - p2) / (p1 - p2)
            return 10 ** (math.log10(d2) + f * (math.log10(d1) - math.log10(d2)))
    return None


def _diametros(df, alertas):
    d10, d30, d60 = (diametro(df, p) for p in (10, 30, 60))
    out = {"D10": d10, "D30": d30, "D60": d60, "Cu": None, "Cc": None}
    if None in (d10, d30, d60):
        alertas.append(Alerta(INFO, MOD, "No se pudo obtener D10, D30 o D60 dentro del rango de mallas; Cu y Cc no se calculan."))
        return out
    out["Cu"] = d60 / d10
    out["Cc"] = d30 ** 2 / (d60 * d10)
    return out


def comparar_zona(df, zona):
    """Compara la curva con una zona granulométrica.

    zona: dict nombre de malla -> (mínimo, máximo) de porcentaje que pasa.
    Devuelve (DataFrame con la comparación, lista de alertas).
    """
    alertas = []
    filas = []
    for _, f in df.iterrows():
        if f["malla"] not in zona:
            continue
        lo, hi = zona[f["malla"]]
        ok = lo <= f["pasa_pct"] <= hi
        filas.append({"malla": f["malla"], "abertura_mm": f["abertura_mm"], "pasa_pct": f["pasa_pct"],
                      "minimo": lo, "maximo": hi, "cumple": ok})
    comp = pd.DataFrame(filas)
    if not comp.empty:
        n_mal = int((~comp["cumple"]).sum())
        if n_mal:
            bajos = int((comp["pasa_pct"] < comp["minimo"]).sum())
            altos = n_mal - bajos
            txt = []
            if bajos:
                txt.append(f"{bajos} por debajo del mínimo (material más grueso)")
            if altos:
                txt.append(f"{altos} por encima del máximo (material más fino)")
            alertas.append(Alerta(ADVERTENCIA, MOD, f"La curva sale de la zona en {n_mal} de {len(comp)} mallas: " + "; ".join(txt) + "."))
    return comp, alertas
