#!/usr/bin/env bash
# Marcador TEI-DraCor · arranque en Linux / macOS
# La primera vez crea un entorno virtual e instala las dependencias de Python.
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Creando el entorno virtual (.venv)…"
  python3 -m venv .venv
  ./.venv/bin/pip install --upgrade pip >/dev/null
  ./.venv/bin/pip install -r requirements.txt
fi
command -v tesseract >/dev/null || echo "AVISO: Tesseract no está instalado; las páginas sin texto no se podrán leer (ver README)."
command -v java >/dev/null || echo "AVISO: Java no está instalado; no habrá validación Relax NG (ver README)."
exec ./.venv/bin/python -m app "$@"
