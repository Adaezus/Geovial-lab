"""Contracción lineal y su relación con la plasticidad."""
import numpy as np

from .validacion import ADVERTENCIA, ERROR, Alerta

MOD = "Contracción lineal"
DIF_MAX_PAR = 2.0  # puntos entre barras del mismo material


def potencial_altmeyer(cl):
    """Potencial de expansión según Altmeyer (1955)."""
    if cl < 5:
        return "No crítico (bajo)"
    if cl <= 8:
        return "Marginal (medio)"
    return "Crítico (alto)"


def analizar(barras):
    """barras: lista de dicts con id, grupo (vaso o muestra), Li y Lf en mm."""
    alertas = []
    det = []
    for b in barras:
        if b["Li"] <= 0 or b["Lf"] <= 0:
            alertas.append(Alerta(ERROR, MOD, f"{b['id']}: longitudes no válidas."))
            continue
        if b["Lf"] > b["Li"]:
            alertas.append(Alerta(ERROR, MOD, f"{b['id']}: la longitud final es mayor que la inicial."))
        cl = 100 * (b["Li"] - b["Lf"]) / b["Li"]
        det.append({**b, "CL": cl, "potencial": potencial_altmeyer(cl), "IP_estimado": 2.13 * cl})
    if not det:
        return {"detalle": [], "alertas": alertas}

    grupos = {}
    for d in det:
        grupos.setdefault(d.get("grupo", "—"), []).append(d["CL"])
    for g, vals in grupos.items():
        if len(vals) > 1 and max(vals) - min(vals) > DIF_MAX_PAR:
            alertas.append(Alerta(ADVERTENCIA, MOD, f"Las barras de {g} difieren {max(vals) - min(vals):.1f} puntos; revisa el llenado o la humedad inicial."))

    cls = [d["CL"] for d in det]
    prom = float(np.mean(cls))
    return {
        "detalle": det,
        "CL_promedio": prom,
        "desv_est": float(np.std(cls, ddof=1)) if len(cls) > 1 else 0.0,
        "por_grupo": {g: float(np.mean(v)) for g, v in grupos.items()},
        "potencial": potencial_altmeyer(prom),
        "IP_estimado": 2.13 * prom,
        "alertas": alertas,
    }


def comparar_con_ip(cl_prom, ip_medido, tolerancia=5.0):
    """Compara el IP medido con el estimado por IP ≈ 2.13·CL (BS 1377)."""
    est = 2.13 * cl_prom
    alertas = []
    if abs(est - ip_medido) > tolerancia:
        alertas.append(Alerta(ADVERTENCIA, MOD, f"El IP medido ({ip_medido:.1f} %) difiere {abs(est - ip_medido):.1f} puntos del estimado con la contracción lineal ({est:.1f} %). Revisa LL, LP o CL."))
    return est, alertas
