"""Construcción del documento TEI conforme al esquema DraCor.

El XML lo construye siempre este módulo, de forma determinista, a partir de
las líneas etiquetadas y de la tabla de personajes. El modelo de lenguaje
(si se usa) nunca escribe XML: solo propone etiquetas. Así se evitan los
errores del experimento anterior (``@who`` inconsistentes, personajes
duplicados, XML truncado o mal formado).
"""
from __future__ import annotations

import datetime as dt
import re
from typing import Optional

from lxml import etree

TEI_NS = "http://www.tei-c.org/ns/1.0"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NSMAP = {None: TEI_NS}

GENRES = {
    "": ("", ""),
    "comedy": ("Comedia", "Q40831"),
    "tragedy": ("Tragedia", "Q80930"),
    "libretto": ("Libreto", "Q131084"),
    "tragicomedy": ("Tragicomedia", "Q192881"),
    "satyr": ("Drama satírico", "Q1050848"),
}

LICENCES = {
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC BY-NC 4.0": "https://creativecommons.org/licenses/by-nc/4.0/",
    "CC BY-NC-SA 4.0": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
}

DEFAULT_META = {
    "play_id": "fil000001",
    "lang": "es",
    "title": "",
    "subtitle": "",
    "authors": [{"forename": "", "surname": "", "name": "", "wikidata": ""}],
    "play_wikidata": "",
    "licence": "CC0 1.0",
    "digital_source_name": "",
    "digital_source_url": "",
    "digital_source_licence": "",
    "original_source": "",          # cita libre del impreso
    "original_title": "",
    "original_place": "",
    "original_publisher": "",
    "original_date": "",
    "date_print": "",
    "date_premiere": "",
    "date_written": "",
    "genre": "",
    "encoder": "",
    "keep_parens": True,
    "page_breaks": True,
}


def _q(tag: str) -> str:
    return f"{{{TEI_NS}}}{tag}"


def E(parent, tag, text=None, **attrs):
    el = etree.SubElement(parent, _q(tag))
    for k, v in attrs.items():
        if v is None or v == "":
            continue
        if k == "xml_id":
            el.set(f"{{{XML_NS}}}id", v)
        elif k == "xml_lang":
            el.set(f"{{{XML_NS}}}lang", v)
        else:
            el.set(k, str(v))
    if text:
        el.text = text
    return el


def _append_text(container, text: str):
    if not text:
        return
    if len(container):
        last = container[-1]
        last.tail = (last.tail or "") + text
    else:
        container.text = (container.text or "") + text


def join_lines(parts: list[str]) -> str:
    """Une líneas de prosa: elimina guiones de corte de palabra («cere-/monias»)."""
    out = ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if not out:
            out = p
        elif re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ][-¬]$", out) and re.match(r"^[a-záéíóúñü]", p):
            out = out[:-1] + p
        else:
            out += " " + p
    return re.sub(r"[ \t]+", " ", out)


def emit_mixed(parent, segments: list, inline_stage: bool = True, keep_parens: bool = True):
    """Escribe en *parent* una secuencia de segmentos de texto y saltos de
    página, convirtiendo los paréntesis en <stage> si inline_stage."""
    stage = None
    depth = 0
    for seg in segments:
        if isinstance(seg, tuple) and seg[0] == "pb":
            tgt = stage if stage is not None else parent
            pb = etree.SubElement(tgt, _q("pb"))
            pb.set("n", str(seg[1]))
            continue
        text = seg
        if not inline_stage:
            _append_text(parent, text)
            continue
        for tok in re.split(r"([()])", text):
            if tok == "(":
                depth += 1
                if depth == 1:
                    stage = etree.SubElement(parent, _q("stage"))
                    if keep_parens:
                        stage.text = "("
                    continue
                _append_text(stage, tok)
            elif tok == ")":
                if depth == 0:
                    _append_text(parent, tok)
                    continue
                depth -= 1
                if depth == 0:
                    if keep_parens:
                        _append_text(stage, ")")
                    stage = None
                    continue
                _append_text(stage, tok)
            elif tok:
                _append_text(stage if stage is not None else parent, tok)
    # limpieza de espacios en los bordes
    if parent.text:
        parent.text = parent.text.lstrip()
    for el in parent.iter():
        if el.text:
            el.text = re.sub(r"\s+", " ", el.text)
        if el.tail:
            el.tail = re.sub(r"\s+", " ", el.tail)
    if len(parent) and parent[-1].tail:
        parent[-1].tail = parent[-1].tail.rstrip()
    elif parent.text:
        parent.text = parent.text.rstrip()


def segments_from_lines(items: list[tuple[str, int]], page_breaks: bool) -> list:
    """items: [(texto, página)] → segmentos con saltos de página y guiones resueltos."""
    segs: list = []
    buf: list[str] = []
    cur_page = None
    for text, page in items:
        if page_breaks and cur_page is not None and page != cur_page:
            if buf:
                joined = join_lines(buf)
                # palabra cortada entre páginas: «desli-» | «zando»
                if re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ][-¬]$", joined) and re.match(r"^[a-záéíóúñ]", text.strip()):
                    head = joined[:-1]
                    m = re.search(r"(\S+)$", head)
                    w = m.group(1) if m else ""
                    segs.append(head[: len(head) - len(w)] + " ")
                    segs.append(("pb", page))
                    buf = [w + text.strip()]
                    cur_page = page
                    continue
                segs.append(joined + " ")
            segs.append(("pb", page))
            buf = []
        buf.append(text)
        cur_page = page
    if buf:
        segs.append(join_lines(buf))
    return segs


# --------------------------------------------------------------- cabecera

def _author_el(parent, a: dict, tag="author"):
    if not (a.get("forename") or a.get("surname") or a.get("name")):
        return
    au = E(parent, tag)
    pn = E(au, "persName")
    if a.get("forename") or a.get("surname"):
        if a.get("forename"):
            fn = E(pn, "forename", a["forename"])
            fn.tail = " " if a.get("surname") else None
        if a.get("surname"):
            E(pn, "surname", a["surname"])
    else:
        pn.text = a["name"]
    if a.get("wikidata"):
        E(au, "idno", a["wikidata"].strip().split("/")[-1], type="wikidata")


def build_header(tei, meta: dict, characters: list[dict], method_note: str):
    h = E(tei, "teiHeader")
    fd = E(h, "fileDesc")
    ts = E(fd, "titleStmt")
    E(ts, "title", meta.get("title") or "Sin título", type="main")
    if meta.get("subtitle"):
        E(ts, "title", meta["subtitle"], type="sub")
    for a in meta.get("authors") or []:
        _author_el(ts, a)
    if meta.get("encoder"):
        rs = E(ts, "respStmt")
        E(rs, "resp", "Codificación TEI")
        E(rs, "name", meta["encoder"])

    ps = E(fd, "publicationStmt")
    E(ps, "publisher", "DraCor", xml_id="dracor")
    E(ps, "idno", "https://dracor.org", type="URL")
    av = E(ps, "availability")
    lic = meta.get("licence") or "CC0 1.0"
    E(av, "licence", lic, target=LICENCES.get(lic, ""))

    sd = E(fd, "sourceDesc")
    if meta.get("digital_source_name") or meta.get("digital_source_url"):
        b = E(sd, "bibl", type="digitalSource")
        E(b, "ref", meta.get("digital_source_name") or meta.get("digital_source_url"),
          target=meta.get("digital_source_url") or None)
        if meta.get("digital_source_licence"):
            a = E(b, "availability")
            dl = meta["digital_source_licence"]
            if dl in LICENCES:
                E(a, "licence", dl, target=LICENCES[dl])
            else:
                E(E(a, "licence"), "p", dl)
    ob = E(sd, "bibl", type="originalSource")
    if meta.get("original_source") and not (meta.get("original_title") or meta.get("original_publisher")):
        ob.text = meta["original_source"]
    else:
        parts = []
        for a in meta.get("authors") or []:
            nm = " ".join(x for x in (a.get("forename"), a.get("surname")) if x) or a.get("name")
            if nm:
                parts.append(("author", nm))
        parts.append(("title", meta.get("original_title") or meta.get("title") or "Sin título"))
        if meta.get("original_place"):
            parts.append(("pubPlace", meta["original_place"]))
        if meta.get("original_publisher"):
            parts.append(("publisher", meta["original_publisher"]))
        if meta.get("original_date"):
            parts.append(("date", meta["original_date"]))
        seps = {"author": ": ", "title": ". ", "pubPlace": ": ", "publisher": ", ", "date": "."}
        for tag, val in parts:
            if tag == "date":
                y = re.search(r"\d{4}", val)
                el = E(ob, "date", val, when=y.group(0) if y else None)
            else:
                el = E(ob, tag, val)
            el.tail = seps[tag]
        if len(ob):
            ob[-1].tail = "." if ob[-1].tag != _q("date") else "."
        if meta.get("original_source"):
            E(ob, "note", meta["original_source"])
    if meta.get("play_wikidata"):
        wb = E(sd, "bibl", type="wikidata")
        E(wb, "idno", meta["play_wikidata"].strip().split("/")[-1], type="wikidata")
    events = [(t, meta.get(k)) for t, k in (("written", "date_written"), ("print", "date_print"), ("premiere", "date_premiere"))]
    events = [(t, v) for t, v in events if v]
    if events:
        le = E(sd, "listEvent")
        for t, v in events:
            v = v.strip()
            if re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", v):
                ev = E(le, "event", type=t, when=v)
            elif re.fullmatch(r"\d{4}\s*[-–/]\s*\d{4}", v):
                a, b = re.findall(r"\d{4}", v)
                ev = E(le, "event", type=t, notBefore=a, notAfter=b)
            else:
                y = re.search(r"\d{4}", v)
                ev = E(le, "event", type=t, when=y.group(0) if y else None)
                E(ev, "desc", v)
                continue
            E(ev, "desc")

    pd = E(h, "profileDesc")
    part = E(pd, "particDesc")
    lp = E(part, "listPerson")
    for c in characters:
        if c.get("group"):
            p = E(lp, "personGrp", xml_id=c["id"], sex=c.get("sex") or "UNKNOWN")
            E(p, "name", c["name"])
        else:
            p = E(lp, "person", xml_id=c["id"], sex=c.get("sex") or "UNKNOWN")
            E(p, "persName", c["name"])
        if c.get("wikidata"):
            E(p, "idno", c["wikidata"], type="wikidata")
    label, qid = GENRES.get(meta.get("genre") or "", ("", ""))
    if qid:
        tc = E(pd, "textClass")
        kw = E(tc, "keywords")
        E(kw, "term", label, type="genreTitle")
        E(tc, "classCode", qid, scheme="http://www.wikidata.org/entity/")

    rd = E(h, "revisionDesc")
    E(rd, "change", f"Codificación generada con Marcador TEI-DraCor (LINHD-UNED). {method_note} "
                    "Requiere revisión filológica.", when=dt.date.today().isoformat())


# --------------------------------------------------------------- cuerpo

def build_tei(lines: list[dict], characters: list[dict], speaker_map: dict[str, list[str]],
              meta: dict, method_note: str = "") -> str:
    m = {**DEFAULT_META, **(meta or {})}
    keep_parens = bool(m.get("keep_parens", True))
    pbreaks = bool(m.get("page_breaks", True))

    tei = etree.Element(_q("TEI"), nsmap=NSMAP)
    tei.set(f"{{{XML_NS}}}id", m.get("play_id") or "fil000001")
    tei.set(f"{{{XML_NS}}}lang", m.get("lang") or "es")

    used_ids = {c["id"] for c in characters}
    build_header(tei, m, characters, method_note)

    text = E(tei, "text")
    front = E(text, "front")
    body = E(text, "body")

    L = [l for l in lines if l.get("label") and l["label"] != "ruido"]

    # ---------- front
    front_labels = {"titulo", "subtitulo", "autor", "paratexto", "reparto_titulo", "reparto_grupo", "reparto", "actor"}
    first_body = next((i for i, l in enumerate(L) if l["label"] not in front_labels), len(L))
    # Las líneas de front que aparezcan después del primer elemento del cuerpo
    # (p. ej. un título corrido) se tratan como acotación para no perder texto.
    fl = L[:first_body]
    rest = L[first_body:]
    cast_labels = {"reparto_titulo", "reparto_grupo", "reparto", "actor"}
    late_cast = [l for l in rest if l["label"] in cast_labels]
    if late_cast:      # reparto partido por el encabezado del acto (PDF impresos desde la web)
        last = max((i for i, l in enumerate(fl) if l["label"] in cast_labels), default=len(fl) - 1)
        fl = fl[:last + 1] + late_cast + fl[last + 1:]
        rest = [l for l in rest if l["label"] not in cast_labels]
    # Paratexto al final de la obra (críticas, notas, colofón) → <back>
    last_body = max((i for i, l in enumerate(rest) if l["label"] != "paratexto"), default=-1)
    back_lines = rest[last_body + 1:]
    rest = rest[:last_body + 1]

    tp_lines = [l for l in fl if l["label"] in ("titulo", "subtitulo", "autor")]
    if tp_lines:
        tp = E(front, "titlePage")
        dtit = None
        for l in tp_lines:
            if l["label"] in ("titulo", "subtitulo"):
                if dtit is None:
                    dtit = E(tp, "docTitle")
                E(dtit, "titlePart", l["text"].strip(), type="main" if l["label"] == "titulo" else "sub")
            else:
                E(tp, "docAuthor", l["text"].strip())

    def flush_par(div, buf):
        if not buf:
            return
        p = E(div, "p")
        emit_mixed(p, segments_from_lines(buf, pbreaks), inline_stage=False)

    i = 0
    cast_done = False
    while i < len(fl):
        l = fl[i]
        lab = l["label"]
        if lab in ("titulo", "subtitulo", "autor"):
            i += 1
            continue
        if lab == "paratexto":
            div = E(front, "div", type="front")
            buf = []
            while i < len(fl) and fl[i]["label"] == "paratexto":
                t = fl[i]["text"]
                buf.append((t, fl[i]["page"]))
                # fin de párrafo: línea corta que termina en puntuación fuerte
                if fl[i].get("rel", 1) < 0.8 and re.search(r"[.!?»\"”:]$", t.strip()):
                    flush_par(div, buf)
                    buf = []
                i += 1
            flush_par(div, buf)
            continue
        if lab in ("reparto_titulo", "reparto_grupo", "reparto", "actor"):
            cl = E(front, "castList") if not cast_done else front.findall(_q("castList"))[-1]
            cast_done = True
            group = None
            pending_actor = None
            while i < len(fl) and fl[i]["label"] in ("reparto_titulo", "reparto_grupo", "reparto", "actor"):
                x = fl[i]
                t = x["text"].strip()
                if x["label"] == "reparto_titulo":
                    if len(cl) == 0 or all(ch.tag == _q("head") for ch in cl):
                        E(cl, "head", t)
                    else:
                        group = None
                        E(cl, "castGroup")  # separador raro: se ignora como grupo vacío
                        cl.remove(cl[-1])
                elif x["label"] == "reparto_grupo":
                    group = E(cl, "castGroup")
                    E(group, "head", t)
                elif x["label"] == "actor" and x.get("actor_after"):
                    last = cl.findall(".//" + _q("castItem"))
                    if last and last[-1].find(_q("actor")) is None:
                        last[-1].append(etree.Element(_q("actor")))
                        last[-1][-1].text = t.rstrip(".")
                        if len(last[-1]) > 1 and not last[-1][-2].tail:
                            last[-1][-2].tail = " "
                    else:
                        pending_actor = t
                elif x["label"] == "actor":
                    pending_actor = t
                elif x.get("cast_desc"):
                    last = cl.findall(".//" + _q("castItem"))
                    if last:
                        rd = last[-1].find(_q("roleDesc"))
                        if rd is None:
                            role = last[-1].find(_q("role"))
                            rd = etree.Element(_q("roleDesc"))
                            role.addnext(rd)
                            role.tail = " "
                            rd.text = t.rstrip(".")
                        else:
                            rd.text = (rd.text or "") + ", " + t.rstrip(".")
                else:
                    tgt = group if group is not None else cl
                    ci = E(tgt, "castItem")
                    c = _cast_char(t, characters)
                    from .characters import split_cast_entry
                    name, desc = split_cast_entry(t)
                    r = E(ci, "role", name, corresp=("#" + c["id"]) if c else None)
                    if desc:
                        r.tail = " "
                        E(ci, "roleDesc", desc)
                    if pending_actor:
                        E(ci, "actor", pending_actor)
                        pending_actor = None
                i += 1
            # castList sin personajes (solo un encabezado) no es válido: pasa a párrafo
            if cl.find(".//" + _q("castItem")) is None and cl.find(_q("castGroup")) is None:
                heads = [h.text or "" for h in cl.findall(_q("head"))]
                front.remove(cl)
                cast_done = False
                if heads:
                    dv = E(front, "div", type="front")
                    for h in heads:
                        E(dv, "p", h)
                continue
            # castGroup sin castItem no es válido: se convierten en castItem
            for g in cl.findall(_q("castGroup")):
                if g.find(_q("castItem")) is None:
                    idx = list(cl).index(g)
                    ci = etree.Element(_q("castItem"))
                    ci.text = g.findtext(_q("head")) or ""
                    cl.remove(g)
                    cl.insert(idx, ci)
            continue
        i += 1

    if len(front) == 0:
        text.remove(front)

    # ---------- body
    has_acts = any(l["label"] == "acto" for l in rest)
    has_scenes = any(l["label"] == "escena" for l in rest)
    act = scene = None
    n_act = n_scene = 0
    container = body
    if not has_acts and not has_scenes:
        container = E(body, "div", type="scene", n="1")

    sp = None
    para: list = []          # buffer de prosa [(texto, página)]
    para_kind = None         # 'p' | 'l'
    stage_buf: list = []
    last_page = None

    def cur_div():
        return container

    def flush_text():
        nonlocal para, para_kind
        if not para:
            return
        tgt = sp if sp is not None else cur_div()
        if para_kind == "l":
            if sp is None:
                lg = E(tgt, "lg")
                tgt = lg
            for t, pg in para:
                if t is None:
                    pb = etree.SubElement(tgt, _q("pb"))
                    pb.set("n", str(pg))
                    continue
                el = E(tgt, "l")
                emit_mixed(el, [t], inline_stage=True, keep_parens=keep_parens)
        else:
            el = E(tgt, "p")
            emit_mixed(el, segments_from_lines(para, pbreaks), inline_stage=True, keep_parens=keep_parens)
        para, para_kind = [], None

    def flush_stage(inside_sp: bool):
        nonlocal stage_buf
        if not stage_buf:
            return
        tgt = sp if (inside_sp and sp is not None) else cur_div()
        # separar acotaciones consecutivas «(…)» «(…)»
        groups: list[list] = [[]]
        prev_solo = False
        for t, pg, solo in stage_buf:
            if groups[-1] and (solo or prev_solo or
                               (t.strip().startswith("(") and groups[-1][-1][0].strip().endswith(")"))):
                groups.append([])
            groups[-1].append((t, pg))
            prev_solo = solo
        for g in groups:
            if g:
                st = E(tgt, "stage")
                emit_mixed(st, segments_from_lines(g, pbreaks), inline_stage=False)
        stage_buf = []

    def close_sp():
        nonlocal sp
        flush_text()
        flush_stage(inside_sp=True)
        sp = None

    def next_content_label(k):
        for j in range(k + 1, len(rest)):
            lab = rest[j]["label"]
            if lab != "acotacion":
                return lab
        return None

    for k, l in enumerate(rest):
        lab = l["label"]
        t = l["text"]
        pg = l["page"]
        page_changed = pbreaks and last_page is not None and pg != last_page
        last_page = pg

        if lab == "acto":
            close_sp()
            flush_stage(False)
            n_act += 1
            n_scene = 0
            act = E(body, "div", type="act", n=str(n_act))
            E(act, "head", t.strip())
            container = act
            scene = None
            continue
        if lab == "escena":
            close_sp()
            flush_stage(False)
            n_scene += 1
            parent = act if act is not None else body
            scene = E(parent, "div", type="scene", n=str(n_scene))
            E(scene, "head", t.strip())
            container = scene
            continue
        if lab == "personaje":
            close_sp()
            flush_stage(False)
            spk = (l.get("spk") or t).strip()
            ids = speaker_map.get(spk) or speaker_map.get(spk.rstrip(".:")) or []
            ids = [x for x in ids if x in used_ids]
            sp = E(container, "sp", who=" ".join("#" + x for x in ids) or None)
            if page_changed:
                pb = etree.Element(_q("pb"))
                pb.set("n", str(pg))
                sp.addprevious(pb)
            split = l.get("split")
            E(sp, "speaker", t[:split].strip() if split else t.strip())
            if split and split < len(t) and t[split:].strip():
                para_kind = "p"
                para = [(t[split:], pg)]
            continue
        if lab == "acotacion":
            if sp is not None and next_content_label(k) in ("texto", "verso"):
                # acotación dentro del parlamento
                if stage_buf and page_changed:
                    stage_buf.append((t, pg, bool(l.get("solo"))))
                    continue
                flush_text()
                stage_buf.append((t, pg, bool(l.get("solo"))))
            else:
                if sp is not None:
                    close_sp()
                if page_changed and not stage_buf:
                    pb = E(container, "pb", n=str(pg))
                stage_buf.append((t, pg, bool(l.get("solo"))))
            continue
        # texto / verso / restos de front en el cuerpo
        kind = "l" if lab == "verso" else "p"
        if stage_buf:
            flush_stage(inside_sp=sp is not None)
        if sp is None and lab not in ("texto", "verso"):
            # paratexto o reparto tardío → acotación para no perder texto
            stage_buf.append((t, pg, False))
            continue
        if para_kind and para_kind != kind:
            flush_text()
        para_kind = kind
        if kind == "l":
            if page_changed and para:
                para.append((None, pg))
            para.append((t, pg))
        else:
            if page_changed and not para:
                tgt = sp if sp is not None else container
                E(tgt, "pb", n=str(pg))
            para.append((t, pg))

    close_sp()
    flush_stage(False)

    if back_lines:
        back = E(text, "back")
        div = E(back, "div", type="back")
        buf = []
        for x in back_lines:
            buf.append((x["text"], x["page"]))
            if x.get("rel", 1) < 0.8 and re.search(r"[.!?»\"”:]$", x["text"].strip()):
                flush_par(div, buf)
                buf = []
        flush_par(div, buf)

    xml = etree.tostring(tei, encoding="unicode", pretty_print=True)
    pi = ('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<?xml-model href="https://dracor.org/schema.rng" type="application/xml" '
          'schematypens="http://relaxng.org/ns/structure/1.0"?>\n')
    return pi + xml


def _cast_char(text: str, characters: list[dict]) -> Optional[dict]:
    for c in characters:
        if c.get("cast_label") and c["cast_label"].strip() == _strip_cast(text):
            return c
    return None


def _strip_cast(t: str) -> str:
    from .characters import split_cast_entry
    return split_cast_entry(t.strip())[0]
