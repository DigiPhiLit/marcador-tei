#!/usr/bin/env python3
"""Procesamiento por lotes, sin interfaz: PDF/TXT → TEI-DraCor validado.

Ejemplos
    python scripts/procesar.py obra.pdf
    python scripts/procesar.py corpus/*.pdf --salida tei/ --modo hibrido --modelo gemma4:26b
    python scripts/procesar.py obra.pdf --id fil000003 --titulo "El cablegrama fatal" \\
        --autor "Severino Reyes" --wikidata-autor Q3548400 --fuente bvmc --url https://…

Útil para tratar un corpus entero y revisar después cada obra en la interfaz
(importando el «.marcador.json» que se guarda junto al TEI).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import DEFAULT_SETTINGS, SOURCE_PRESETS, _suggest_roles  # noqa: E402
from app.pipeline import analyze as A  # noqa: E402
from app.pipeline.classify import classify  # noqa: E402
from app.pipeline.extract import extract  # noqa: E402
from app.pipeline.tei import DEFAULT_META, build_tei  # noqa: E402
from app.pipeline.validate import stats, validate  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ficheros", nargs="+", type=Path)
    ap.add_argument("--salida", type=Path, default=Path("salida_tei"))
    ap.add_argument("--modo", choices=["reglas", "hibrido", "ia"], default="reglas")
    ap.add_argument("--modelo", default=DEFAULT_SETTINGS["llm"]["model"])
    ap.add_argument("--servidor", default=DEFAULT_SETTINGS["llm"]["base_url"])
    ap.add_argument("--proveedor", choices=["ollama", "openai"], default="ollama")
    ap.add_argument("--ocr", default="spa", help="idiomas de Tesseract, p. ej. spa+tgl")
    ap.add_argument("--forzar-ocr", action="store_true")
    ap.add_argument("--forma", choices=["auto", "prosa", "verso"], default="auto")
    ap.add_argument("--id", help="xml:id DraCor (solo si se procesa un fichero)")
    ap.add_argument("--prefijo", default="fil", help="prefijo de corpus para numerar ids (fil000001…)")
    ap.add_argument("--titulo"); ap.add_argument("--subtitulo")
    ap.add_argument("--autor"); ap.add_argument("--wikidata-autor")
    ap.add_argument("--impresion", help="año de impresión (listEvent/print y fuente original)")
    ap.add_argument("--estreno", help="fecha de estreno AAAA[-MM-DD]")
    ap.add_argument("--lugar", help="lugar de impresión"); ap.add_argument("--imprenta")
    ap.add_argument("--genero", choices=["comedy", "tragedy", "libretto", "tragicomedy", "satyr"])
    ap.add_argument("--fuente", choices=[s["id"] for s in SOURCE_PRESETS])
    ap.add_argument("--url", help="URL del documento en la biblioteca digital")
    ap.add_argument("--sin-validar", action="store_true")
    a = ap.parse_args()
    a.salida.mkdir(parents=True, exist_ok=True)
    llm = {"provider": a.proveedor, "base_url": a.servidor, "model": a.modelo}

    for k, f in enumerate(a.ficheros, 1):
        t0 = time.time()
        print(f"\n▶ {f.name}")
        pages = extract(f, force_ocr=a.forzar_ocr, ocr_lang=a.ocr,
                        progress=(lambda d, n, m: print(f"\r  {m:<40}", end="", flush=True)) if sys.stdout.isatty() else None)
        state = {"pages": [p.to_dict() | {"role": "obra"} for p in pages]}
        _suggest_roles(state)
        lines = classify(state["pages"], form=a.forma)
        chars, cmap = A.build_characters(lines)
        note = "Método: reglas (procesamiento por lotes)."
        if a.modo != "reglas":
            st = A.llm_review(lines, llm, chars, mode=a.modo,
                              progress=(lambda d, n, m: print(f"\r  {m:<40}", end="", flush=True)) if sys.stdout.isatty() else None)
            chars, cmap = A.build_characters(lines)
            note = f"Método: reglas + revisión con {a.modelo} (local). {st['cambios']} cambios."
        g = A.guess_metadata(state["pages"])
        meta = dict(DEFAULT_META)
        meta.update({k2: v for k2, v in g.items() if k2 in meta})
        meta["play_id"] = a.id if (a.id and len(a.ficheros) == 1) else f"{a.prefijo}{k:06d}"
        if a.titulo: meta["title"] = a.titulo
        if a.subtitulo: meta["subtitle"] = a.subtitulo
        autor = a.autor or g.get("author", "")
        if autor:
            parts = autor.split()
            k2 = 1
            while k2 < len(parts) - 1 and len(parts[k2]) == 2 and parts[k2].endswith("."):
                k2 += 1
            meta["authors"] = [{"forename": " ".join(parts[:k2]), "surname": " ".join(parts[k2:]), "name": autor,
                                "wikidata": a.wikidata_autor or ""}]
        if a.impresion: meta["date_print"] = meta["original_date"] = a.impresion
        if a.estreno: meta["date_premiere"] = a.estreno
        if a.lugar: meta["original_place"] = a.lugar
        if a.imprenta: meta["original_publisher"] = a.imprenta
        if a.genero: meta["genre"] = a.genero
        if a.fuente:
            s = next(x for x in SOURCE_PRESETS if x["id"] == a.fuente)
            meta["digital_source_name"] = s["name"]
            meta["digital_source_url"] = a.url or s["url"]
        xml = build_tei(lines, chars, cmap, meta, note)
        out = a.salida / f"{meta['play_id']}-{f.stem[:40]}.xml"
        out.write_text(xml, encoding="utf-8")
        proj = {"id": "", "name": f.stem, "source": f.name, "source_file": f.name, "status": "analizado",
                "settings": DEFAULT_SETTINGS | {"llm": llm}, "pages": state["pages"], "lines": lines,
                "characters": chars, "speaker_map": cmap, "meta": meta, "log": [note], "tei": xml,
                "tei_manual": False, "method_note": note}
        (a.salida / f"{meta['play_id']}-{f.stem[:40]}.marcador.json").write_text(json.dumps(proj, ensure_ascii=False), encoding="utf-8")
        st = stats(xml)
        print(f"\r  {st['actos']} actos · {st['escenas']} escenas · {st['parlamentos']} parlamentos · "
              f"{st['personajes']} personajes  ({time.time() - t0:.1f} s)")
        if not a.sin_validar:
            v = validate(xml)
            for name, key in (("Relax NG", "rng"), ("Schematron", "schematron")):
                r = v.get(key, {})
                if r.get("skipped"):
                    print(f"  {name}: no ejecutado ({r['skipped']})")
                else:
                    errs = [m for m in r.get("messages", []) if m["level"] not in ("warning", "info")]
                    print(f"  {name}: {'válido' if r.get('ok') else f'{len(errs)} errores'}")
                    for m in errs[:5]:
                        print(f"     · {m['msg']}")
        print(f"  → {out}")


if __name__ == "__main__":
    main()
