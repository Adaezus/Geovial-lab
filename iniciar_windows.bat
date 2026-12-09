@echo off
REM Instala las librerias la primera vez y abre GeoVial Lab en el navegador.
cd /d "%~dp0"
if not exist .venv (
    echo Creando entorno de Python...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)
streamlit run app.py
pause
