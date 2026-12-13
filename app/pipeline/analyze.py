"""Orquestación: páginas → líneas etiquetadas → personajes → TEI.

Tres modos:

* ``reglas``   – solo heurísticas (sin IA, instantáneo, reproducible).
* ``hibrido``  – las reglas proponen y un modelo abierto local revisa los
                 tramos con confianza baja (recomendado).
* ``ia``       – el modelo revisa todos los tramos (más lento).

En los modos con IA el modelo solo devuelve etiquetas en JSON restringido por
esquema; nunca escribe XML.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Callable, Optional

from .characters import (Character, build_cast, resolve_speakers, make_id, smart_title,
                         expand_display, guess_sex, is_group, strip_accents)
from .classify import LABELS, classify
from .llm import LLMClient, LLMError

LLM_LABELS = [k for k in LABELS if k not in ("titulo", "subtitulo", "autor")]


# ------------------------------------------------------------------ personajes

def build_characters(lines: list[dict], previous: Optional[list[dict]] = None,
                     prev_map: Optional[dict] = None) -> tuple[list[dict], dict]:
    """Construye la tabla de personajes a partir de las líneas etiquetadas.

    Si hay una tabla previa (editada por la persona usuaria), se conservan sus
    decisiones: ids, nombres, sexo y fusiones de alias."""
    entries = []
    group_head = ""
    pending_actor = ""
    for l in lines:
        if l["label"] == "reparto_grupo":
            group_head = l["text"].strip()
        elif l["label"] == "actor":
            pending_actor = l["text"].strip()
        elif l["label"] == "reparto":
            entries.append({"text": l["text"], "group_head": group_head, "actor": pending_actor})
            pending_actor = ""
        elif l["label"] in ("acto", "escena"):
            group_head = ""
    cast = build_cast(entries)
    raw_forms = Counter()
    for l in lines:
        if l["label"] == "personaje":
            raw_forms[(l.get("spk") or l["text"]).strip()] += 1
    clean = Counter()
    for f, c in raw_forms.items():
        clean[re.sub(r"[.:]+$", "", f).strip()] += c

    # Decisiones previas del usuario: alias fijados a mano
    fixed: dict[str, list[str]] = {}
    prev_by_id = {c["id"]: c for c in (previous or [])}
    if previous:
        for c in previous:
            for a in c.get("aliases", []):
                fixed[a] = [c["id"]]
        for f, ids in (prev_map or {}).items():
            if f not in fixed and all(i in prev_by_id for i in ids):
                fixed[f] = ids

    chars, mapping = resolve_speakers(cast, {f: c for f, c in clean.items() if f not in fixed})
    by_id = {c.id: c for c in chars}
    # Reincorporar personajes previos (conservando ediciones)
    for pc in previous or []:
        if pc["id"] not in by_id:
            c = Character(**{k: v for k, v in pc.items() if k in Character.__dataclass_fields__})
            c.speeches = 0
            chars.append(c)
            by_id[c.id] = c
        else:
            c = by_id[pc["id"]]
            for k in ("name", "sex", "group", "role_desc", "actor", "sex_reason"):
                if pc.get(k) not in (None, ""):
                    setattr(c, k, pc[k])
            c.aliases = list(dict.fromkeys(c.aliases + pc.get("aliases", [])))
    for f, ids in fixed.items():
        if f in clean:
            mapping[f] = [i for i in ids if i in by_id]
            if len(ids) == 1 and ids[0] in by_id:
                c = by_id[ids[0]]
                if f not in c.aliases:
                    c.aliases.append(f)
    # Recuento de parlamentos
    for c in chars:
        c.speeches = 0
    for f, ids in mapping.items():
        for i in ids:
            if i in by_id:
                by_id[i].speeches += clean.get(f, 0)

    # Nombre corto para persName: la forma de hablante más frecuente si es más
    # breve que la del reparto (DraCor recomienda etiquetas cortas en la red).
    if not previous:
        taken = set()
        renames = {}
        for c in chars:
            if c.in_cast and c.aliases:
                best = max(c.aliases, key=lambda a: clean.get(a, 0))
                cand = smart_title(expand_display(best))
                abbreviated = re.search(r"(?<![A-Za-zÁÉÍÓÚáéíóúñÑ])[A-Za-zÁÉÍÓÚÑ]\.", cand)
                if not abbreviated and len(cand) <= len(c.name) and clean.get(best, 0) >= 2:
                    c.name = cand
            new_id = make_id(c.name, taken=taken)
            if new_id != c.id:
                renames[c.id] = new_id
                c.id = new_id
        if renames:
            mapping = {f: [renames.get(i, i) for i in ids] for f, ids in mapping.items()}

    # Mapa también para las formas con puntuación final tal como aparecen
    full_map = {}
    for raw in raw_forms:
        key = re.sub(r"[.:]+$", "", raw).strip()
        if key in mapping:
            full_map[raw] = mapping[key]
            full_map[key] = mapping[key]
    for f, ids in mapping.items():
        full_map.setdefault(f, ids)
    out = [c.to_dict() for c in chars]
    return out, full_map


# ------------------------------------------------------------------ IA

SYSTEM_PROMPT = """Eres un asistente experto en edición digital de teatro y en TEI según las pautas de DraCor.
Recibes líneas numeradas de una obra de teatro impresa (español, a veces con tagalo, latín o inglés), extraídas de un PDF u OCR.
Para CADA línea numerada devuelve UNA etiqueta de esta lista:
- paratexto: portada, dedicatoria, prólogo, pie de imprenta, notas fuera de la acción.
- reparto_titulo: encabezado de la lista de personajes (PERSONAJES, REPARTO, DRAMATIS PERSONAE).
- reparto_grupo: subtítulo dentro del reparto que agrupa personajes («Hijos de María Luisa», «Sirvientes»).
- reparto: un personaje de la lista de personajes.
- actor: nombre del actor o actriz en la lista de reparto.
- acto: encabezado de acto, jornada o cuadro.
- escena: encabezado de escena.
- acotacion: acotación escénica (indicaciones de entrada, decorado, gestos, «Telón», «Música», lista de personajes en escena).
- personaje: la línea empieza por el nombre de quien habla (solo o seguido de su parlamento: «Doña Teodora. Venid amigos…»).
- texto: continuación de un parlamento en prosa.
- verso: continuación de un parlamento en verso (líneas cortas, con mayúscula inicial, canciones).
- ruido: números de página, encabezados repetidos, pies de foto, basura del OCR.
Si la etiqueta es «personaje», indica en «hablante» exactamente el nombre tal como aparece en la línea (sin el parlamento).
Las líneas marcadas como CONTEXTO solo sirven de contexto: no las etiquetes.
Te damos una propuesta automática de etiqueta para cada línea: corrígela solo si está mal.
Responde únicamente con JSON."""

SCHEMA = {
    "type": "object",
    "properties": {
        "lineas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "n": {"type": "integer"},
                    "etiqueta": {"type": "string", "enum": LLM_LABELS},
                    "hablante": {"type": "string"},
                },
                "required": ["n", "etiqueta"],
            },
        }
    },
    "required": ["lineas"],
}


def _chunks(lines: list[dict], size: int, mode: str) -> list[tuple[int, int]]:
    idx = [i for i, l in enumerate(lines) if l["label"] != "ruido" or l["conf"] < 0.9]
    spans = []
    for s in range(0, len(lines), size):
        e = min(len(lines), s + size)
        if mode == "ia":
            spans.append((s, e))
        else:
            if any(lines[i]["conf"] < 0.7 and lines[i]["source"] != "usuario" for i in range(s, e)):
                spans.append((s, e))
    return spans


def llm_review(lines: list[dict], cfg: dict, characters: list[dict], mode: str = "hibrido",
               progress: Optional[Callable[[int, int, str], None]] = None,
               chunk: int = 40) -> dict:
    """Revisa las etiquetas con un modelo abierto local. Modifica *lines*."""
    client = LLMClient(**cfg)
    if not client.available():
        raise LLMError(f"No se encuentra el servidor de modelos en {client.base_url}. "
                       "¿Está Ollama en marcha? (ollama serve)")
    client.require_model()
    cfg["model_used"] = client.model
    cast_txt = ", ".join(sorted({c["name"] for c in characters})[:80]) or "(desconocido)"
    spans = _chunks(lines, chunk, mode)
    changed = 0
    errors = 0
    for k, (s, e) in enumerate(spans):
        if progress:
            progress(k, len(spans), f"IA: tramo {k + 1} de {len(spans)}")
        ctx_s = max(0, s - 4)
        rows = []
        for i in range(ctx_s, e):
            l = lines[i]
            tag = "CONTEXTO" if i < s else f"{i}"
            hint = l["label"] + (f" ({l.get('spk')})" if l.get("spk") else "")
            rows.append(f"[{tag}] {l['text']}    → propuesta: {hint}")
        user = (f"Personajes conocidos: {cast_txt}\n\nLíneas:\n" + "\n".join(rows) +
                f"\n\nDevuelve un objeto JSON con la clave «lineas»: una entrada por cada línea numerada ({s}–{e - 1}).")
        try:
            data = client.chat_json([{"role": "system", "content": SYSTEM_PROMPT},
                                     {"role": "user", "content": user}], SCHEMA)
        except Exception:
            errors += 1
            continue
        for item in data.get("lineas", []):
            try:
                n = int(item["n"])
            except Exception:
                continue
            if not (s <= n < e):
                continue
            l = lines[n]
            if l.get("source") == "usuario":
                continue
            lab = item.get("etiqueta")
            if lab not in LABELS or lab == l["label"]:
                if lab == "personaje" and item.get("hablante") and not l.get("spk"):
                    l["spk"] = item["hablante"]
                continue
            l["label"] = lab
            l["source"] = "ia"
            l["conf"] = 0.75
            if lab == "personaje":
                spk = (item.get("hablante") or "").strip()
                if spk and l["text"].startswith(spk):
                    l["spk"] = spk
                    rest = l["text"][len(spk):]
                    m = re.match(r"^\s*[.:]?\s*[—–-]?\s*", rest)
                    j = len(spk) + (m.end() if m else 0)
                    l["split"] = j if j < len(l["text"]) else None
                else:
                    l["spk"] = l["text"].strip()
                    l.pop("split", None)
            else:
                l.pop("spk", None)
                l.pop("split", None)
            changed += 1
    if progress:
        progress(len(spans), len(spans), "IA: revisión terminada")
    return {"tramos": len(spans), "cambios": changed, "errores": errors, "modelo": client.model}


SEX_SCHEMA = {
    "type": "object",
    "properties": {"personajes": {"type": "array", "items": {
        "type": "object",
        "properties": {"id": {"type": "string"},
                       "sexo": {"type": "string", "enum": ["FEMALE", "MALE", "UNKNOWN"]},
                       "grupo": {"type": "boolean"}},
        "required": ["id", "sexo", "grupo"]}}},
    "required": ["personajes"],
}


def llm_characters(characters: list[dict], cfg: dict) -> int:
    """Pide al modelo sexo y carácter colectivo de los personajes con sexo UNKNOWN."""
    todo = [c for c in characters if c.get("sex") == "UNKNOWN" and not c.get("locked")]
    if not todo:
        return 0
    client = LLMClient(**cfg)
    client.require_model()
    lst = "\n".join(f"- id={c['id']}; nombre={c['name']}; descripción={c.get('role_desc', '')}" for c in todo)
    prompt = ("Para cada personaje de una obra de teatro en español indica su sexo según DraCor "
              "(FEMALE, MALE o UNKNOWN si no hay indicios claros; grupos mixtos o abstracciones = UNKNOWN) "
              "y si es un personaje colectivo (grupo=true).\n" + lst)
    data = client.chat_json([{"role": "user", "content": prompt}], SEX_SCHEMA)
    by = {c["id"]: c for c in characters}
    n = 0
    for it in data.get("personajes", []):
        c = by.get(it.get("id"))
        if c and it.get("sexo") in ("FEMALE", "MALE", "UNKNOWN"):
            if c["sex"] != it["sexo"]:
                c["sex"] = it["sexo"]
                c["sex_reason"] = "IA"
                n += 1
            c["group"] = bool(it.get("grupo", c.get("group")))
    return n


# ------------------------------------------------------------------ metadatos

def guess_metadata(pages: list[dict]) -> dict:
    """Sugerencias de título, autor y fecha a partir de las primeras páginas."""
    from .classify import is_act, is_scene, is_cast_header
    meta: dict = {}
    # Solo las páginas preliminares: hasta la primera con acto, escena o reparto
    pre = []
    for p in pages[:8]:
        ls = []
        stop = False
        for l in p["lines"]:
            if is_act(l["text"]) or is_scene(l["text"]) or is_cast_header(l["text"]):
                stop = True
                break
            ls.append(l)
        pre.append({**p, "lines": ls})
        if stop:
            break
    pages = pre
    first = [l for p in pages[:4] for l in p["lines"]]
    if not first:
        return meta
    # Título: la línea (2–8 palabras) que más se repite en las primeras páginas
    # (cubierta, portada, cabecera del acto I); a igualdad, la de mayor cuerpo.
    from collections import Counter as _C
    norm = lambda t: re.sub(r"[^a-z0-9 ]", "", strip_accents(t).lower()).strip()
    pool = [l for p in pages[:6] for l in p["lines"]]
    freq = _C(norm(l["text"]) for l in pool)
    cands = [l for l in first if 2 <= len(l["text"].split()) <= 8 and len(norm(l["text"])) > 4
             and not re.search(r"\d{3,}|imprenta|manila|telefono", norm(l["text"]))]
    if cands:
        cand = max(cands, key=lambda l: (freq[norm(l["text"])], l.get("size") or 0))
        t = cand["text"].strip(" \"'«»“”.")
        if 2 < len(t) < 90:
            meta["title"] = smart_title(t) if t.isupper() else t
    txt = "\n".join(l["text"] for l in first)
    # Autor: «POR / D. Severino Reyes», «DE JESUS BALMORI», «Rosa L. Sevilla de Alvero Autora»
    m = (re.search(r"(?m)^\s*(?:POR|Por|por)\s*$\n\s*(?:D\.|Don|DON)?\s*([A-ZÁÉÍÓÚÑ][^\n]{3,40})$", txt)
         or re.search(r"(?m)^\s*(?:POR|DE)\s+((?:[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ.]+\s*){2,4})", txt)
         or re.search(r"(?m)^\s*((?!ES\b|Es\b)(?:[A-ZÁÉÍÓÚÑ][\wáéíóúñ.]*\s+|(?:de|del|y)\s+){1,6}[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+)\s+(?:Autora?|AUTORA?)\s*$", txt))
    if m:
        meta["author"] = smart_title(re.sub(r"\s+", " ", m.group(1)).strip(" ."))
    m = re.search(r"\b(1[5-9]\d\d)\b", txt)
    if m:
        meta["original_date"] = m.group(1)
        meta["date_print"] = m.group(1)
    sub = re.search(r"^(?:Drama|Comedia|Zarzuela|Intermedio|Poema|Juguete|Tragedia|Sainete|Melodrama|Auto)[^\n]{3,80}$",
                    txt, re.I | re.M)
    if sub:
        meta["subtitle"] = sub.group(0).strip()
    m = re.search(r"^\s*(MANILA|Manila|MADRID|Madrid|BARCELONA|Barcelona|Iloilo|Cebú)\b", txt, re.M)
    if m:
        meta["original_place"] = m.group(1).title()
    m = re.search(r"(?i)(imprenta[^\n]{0,60})", txt)
    if m:
        meta["original_publisher"] = m.group(1).strip(" .")
    return meta
