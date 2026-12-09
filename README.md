# GeoVial Lab

Sistema de captura, revisión y dictamen de ensayes de suelos para vías terrestres (prototipo, versión 0.1).

El programa calcula los ensayes de laboratorio más comunes y revisa automáticamente los datos para detectar errores o resultados sospechosos. También compara el material con los requisitos de la normativa SCT y genera un reporte en Word de cada ensaye.

## Módulos

| Módulo | Qué calcula | Qué revisa automáticamente |
|---|---|---|
| Granulometría | % que pasa, grava/arena/finos, D10, D30, D60, Cu, Cc, SUCS | Pérdidas de material, curva fuera de la zona granulométrica |
| Límites de consistencia | LL multipunto (semilogarítmico) y de un punto, LP, IP, carta de plasticidad, SUCS | Golpes fuera de 15–35, pendiente positiva, R² bajo, LL extrapolado, humedades en fracción, poca masa en el LP, dispersión entre determinaciones, casos de frontera |
| Contracción lineal | CL, potencial de expansión (Altmeyer), IP estimado (2.13·CL) | Diferencia entre barras del mismo material, IP medido distinto del estimado |
| Relaciones de fases | w, e, n, Gw, γm, γd | Aire negativo o saturación > 100 % (indica la Ss que haría falta) |
| Volumen de cajas Petri | V = π·D²/4·h | Mediciones de altura o diámetro muy dispersas |
| Triaxial UU | Área corregida, esfuerzo desviador, cu, círculos de Mohr, c y φ (p-q) | Prueba detenida antes de la falla, ensayo fallido, caídas bruscas de carga, confinamiento insuficiente para obtener c y φ |
| Consolidación | Esfuerzo de preconsolidación (Casagrande), Cc, OCR | Datos no crecientes, quiebre poco claro, σ'p fuera del rango |
| Dictamen SCT | Comparación con N·CMT·1·03/02 (subrasante) y N·CMT·4·02·002/04 (base hidráulica) | Requisitos sin dato, sugerencias de tratamiento |

Los datos de las prácticas del curso vienen precargados en `geovial/ejemplos.py`.

## Instalación y uso

1. Instala **Python 3.10 o más reciente** desde https://www.python.org (en Windows, marca la casilla *Add Python to PATH*).
2. Descomprime la carpeta `geovial_lab`.
3. Ejecuta:
   - **Windows:** doble clic en `iniciar_windows.bat`.
   - **Mac o Linux:** en una terminal, `sh iniciar_mac_linux.sh`.

   La primera vez tarda unos minutos porque instala las librerías. Después se abre el programa en tu navegador.

Si prefieres hacerlo a mano:

```
pip install -r requirements.txt
streamlit run app.py
```

## Pruebas

Las pruebas comprueban que el programa reproduce los resultados revisados de las prácticas (por ejemplo, LL del vaso 4 = 72.05 %, volumen de la caja PC4 = 38.70 cm³, cu de la serie 3 = 2.51 kg/cm²) y que detecta los errores encontrados en ellas:

```
python -m pytest
```

## Estructura

```
geovial_lab/
├── app.py                 interfaz (Streamlit)
├── geovial/
│   ├── granulometria.py
│   ├── limites.py
│   ├── contraccion.py
│   ├── fases.py
│   ├── triaxial.py
│   ├── consolidacion.py
│   ├── sucs.py            clasificación SUCS
│   ├── normas_sct.py      requisitos SCT y dictamen
│   ├── validacion.py      alertas
│   ├── graficas.py
│   ├── reporte.py         reportes en Word
│   └── ejemplos.py        datos del curso
└── tests/
```

## Limitaciones y trabajo futuro

- Los requisitos normativos se tomaron de las ediciones indicadas en `normas_sct.py`; hay que verificar que coincidan con la edición vigente antes de usarlos en un proyecto. Para agregar otra capa (terraplén, subyacente, subbase) basta con agregar una entrada al diccionario `REQUISITOS`.
- La clasificación SUCS no distingue suelos orgánicos.
- El método de Casagrande localiza el punto de máxima curvatura automáticamente; con pocos escalones conviene fijarlo a mano (la interfaz lo permite) y compararlo con la construcción gráfica.
- Pendiente: límite líquido con cono, límite de contracción, compactación Proctor, CBR, clasificación AASHTO, importación directa de las hojas de Excel del laboratorio.
