#!/usr/bin/env python3
"""Actualiza el esquema DraCor que usa la aplicación para validar.

Opción 1 (por defecto): descarga los ficheros publicados por DraCor
    https://dracor.org/schema.rng  y  https://dracor.org/dracor.sch

Opción 2 (--desde-odd RUTA): compila desde una copia local del repositorio
    https://github.com/dracor-org/dracor-schema (con el submódulo Stylesheets)
    y de la versión de TEI P5 que declara el ODD (p5subset.xml). Requiere Java.
    Es lo que se hizo para la versión incluida (ver README, §Esquema).

En ambos casos se vuelve a compilar el Schematron a XSLT para SaxonC.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "app" / "schema"
sys.path.insert(0, str(ROOT))


def descargar():
    import requests
    for url, name in (("https://dracor.org/schema.rng", "dracor.rng"), ("https://dracor.org/dracor.sch", "dracor.sch")):
        print(f"Descargando {url}…")
        r = requests.get(url, timeout=60)
        r.raise_for_status()
        (SCHEMA / name).write_bytes(r.content)
    (SCHEMA / "VERSION").write_text("dracor.org (descargado) " + __import__("time").strftime("%Y-%m-%d") + "\n")


def desde_odd(repo: Path, p5subset: Path):
    """Reproduce el «build» del repositorio dracor-schema llamando directamente a
    las XSLT de las TEI Stylesheets con Saxon (sin ant)."""
    saxon = repo / "Stylesheets" / "lib" / "saxon10he.jar"
    odds = repo / "Stylesheets" / "odds"
    version = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%H %ad"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, JAVA_TOOL_OPTIONS="-Djdk.xml.maxGeneralEntitySizeLimit=0 -Djdk.xml.totalEntitySizeLimit=0")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # El ODD declara source="tei:X.Y.Z": se simula el servidor del TEI con una carpeta local
        import re
        ver = re.search(r'source="tei:([\d.]+)"', (repo / "dracor.odd").read_text(encoding="utf-8"))
        ver = ver.group(1) if ver else "current"
        srv = tmp / "teiserver" / ver / "xml" / "tei" / "odd"
        srv.mkdir(parents=True)
        shutil.copy(p5subset, srv / "p5subset.xml")
        full = tmp / "dracor.odd.tmp"
        run = lambda *a: subprocess.run(["java", "-jar", str(saxon), *a], check=True, env=env)
        print("ODD → ODD compilado…")
        run(f"-s:{repo / 'dracor.odd'}", f"-xsl:{odds / 'odd2odd.xsl'}", f"-o:{full}", f"defaultTEIServer={(tmp / 'teiserver').as_uri()}/")
        print("ODD → Relax NG…")
        run(f"-s:{full}", f"-xsl:{odds / 'odd2relax.xsl'}", f"-o:{SCHEMA / 'dracor.rng'}")
        print("ODD → Schematron…")
        run(f"-s:{full}", f"-xsl:{odds / 'extract-isosch.xsl'}", f"-o:{SCHEMA / 'dracor.sch'}", "lang=en")
    (SCHEMA / "VERSION").write_text(version + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desde-odd", type=Path, metavar="REPO_DRACOR_SCHEMA")
    ap.add_argument("--p5subset", type=Path, help="p5subset.xml de la versión de TEI que declara el ODD")
    a = ap.parse_args()
    if a.desde_odd:
        if not a.p5subset:
            sys.exit("Indique --p5subset (está en el zip de la versión de TEI P5: xml/tei/odd/p5subset.xml)")
        desde_odd(a.desde_odd, a.p5subset)
    else:
        descargar()
    from app.pipeline.validate import compile_schematron
    compile_schematron(force=True)
    print("Schematron compilado a XSLT. Esquema actualizado en", SCHEMA)


if __name__ == "__main__":
    main()
