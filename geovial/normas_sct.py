"""Requisitos de calidad de la normativa SCT y dictamen de un material.

IMPORTANTE: los valores se tomaron de las ediciones indicadas en cada norma.
Antes de usar el dictamen en un proyecto, verifica que coincidan con la
edición vigente. Para agregar otra capa (terraplén, subyacente, subbase...)
solo agrega una entrada al diccionario REQUISITOS.
"""
from .validacion import ADVERTENCIA, INFO, Alerta

MOD = "Dictamen SCT"

# Cada requisito: clave -> (texto, tipo "max"/"min", valor, unidad)
REQUISITOS = {
    "Subrasante": {
        "norma": "N·CMT·1·03/02, Tabla 1",
        "req": {
            "tamano_max_mm": ("Tamaño máximo", "max", 76, "mm"),
            "LL": ("Límite líquido", "max", 40, "%"),
            "IP": ("Índice plástico", "max", 12, "%"),
            "CBR": ("Valor Soporte de California (CBR)", "min", 20, "%"),
            "expansion": ("Expansión", "max", 2, "%"),
        },
    },
    "Base hidráulica (pavimento de concreto hidráulico)": {
        "norma": "N·CMT·4·02·002/04, Tabla 2",
        "req": {
            "LL": ("Límite líquido", "max", 25, "%"),
            "IP": ("Índice plástico", "max", 6, "%"),
            "equivalente_arena": ("Equivalente de arena", "min", 40, "%"),
            "CBR": ("Valor Soporte de California (CBR)", "min", 80, "%"),
            "desgaste_LA": ("Desgaste Los Ángeles", "max", 35, "%"),
        },
    },
}


def dictamen(propiedades, capa):
    """Compara las propiedades de un material con los requisitos de una capa.

    propiedades: dict con claves como LL, IP, CBR, expansion... (None si no hay dato).
    Devuelve (filas, veredicto, alertas).
    """
    info = REQUISITOS[capa]
    filas = []
    fallas = 0
    sin_dato = 0
    for clave, (texto, tipo, lim, unidad) in info["req"].items():
        valor = propiedades.get(clave)
        if valor is None:
            cumple = None
            sin_dato += 1
        else:
            cumple = valor <= lim if tipo == "max" else valor >= lim
            if not cumple:
                fallas += 1
        filas.append({
            "caracteristica": texto,
            "requisito": f"{'≤' if tipo == 'max' else '≥'} {lim} {unidad}",
            "valor": None if valor is None else round(valor, 2),
            "cumple": {True: "Sí", False: "No", None: "Sin dato"}[cumple],
        })
    if fallas:
        veredicto = f"NO CUMPLE para {capa.lower()} ({fallas} requisito(s) fuera de norma)"
    elif sin_dato:
        veredicto = f"Cumple lo ensayado, pero faltan {sin_dato} requisito(s) por verificar"
    else:
        veredicto = f"CUMPLE para {capa.lower()}"
    alertas = [Alerta(INFO, MOD, f"Valores de {info['norma']}. Verifica que correspondan a la edición vigente.")]
    alertas += [Alerta(ADVERTENCIA, MOD, s) for s in sugerencias(propiedades, filas)]
    return filas, veredicto, alertas


def sugerencias(p, filas):
    """Sugerencias generales de tratamiento. Son orientativas, no sustituyen un diseño."""
    out = []
    ip = p.get("IP")
    if ip is not None and ip > 12:
        out.append("El índice plástico es alto: podría evaluarse una estabilización con cal (verificar con pruebas de laboratorio de la mezcla) o la sustitución del material.")
    cl = p.get("CL")
    if cl is not None and cl > 8:
        out.append(f"La contracción lineal ({cl:.1f} %) indica potencial de expansión crítico: proteger de cambios de humedad y medir la expansión en la prueba de CBR.")
    if p.get("fuera_de_zona"):
        out.append("La granulometría sale de la zona especificada: considerar cribado o mezcla con otro material.")
    return out
