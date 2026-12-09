"""GeoVial Lab: interfaz web (Streamlit).

Ejecutar con:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

from geovial import (consolidacion, contraccion, ejemplos, fases, granulometria, graficas,
                     limites, normas_sct, reporte, sucs, triaxial)
from geovial.validacion import ADVERTENCIA, ERROR

st.set_page_config(page_title="GeoVial Lab", layout="wide")

PAGINAS = ["Inicio", "Granulometría", "Límites de consistencia", "Contracción lineal",
           "Relaciones de fases", "Volumen de cajas Petri", "Triaxial UU", "Consolidación", "Dictamen SCT"]

if "resultados" not in st.session_state:
    st.session_state.resultados = {}
R = st.session_state.resultados

with st.sidebar:
    st.title("GeoVial Lab")
    pagina = st.radio("Módulo", PAGINAS)
    st.divider()
    st.caption("Datos del reporte")
    portada = {
        "Proyecto": st.text_input("Proyecto", "Prácticas de Geotecnia"),
        "Muestra": st.text_input("Muestra", "Suelo del curso"),
        "Elaboró": st.text_input("Elaboró", ""),
        "Laboratorio": st.text_input("Laboratorio", ""),
    }


def mostrar_alertas(alertas):
    for a in alertas:
        if a.nivel == ERROR:
            st.error(a.mensaje)
        elif a.nivel == ADVERTENCIA:
            st.warning(a.mensaje)
        else:
            st.info(a.mensaje)
    if not any(a.nivel in (ERROR, ADVERTENCIA) for a in alertas):
        st.success("La revisión automática no encontró problemas.")


def boton_reporte(titulo, secciones, archivo):
    datos = reporte.generar(titulo, portada, secciones)
    st.download_button("Descargar reporte en Word", datos, file_name=archivo,
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


# ---------------------------------------------------------------- Inicio
if pagina == "Inicio":
    st.title("GeoVial Lab")
    st.write("Sistema de captura, revisión y dictamen de ensayes de suelos para vías terrestres.")
    st.markdown(
        "- Captura los datos de cada ensaye en las tablas (vienen precargados los datos de las prácticas del curso).\n"
        "- El programa calcula, grafica y **revisa automáticamente** los datos: avisa si hay errores o resultados sospechosos.\n"
        "- En **Dictamen SCT** se comparan los resultados con los requisitos de las normas N·CMT.\n"
        "- Cada módulo genera su reporte en Word."
    )
    st.info("Los requisitos normativos se tomaron de las ediciones indicadas; verifica que correspondan a la edición vigente antes de usarlos en un proyecto.")

# ---------------------------------------------------------------- Granulometría
elif pagina == "Granulometría":
    st.header("Análisis granulométrico")
    G = ejemplos.GRANULOMETRIA
    filas = []
    for nombre, ab in G["mallas"]:
        lo, hi = G["zona"].get(nombre, (None, None))
        filas.append({"malla": nombre, "abertura_mm": ab, "retenido_gruesa_g": G["gruesa"].get(nombre),
                      "retenido_fina_g": G["fina"].get(nombre), "zona_min": lo, "zona_max": hi})
    df = st.data_editor(pd.DataFrame(filas), num_rows="dynamic", use_container_width=True)
    c1, c2, c3, c4 = st.columns(4)
    pasa_g = c1.number_input("Pasa la última malla gruesa (g)", value=float(G["gruesa"]["pasa"]))
    m_g = c2.number_input("Masa inicial fracción gruesa (g)", value=float(G["masa_inicial_gruesa"]))
    pasa_f = c3.number_input("Pasa la última malla fina (g)", value=float(G["fina"]["pasa"]))
    m_f = c4.number_input("Masa inicial porción fina (g)", value=float(G["masa_inicial_fina"]))

    mallas = list(zip(df["malla"], df["abertura_mm"]))
    gruesa = {m: v for m, v in zip(df["malla"], df["retenido_gruesa_g"]) if pd.notna(v)}
    fina = {m: v for m, v in zip(df["malla"], df["retenido_fina_g"]) if pd.notna(v)}
    gruesa["pasa"] = pasa_g
    if fina:
        fina["pasa"] = pasa_f
    r = granulometria.analizar(mallas, gruesa, fina or None, m_g, m_f if fina else None)
    zona = {m: (lo, hi) for m, lo, hi in zip(df["malla"], df["zona_min"], df["zona_max"]) if pd.notna(lo) and pd.notna(hi)}
    comp, al_z = granulometria.comparar_zona(r["tabla"], zona) if zona else (pd.DataFrame(), [])
    simbolo, nombre = sucs.clasificar(r["finos_pct"], r.get("grava_pct"), r.get("arena_pct"), r["Cu"], r["Cc"])

    m = st.columns(5)
    m[0].metric("Grava", f"{r.get('grava_pct', 0):.1f} %")
    m[1].metric("Arena", f"{r.get('arena_pct', 0):.1f} %")
    m[2].metric("Finos", f"{r['finos_pct']:.2f} %")
    m[3].metric("Cu / Cc", "—" if r["Cu"] is None else f"{r['Cu']:.1f} / {r['Cc']:.2f}")
    m[4].metric("SUCS", simbolo)
    st.caption(nombre)
    fig = graficas.curva_granulometrica(r["tabla"], comp)
    st.pyplot(fig)
    st.dataframe(r["tabla"].round(2), use_container_width=True)
    alertas = r["alertas"] + al_z
    mostrar_alertas(alertas)
    R["granulometria"] = {"finos": r["finos_pct"], "simbolo": simbolo, "fuera_de_zona": bool(len(comp)) and not comp["cumple"].all(),
                          "tamano_max": float(df["abertura_mm"].max()) if r["tabla"]["pasa_pct"].iloc[0] >= 100 else None}
    boton_reporte("Análisis granulométrico", [
        {"titulo": "Resultados", "texto": [f"Grava {r.get('grava_pct', 0):.1f} %, arena {r.get('arena_pct', 0):.1f} %, finos {r['finos_pct']:.2f} %.",
                                           f"Clasificación SUCS: {simbolo} ({nombre})."],
         "tabla": r["tabla"][["malla", "abertura_mm", "retenido_g", "ret_pct", "pasa_pct"]], "figura": graficas.curva_granulometrica(r["tabla"], comp),
         "alertas": alertas},
        {"titulo": "Comparación con la zona granulométrica", "tabla": comp if not comp.empty else None},
    ], "granulometria.docx")

# ---------------------------------------------------------------- Límites
elif pagina == "Límites de consistencia":
    st.header("Límites de consistencia")
    st.subheader("Límite líquido (multipunto)")
    vasos = list(ejemplos.LIMITE_LIQUIDO)
    vaso = st.selectbox("Muestra", vasos)
    ll_df = st.data_editor(pd.DataFrame(ejemplos.LIMITE_LIQUIDO[vaso]), num_rows="dynamic", key=f"ll_{vaso}")
    cf = limites.curva_fluidez(ll_df["golpes"].tolist(), ll_df["w"].tolist())
    if cf["LL"] is not None:
        st.metric("Límite líquido", f"{cf['LL']:.2f} %", help=f"Índice de fluidez {cf['indice_fluidez']:.1f}; R² {cf['R2']:.2f}")
        st.pyplot(graficas.curva_fluidez(cf, f"Curva de fluidez, {vaso}"))
    mostrar_alertas(cf["alertas"])

    st.subheader("Límite plástico")
    lp_df = st.data_editor(pd.DataFrame(ejemplos.LIMITE_PLASTICO), num_rows="dynamic", key="lp")
    lp = limites.limite_plastico(lp_df.to_dict("records"))
    st.dataframe(pd.DataFrame(lp["detalle"]).round(2), use_container_width=True)
    st.metric("Límite plástico promedio", f"{lp['LP']:.2f} %")
    mostrar_alertas(lp["alertas"])

    st.subheader("Índice plástico y clasificación")
    ll_usar = st.number_input("LL para clasificar (%)", value=float(round(cf["LL"], 2)) if cf["LL"] else 50.0)
    res = limites.resultado(ll_usar, lp["LP"])
    c = st.columns(3)
    c[0].metric("IP", f"{res['IP']:.1f} %")
    c[1].metric("IP en la línea A", f"{res['IP_linea_A']:.1f} %")
    c[2].metric("SUCS", res["simbolo"])
    st.caption(res["nombre"])
    st.pyplot(graficas.carta_plasticidad([("Muestra", ll_usar, res["IP"])]))
    mostrar_alertas(res["alertas"])
    R["limites"] = {"LL": ll_usar, "LP": lp["LP"], "IP": res["IP"], "simbolo": res["simbolo"]}
    boton_reporte("Límites de consistencia", [
        {"titulo": "Límite líquido", "texto": f"LL = {cf['LL']:.2f} % (R² = {cf['R2']:.2f})." if cf["LL"] else "",
         "tabla": ll_df, "figura": graficas.curva_fluidez(cf) if cf["LL"] else None, "alertas": cf["alertas"]},
        {"titulo": "Límite plástico", "texto": f"LP promedio = {lp['LP']:.2f} %.", "tabla": pd.DataFrame(lp["detalle"]), "alertas": lp["alertas"]},
        {"titulo": "Clasificación", "texto": f"IP = {res['IP']:.2f} %. Clasificación SUCS: {res['simbolo']} ({res['nombre']}).",
         "figura": graficas.carta_plasticidad([("Muestra", ll_usar, res["IP"])]), "alertas": res["alertas"]},
    ], "limites.docx")

# ---------------------------------------------------------------- Contracción
elif pagina == "Contracción lineal":
    st.header("Contracción lineal")
    df = st.data_editor(pd.DataFrame(ejemplos.CONTRACCION), num_rows="dynamic")
    r = contraccion.analizar(df.to_dict("records"))
    if r["detalle"]:
        c = st.columns(3)
        c[0].metric("CL promedio", f"{r['CL_promedio']:.1f} %")
        c[1].metric("Potencial de expansión", r["potencial"])
        c[2].metric("IP estimado (2.13·CL)", f"{r['IP_estimado']:.1f} %")
        st.pyplot(graficas.contraccion(r["detalle"]))
        st.dataframe(pd.DataFrame(r["detalle"]).round(2), use_container_width=True)
        alertas = list(r["alertas"])
        if "limites" in R:
            _, al = contraccion.comparar_con_ip(r["CL_promedio"], R["limites"]["IP"])
            alertas += al
        mostrar_alertas(alertas)
        R["contraccion"] = {"CL": r["CL_promedio"]}
        boton_reporte("Contracción lineal", [
            {"titulo": "Resultados", "texto": [f"Contracción lineal promedio: {r['CL_promedio']:.1f} % (desviación estándar {r['desv_est']:.1f}).",
                                               f"Potencial de expansión (Altmeyer, 1955): {r['potencial']}."],
             "tabla": pd.DataFrame(r["detalle"])[["id", "grupo", "Li", "Lf", "CL", "potencial"]],
             "figura": graficas.contraccion(r["detalle"]), "alertas": alertas},
        ], "contraccion.docx")

# ---------------------------------------------------------------- Fases
elif pagina == "Relaciones de fases":
    st.header("Relaciones volumétricas y gravimétricas")
    df = st.data_editor(pd.DataFrame(ejemplos.FASES), num_rows="dynamic")
    filas, alertas = [], []
    for m in df.to_dict("records"):
        r = fases.relaciones(m["Wt"], m["Vt"], m["Ws"], m["Ss"])
        filas.append({"id": m["id"], **{k: v for k, v in r.items() if k != "alertas"}})
        alertas += [type(a)(a.nivel, a.modulo, f"{m['id']}: {a.mensaje}") for a in r["alertas"]]
    tabla = pd.DataFrame(filas).round(3)
    st.dataframe(tabla, use_container_width=True)
    mostrar_alertas(alertas)
    boton_reporte("Relaciones volumétricas y gravimétricas", [
        {"titulo": "Resultados", "tabla": tabla[["id", "w", "e", "n", "S", "gamma_m", "gamma_d", "Va"]], "alertas": alertas}],
        "fases.docx")

# ---------------------------------------------------------------- Cajas Petri
elif pagina == "Volumen de cajas Petri":
    st.header("Volumen de recipientes cilíndricos")
    filas = [{"caja": k, "h1": v["h"][0], "h2": v["h"][1], "h3": v["h"][2], "D1": v["D"][0], "D2": v["D"][1], "D3": v["D"][2]}
             for k, v in ejemplos.CAJAS_PETRI.items()]
    df = st.data_editor(pd.DataFrame(filas), num_rows="dynamic")
    out, alertas = [], []
    for f in df.to_dict("records"):
        r = fases.volumen_cilindro([f["D1"], f["D2"], f["D3"]], [f["h1"], f["h2"], f["h3"]], f["caja"])
        out.append({"caja": f["caja"], "h_prom_mm": r["h"], "D_prom_mm": r["D"], "V_cm3": r["V"]})
        alertas += r["alertas"]
    tabla = pd.DataFrame(out).round(2)
    st.dataframe(tabla, use_container_width=True)
    st.caption("V = π·D²/4·h")
    mostrar_alertas(alertas)
    boton_reporte("Volumen de cajas Petri", [{"titulo": "Volúmenes", "tabla": tabla, "alertas": alertas}], "cajas_petri.docx")

# ---------------------------------------------------------------- Triaxial
elif pagina == "Triaxial UU":
    st.header("Ensaye triaxial no consolidado no drenado (UU)")
    T = ejemplos.TRIAXIAL
    c = st.columns(2)
    k = c[0].number_input("Constante del anillo (kg/división)", value=T["k_anillo"])
    resol = c[1].number_input("Precisión del micrómetro (mm/división)", value=T["resol_micrometro"], format="%.3f")
    ensayes, alertas = [], []
    for p in T["probetas"]:
        with st.expander(p["nombre"]):
            cc = st.columns(3)
            H0 = cc[0].number_input("Altura inicial (mm)", value=float(p["H0_mm"]), key=p["nombre"] + "H")
            D0 = cc[1].number_input("Diámetro promedio (mm)", value=float(np.mean(p["D0_mm"])), key=p["nombre"] + "D")
            s3 = cc[2].number_input("σ3 (psi)", value=float(p["sigma3_psi"]), key=p["nombre"] + "s")
            lec = st.data_editor(pd.DataFrame({"deformacion_div": p["lect_def"], "carga_div": p["lect_carga"]}),
                                 num_rows="dynamic", key=p["nombre"] + "t")
        e = triaxial.ensaye(H0, D0, s3, lec["deformacion_div"].tolist(), lec["carga_div"].tolist(), k, resol, p["nombre"])
        ensayes.append(e)
        alertas += e["alertas"]
    env = triaxial.envolvente(ensayes)
    alertas += env["alertas"]
    resumen = pd.DataFrame([{"probeta": e["nombre"], "σ3 (kg/cm²)": e["sigma3"], "(σ1−σ3) máx (kg/cm²)": e["desv_max"],
                             "ε falla (%)": e["eps_falla_pct"], "cu (kg/cm²)": e["cu"]} for e in ensayes]).round(3)
    st.dataframe(resumen, use_container_width=True)
    st.metric("cu promedio", f"{env['cu_prom']:.2f} kg/cm²")
    if env["phi"] is not None:
        st.metric("c / φ", f"{env['c']:.2f} kg/cm² / {env['phi']:.1f}°")
    c = st.columns(2)
    c[0].pyplot(graficas.esfuerzo_deformacion(ensayes))
    c[1].pyplot(graficas.mohr(ensayes, env))
    mostrar_alertas(alertas)
    boton_reporte("Ensaye triaxial UU", [
        {"titulo": "Resumen", "tabla": resumen, "texto": f"Resistencia no drenada promedio: {env['cu_prom']:.2f} kg/cm².",
         "figura": graficas.esfuerzo_deformacion(ensayes), "alertas": alertas},
        {"titulo": "Círculos de Mohr", "figura": graficas.mohr(ensayes, env)},
    ], "triaxial.docx")

# ---------------------------------------------------------------- Consolidación
elif pagina == "Consolidación":
    st.header("Esfuerzo de preconsolidación (Casagrande)")
    C = ejemplos.CONSOLIDACION
    st.caption(C["nota"])
    df = st.data_editor(pd.DataFrame({"esfuerzo": C["esfuerzos"], "e": C["e"]}), num_rows="dynamic")
    c = st.columns(3)
    n_v = c[0].number_input("Puntos del tramo virgen", 2, 6, 3)
    manual = c[1].number_input("Esfuerzo del punto de máxima curvatura (0 = automático)", value=0.0)
    s_v0 = c[2].number_input("Esfuerzo vertical efectivo actual σ'v0 (opcional)", value=0.0)
    r = consolidacion.casagrande(df["esfuerzo"].tolist(), df["e"].tolist(), int(n_v), sigma_curvatura=manual or None)
    if r.get("sigma_p"):
        m = st.columns(3)
        m[0].metric("σ'p", f"{r['sigma_p']:.2f}")
        m[1].metric("Cc", f"{r['Cc']:.3f}")
        if s_v0 > 0:
            m[2].metric("OCR", f"{consolidacion.ocr(r['sigma_p'], s_v0):.2f}")
        st.pyplot(graficas.consolidacion(df["esfuerzo"].tolist(), df["e"].tolist(), r))
    mostrar_alertas(r["alertas"])
    if r.get("sigma_p"):
        boton_reporte("Esfuerzo de preconsolidación", [
            {"titulo": "Método de Casagrande", "texto": [f"σ'p = {r['sigma_p']:.2f}; Cc = {r['Cc']:.3f}."], "tabla": df,
             "figura": graficas.consolidacion(df["esfuerzo"].tolist(), df["e"].tolist(), r), "alertas": r["alertas"]}],
            "consolidacion.docx")

# ---------------------------------------------------------------- Dictamen
elif pagina == "Dictamen SCT":
    st.header("Dictamen según la normativa SCT")
    st.write("Los valores se llenan con los resultados de los otros módulos; puedes corregirlos o agregar los que falten (CBR, expansión...).")
    lim = R.get("limites", {})
    c = st.columns(3)
    props = {
        "LL": c[0].number_input("Límite líquido (%)", value=float(round(lim.get("LL", 0.0), 2))) or None,
        "IP": c[1].number_input("Índice plástico (%)", value=float(round(lim.get("IP", 0.0), 2))) or None,
        "CL": c[2].number_input("Contracción lineal (%)", value=float(round(R.get("contraccion", {}).get("CL", 0.0), 2))) or None,
    }
    c = st.columns(4)
    props["CBR"] = c[0].number_input("CBR (%)", value=0.0) or None
    props["expansion"] = c[1].number_input("Expansión (%)", value=0.0) or None
    props["equivalente_arena"] = c[2].number_input("Equivalente de arena (%)", value=0.0) or None
    props["desgaste_LA"] = c[3].number_input("Desgaste Los Ángeles (%)", value=0.0) or None
    props["tamano_max_mm"] = R.get("granulometria", {}).get("tamano_max")
    props["fuera_de_zona"] = R.get("granulometria", {}).get("fuera_de_zona")
    secciones = []
    for capa in normas_sct.REQUISITOS:
        filas, veredicto, alertas = normas_sct.dictamen(props, capa)
        st.subheader(capa)
        st.caption(normas_sct.REQUISITOS[capa]["norma"])
        (st.error if veredicto.startswith("NO") else st.success)(veredicto)
        st.dataframe(pd.DataFrame(filas), use_container_width=True)
        mostrar_alertas(alertas)
        secciones.append({"titulo": capa, "texto": [normas_sct.REQUISITOS[capa]["norma"], veredicto],
                          "tabla": pd.DataFrame(filas), "alertas": alertas})
    boton_reporte("Dictamen de calidad del material (SCT)", secciones, "dictamen_sct.docx")
