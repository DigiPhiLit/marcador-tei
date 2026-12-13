"""Clasificación de líneas por reglas (sin IA).

Cada línea recibe una etiqueta (ver LABELS) y una confianza. Las líneas con
confianza baja son las que, en modo híbrido, se envían al modelo de lenguaje
abierto para revisión.
"""
from __future__ import annotations

import difflib
import re
import statistics
from collections import Counter, defaultdict
from typing import Optional

from .characters import norm_key, match_score, strip_accents

LABELS = {
    "titulo": "Título",
    "subtitulo": "Subtítulo",
    "autor": "Autor",
    "paratexto": "Paratexto",
    "reparto_titulo": "Encabezado del reparto",
    "reparto_grupo": "Grupo del reparto",
    "reparto": "Personaje del reparto",
    "actor": "Actor/actriz",
    "acto": "Acto / jornada",
    "escena": "Escena / cuadro",
    "acotacion": "Acotación",
    "personaje": "Hablante",
    "texto": "Parlamento (prosa)",
    "verso": "Parlamento (verso)",
    "ruido": "Ruido (se ignora)",
}

# Equivalencia TEI (documentación y leyenda de la interfaz)
TEI_OF = {
    "titulo": "titlePage/docTitle/titlePart[@type='main']",
    "subtitulo": "titlePage/docTitle/titlePart[@type='sub']",
    "autor": "titlePage/docAuthor",
    "paratexto": "front/div/p",
    "reparto_titulo": "castList/head",
    "reparto_grupo": "castGroup/head",
    "reparto": "castItem/role (+ roleDesc)",
    "actor": "castItem/actor",
    "acto": "div[@type='act']/head",
    "escena": "div[@type='scene']/head",
    "acotacion": "stage",
    "personaje": "sp[@who]/speaker",
    "texto": "sp/p",
    "verso": "sp/l",
    "ruido": "—",
}

ORDINAL_WORDS = r"(?:FINAL|PRIMER[OA]?|SEGUND[OA]|TERCER[OA]?|CUART[OA]|QUINT[OA]|SEXT[OA]|S[EÉ]PTIM[OA]|OCTAV[OA]|NOVEN[OA]|D[EÉ]CIM[OA]|[UÚ]NIC[OA]|[UÚ]LTIM[OA]|PR[OÓ]LOGO|EP[IÍ]LOGO)"
NUM = r"(?:[IVXLC]+|\d+|[IVX1l]+)[\s.]*(?:[oºaª°]|er|ra|ro)?\.?"

ACT_WORDS = ["ACTO", "JORNADA", "CUADRO", "PARTE", "TRATADO", "AUTO", "PROLOGO", "EPILOGO"]
SCENE_WORDS = ["ESCENA"]
CAST_WORDS = ["PERSONAJES", "REPARTO", "PERSONAS", "INTERLOCUTORES", "DRAMATIS", "ACTORES"]
END_RE = re.compile(r"^\W*(TEL[OÓ]N|FIN|CAE EL TEL[OÓ]N|TELON R[AÁ]PIDO|MUTACI[OÓ]N|OSCURO)\b.*$", re.I)
MUSIC_RE = re.compile(r"^\W*(M[UÚ]SICA|CANTO|CANCI[OÓ]N|CORO|D[UÚ]O|BAILE|DANZA|MUTIS)\W*$", re.I)
CAPTION_RE = re.compile(r"^\W*(Caracterizad[oa]s?\s+por|Retrato\s+de|Fotograf[ií]a\s+de|Grabado|L[aá]mina\s+\d)", re.I)
PAGENUM_RE = re.compile(r"^[\W_]*(\d{1,4}|[IVXLC]{1,6})[\W_]*$")


def _fuzzy_word(w: str, vocab: list[str], cutoff: float = 0.78) -> Optional[str]:
    w = strip_accents(w).upper().strip(".,:;-—")
    if not w:
        return None
    m = difflib.get_close_matches(w, vocab, n=1, cutoff=cutoff)
    return m[0] if m else None


def is_act(text: str) -> bool:
    t = strip_accents(text).upper().strip(" .\"'«»“”")
    words = t.split()
    if not words or len(words) > 6 or len(t) > 45:
        return False
    # «ACTO PRIMERO», «PRIMERA JORNADA», «JORNADA SEGUNDA», «ACTO III», «CUADRO 2.º»
    for i, w in enumerate(words[:2]):
        hit = _fuzzy_word(w, ACT_WORDS, 0.8) if w.strip(".,:") not in CAST_WORDS else None
        if hit:
            rest = " ".join(words[:i] + words[i + 1:])
            if not rest or re.fullmatch(rf"({ORDINAL_WORDS}|{NUM})(\s.*)?", rest):
                return True
    return False


def is_scene(text: str) -> bool:
    t = strip_accents(text).upper().strip(" .\"'«»“”")
    words = t.split()
    if not words or len(words) > 5 or len(t) > 40:
        return False
    for i, w in enumerate(words[:2]):
        if _fuzzy_word(w, SCENE_WORDS, 0.75):
            rest = " ".join(words[:i] + words[i + 1:])
            if not rest or re.fullmatch(rf"({ORDINAL_WORDS}|{NUM}|[0-9IVXL]+.*)", rest):
                return True
    return False


def is_cast_header(text: str) -> bool:
    t = strip_accents(text).upper().strip(" .:\"'")
    if len(t) > 40:
        return False
    return any(re.fullmatch(rf"{w}\b.*", t) for w in CAST_WORDS) and len(t.split()) <= 4


def upper_ratio(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum(c.isupper() for c in letters) / len(letters)


def is_garbage(text: str) -> bool:
    t = text.strip()
    if not t:
        return True
    if PAGENUM_RE.match(t):
        return True
    if len(t) <= 2 and not t.isalpha() or len(t) == 1:
        return True
    toks = [x for x in t.split() if not re.fullmatch(r"\d+\.?", x)]
    if len(toks) >= 4 and sum(len(x.strip(".,;:-")) <= 1 for x in toks) / len(toks) > 0.5:
        return True
    letters = sum(c.isalpha() for c in t)
    odd = sum(not c.isalpha() and not c.isspace() and c not in "¡!¿?.,;:…-—'\"()«»“”" for c in t)
    if letters < 2 or (odd > letters and len(t) > 3):
        return True
    return False


def _norm_hf(t: str) -> str:
    t = strip_accents(t).lower()
    t = re.sub(r"\d+", "", t)
    return re.sub(r"[\W_]+", "", t)


def detect_running_heads(pages: list[dict]) -> set[tuple[int, int]]:
    """Encabezados y pies repetidos en ≥3 páginas (título corrido, números…)."""
    cnt = Counter()
    pos = defaultdict(list)
    for p in pages:
        ls = p["lines"]
        cand = list(range(min(2, len(ls)))) + list(range(max(0, len(ls) - 2), len(ls)))
        for i in set(cand):
            k = _norm_hf(ls[i]["text"])
            if 3 <= len(k) <= 60:
                cnt[k] += 1
                pos[k].append((p["n"], i))
    total = Counter(_norm_hf(l["text"]) for p in pages for l in p["lines"])
    out = set()
    n_pages = len(pages)
    for k, c in cnt.items():
        # Debe repetirse en ≥3 páginas y aparecer casi solo en cabeza o pie
        # (así no se confunde con un hablante que abre muchas páginas)
        if c >= 3 and c >= 0.15 * n_pages and c >= 0.7 * total[k]:
            out.update(pos[k])
    return out


# ------------------------------------------------------------------ hablantes

_SPLIT_CHARS = re.compile(r"[.:]")


def inline_candidates(text: str, maxlen: int = 48):
    """Posibles prefijos de hablante en «Nombre. Texto» / «NOMBRE.—Texto».

    Devuelve [(speaker, split_index)] de más corto a más largo."""
    out = []
    for m in _SPLIT_CHARS.finditer(text[: maxlen + 1]):
        cut = m.start()
        spk = text[:cut].strip()
        if not spk or len(spk) < 2:
            continue
        if not (spk[0].isupper() or spk[0].isdigit()):
            continue
        if re.search(r"[¡!¿?;,«»\"“”()]", spk):
            break
        if len(spk.split()) > 6:
            break
        rest_i = m.end()
        rest = text[rest_i:]
        lead = re.match(r"^\s*(?:[—–-]+\s*)?", rest)
        j = rest_i + (lead.end() if lead else 0)
        rest2 = text[j:]
        if rest2 and not re.match(r"^[\(\[¡¿\"«“A-ZÁÉÍÓÚÑ…\.]|^\d", rest2):
            continue  # «1.er» → la parte siguiente empieza en minúscula
        out.append((spk, j))
    return out


def ownline_candidate(text: str) -> bool:
    t = text.strip()
    if len(t) > 48 or len(t) < 2:
        return False
    if t.endswith((",", ";", "-")):
        return False
    words = t.split()
    if len(words) > 7 or not any(len(re.sub(r"\W", "", w)) >= 3 for w in words):
        return False
    if re.search(r"[¡!¿?«»\"“”]", t):
        return False
    return upper_ratio(t) >= 0.75 or t.endswith(".") and t[0].isupper() and len(words) <= 4


def classify(pages: list[dict], *, form: str = "auto", cast_threshold: float = 0.72) -> list[dict]:
    """pages: [{n, role, width, lines:[{text,x0,x1,...}]}] → lista plana de líneas
    etiquetadas: {id, page, text, label, conf, spk?, split?}."""
    heads = detect_running_heads([p for p in pages if p.get("role", "obra") != "excluir"])
    lines: list[dict] = []
    for p in pages:
        role = p.get("role", "obra")
        widths = [l["x1"] - l["x0"] for l in p["lines"] if l["x1"] > l["x0"]]
        full = (sorted(widths)[int(len(widths) * 0.9)] if len(widths) >= 3 else (max(widths) if widths else 1.0)) or 1.0
        for i, l in enumerate(p["lines"]):
            d = {
                "id": f"p{p['n']}l{i}", "page": p["n"], "text": l["text"],
                "rel": round((l["x1"] - l["x0"]) / full, 3) if l["x1"] > l["x0"] else 1.0,
                "x0": l.get("x0", 0.0), "x1": l.get("x1", 0.0), "pw": full,
                "italic": l.get("italic", False), "size": l.get("size", 0.0),
                "label": None, "conf": 0.5, "source": "reglas",
            }
            if role == "excluir":
                d["label"], d["conf"] = "ruido", 1.0
            elif role == "back":
                d["label"], d["conf"] = ("ruido", 0.85) if is_garbage(l["text"]) else ("paratexto", 0.9)
            elif (p["n"], i) in heads or is_garbage(l["text"]):
                d["label"], d["conf"] = "ruido", 0.85
            d["_role"] = role
            lines.append(d)

    # Pies de ilustración explícitos («Caracterizado por el Sr. …»)
    for i, d in enumerate(lines):
        if d["label"] is None and CAPTION_RE.match(d["text"]):
            d["label"], d["conf"], d["note"] = "ruido", 0.75, "pie de ilustración"
            if i and lines[i - 1]["page"] == d["page"] and lines[i - 1]["label"] is None and len(lines[i - 1]["text"]) < 50:
                lines[i - 1]["label"], lines[i - 1]["conf"], lines[i - 1]["note"] = "ruido", 0.6, "pie de ilustración"

    # Páginas casi vacías dentro del cuerpo (pies de ilustración, retratos…)
    by_page = defaultdict(list)
    for d in lines:
        if d["label"] is None:
            by_page[d["page"]].append(d)
    pnums = sorted(by_page)
    for idx, pn in enumerate(pnums):
        ls = by_page[pn]
        if 0 < len(ls) <= 3 and 0 < idx < len(pnums) - 1:
            if not any(is_act(x["text"]) or is_scene(x["text"]) or END_RE.match(x["text"]) for x in ls):
                prev_n, next_n = len(by_page[pnums[idx - 1]]), len(by_page[pnums[idx + 1]])
                if prev_n >= 8 and next_n >= 8:
                    for x in ls:
                        x["label"], x["conf"] = "ruido", 0.6
                        x["note"] = "página casi vacía (¿pie de ilustración?)"

    content = [d for d in lines if d["label"] is None]

    # 1. Encabezados estructurales
    first_body = None
    for k, d in enumerate(content):
        if d["_role"] == "front":
            continue
        if is_act(d["text"]):
            d["label"], d["conf"] = "acto", 0.95
        elif is_scene(d["text"]):
            d["label"], d["conf"] = "escena", 0.95
        if d["label"] and first_body is None:
            first_body = k

    # 2. Reparto
    cast_idx: list[int] = []
    cast_end = None
    limit = first_body if first_body is not None else len(content)
    for k in range(limit):
        if is_cast_header(content[k]["text"]) and content[k]["_role"] != "excluir":
            start = k
            page = content[k]["page"]
            k2 = k
            while k2 < limit and content[k2]["page"] == page:
                cast_idx.append(k2)
                k2 += 1
            # ¿continúa en la página siguiente? (dos líneas seguidas con aspecto de nombre)
            def looks_name(x):
                t = re.sub(r"\(.*", "", x["text"]).strip()
                return 1 <= len(t.split()) <= 6 and upper_ratio(t) > 0.6 and len(t) > 2
            if k2 + 1 < limit and content[k2]["page"] == page + 1 and looks_name(content[k2]) and looks_name(content[k2 + 1]):
                while k2 < limit and content[k2]["page"] == page + 1:
                    cast_idx.append(k2)
                    k2 += 1
            cast_end = k2
            break
    cast_entries_text = []
    if cast_idx:
        has_actors = any(strip_accents(content[i]["text"]).upper().strip(" .:") == "ACTORES" for i in cast_idx)
        entries = [i for i in cast_idx if not is_cast_header(content[i]["text"])]
        upper_major = sum(upper_ratio(re.sub(r"\(.*", "", content[i]["text"])) > 0.8 for i in entries) > 0.5 * max(1, len(entries))
        cast_closed = False
        for i in cast_idx:
            d = content[i]
            t = d["text"].strip()
            if cast_closed:
                d["label"], d["conf"] = "paratexto", 0.6
                continue
            namepart = re.sub(r"\(.*", "", t).strip()
            if is_cast_header(t):
                d["label"], d["conf"] = "reparto_titulo", 0.9
            elif re.match(r'^["«“].*["»”]$', t):
                d["label"], d["conf"] = "paratexto", 0.6
            elif len(t.split()) > 9 or re.match(r"^\(?\d\)", t) or re.match(r"^(NOTA|La acci[oó]n|[EÉ]poca|Derecha|Izquierda|La escena)", t, re.I):
                d["label"], d["conf"] = "paratexto", 0.6
                cast_closed = True
            elif has_actors:
                if upper_ratio(t) > 0.8:
                    d["label"], d["conf"] = "actor", 0.65
                else:
                    d["label"], d["conf"] = "reparto", 0.65
                    cast_entries_text.append(t)
            elif upper_major and upper_ratio(namepart) < 0.5 and len(t.split()) <= 6 and not t.startswith("("):
                d["label"], d["conf"] = "reparto_grupo", 0.6
            elif t.endswith(":") and len(t.split()) <= 6:
                d["label"], d["conf"] = "reparto_grupo", 0.7
            else:
                d["label"], d["conf"] = "reparto", 0.8
                cast_entries_text.append(t)

    # 3. Paratexto (todo lo anterior al primer acto/escena)
    for k in range(limit):
        d = content[k]
        if d["label"] is None:
            d["label"], d["conf"] = "paratexto", 0.7 if first_body is not None else 0.4
    if first_body is None:
        # Sin actos ni escenas: el cuerpo empieza en el primer hablante detectado
        for d in content:
            if d["label"] == "paratexto":
                d["label"] = None
    body = [d for d in content if d["label"] is None or d["label"] in ("acto", "escena")]

    # 4. Vocabulario de hablantes
    cast_names = [re.sub(r"\(.*", "", t).strip(" .,") for t in cast_entries_text]

    def cast_match(s: str) -> float:
        return max([match_score(s, c) for c in cast_names] or [0.0])

    own_cnt: Counter = Counter()
    inl_cnt: Counter = Counter()
    for k, d in enumerate(body):
        if d["label"]:
            continue
        t = d["text"].strip()
        if ownline_candidate(t):
            own_cnt[norm_key(t.rstrip(".:"))] += 1
        for key in {norm_key(spk) for spk, _ in inline_candidates(t)}:
            inl_cnt[key] += 1
    own_ok = {k for k, c in own_cnt.items() if k and c >= 2}
    inl_ok = {k for k, c in inl_cnt.items() if k and c >= 3}

    def own_speaker(t: str) -> Optional[float]:
        short = len(t) <= 48 and len(t.split()) <= 7 and not re.search(r"[¡!¿?«»\"“”,;]", t)
        if not short:
            return None
        k = norm_key(t.rstrip(".:"))
        if not k or is_act(t) or is_scene(t) or END_RE.match(t) or MUSIC_RE.match(t) or is_cast_header(t):
            return None
        cm = cast_match(t.rstrip(".:"))
        if cm >= cast_threshold:
            return 0.92
        if not ownline_candidate(t):
            return None
        if k in own_ok and upper_ratio(t) >= 0.75:
            return 0.8 if own_cnt[k] >= 3 else 0.65
        return None

    def inline_speaker(t: str) -> Optional[tuple[str, int, float]]:
        best = None
        for spk, j in inline_candidates(t):
            k = norm_key(spk)
            if not k:
                continue
            cm = cast_match(spk)
            if cm >= cast_threshold:
                return spk, j, 0.9
            if j >= len(t.rstrip()):
                continue  # «No.» / «Ave María.»: sin parlamento detrás, no es un hablante
            if k in inl_ok and best is None:
                best = (spk, j, 0.75 if inl_cnt[k] >= 5 else 0.62)
        return best

    # Estilo dominante: hablante en línea propia o «Nombre. Texto»
    n_own = sum(1 for d in body if d["label"] is None and own_speaker(d["text"].strip()) is not None)
    n_inl = sum(1 for d in body if d["label"] is None and inline_speaker(d["text"].strip()))
    own_style = n_own > 4 * max(1, n_inl)

    # 5. Etiquetado secuencial del cuerpo
    speaking = False
    prev_own = False
    after_head = False
    k = 0
    n = len(body)
    while k < n:
        d = body[k]
        t = d["text"].strip()
        if d["label"] in ("acto", "escena"):
            speaking, after_head = False, True
            k += 1
            continue
        if END_RE.match(t) or MUSIC_RE.match(t):
            d["label"], d["conf"] = "acotacion", 0.9
            d["solo"] = True
            speaking = False if END_RE.match(t) else speaking
            if MUSIC_RE.match(t) and not speaking:
                after_head = False   # lo que sigue suele ser un canto (posible verso)
            k += 1
            continue
        c = own_speaker(t)
        if c is not None and not prev_own:
            d["label"], d["conf"], d["spk"] = "personaje", c, t.rstrip(":").strip()
            speaking, after_head = True, False
            prev_own = True
            k += 1
            continue
        was_own, prev_own = prev_own, False
        inl = inline_speaker(t)
        if inl and (own_style or was_own) and inl[2] < 0.9:
            inl = None
        if inl and was_own and own_style:
            inl = None
        if inl:
            spk, j, c = inl
            d["label"], d["conf"], d["spk"], d["split"] = "personaje", c, spk, j
            speaking, after_head = True, False
            k += 1
            continue
        # Acotación entre paréntesis que ocupa líneas completas
        if t.startswith("(") or (t.endswith(")") and "(" not in t and len(t) < 60 and not speaking):
            bal = t.count("(") - t.count(")")
            run = [k]
            kk = k
            while bal > 0 and kk + 1 < n and body[kk + 1]["label"] is None and len(run) < 12:
                kk += 1
                run.append(kk)
                bal += body[kk]["text"].count("(") - body[kk]["text"].count(")")
            tail = body[run[-1]]["text"].rsplit(")", 1)[-1].strip(" .;,")
            if not speaking or not tail:
                for r in run:
                    body[r]["label"], body[r]["conf"] = "acotacion", 0.85
                k = run[-1] + 1
                continue
        if after_head and not speaking:
            d["label"], d["conf"] = "acotacion", 0.65 if not d.get("italic") else 0.8
        elif speaking:
            d["label"], d["conf"] = "texto", 0.8
            if d.get("italic") and not t.startswith("("):
                d["label"], d["conf"] = "acotacion", 0.55
        else:
            d["label"], d["conf"] = "acotacion", 0.45
        k += 1

    if form != "verso":
        mark_inset_stages(lines)

    # 6. Verso / prosa por bloques de parlamento
    _decide_verse(lines, form)

    for d in lines:
        d.pop("_role", None)
        if d["label"] is None:
            d["label"], d["conf"] = "paratexto", 0.3
    return lines


def mark_inset_stages(lines):
    """Acotaciones sin paréntesis impresas en caja estrecha y cuerpo menor."""
    pages = defaultdict(list)
    for line in lines:
        pages[line.get("page")].append(line)
    cue = re.compile(r"^(?:mutis|pausa|silencio|aparte|con (?:ansiedad|miedo|ira|alegría|tristeza|asombro|ternura|voz|emoción)|por el foro|dirigiéndose|se (?:levanta|sienta|retira|acerca|aleja)|entra|sale|mientras dice|alzando|mirando|llorando|riendo)\b", re.I)
    for page in pages.values():
        reference = [l for l in page if l.get("label") == "texto" and
                     (l.get("size") or 0) > 0 and (l.get("rel") or 0) >= .68]
        if len(reference) < 3:
            continue
        left = statistics.median(l["x0"] for l in reference)
        width = statistics.median(l["pw"] for l in reference)
        size = statistics.median(l["size"] for l in reference)
        if width <= 0:
            continue
        run = []

        def finish():
            if not run:
                return
            first = run[0]["text"].strip()
            if cue.match(first) or (len(run) >= 2 and
                    statistics.median(l["size"] for l in run) <= size * .92
                    and not first.startswith(("¡", "¿", "—"))):
                for l in run:
                    l.update(label="acotacion", conf=.66, reason="sangría y cuerpo menor")
            run.clear()

        for l in page:
            if (l.get("label") == "texto" and l.get("source","reglas") == "reglas"
                    and 0 < (l.get("size") or 0) <= .955 * size
                    and l["x0"] - left >= .32 * width and l.get("rel",1) <= .65
                    and not l["text"].isupper()):
                run.append(l)
            else:
                finish()
        finish()



def _decide_verse(lines: list[dict], form: str):
    """Decide si los bloques de 'texto' son verso (l) o prosa (p).

    Criterio: en prosa casi todas las líneas (salvo la última) llegan al margen
    derecho; en verso la mayoría son más cortas y empiezan con mayúscula."""
    blocks: list[list[dict]] = []
    cur: list[dict] = []
    for d in lines:
        if d["label"] == "ruido":
            continue
        if d["label"] == "texto" or (d["label"] == "acotacion" and d["conf"] <= 0.45):
            cur.append(d)
        else:
            if cur:
                blocks.append(cur)
            cur = []
            if d["label"] == "personaje" and d.get("split") and d["split"] < len(d["text"]):
                cur = []
    if cur:
        blocks.append(cur)
    for b in blocks:
        if form == "prosa":
            continue
        if form == "verso":
            for d in b:
                if d["label"] == "texto":
                    d["label"] = "verso"
            continue
        if len(b) < 2:
            continue
        caps = sum(bool(re.match(r"^[\W_]*[A-ZÁÉÍÓÚÑ]", d["text"])) for d in b) / len(b)
        hyph = sum(d["text"].rstrip().endswith(("-", "¬")) for d in b)
        if hyph:
            continue
        if len(b) == 2:
            is_verse = all(d["rel"] < 0.8 for d in b) and caps == 1.0
        else:
            # ¿Llegan las líneas al margen derecho del bloque? En prosa sí (salvo la
            # última, y aunque haya sangría francesa); en verso acaban a alturas distintas.
            # tramos por página y columna (un salto de x0 > 40 % del ancho = otra columna)
            segs, seg = [], [b[0]]
            for d in b[1:]:
                if d["page"] != seg[0]["page"] or abs(d["x0"] - seg[0]["x0"]) > 0.4 * (d.get("pw") or 1):
                    segs.append(seg)
                    seg = [d]
                else:
                    seg.append(d)
            segs.append(seg)
            reach = []
            for k, sg in enumerate(segs):
                right = max(d["x1"] for d in sg)
                colw = (right - min(d["x0"] for d in sg)) or 1.0
                body_ = sg[:-1] if k == len(segs) - 1 else sg
                reach += [(right - d["x1"]) / colw < 0.08 for d in body_ if len(sg) > 1]
            reach_frac = sum(reach) / len(reach) if reach else 1.0
            short = sum(d["rel"] < 0.8 for d in b[:-1]) / max(1, len(b) - 1)
            is_verse = reach_frac <= 0.5 and (caps >= 0.6 or short >= 0.7)
        if is_verse:
            for d in b:
                d["label"] = "verso"
                d["conf"] = min(d["conf"], 0.7)
