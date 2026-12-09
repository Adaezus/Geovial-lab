"""Pruebas: el programa debe reproducir los resultados revisados a mano de las
prácticas del curso y detectar los errores que se encontraron en ellas.

Ejecutar con:  python -m pytest
"""
import numpy as np
import pytest

from geovial import (consolidacion, contraccion, ejemplos as ex, fases, granulometria, limites,
                     normas_sct, sucs, triaxial)
from geovial.validacion import ADVERTENCIA, ERROR


def niveles(alertas):
    return [a.nivel for a in alertas]


# --------------------------------------------------------------- Granulometría
def test_granulometria_curso():
    G = ex.GRANULOMETRIA
    r = granulometria.analizar(G["mallas"], G["gruesa"], G["fina"], G["masa_inicial_gruesa"], G["masa_inicial_fina"])
    assert r["grava_pct"] == pytest.approx(78.06, abs=0.01)
    assert r["arena_pct"] == pytest.approx(21.36, abs=0.01)
    assert r["finos_pct"] == pytest.approx(0.58, abs=0.01)
    assert r["Cu"] == pytest.approx(17.8, abs=0.1)
    assert r["Cc"] == pytest.approx(1.95, abs=0.02)
    assert r["perdida_gruesa_pct"] == pytest.approx(0.60, abs=0.01)
    assert r["perdida_fina_pct"] == pytest.approx(1.96, abs=0.01)
    assert sucs.clasificar(r["finos_pct"], r["grava_pct"], r["arena_pct"], r["Cu"], r["Cc"])[0] == "GW"
    comp, al = granulometria.comparar_zona(r["tabla"], G["zona"])
    assert int((~comp["cumple"]).sum()) == 10          # solo cumple la No. 200
    assert ADVERTENCIA in niveles(al)


# --------------------------------------------------------------- Límites
def test_limite_liquido_vaso4_y_alertas():
    d = ex.LIMITE_LIQUIDO["Vaso 4"]
    cf = limites.curva_fluidez(d["golpes"], d["w"])
    assert cf["LL"] == pytest.approx(72.05, abs=0.05)   # no 57.73 como en la hoja
    assert any("fuera del rango" in a.mensaje for a in cf["alertas"])
    assert any("extrapolación" in a.mensaje for a in cf["alertas"])


def test_limite_liquido_vaso3_pendiente_positiva():
    d = ex.LIMITE_LIQUIDO["Vaso 3"]
    cf = limites.curva_fluidez(d["golpes"], d["w"])
    assert ERROR in niveles(cf["alertas"])


def test_limite_liquido_vasos_buenos():
    for vaso, ll in (("Vaso 1", 74.7), ("Vaso 5", 79.0)):
        d = ex.LIMITE_LIQUIDO[vaso]
        cf = limites.curva_fluidez(d["golpes"], d["w"])
        assert cf["LL"] == pytest.approx(ll, abs=0.1)
        assert cf["R2"] > 0.9


def test_humedad_en_fraccion_se_detecta():
    cf = limites.curva_fluidez([15, 25, 35], [0.80, 0.75, 0.72])
    assert cf["LL"] == pytest.approx(75, abs=1)
    assert any("fracción" in a.mensaje for a in cf["alertas"])


def test_limite_plastico_y_clasificacion():
    lp = limites.limite_plastico(ex.LIMITE_PLASTICO)
    assert lp["LP"] == pytest.approx(33.97, abs=0.01)
    assert any("solo 1.7 g" in a.mensaje for a in lp["alertas"])
    res = limites.resultado(74.93, lp["LP"])
    assert res["IP"] == pytest.approx(40.96, abs=0.01)
    assert res["simbolo"] == "CH"


def test_sucs_finos():
    assert sucs.clasificar_fino(78.46, 34.82)[0] == "MH"
    assert sucs.clasificar_fino(35, 15)[0] == "CL"
    assert sucs.clasificar_fino(22, 5)[0] == "CL-ML"
    assert sucs.clasificar_fino(30, 5)[0] == "ML"   # debajo de la línea A
    assert sucs.clasificar_fino(30, 2)[0] == "ML"


# --------------------------------------------------------------- Contracción
def test_contraccion_curso():
    r = contraccion.analizar(ex.CONTRACCION)
    assert r["CL_promedio"] == pytest.approx(19.5, abs=0.05)
    assert r["potencial"] == "Crítico (alto)"
    assert r["IP_estimado"] == pytest.approx(41.5, abs=0.2)
    assert any("Vaso 2" in a.mensaje for a in r["alertas"])


# --------------------------------------------------------------- Fases y volúmenes
def test_fases_saturacion_mayor_100():
    m = ex.FASES[1]
    r = fases.relaciones(m["Wt"], m["Vt"], m["Ws"], m["Ss"])
    assert r["Va"] == pytest.approx(-2.41, abs=0.01)
    assert r["S"] == pytest.approx(105.3, abs=0.1)
    assert any("Ss = 2.90" in a.mensaje for a in r["alertas"])


def test_volumen_cajas_petri():
    esperado = {"PC1": 25.74, "PC2": 25.88, "PC4": 38.70, "PC7": 30.45}
    for k, v in esperado.items():
        c = ex.CAJAS_PETRI[k]
        assert fases.volumen_cilindro(c["D"], c["h"])["V"] == pytest.approx(v, abs=0.01)
    c = ex.CAJAS_PETRI["PC1"]
    assert fases.volumen_cilindro(c["D"], c["h"], "PC1")["alertas"]  # altura con más de 1 mm de diferencia


# --------------------------------------------------------------- Triaxial
def _serie3():
    T = ex.TRIAXIAL
    return [triaxial.ensaye(p["H0_mm"], float(np.mean(p["D0_mm"])), p["sigma3_psi"], p["lect_def"],
                            p["lect_carga"], T["k_anillo"], T["resol_micrometro"], p["nombre"]) for p in T["probetas"]]


def test_triaxial_serie3():
    es = _serie3()
    assert [round(e["desv_max"], 2) for e in es] == [5.49, 4.62, 4.95]
    env = triaxial.envolvente(es)
    assert env["cu_prom"] == pytest.approx(2.51, abs=0.01)
    assert env["phi"] is None  # confinamiento demasiado bajo para separar c y φ


def test_triaxial_detecta_prueba_detenida_y_fallida():
    e = triaxial.ensaye(75, 37.7, 4, [0, 5, 10, 15, 20], [0, 10, 20, 30, 40], 0.8)
    assert any("seguía subiendo" in a.mensaje for a in e["alertas"])
    e = triaxial.ensaye(100, 50, 6, [0, 5, 10, 15, 20, 25], [0, 0.5, 1, 1, 1, 1], 0.8)
    assert ERROR in niveles(e["alertas"])


# --------------------------------------------------------------- Consolidación
def test_casagrande():
    C = ex.CONSOLIDACION
    r = consolidacion.casagrande(C["esfuerzos"], C["e"])
    assert 1.2 < r["sigma_p"] < 2.6
    assert r["Cc"] == pytest.approx(0.43, abs=0.03)


def test_casagrande_valida_datos():
    r = consolidacion.casagrande([1, 2, 1.5, 4, 8], [1, 0.9, 0.95, 0.8, 0.7])
    assert r["sigma_p"] is None and ERROR in niveles(r["alertas"])


# --------------------------------------------------------------- Dictamen
def test_dictamen_subrasante():
    filas, veredicto, alertas = normas_sct.dictamen({"LL": 74.93, "IP": 40.96, "CL": 19.5}, "Subrasante")
    assert veredicto.startswith("NO CUMPLE")
    assert {f["caracteristica"]: f["cumple"] for f in filas}["Límite líquido"] == "No"
    assert any("cal" in a.mensaje for a in alertas)


def test_dictamen_material_que_cumple():
    props = {"tamano_max_mm": 50, "LL": 30, "IP": 8, "CBR": 25, "expansion": 1}
    _, veredicto, _ = normas_sct.dictamen(props, "Subrasante")
    assert veredicto.startswith("CUMPLE")
