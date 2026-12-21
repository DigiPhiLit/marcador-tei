"""Personajes: normalización de nombres, identificadores DraCor, emparejamiento
de las formas que aparecen como hablante con las del reparto y heurísticas
de sexo (FEMALE / MALE / UNKNOWN).

Las reglas están pensadas para impresos teatrales en español de los siglos
XIX y XX (abreviaturas como «D.a», «Gral.», ordinales «1.er», «2.o», «2.a»…),
y toleran errores típicos de OCR («GABALLERO», «SORI NES», «I.er»).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field, asdict
from typing import Optional

ARTICLES = {"EL", "LA", "LOS", "LAS", "UN", "UNA", "UNOS", "UNAS"}
LINKERS = {"DE", "DEL", "Y", "E"}

# Abreviaturas frecuentes en los impresos → forma desarrollada
ABBR = {
    "DN": "DON", "DA": "DONA", "DNA": "DONA", "DÑA": "DONA",
    "SR": "SENOR", "SRA": "SENORA", "SRTA": "SENORITA", "STA": "SENORITA",
    "GRAL": "GENERAL", "GRL": "GENERAL", "GNRAL": "GENERAL",
    "DR": "DOCTOR", "DRA": "DOCTORA", "FR": "FRAY", "STO": "SANTO",
    "CAP": "CAPITAN", "TTE": "TENIENTE", "CRIA": "CRIADA",
}

TITLES = {"DON", "DONA", "SENOR", "SENORA", "SENORITA", "SOR", "FRAY", "PADRE", "MADRE", "DOCTOR",
          "DOCTORA", "TIO", "TIA", "NANAY", "TATAY", "MISS", "MISTER", "MR", "MRS", "CAPITAN", "GENERAL",
          "HERMANO", "HERMANA", "SANTO", "SANTA", "SAN", "TENIENTE", "CORONEL", "MAESTRO"}

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
ORD_WORDS = {
    "PRIMER": 1, "PRIMERO": 1, "PRIMERA": 1, "SEGUNDO": 2, "SEGUNDA": 2, "TERCER": 3,
    "TERCERO": 3, "TERCERA": 3, "CUARTO": 4, "CUARTA": 4, "QUINTO": 5, "QUINTA": 5,
    "SEXTO": 6, "SEXTA": 6,
}

GROUP_WORDS = {"TODOS", "TODAS", "CORO", "COROS", "AMBOS", "AMBAS", "LOS DOS", "LAS DOS",
               "VOCES", "UNOS", "OTROS", "VARIOS", "VARIAS", "INVITADOS", "SEGADORES"}

FEMALE_TITLES = {"DONA", "SENORA", "SENORITA", "SOR", "MADRE", "REINA", "PRINCESA", "CONDESA",
                 "MARQUESA", "DUQUESA", "HIJA", "NINA", "TIA", "ABUELA", "CRIADA", "DOCTORA",
                 "VIUDA", "VDA", "LA", "UNA", "MONJA", "HERMANA", "ESPOSA", "MUJER", "MUCHACHA",
                 "SIRVIENTA", "NODRIZA", "AMA", "VIEJA", "JOVEN_F", "SANTA", "VIRGEN", "BEATA"}
MALE_TITLES = {"DON", "SENOR", "PADRE", "FRAY", "REY", "PRINCIPE", "CONDE", "MARQUES", "DUQUE",
               "GENERAL", "CAPITAN", "TENIENTE", "MINISTRO", "CABALLERO", "HIJO", "NINO", "TIO",
               "ABUELO", "CRIADO", "DOCTOR", "EL", "UN", "SACERDOTE", "CURA", "FRAILE", "HERMANO",
               "ESPOSO", "MARIDO", "HOMBRE", "MUCHACHO", "SIRVIENTE", "VIEJO", "SANTO", "ORDENANZA",
               "SOLDADO", "CORONEL", "SARGENTO", "ALCALDE", "GOBERNADOR", "OBISPO", "POETA"}
FEMALE_NAMES = set("""MARIA LUISA ROSA ROSITA CARMEN JUANA LEONOR ADELA TERESA TERESITA ANA ISABEL
INES IMELDA CONSUELO ANGELES PILAR DOLORES LOLA PEPAY NENA NINA BELEN JOSEFA ELENA SOFIA LUCIA
MERCEDES CONCHA CONCEPCION ROSARIO SOLEDAD AMPARO ELVIRA LAURA CLARA JULIA MARTA PAZ LUZ
MARGARITA ENCARNACION TRINIDAD REMEDIOS ASUNCION GLORIA AURORA ESPERANZA EMILIA PURA""".split())
MALE_NAMES = set("""JUAN PEDRO JOSE ENRIQUE MARIO ALBERTO ALBERTING CESAR RAFAEL EDUARDO MANUEL
RAMON LUIS CARLOS ANTONIO FRANCISCO PABLO MIGUEL JORGE FERNANDO ANDRES IGNACIO SEVERINO
ANONG MONOY SANCHEZ FELIPE TOMAS VICENTE RICARDO ALFONSO DIEGO GONZALO ROBERTO JULIO
SANTIAGO JAIME ERNESTO ARTURO GUILLERMO BONIFACIO LEDESMA MARASIGAN KATIGBAK MONTOJO""".split())
FEMALE_PAREN = re.compile(r"\b(hija|madre|esposa|mujer|viuda|t[ií]a|abuela|criada|sirvienta|hermana|novia|joven\s+campesina|señora|señorita|monja|religiosa)\b", re.I)
MALE_PAREN = re.compile(r"\b(hijo|padre|esposo|marido|viudo|t[ií]o|abuelo|criado|sirviente|hermano|novio|poeta|sacerdote|propietario|primo|joven\s+campesino|general|ministro|caballero)\b", re.I)


def strip_accents(s: str) -> str:
    s = s.replace("ñ", "\u0000n").replace("Ñ", "\u0000N")  # proteger Ñ
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return s.replace("\u0000n", "n").replace("\u0000N", "N")


def ascii_fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


# --------------------------------------------------------------- ordinales

_ORD_DIGIT = re.compile(
    r"(?<![A-Za-z0-9])(?P<num>\d{1,2})\s*[.,]?\s*(?P<suf>(?i:er|ro|ra|do|da|o|a)|º|ª|°)?(?![A-Za-zñÑ0-9])")
_ORD_ROMAN = re.compile(
    r"(?<![A-Za-z0-9])(?P<num>I{1,3}|IV|VI{0,3}|IX|X)\s*(?:\.\s*(?P<suf>(?i:er|o|a)|º|ª)|(?P<suf2>[º°ª]))(?![A-Za-zñÑ0-9])")


def extract_ordinals(name: str) -> tuple[str, list[int]]:
    """Devuelve (nombre_sin_ordinal, [ordinales]).

    «1.er Segador» → («Segador», [1]); «CABALLEROS 1º y 2º» → («CABALLEROS y», [1, 2]);
    «I. ER SEGADOR» → («SEGADOR», [1]). Los romanos solo cuentan con sufijo
    ordinal («I.er», «II.º»), para no confundir «V» de «Vda.»."""
    found: list[tuple[int, int]] = []

    def rep_d(m):
        found.append((m.start(), int(m.group("num"))))
        return " "

    def rep_r(m):
        found.append((m.start(), ROMAN[m.group("num").upper()]))
        return " "

    out = _ORD_ROMAN.sub(rep_r, name)
    out = _ORD_DIGIT.sub(rep_d, out)
    nums = [n for _, n in sorted(found)]
    toks = []
    for t in re.split(r"\s+", out):
        u = strip_accents(t).upper().strip(".,:;")
        if u in ORD_WORDS:
            nums.append(ORD_WORDS[u])
            continue
        toks.append(t)
    return re.sub(r"\s+", " ", " ".join(toks)).strip(), nums


def expand_display(name: str) -> str:
    """Desarrolla abreviaturas para un nombre legible: «D.a Teodora» → «Doña Teodora»."""
    s = re.sub(r"\bD\s*\.\s*[aªA]\b\.?|\bDª|\bD\.ª", "Doña", name)
    s = re.sub(r"\bD\s*[.,]\s*(?=[A-ZÁÉÍÓÚ])", "Don ", s)
    s = re.sub(r"\bGral\.?", "General", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip()
    if name.isupper():
        s = s.upper()
    return s


# --------------------------------------------------------------- normalización

def tokens(name: str) -> tuple[list[str], list[int]]:
    """Tokens normalizados (mayúsculas, sin tildes, abreviaturas desarrolladas,
    sin artículos) y ordinales."""
    name = re.sub(r"\(.*?\)", " ", name)
    name = re.sub(r"\[.*?\]", " ", name)
    base, ords = extract_ordinals(name)
    s = strip_accents(base).upper()
    s = s.replace("Ñ", "N")
    # «D.a», «D.ª», «Dª» → DA
    s = re.sub(r"\bD\s*\.?\s*[AªA]\b\.?", "DA ", s)
    raw = re.findall(r"[A-Z0-9]+", s)
    out = []
    for i, t in enumerate(raw):
        if t in ARTICLES:
            continue
        t = ABBR.get(t, t)
        out.append(t)
    return out, ords


def norm_key(name: str) -> str:
    t, o = tokens(name)
    return " ".join(t) + ("#" + ",".join(map(str, o)) if o else "")


def _lev1(a: str, b: str) -> bool:
    """¿distancia de edición ≤ 1? (para errores de OCR en palabras largas)"""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    if len(a) > len(b):
        a, b = b, a
    i = j = diff = 0
    while i < len(a) and j < len(b):
        if a[i] != b[j]:
            diff += 1
            j += 1
            if diff > 1:
                return False
        else:
            i += 1
            j += 1
    return True


def _tok_match(sp: str, ca: str) -> bool:
    if ca.startswith(sp):
        return True
    if len(sp) >= 5 and len(ca) >= 5 and _lev1(sp, ca):
        # no confundir masculino/femenino: SEGADOR ≠ SEGADORA, CRIADO ≠ CRIADA
        if not (sp + "A" == ca or ca + "A" == sp or (sp[:-1] == ca[:-1] and {sp[-1], ca[-1]} == {"A", "O"})):
            return True
    # plurales: CABALLEROS ↔ CABALLERO
    if sp.rstrip("S") == ca.rstrip("S") and len(sp) > 3:
        return True
    return False


def match_score(speaker: str, cand: str) -> float:
    """Puntuación 0..1 de que la forma *speaker* designe al personaje *cand*."""
    st, so = tokens(speaker)
    ct, co = tokens(cand)
    if not st or not ct:
        return 0.0
    if so and co and set(so) != set(co) and not set(so) <= set(co):
        return 0.0
    if so and not co:
        ord_pen = 0.15
    elif co and not so:
        ord_pen = 0.3
    else:
        ord_pen = 0.0
    # comparación compacta (errores de segmentación: «SORI NES» = «SOR INES»)
    cs, cc = "".join(st), "".join(ct)
    if cs == cc:
        return 1.0 - ord_pen
    if len(cs) >= 6 and cc.startswith(cs):
        return 0.85 - ord_pen
    if st[0] in LINKERS:          # «Y EL ORDENANZA» no es un hablante
        return 0.0
    if sum(len(t) for t in st if t not in LINKERS) < 3:   # «en», «EL M»: demasiado poco
        return 0.0
    st_c = [t for t in st if t not in LINKERS]
    ct_c = [t for t in ct if t not in LINKERS]
    # Solo se pueden omitir del nombre completo los tratamientos iniciales
    # («Teodora» = «Doña Teodora»), no palabras con contenido («Plata» ≠ «Marqués de Peña Plata»)
    lead = 0
    while lead < len(ct_c) - 1 and ct_c[lead] in TITLES:
        lead += 1
    if not any(_tok_match(st_c[0], c) for c in ct_c[: lead + 1]) if st_c else True:
        return 0.0
    j = 0
    matched = 0
    for t in st_c:
        while j < len(ct_c) and not _tok_match(t, ct_c[j]):
            j += 1
        if j == len(ct_c):
            return 0.0 if matched == 0 else matched / (len(st_c) + 1) * 0.5
        matched += 1
        j += 1
    full_len = sum(len(t) for t in ct_c)
    exact = sum(t in ct_c for t in st_c) / max(1, len(st_c))
    cov = sum(min(len(t), 6) for t in st_c) / max(1, sum(min(len(t), 6) for t in ct_c))
    return max(0.0, min(1.0, 0.62 + 0.3 * cov + 0.08 * exact) - ord_pen) if full_len else 0.0


# --------------------------------------------------------------- IDs DraCor

def make_id(name: str, ords: Optional[list[int]] = None, taken: Optional[set] = None) -> str:
    """xml:id conforme a ^[a-z]([-_a-z0-9]*[a-z0-9])?$ (reglas DraCor)."""
    base, o = extract_ordinals(expand_display(name))
    ords = ords if ords is not None else o
    s = ascii_fold(base).lower()
    s = re.sub(r"\(.*?\)", " ", s)
    words = [w for w in re.findall(r"[a-z0-9]+", s)]
    if words and words[0] in ("el", "la", "los", "las", "un", "una") and len(words) > 1:
        words = words[1:]
    s = "_".join(words)[:40].strip("_") or "personaje"
    if not s[0].isalpha():
        s = "p_" + s
    if ords:
        s += "_" + "_".join(map(str, ords))
    s = re.sub(r"_+", "_", s).strip("_")
    if taken is not None:
        cand, k = s, 2
        while cand in taken:
            cand = f"{s}_{k}"
            k += 1
        s = cand
        taken.add(s)
    return s


def smart_title(s: str) -> str:
    """«MARIA LUISA» → «María Luisa»; deja intacto lo que ya está en minúsculas."""
    if s.upper() != s:
        return s
    small = {"de", "del", "la", "las", "los", "y", "e", "el"}
    out = []
    for i, w in enumerate(s.lower().split()):
        if (i and w in small) or re.fullmatch(r"(er|o|a|ro|ra)\.?", w):
            out.append(w)
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


# --------------------------------------------------------------- sexo

def guess_sex(name: str, desc: str = "") -> tuple[str, str]:
    """Devuelve (FEMALE|MALE|UNKNOWN, motivo)."""
    toks, _ = tokens(name)
    raw_first = strip_accents(name).upper().split()
    u = set(toks) | {strip_accents(t).upper().strip(".,") for t in raw_first}
    if u & {"TODAS", "AMBAS"}:
        return "FEMALE", "grupo femenino"
    if u & {"TODOS", "CORO", "VOCES", "VOZ", "VARIOS", "INVITADOS", "GENTE", "PUEBLO"}:
        return "UNKNOWN", "grupo"
    if desc:
        f, m = FEMALE_PAREN.search(desc), MALE_PAREN.search(desc)
        if f and not m:
            return "FEMALE", f"descripción: {f.group(0)}"
        if m and not f:
            return "MALE", f"descripción: {m.group(0)}"
    for t in toks:
        if t in FEMALE_TITLES and t not in ("LA", "UNA"):
            return "FEMALE", f"tratamiento: {t.lower()}"
        if t in MALE_TITLES and t not in ("EL", "UN"):
            return "MALE", f"tratamiento: {t.lower()}"
    for t in toks:
        if t in FEMALE_NAMES:
            return "FEMALE", f"nombre: {t.title()}"
        if t in MALE_NAMES:
            return "MALE", f"nombre: {t.title()}"
    first = raw_first[0] if raw_first else ""
    if first in ("LA", "UNA"):
        return "FEMALE", "artículo femenino"
    if first in ("EL", "UN"):
        return "MALE", "artículo masculino"
    # sustantivos de oficio con -ora/-era/-ona → femenino; -or/-ero/-ón → masculino
    for t in toks:
        if re.search(r"(ORA|ERA|ONA|ESA|ISA|INA)$", t) and len(t) > 4:
            return "FEMALE", f"terminación: {t.lower()}"
        if re.search(r"(OR|ERO|ON|ANO|INO|ADO|IDO)$", t) and len(t) > 3:
            return "MALE", f"terminación: {t.lower()}"
    return "UNKNOWN", "sin indicios"


def is_group(name: str) -> bool:
    u = strip_accents(name).upper()
    if any(re.search(rf"\b{g}\b", u) for g in GROUP_WORDS):
        return True
    _, ords = extract_ordinals(name)
    if len(ords) > 1:
        return True
    first = re.findall(r"[A-Z]+", u)
    return bool(first) and first[0] in ("LOS", "LAS", "UNOS", "UNAS", "VARIOS", "VARIAS")


# --------------------------------------------------------------- modelo

@dataclass
class Character:
    id: str
    name: str                    # nombre para persName/name (corto)
    sex: str = "UNKNOWN"
    sex_reason: str = ""
    group: bool = False
    aliases: list[str] = field(default_factory=list)   # formas vistas como hablante
    cast_label: str = ""         # forma en la lista de personajes
    role_desc: str = ""          # descripción («Hija de una rica hacendera»)
    actor: str = ""
    in_cast: bool = False
    speeches: int = 0
    members: list[str] = field(default_factory=list)   # para grupos explícitos («#a #b»)

    def to_dict(self):
        return asdict(self)


def split_cast_entry(text: str) -> tuple[str, str]:
    """«MARIA LUISA (Hija de una rica Hacendera)» → (nombre, descripción).
    También separa «NOMBRE, su criado» o «NOMBRE.— descripción»."""
    t = text.strip().rstrip(".").strip()
    t = re.sub(r"\s*\(\d+\)", "", t).strip()      # llamadas de nota: «Un viejo General (1)»
    # Línea de puntos hasta la edad o el actor: «AMELIA.............. ., 28 años»
    m = re.match(r"^(.*?[^\s.])\s*(?:\.\s*){3,}[\s.,;:]*(.*)$", t)
    if m:
        return m.group(1).strip(" ,.;:-—"), m.group(2).strip(" .,;")
    m = re.match(r"^(.*?)\s*\((.+?)\)?\s*\.?$", t)
    if m and m.group(1):
        return m.group(1).strip(" ,.;:-—"), m.group(2).strip(" .")
    m = re.match(r"^([^,—:]{2,40}?)\s*(?:,|—|:|\.—)\s*(.{3,})$", t)
    if m and not re.match(r"^\d", m.group(2)):
        return m.group(1).strip(), m.group(2).strip()
    # «Un viejo General (1)» → quitar llamadas de nota
    t = re.sub(r"\(\d+\)", "", t).strip()
    return t, ""


def _ocr_ordinal_variants(form: str, ords: list[int]) -> list[str]:
    """«AMIGO 19» / «MOZO 12» → «AMIGO 1º» / «MOZO 1º»; «AMIGO 1 2» → «AMIGO 1º»."""
    out = []
    base, _ = extract_ordinals(form)
    if len(ords) == 1 and ords[0] >= 10 and ords[0] % 10 in (2, 9, 0):
        out.append(f"{base} {ords[0] // 10}º")
    if len(ords) == 2 and ords[1] in (2, 9, 0) and not re.search(r"(?i)\by\b|,", form):
        out.append(f"{base} {ords[0]}º")
    return out


def _compact(name: str) -> str:
    toks, o = tokens(name)
    return "".join(t for t in toks if t not in TITLES) + "".join(map(str, o))


def _gender_pair(a: str, b: str) -> bool:
    if a + "A" == b or b + "A" == a:
        return True
    return len(a) == len(b) and a[:-1] == b[:-1] and {a[-1], b[-1]} == {"A", "O"}


def _ocr_near(form: str, chars: list, speaker_forms: dict, cnt: int, cutoff: float = 0.75, minlen: int = 4):
    """Personaje frecuente del que *form* parece una errata de OCR."""
    import difflib
    fc = _compact(form)
    if len(fc) < minlen:
        return None
    best_c, best_r = None, 0.0
    for c in chars:
        n = sum(speaker_forms.get(a, 0) for a in c.aliases)
        if n < max(5, 3 * cnt):
            continue
        for a in [c.name] + c.aliases:
            ac = _compact(a)
            if len(ac) < minlen:
                continue
            if _gender_pair(fc, ac):
                continue      # JUAN / JUANA, CRIADO / CRIADA: personajes distintos
            r = difflib.SequenceMatcher(None, fc, ac).ratio()
            if r > best_r:
                best_c, best_r = c, r
    return best_c if best_r >= cutoff else None


def resolve_speakers(cast: list[Character], speaker_forms: dict[str, int],
                     threshold: float = 0.72, weak: Optional[set] = None) -> tuple[list[Character], dict[str, list[str]]]:
    """Empareja cada forma de hablante con un personaje del reparto o crea uno
    nuevo. Devuelve (personajes, mapa forma → [ids])."""
    chars = list(cast)
    taken = {c.id for c in chars}
    mapping: dict[str, list[str]] = {}

    def best(form: str) -> tuple[Optional[Character], float]:
        sc = [(match_score(form, c.cast_label or c.name), c) for c in chars]
        sc += [(max([match_score(form, a) for a in c.aliases] or [0]), c) for c in chars]
        sc = [s for s in sc if s[0] > 0]
        if not sc:
            return None, 0.0
        sc.sort(key=lambda x: -x[0])
        return sc[0][1], sc[0][0]

    # «MOZO 12», «MOZO 22», «MOZO 32»: el OCR lee «º» como «2» (o «9»)
    ocr_ord: dict[str, str] = {}
    groups: dict[str, list] = {}
    for form in speaker_forms:
        b0, o0 = extract_ordinals(form)
        if len(o0) == 1 and o0[0] >= 10:
            groups.setdefault(norm_key(b0), []).append((form, o0[0], b0))
    for g in groups.values():
        ends = {n % 10 for _, n, _ in g}
        if len(g) >= 2 and len(ends) == 1 and ends <= {2, 9, 0} and len({n // 10 for _, n, _ in g}) == len(g):
            for form, n, b0 in g:
                ocr_ord[form] = f"{b0} {n // 10}º"

    # Primero las formas más frecuentes (fijan alias para las variantes)
    for form, cnt in sorted(speaker_forms.items(), key=lambda x: -x[1]):
        base, ords = extract_ordinals(form)
        # Hablante colectivo con varios ordinales: «CABALLEROS 1º y 2º»
        if len(ords) > 1 and len(set(ords)) == len(ords) and re.search(r"(?i)\by\b|\be\b|,|&", base):
            stem = re.sub(r"\by\b|\be\b|,", " ", base, flags=re.I).strip()
            ids = []
            for o in ords:
                c, s = best(f"{stem} {o}")
                if c is None or s < threshold:
                    sing = re.sub(r"(?i)es$|s$", "", stem.strip())
                    c, s = best(f"{sing} {o}")
                if c is not None and s >= threshold:
                    ids.append(c.id)
            if len(ids) == len(ords):
                mapping[form] = ids
                continue
        c, s = best(form)
        if (c is None or s < threshold) and ords:
            # Ordinal deformado por el OCR: «AMIGO 19», «MOZO 12» (1º), «AMIGO 1 2» (1º)
            for alt in _ocr_ordinal_variants(form, ords):
                c2, s2 = best(alt)
                if c2 is not None and s2 >= threshold:
                    c, s = c2, s2
                    break
        if c is not None and s >= threshold:
            if form not in c.aliases:
                c.aliases.append(form)
            c.speeches += cnt
            mapping[form] = [c.id]
            continue
        # Hablante colectivo «BLANCA y PLÁCIDO», «ROSY, LULU y MARY»
        parts = [p for p in re.split(r"\s*,\s*|\s+(?:y|e|Y|E)\s+", base) if p.strip()]
        if len(parts) >= 2:
            ids = []
            for p in parts:
                c2, s2 = best(p)
                if c2 is None or s2 < threshold:
                    break
                ids.append(c2.id)
            if len(ids) == len(parts) and len(set(ids)) == len(ids):
                mapping[form] = ids
                continue
        # Variante rara deformada por el OCR de un personaje frecuente: «KARY» → MARY
        is_weak = form in (weak or ())
        if is_weak or cnt <= 2 or cnt * 5 <= max((sum(speaker_forms.get(a, 0) for a in c.aliases) for c in chars), default=0):
            near = _ocr_near(form, chars, speaker_forms, cnt, 0.5 if is_weak else 0.7, 3 if is_weak else 4)
            if near is not None:
                if form not in near.aliases:
                    near.aliases.append(form)
                mapping[form] = [near.id]
                continue
        # Nuevo personaje (no figura en el reparto)
        shown = ocr_ord.get(form, form)
        name = smart_title(expand_display(re.sub(r"[.:]+$", "", shown).strip()))
        nid = make_id(shown, taken=taken)
        sex, why = guess_sex(form)
        nc = Character(nid, name, sex, why, is_group(form), [form], speeches=cnt)
        chars.append(nc)
        mapping[form] = [nid]
    return chars, mapping


def build_cast(entries: list[dict]) -> list[Character]:
    """entries: [{text, group_head?, actor?}] procedentes de las líneas del reparto."""
    out: list[Character] = []
    taken: set[str] = set()
    seen_keys: dict[str, Character] = {}
    for e in entries:
        name, desc = split_cast_entry(e["text"])
        if not name or len(name) > 80:
            continue
        key = norm_key(name)
        if key in seen_keys:      # duplicado (p. ej. errata del OCR)
            continue
        short = smart_title(expand_display(re.sub(r"\s+", " ", name)))
        cid = make_id(name, taken=taken)
        sex, why = guess_sex(name, desc or e.get("group_head", ""))
        c = Character(cid, short, sex, why, is_group(name), [], cast_label=name,
                      role_desc=desc, actor=e.get("actor", ""), in_cast=True)
        if e.get("group_head"):
            c.role_desc = (c.role_desc + "; " if c.role_desc else "") + e["group_head"]
        seen_keys[key] = c
        out.append(c)
    return out
