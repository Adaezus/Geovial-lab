"""Clasificación SUCS (Sistema Unificado de Clasificación de Suelos, ASTM D2487).

Versión simplificada: no distingue suelos orgánicos (requiere el LL del
suelo secado al horno) ni agrega los nombres de grupo completos.
"""


def linea_a(ll):
    """IP de la línea A de la carta de plasticidad."""
    return 0.73 * (ll - 20)


def linea_u(ll):
    """IP de la línea U (límite superior de suelos naturales)."""
    return 0.9 * (ll - 8)


def _plasticidad_finos(ll, ip):
    """Devuelve 'C', 'M' o 'CM' según la posición en la carta de plasticidad."""
    if ip is None or ll is None:
        return None
    if ip < 4 or ip < linea_a(ll):
        return "M"
    if ip <= 7:
        return "CM"
    return "C"


def clasificar_fino(ll, ip):
    """Clasifica un suelo de grano fino (50 % o más pasa la malla No. 200)."""
    if ll is None or ip is None:
        return "Sin clasificar", "Faltan LL o IP para clasificar el suelo fino."
    alta = ll >= 50
    arriba = ip >= linea_a(ll)
    if alta:
        if arriba:
            return "CH", "Arcilla de alta plasticidad"
        return "MH", "Limo de alta plasticidad (MH u OH: falta la prueba de materia orgánica)"
    if ip > 7 and arriba:
        return "CL", "Arcilla de baja plasticidad"
    if 4 <= ip <= 7 and arriba:
        return "CL-ML", "Arcilla limosa"
    return "ML", "Limo de baja plasticidad (ML u OL: falta la prueba de materia orgánica)"


def clasificar_grueso(p_grava, p_arena, p_finos, cu=None, cc=None, ll=None, ip=None):
    """Clasifica un suelo de grano grueso (menos de 50 % pasa la No. 200).

    p_grava, p_arena, p_finos: porcentajes de la muestra total.
    """
    letra = "G" if p_grava >= p_arena else "S"
    nombre_base = "Grava" if letra == "G" else "Arena"
    cu_min = 4 if letra == "G" else 6

    def graduacion():
        if cu is None or cc is None:
            return None
        return "W" if (cu >= cu_min and 1 <= cc <= 3) else "P"

    g = graduacion()
    pl = _plasticidad_finos(ll, ip)

    if p_finos < 5:
        if g is None:
            return f"{letra}?", f"{nombre_base}: faltan Cu y Cc para definir la graduación."
        txt = "bien graduada" if g == "W" else "mal graduada"
        return f"{letra}{g}", f"{nombre_base} {txt}"

    if p_finos > 12:
        if pl is None:
            return f"{letra}M o {letra}C", f"{nombre_base} con finos: faltan LL e IP."
        if pl == "CM":
            return f"{letra}C-{letra}M", f"{nombre_base} arcillo-limosa"
        txt = "arcillosa" if pl == "C" else "limosa"
        return f"{letra}{pl}", f"{nombre_base} {txt}"

    # Entre 5 y 12 % de finos: símbolo doble
    if g is None or pl is None:
        return f"{letra}?-{letra}?", f"{nombre_base} con 5 a 12 % de finos: faltan datos para el símbolo doble."
    pl2 = "M" if pl in ("M", "CM") else "C"
    txt_g = "bien graduada" if g == "W" else "mal graduada"
    txt_f = "limo" if pl2 == "M" else "arcilla"
    return f"{letra}{g}-{letra}{pl2}", f"{nombre_base} {txt_g} con {txt_f}"


def clasificar(p_finos, p_grava=None, p_arena=None, cu=None, cc=None, ll=None, ip=None):
    """Punto de entrada único. Devuelve (símbolo, descripción)."""
    if p_finos is None:
        return "Sin clasificar", "Falta el porcentaje de finos."
    if p_finos >= 50:
        return clasificar_fino(ll, ip)
    if p_grava is None or p_arena is None:
        return "Sin clasificar", "Faltan los porcentajes de grava y arena."
    return clasificar_grueso(p_grava, p_arena, p_finos, cu, cc, ll, ip)
