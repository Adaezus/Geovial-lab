"""Alertas comunes a todos los módulos.

Cada cálculo devuelve, además de sus resultados, una lista de alertas que
señalan datos sospechosos o fuera de norma. Así el usuario se entera del
problema en el momento, no al final.
"""
from dataclasses import dataclass

ERROR = "error"            # el resultado no es válido
ADVERTENCIA = "advertencia"  # el resultado existe pero hay que revisarlo
INFO = "info"              # nota aclaratoria


@dataclass
class Alerta:
    nivel: str
    modulo: str
    mensaje: str

    def __str__(self):
        return f"[{self.nivel.upper()}] {self.modulo}: {self.mensaje}"


def resumen(alertas):
    """Cuenta las alertas por nivel."""
    out = {ERROR: 0, ADVERTENCIA: 0, INFO: 0}
    for a in alertas:
        out[a.nivel] = out.get(a.nivel, 0) + 1
    return out
