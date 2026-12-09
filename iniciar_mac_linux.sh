#!/bin/sh
# Instala las librerías la primera vez y abre GeoVial Lab en el navegador.
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Creando entorno de Python..."
  python3 -m venv .venv
  . .venv/bin/activate
  pip install --upgrade pip
  pip install -r requirements.txt
else
  . .venv/bin/activate
fi
streamlit run app.py
