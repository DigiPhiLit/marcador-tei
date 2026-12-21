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
CAST_WORDS = ["PERSONAJES", "REPARTO", "PERSONAS", "INTERLOCUTORES", "DRAMATIS", "ACTORES", "ACTRICES", "INTERPRETES"]
ACTOR_HON = re.compile(r"^(SR|SRA|SRTA|SRITA|SRES|SE[ÑN]OR|SE[ÑN]ORA|SE[ÑN]ORITA|MR|MRS|MISS)\.?\s+\S", re.I)
END_RE = re.compile(r"^\W*(TEL[OÓ]N|FIN|CAE EL TEL[OÓ]N|TELON R[AÁ]PIDO|MUTACI[OÓ]N|OSCURO)\b.*$", re.I)
MUSIC_RE = re.compile(r"^\W*(M[UÚ]SICA|CANTO|CANCI[OÓ]N|CORO|D[UÚ]O|BAILE|DANZA|MUTIS)\W*$", re.I)
CAPTION_RE = re.compile(r"^\W*(Caracterizad[oa]s?\s+por|Retrato\s+de|Fotograf[ií]a\s+de|Grabado|L[aá]mina\s+\d)", re.I)
PAGENUM_RE = re.compile(r"^[\W_]*(?:p[áa]g(?:ina)?\.?\s*|p\.\s*)?(\d{1,4}|[IVXLC]{1,6})[\W_]*$", re.I)
# Fragmentos web dentro de una línea: direcciones y nombres de archivo del visor
# de la biblioteca («(ff4f1496-82b1-11df-acc7-002185ce6064_1.html)»)
WEB_FRAG_RE = re.compile(
    r"\(?\s*(?:https?://|www\.)\S+\)?"
    r"|\(?\s*[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{0,4}-?[0-9a-f]*(?:_\d+)?(?:\.html?)?(?:#\S*)?\)?"
    r"|\(?\s*[0-9a-f]{12}(?:_\d+)?\.html?(?:#\S*)?\)?", re.I)


def strip_web_fragments(text: str) -> str:
    return re.sub(r"\s{2,}", " ", WEB_FRAG_RE.sub(" ", text)).strip()


def has_letters(name: str, n: int = 2) -> bool:
    """Un nombre de personaje tiene que tener letras: nunca solo números,
    fechas, horas o símbolos («19/12/26, 1:29», «-41-», «8/67»)."""
    return sum(c.isalpha() for c in name or "") >= n


def _fuzzy_word(w: str, vocab: list[str], cutoff: float = 0.78) -> Optional[str]:
    w = strip_accents(w).upper().strip(".,:;-—")
    if not w:
        return None
    m = difflib.get_close_matches(w, vocab, n=1, cutoff=cutoff)
    return m[0] if m else None


ORDINAL_LIST = ["FINAL", "PRIMERO", "PRIMERA", "PRIMER", "SEGUNDO", "SEGUNDA", "TERCERO", "TERCERA",
                "TERCER", "CUARTO", "CUARTA", "QUINTO", "QUINTA", "SEXTO", "SEXTA", "SEPTIMO", "SEPTIMA",
                "OCTAVO", "OCTAVA", "NOVENO", "NOVENA", "DECIMO", "DECIMA", "UNICO", "UNICA", "ULTIMO",
                "ULTIMA", "PROLOGO", "EPILOGO", "UNDECIMA", "UNDECIMO", "DUODECIMA", "DUODECIMO"]


def _head_text(text: str) -> str:
    """Texto de un posible encabezado sin adornos tipográficos ni puntuación en
    los extremos: «=ACTO UNICO=», «ACTO I,», «— ESCENA II —», «*ESCENA FINAL*»."""
    t = strip_accents(text).upper().replace("Ñ", "N").strip()
    if t[:1] in "(¡¿[" or t[-1:] in ")!?]":
        return ""          # «(Aparte)», «¡Cuándo!»: no son encabezados
    deco = r"[\s=*_~#|·•\-—–,;:.\"'«»“”]+"
    return re.sub(rf"^{deco}|{deco}$", "", t).strip()


def _is_ordinal_rest(rest: str, extra: str = "") -> bool:
    if not rest:
        return True
    if re.fullmatch(rf"({ORDINAL_WORDS}|{NUM}{extra})(\s.*)?", rest):
        return True
    # erratas de OCR en el ordinal: «EFUNDO» (SEGUNDO), «FIBAL» (FINAL)
    w = rest.split()
    return len(w) == 1 and len(w[0]) >= 4 and bool(difflib.get_close_matches(w[0], ORDINAL_LIST, 1, 0.75))


def is_act(text: str) -> bool:
    t = _head_text(text)
    words = t.split()
    if not words or len(words) > 6 or len(t) > 45:
        return False
    # «ACTO PRIMERO», «PRIMERA JORNADA», «JORNADA SEGUNDA», «ACTO III», «CUADRO 2.º»
    for i, w in enumerate(words[:2]):
        hit = _fuzzy_word(w, ACT_WORDS, 0.8) if w.strip(".,:") not in CAST_WORDS else None
        if hit:
            rest = " ".join(words[:i] + words[i + 1:]).strip(" .,;:")
            if not rest and w.strip(".,:") not in ACT_WORDS:
                continue   # una palabra sola debe ser exactamente «ACTO», «PRÓLOGO»…
            if rest and re.fullmatch(r"SEGUID[OA]", rest):
                continue   # «Acto seguido»
            if _is_ordinal_rest(rest):
                return True
    return False


def is_scene(text: str) -> bool:
    t = _head_text(text)
    words = t.split()
    if not words or len(words) > 5 or len(t) > 40:
        return False
    for i, w in enumerate(words[:2]):
        if _fuzzy_word(w, SCENE_WORDS, 0.75):
            rest = " ".join(words[:i] + words[i + 1:]).strip(" .,;:")
            if _is_ordinal_rest(rest) or re.fullmatch(r"[0-9IVXL]+.*", rest):
                return True
    return False


def _is_actor_header(text: str) -> bool:
    t = strip_accents(re.sub(r"\(.*", "", text)).upper().strip(" .:\"'")
    return bool(re.match(r"ACT(ORES|RICES)|INTERPRETES|REPARTO DE ESTRENO", t))


def is_cast_header(text: str) -> bool:
    raw = text.strip().lstrip(" .:\"'«“")
    if not raw or not raw[0].isupper():
        return False      # «personajes (Escena séptima)» dentro de un prólogo
    # «ACTORES (ff6aad64-…_1.html#N_1_)»: enlace del visor HTML impreso
    raw = re.sub(r"\([^)]*(html|https?:|www\.)[^)]*\)?|\([0-9a-f]{6,}.*$|https?://\S+", "", raw)
    t = strip_accents(raw).upper().strip(" .:\"'")
    if len(t) > 40:
        return False
    return any(re.fullmatch(rf"{w}\b.*", t) for w in CAST_WORDS) and len(t.split()) <= 4


def upper_ratio(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum(c.isupper() for c in letters) / len(letters)


def _despace(text: str) -> str:
    """«M e  i n s u l t a s» → «M einsultas»: solo para juzgar si una línea es
    basura (el texto no se modifica). Une las rachas de letras sueltas que deja
    el OCR de los textos mecanografiados con espaciado."""
    return re.sub(r"(?<!\S)(?:\w ){2,}\w(?!\S)", lambda m: m.group(0).replace(" ", ""), text)


def is_garbage(text: str) -> bool:
    t = text.strip()
    if len(t) > 12 and _despace(t) != t:
        t = _despace(t)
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


WEB_NOISE = {"accesibilidad", "aviso legal", "mapa web", "politica de privacidad", "politica de cookies",
             "volver arriba", "imprimir", "compartir"}
_WEB_RE = re.compile(r"\s\|\s.*(Biblioteca|Library|Archive|Digital|Gutenberg)|^\(?\s*(https?://|www\.)|\.x?html?\)?$|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-|"
                     r"^\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}$|^\d{1,4}\s*/\s*\d{1,4}$", re.I)


def is_web_noise(text: str) -> bool:
    """Restos de páginas web impresas desde el navegador (direcciones, fechas de
    impresión, «1/21», enlaces de accesibilidad), frecuentes en los PDF que se
    obtienen imprimiendo el visor HTML de una biblioteca digital."""
    t = text.strip()
    if re.search(r"\s\|\s.*(Biblioteca|Library|Archive|Digital|Gutenberg)", t):
        return True       # «Casandra : drama | Biblioteca Virtual Miguel de Cervantes»
    if _WEB_RE.search(t):
        # «ACTORES (ff6aad64-…html#N_1_)»: el texto útil se conserva
        rest = re.sub(r"\(?\s*(https?://|www\.)\S*|\(?[0-9a-f]{8}-[0-9a-f-]+\S*", "", t)
        return sum(c.isalpha() for c in rest) < 4
    return strip_accents(t).lower().strip(" .") in WEB_NOISE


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
    m = re.match(r"^([^,.:;¡!¿?«»\"“”()]{2,40}?)\s*,\s*[-—–]+\s*(?=\S)", text)
    if m and (m.group(1)[0].isupper() or m.group(1)[0].isdigit()) and len(m.group(1).split()) <= 6:
        out.append((m.group(1).strip(), m.end()))   # «DON MIGUEL, - Pues…» (coma por punto)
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


HONORIFIC = (r"(?:D\.?\s?ª|Dª|D\.|DON|Don|DOÑA|Doña|SR\.|Sr\.|SRA\.|Sra\.|SRTA\.|Srta\.|SEÑOR|Señor|SEÑORA|Señora|"
             r"SEÑORITA|Señorita|SOR|Sor|FRAY|Fray|TÍO|Tío|TÍA|Tía|PADRE|Padre|MADRE|Madre|EL|El|LA|La)")
_HON_SPK = re.compile(rf"^\s*({HONORIFIC}\s*[A-ZÁÉÍÓÚÑÜ][\wáéíóúñü'’]+(?:\s+(?:de\s+|del\s+|DE\s+|DEL\s+)?[A-ZÁÉÍÓÚÑÜ][\wáéíóúñü'’]+){{0,2}})"
                      r"\s*(?:[.,:]?\s*[-—–]+|\.{1,2}|:|,)\s*(?=\S)")


def honorific_speaker(text: str) -> Optional[tuple[str, int]]:
    """«D. RAFAEL. ¡Niña!», «DOÑA CONCEPCIÓN.- Hola», «D. RAFAEL, ¡Qué tontas!»,
    «Don Rafael: Ya voy»: tratamiento + nombre propio al principio de la línea,
    seguido de punto, dos puntos, coma o guion, y después el parlamento.
    Solo al principio de línea: una mención en mitad del parlamento no cuenta."""
    m = _HON_SPK.match(text)
    if not m:
        return None
    name = m.group(1).strip()
    if re.match(r"^(EL|El|LA|La)\s", name) and upper_ratio(name) < 0.75:
        return None      # «El señor…», «La casa…»: con artículo, solo en mayúsculas
    rest = text[m.end():]
    if not rest.strip() or not re.match(r"^[\(\[¡¿\"«“A-ZÁÉÍÓÚÑ…]|^\d|^[iIl1]\s?[A-ZÁÉÍÓÚÑ]", rest):
        return None      # «DOÑA CONCEPCIÓN, asomada a la galería…»: sigue en minúscula
    return name, m.end()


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


def _interleave_margin_column(lines: list[dict]) -> list[dict]:
    """Algunos PDF guardan primero la columna estrecha de los nombres de hablante
    (al margen) y después la del texto. Si los nombres están a la misma altura que
    líneas del texto, se reordena la página de arriba abajo."""
    if len(lines) < 8:
        return lines
    xs = [l["x0"] for l in lines]
    x1s = [l["x1"] for l in lines]
    left, right = min(xs), max(x1s)
    w = (right - left) or 1.0
    narrow = [k for k, l in enumerate(lines) if (l["x1"] - l["x0"]) < 0.25 * w and l["x0"] - left < 0.1 * w
              and len(l["text"].split()) <= 4]
    if len(narrow) < 3:
        return lines
    narrow = [k for k in narrow if not is_garbage(lines[k]["text"])]
    if len(narrow) < 3:
        return lines
    ncol_x1 = max(lines[k]["x1"] for k in narrow)
    wide = [k for k, l in enumerate(lines) if k not in set(narrow) and l["x0"] > ncol_x1]
    if len(wide) < 5:
        return lines
    mx = statistics.median(lines[k]["x0"] for k in wide)
    wide = [k for k in wide if abs(lines[k]["x0"] - mx) <= 0.08 * w]   # columna del texto
    if len(wide) < 5:
        return lines
    y0, y1 = min(lines[k]["y"] for k in wide), max(lines[k]["y"] for k in wide)
    narrow = [k for k in narrow if y0 - 5 <= lines[k]["y"] <= y1 + 5]
    if len(narrow) < 3:
        return lines
    # ¿flujo en dos bloques? (todos los nombres antes que el texto, o al revés)
    if not (max(narrow) < min(wide) or max(wide) < min(narrow)):
        return lines
    ys = sorted(lines[k]["y"] for k in wide)
    tol = max(2.0, 0.25 * statistics.median([b - a for a, b in zip(ys, ys[1:]) if b > a] or [10]))
    aligned = sum(1 for k in narrow if any(abs(lines[k]["y"] - y) <= tol for y in ys))
    if aligned < 0.6 * len(narrow):
        return lines
    return sorted(lines, key=lambda l: (round(l["y"] / tol), l["x0"]))


def _late_cast(content: list[dict], first_body: int, cast_idx: list[int], cast_entries_text: list[str]):
    """Repartos de dos columnas (PERSONAJES / ACTORES) que el PDF parte: el resto de
    la tabla aparece después del encabezado del primer acto. Se reconocen series de
    ≥ 4 líneas cortas con aspecto de reparto (nombre en mayúsculas, a veces con edad
    o descripción; actores con «Sr.», «Sra.», «Srta.»; «X, que no hablan») antes de
    la primera escena, y se devuelven al reparto."""
    labels = [content[i]["label"] for i in cast_idx]
    if not any(l == "actor" for l in labels):
        return
    end = next((k for k in range(first_body + 1, len(content)) if content[k]["label"] == "escena"), len(content))

    def looks(t: str) -> bool:
        if len(t) > 60 or t.endswith(("?", "!", ":")) or len(t.split()) > 10:
            return False
        head = re.split(r"[,(]", t)[0].strip(" .")
        return bool(head) and len(head.split()) <= 5 and (upper_ratio(head) >= 0.6 or ACTOR_HON.match(t)
                                                          or re.search(r"que no hablan", t, re.I))

    k = first_body + 1
    while k < end:
        run = []
        kk = k
        while kk < end and content[kk]["label"] is None and looks(content[kk]["text"].strip()):
            run.append(kk)
            kk += 1
        hon_run = [n for n, i in enumerate(run) if ACTOR_HON.match(content[i]["text"].strip())]
        if len(run) >= 4 and len(hon_run) >= 2:
            # la primera parte del reparto (antes del acto) y la recuperada forman una sola
            # tabla: la alternancia personaje / actor se calcula sobre las dos juntas
            orig = [i for i in cast_idx if content[i]["label"] in ("reparto", "actor")]
            for i in orig:
                t0 = content[i]["text"].strip()
                if t0 in cast_entries_text:
                    cast_entries_text.remove(t0)
            allr = orig + run
            hon = [n for n, i in enumerate(allr) if ACTOR_HON.match(content[i]["text"].strip())]
            par = hon[0] % 2 if len({n % 2 for n in hon}) == 1 else None
            for n, i in enumerate(allr):
                d = content[i]
                t = d["text"].strip()
                d.pop("actor_after", None)
                if i in run:
                    d["note"] = "reparto recuperado tras el encabezado del acto"
                if re.search(r"que no hablan", t, re.I):
                    d["label"], d["conf"] = "reparto", 0.7
                    cast_entries_text.append(t)
                elif (par is not None and n % 2 == par) or (par is None and ACTOR_HON.match(t)):
                    d["label"], d["conf"], d["actor_after"] = "actor", 0.65, True
                else:
                    d["label"], d["conf"] = "reparto", 0.7
                    cast_entries_text.append(t)
        k = kk + 1 if kk == k else kk


def _dialogue_start(content: list[dict], start: int, end: int, cast_entries: list[str],
                    threshold: float = 0.72) -> Optional[int]:
    """Índice del primer hablante si entre *start* y *end* hay diálogo claro:
    al menos 8 líneas de hablante de 2 personajes distintos en 2 páginas o más."""
    if end - start < 10:
        return None
    cast_names = [re.sub(r"\(.*", "", t).strip(" .,") for t in cast_entries]
    own, inl = Counter(), Counter()
    for d in content:
        if d["label"] is not None:
            continue
        t = d["text"].strip()
        if ownline_candidate(_strip_dash(t)):
            own[norm_key(_strip_dash(t).rstrip(".:"))] += 1
        for key in {norm_key(s) for s, _ in inline_candidates(t)}:
            inl[key] += 1
    hits = []
    for k in range(start, end):
        d = content[k]
        if d["label"] is not None:
            continue
        t = _strip_dash(d["text"].strip())
        key = None
        if ownline_candidate(t) and upper_ratio(t) >= 0.75 and own[norm_key(t.rstrip(".:"))] >= 3:
            key = norm_key(t.rstrip(".:"))
        else:
            for s, j in inline_candidates(d["text"].strip()):
                ks = norm_key(s)
                if ks and not _is_reply_word(s) and j < len(d["text"].rstrip()) and (
                        inl[ks] >= 5 or max([match_score(s, c) for c in cast_names] or [0]) >= threshold):
                    key = ks
                    break
        if key and not _is_reply_word(t):
            hits.append((k, key, d["page"]))
    if len(hits) >= 8 and len({h[1] for h in hits}) >= 2 and len({h[2] for h in hits}) >= 2:
        return hits[0][0]
    return None


def _page_frames(lines: list[dict]) -> dict:
    """Margen izquierdo y anchura de texto de cada página (en sus propias unidades:
    puntos en la capa de texto, píxeles en el OCR)."""
    by = defaultdict(list)
    for d in lines:
        by[d["page"]].append(d)
    out = {}
    for pg, ls in by.items():
        xs = sorted(d["x0"] for d in ls if d["x1"] > d["x0"])
        if len(xs) < 4:
            continue
        left = xs[int(len(xs) * 0.1)]
        out[pg] = (left, ls[0].get("pw") or 1.0)
    return out


def _rel_pos(d: dict, frames: dict) -> Optional[tuple[float, float]]:
    f = frames.get(d["page"])
    if not f or d["x1"] <= d["x0"]:
        return None
    left, w = f
    return (d["x0"] - left) / w, ((d["x0"] + d["x1"]) / 2 - left) / w


def _speaker_position_profile(body: list[dict], own_fn) -> dict:
    """Posición habitual de los hablantes en línea propia (columna al margen o
    centrados), aprendida de los hablantes seguros de la propia obra. Sirve para
    reconocer nombres que el OCR ha deformado («AND.33S», «ixA.»)."""
    frames = _page_frames(body)
    pos, txt = [], []
    for d in body:
        if d["label"] is not None:
            continue
        rp = _rel_pos(d, frames)
        if rp is None:
            continue
        c = own_fn(d["text"].strip())
        if c is not None and c >= 0.8:
            pos.append(rp)
        elif d.get("rel", 0) >= 0.6:
            txt.append(rp[0])
    if len(pos) < 10 or len(txt) < 10:
        return {}
    xs, cs = [p[0] for p in pos], [p[1] for p in pos]
    mx, mc, mt = statistics.median(xs), statistics.median(cs), statistics.median(txt)
    sx = statistics.median(abs(x - mx) for x in xs)
    sc = statistics.median(abs(c - mc) for c in cs)
    if sx <= 0.02 and abs(mx - mt) >= 0.08:
        return {"mode": "x", "frames": frames, "v": mx, "tol": max(0.025, 2 * sx)}
    if sc <= 0.03 and mx - mt >= 0.12:
        return {"mode": "c", "frames": frames, "v": mc, "tol": max(0.04, 2 * sc)}
    return {}


def _at_speaker_position(d: dict, t: str, prof: dict) -> bool:
    t2 = _strip_dash(t)
    if len(t2) > 32 or len(t2.split()) > 4 or sum(c.isalpha() for c in t2) < 2:
        return False
    if is_act(t2) or is_scene(t2) or END_RE.match(t2) or MUSIC_RE.match(t2) or _is_reply_word(t2):
        return False
    if re.search(r"[¡!¿?«»\"“”;]", t2) or t2.startswith("("):
        return False
    if not (upper_ratio(t2) >= 0.6 or (t2.endswith(".") and t2[:1].isupper() and len(t2) <= 14)):
        return False
    rp = _rel_pos(d, prof["frames"])
    if rp is None:
        return False
    v = rp[0] if prof["mode"] == "x" else rp[1]
    return abs(v - prof["v"]) <= prof["tol"]


def _confirm_position_speakers(body: list[dict], cast_names: list[str]):
    """Los hablantes reconocidos solo por su posición se conservan si se parecen a
    un hablante seguro o del reparto (errata de OCR) o si se repiten; si no, la
    línea vuelve a ser texto o acotación."""
    from .characters import _compact
    strong = {_compact(d["spk"]) for d in body if d["label"] == "personaje" and not d.get("pos")}
    strong |= {_compact(c) for c in cast_names}
    strong.discard("")
    pos_cnt = Counter(_compact(d["spk"]) for d in body if d.get("pos"))
    all_cnt = Counter(_compact(d["spk"]) for d in body if d["label"] == "personaje" and d.get("spk"))
    cast_c = {_compact(c) for c in cast_names}
    prev = None
    for d in body:
        if d["label"] == "personaje" and not d.get("pos") and d.get("spk") and d.get("split") is None:
            # hablante raro con aspecto de basura de OCR («YR», «GORE XSCNORMONCRNSSSCES»)
            f = _compact(d["spk"])
            if all_cnt[f] <= 2 and f not in cast_c and _junk_name(d["spk"]) and not any(
                    difflib.SequenceMatcher(None, f, s).ratio() >= 0.7 for s in strong if s != f and len(s) >= 3):
                d["pos"] = True
        if d.get("pos") and d["label"] == "personaje":
            f = _compact(d["spk"])
            ok = len(f) >= 2 and not _junk_name(d["spk"]) and (f in strong or pos_cnt[f] >= 3 or any(
                difflib.SequenceMatcher(None, f, s).ratio() >= 0.5 for s in strong if len(s) >= 3))
            if not ok:
                d.pop("pos", None)
                d.pop("spk", None)
                speaking = prev is not None and prev["label"] in ("personaje", "texto", "verso")
                d["label"], d["conf"] = ("texto", 0.5) if speaking else ("acotacion", 0.45)
        if d["label"] != "ruido":
            prev = d


def _junk_name(name: str) -> bool:
    """¿Parece un resto de OCR más que un nombre? Letras de menos, rachas de
    consonantes o de una misma letra, o mezcla de símbolos."""
    letters = re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", "", name)
    if len(letters) < 3:
        return True
    u = strip_accents(letters).upper()
    if re.search(r"[BCDFGHJKLMNPQRSTVWXZ]{4,}", u) or re.search(r"(.)\1\1", u):
        return True
    if len(u) > 14 and " " not in name.strip():
        return True
    vowels = sum(c in "AEIOUY" for c in u)
    return vowels / len(u) < 0.2


COLLECTIVE_RE = re.compile(r"^(TODOS|TODAS|LOS DOS|LAS DOS|LOS TRES|LAS TRES|AMBOS|AMBAS|LOS MISMOS|DICHOS|VARIOS|VARIAS|"
                           r"ALGUNOS|ALGUNAS)$|^(VOCES|UNA VOZ|VOZ|CORO|UN GRUPO|EL CORO)\b")


def _collective_ok(s: str, cast_match, threshold: float) -> bool:
    """«TODOS», «LOS DOS», «UNA VOZ» o varios personajes del reparto unidos por «y»."""
    u = strip_accents(re.sub(r"[.:]+$", "", s.strip())).upper()
    if COLLECTIVE_RE.match(u):
        return True
    parts = [x for x in re.split(r"\s*,\s*|\s+(?:Y|E)\s+", u) if x]
    return len(parts) >= 2 and all(cast_match(x) >= threshold for x in parts)


def _scene_cast_line(t: str) -> bool:
    """«ANDRÉS y D. NARCISO; al final MARINA», «MATILDE y DON JUSTO.», «Dichos y JULIO.»:
    varios nombres unidos por «y» / comas, sin guion de parlamento."""
    if re.search(r"[.:,]\s*[-—–]+\s*\S", t):
        return False      # «BLANCA y PLÁCIDO.- ¡Hola!»: hablan los dos
    head = re.split(r"[.;:]\s", t, maxsplit=1)[0]
    parts = [p for p in re.split(r"\s*,\s*|\s+(?:y|e|Y|E)\s+", head.strip(" .")) if p]
    if len(parts) < 2 or len(head) > 90:
        return False
    names = sum(1 for p in parts if len(p.split()) <= 4 and (upper_ratio(p) >= 0.6 or
                re.match(r"(?i)^(dichos?|todos|todas|los mismos)$", p)))
    return names >= 2 and names >= len(parts) - 1


REPLY_WORDS = {"SI", "NO", "BIEN", "BUENO", "GRACIAS", "ADIOS", "NADA", "AH", "OH", "AY", "EH", "PUES", "YA",
               "CLARO", "CIERTO", "QUIZAS", "QUIZA", "NUNCA", "JAMAS", "SIEMPRE", "PERDON", "HOLA", "VAMOS",
               "ADELANTE", "BASTA", "CALLA", "CALLE", "SILENCIO", "OYE", "OIGA", "MIRA", "MIRE", "ENTONCES",
               "AQUI", "ALLI", "ASI", "TODO", "NADIE", "JESUS", "DIOS", "VERDAD", "PERO", "COMO", "QUE",
               "TOMA", "TOME", "VEN", "VENGA", "ESPERA", "ESPERE", "BRAVO", "HOMBRE", "MUJER", "SENOR",
               "SENORA", "SENORITA", "PERFECTAMENTE", "EXACTO", "NATURALMENTE", "TAMPOCO", "TAMBIEN"}


def _is_reply_word(text: str) -> bool:
    """«Sí.», «No.», «Bueno.»: réplicas de una palabra, no nombres de hablante."""
    w = re.findall(r"[A-Z]+", strip_accents(text).upper().replace("Ñ", "N"))
    return bool(w) and len(w) <= 2 and all(x in REPLY_WORDS for x in w)


def _strip_dash(text: str) -> str:
    """«AMELIA. -», «DON MIGUEL, -», «AMIGO 1º.—»: quita el guion que sigue al nombre."""
    return re.sub(r"[\s.,:;]*[-—–]+\s*$", "", text).strip() + ("." if re.search(r"[-—–]\s*$", text) else "")


def classify(pages: list[dict], *, form: str = "auto", cast_threshold: float = 0.72) -> list[dict]:
    """pages: [{n, role, width, lines:[{text,x0,x1,...}]}] → lista plana de líneas
    etiquetadas: {id, page, text, label, conf, spk?, split?}."""
    pages = [dict(p, lines=_interleave_margin_column(p["lines"])) for p in pages]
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
            # Etapa 0: limpieza. Los fragmentos web dentro de la línea se quitan;
            # una línea que solo es número de página, dirección, fecha de impresión…
            # es ruido protegido: ni las reglas ni el modelo la convierten en otra cosa.
            if role != "excluir" and WEB_FRAG_RE.search(l["text"]):
                clean = strip_web_fragments(l["text"])
                if clean != l["text"].strip():
                    d["orig_text"] = l["text"]
                    d["text"] = clean
                    d["note"] = "fragmento web eliminado"
            if role == "excluir":
                d["label"], d["conf"] = "ruido", 1.0
            elif not has_letters(d["text"]) or PAGENUM_RE.match(d["text"].strip()) or is_web_noise(d.get("orig_text", d["text"])) and not has_letters(d["text"], 4):
                d["label"], d["conf"], d["noise"] = "ruido", 0.95, True
            elif role == "back":
                d["label"], d["conf"] = ("ruido", 0.85) if is_garbage(l["text"]) else ("paratexto", 0.9)
            elif (p["n"], i) in heads or is_garbage(d["text"]) or is_web_noise(d["text"]):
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
        has_actors = any(is_cast_header(content[i]["text"]) and _is_actor_header(content[i]["text"]) for i in cast_idx)
        entries = [i for i in cast_idx if not is_cast_header(content[i]["text"])]
        # Reparto con «PERSONAJES / ACTORES» linealizado en una sola columna (visores
        # HTML impresos): personaje y actor alternan, y los actores llevan «Sr.», «Sra.»…
        alt_actor = set()
        if has_actors and entries:
            hon = [n for n, i in enumerate(entries) if ACTOR_HON.match(content[i]["text"].strip())]
            if len(hon) >= max(2, 0.3 * len(entries) / 2) and len({n % 2 for n in hon}) == 1:
                par = hon[0] % 2
                alt_actor = {i for n, i in enumerate(entries) if n % 2 == par}
            else:
                # Dos columnas: personajes a la izquierda, actores bajo «ACTORES» a la derecha
                ah = [content[i] for i in cast_idx if is_cast_header(content[i]["text"]) and
                      _is_actor_header(content[i]["text"])]
                if ah:
                    w = ah[0].get("pw") or 1.0
                    xs = sorted(content[i]["x0"] for i in entries)
                    xl = xs[len(xs) // 4] if xs else 0
                    if ah[0]["x0"] - xl >= 0.25 * w:
                        right = {i for i in entries if content[i]["x0"] >= ah[0]["x0"] - 0.15 * w}
                        if 0 < len(right) < len(entries):
                            alt_actor = right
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
            elif re.fullmatch(r"\(?\d{1,3}\s*(a[ñn]os|ídem|idem)?\.?\)?", t, re.I):
                d["label"], d["conf"], d["cast_desc"] = "reparto", 0.6, True   # «36 años» en otra columna
            elif alt_actor:
                if i in alt_actor:
                    d["label"], d["conf"], d["actor_after"] = "actor", 0.7, True
                else:
                    d["label"], d["conf"] = "reparto", 0.75
                    cast_entries_text.append(t)
            elif has_actors and ACTOR_HON.match(t) and len(t.split()) <= 6:
                d["label"], d["conf"], d["actor_after"] = "actor", 0.7, True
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

    # 3. Paratexto (todo lo anterior al primer acto/escena). Si antes del primer
    # encabezado reconocido ya hay diálogo (porque el OCR ha deformado el primer
    # «ACTO PRIMERO» o la obra no lo tiene), el cuerpo empieza en el primer hablante.
    para_end = limit
    if first_body is not None:
        start = cast_end if cast_end is not None else 0
        para_end = _dialogue_start(content, start, limit, cast_entries_text) or limit
    for k in range(para_end):
        d = content[k]
        if d["label"] is None:
            d["label"], d["conf"] = "paratexto", 0.7 if first_body is not None else 0.4
    for k in range(para_end, limit):
        if content[k]["label"] == "paratexto":
            content[k]["label"] = None
    if first_body is None:
        # Sin actos ni escenas: el cuerpo empieza en el primer hablante detectado
        for d in content:
            if d["label"] == "paratexto":
                d["label"] = None
    if cast_idx and first_body is not None:
        _late_cast(content, first_body, cast_idx, cast_entries_text)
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
        t2 = _strip_dash(t)
        if ownline_candidate(t2) and not _is_reply_word(t2):
            own_cnt[norm_key(t2.rstrip(".:"))] += 1
        for key in {norm_key(spk) for spk, _ in inline_candidates(t) if not _is_reply_word(spk)}:
            inl_cnt[key] += 1
    own_ok = {k for k, c in own_cnt.items() if k and c >= 2}
    inl_ok = {k for k, c in inl_cnt.items() if k and c >= 3}

    # El reparto manda: si la obra tiene un reparto fiable (≥ 3 personajes y la
    # mayoría de las formas de hablante frecuentes casan con él), solo pueden
    # hablar sus personajes, los grupos del reparto y los colectivos («TODOS»).
    cast_strict = False
    if len(cast_names) >= 3:
        freq = Counter()
        for k in own_ok:
            freq[k] += own_cnt[k]
        for k in inl_ok:
            freq[k] += inl_cnt[k]
        tot = sum(freq.values())
        if tot >= 20:
            hit = sum(c for k, c in freq.items() if cast_match(k) >= cast_threshold or _collective_ok(k, cast_match, cast_threshold))
            cast_strict = hit >= 0.6 * tot

    group_names = [re.sub(r",?\s*que no hablan.*|[:.]$", "", content[i]["text"], flags=re.I).strip()
                   for i in cast_idx if content[i]["label"] == "reparto_grupo"] if cast_idx else []

    def allowed(s: str) -> bool:
        if not has_letters(s):
            return False
        if not cast_strict:
            return True
        if cast_match(s) >= cast_threshold or _collective_ok(s, cast_match, cast_threshold):
            return True
        if any(match_score(s, g) >= cast_threshold or match_score(s.rstrip(".:") + "S", g) >= cast_threshold for g in group_names):
            return True      # «CRIADO» con «Criados, que no hablan» en el reparto
        # Fuera del reparto solo se admiten hablantes frecuentes (el reparto impreso
        # puede estar incompleto o partido); una forma aislada no es un personaje.
        k = norm_key(s.rstrip(".:"))
        return own_cnt.get(k, 0) >= 2 or inl_cnt.get(k, 0) >= 3

    pos_profile: dict = {}

    def own_speaker(t: str, d: Optional[dict] = None) -> Optional[float]:
        c = _own_speaker(t)
        if c is None and d is not None and pos_profile and _at_speaker_position(d, t, pos_profile):
            return 0.7
        return c

    def _own_speaker(t: str) -> Optional[float]:
        if re.search(r"[.:,]\s*[-—–]+\s*\S", t):
            return None   # «PLÁCIDO.- Sí.»: hablante en línea, no en línea propia
        t = _strip_dash(t)
        if _is_reply_word(t):
            return None
        short = len(t) <= 48 and len(t.split()) <= 7 and not re.search(r"[¡!¿?«»\"“”,;]", t)
        if not short:
            return None
        k = norm_key(t.rstrip(".:"))
        if not k or is_act(t) or is_scene(t) or END_RE.match(t) or MUSIC_RE.match(t) or is_cast_header(t):
            return None
        if not allowed(t.rstrip(".:")):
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
        hs = honorific_speaker(t)
        if hs and allowed(hs[0]) and not _is_reply_word(hs[0]):
            kh = norm_key(hs[0])
            if upper_ratio(hs[0]) >= 0.75 or cast_match(hs[0]) >= cast_threshold or inl_cnt.get(kh, 0) >= 3:
                return hs[0], hs[1], 0.9     # tratamiento + nombre en mayúsculas: basta una aparición
        for spk, j in inline_candidates(t):
            k = norm_key(spk)
            if not k or _is_reply_word(spk) or not allowed(spk):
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
    if own_style:
        pos_profile.update(_speaker_position_profile(body, _own_speaker))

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
        # Tras «Escena III», la relación de personajes en escena («DOÑA CONCEPCIÓN y
        # DON JUSTO.», «MATILDE y DON JUSTO. MATILDE, en primer término…») es acotación
        if after_head and not speaking and _scene_cast_line(t):
            d["label"], d["conf"] = "acotacion", 0.8
            k += 1
            continue
        c = own_speaker(t, d)
        if c is not None and not prev_own:
            d["label"], d["conf"], d["spk"] = "personaje", c, _strip_dash(t).rstrip(":").strip()
            if _own_speaker(t) is None:
                d["pos"] = True   # reconocido solo por su posición en la página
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

    _confirm_position_speakers(body, cast_names)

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
