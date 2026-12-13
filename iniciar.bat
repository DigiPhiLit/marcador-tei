@echo off
REM Marcador TEI-DraCor · arranque en Windows
cd /d "%~dp0"
if not exist .venv (
  echo Creando el entorno virtual...
  py -3 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\python -m pip install -r requirements.txt
)
where tesseract >nul 2>nul || echo AVISO: Tesseract no esta instalado (ver README).
where java >nul 2>nul || echo AVISO: Java no esta instalado: no habra validacion Relax NG (ver README).
.venv\Scripts\python -m app %*
