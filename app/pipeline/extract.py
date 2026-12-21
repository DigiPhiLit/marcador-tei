"""Extracción de texto de las fuentes (PDF, imágenes, TXT).

Cada página se convierte en una lista de líneas con geometría (x0, x1, y)
y, si el PDF tiene capa de texto, información tipográfica (tamaño, cursiva,
negrita). Si la página no tiene capa de texto o su calidad es mala, se
recurre al OCR (Tesseract o un modelo de visión abierto vía Ollama).
"""
from __future__ import annotations

import io
import re
import statistics
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable, Optional

from PIL import Image, ImageOps

try:  # PyMuPDF
    import pymupdf as fitz
except ImportError:  # versiones antiguas
    import fitz  # type: ignore

from . import ocr as ocr_mod

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
TEXT_EXT = {".txt", ".md"}


@dataclass
class Line:
    text: str
    page: int
    x0: float = 0.0
    x1: float = 0.0
    y: float = 0.0
    size: float = 0.0
    bold: bool = False
    italic: bool = False

    def to_dict(self):
        return asdict(self)


@dataclass
class Page:
    n: int                      # número de página (1-based, físico)
    method: str = "text"        # text | ocr | ocr-vlm | txt
    quality: float = 1.0        # 0..1 calidad estimada del texto
    width: float = 0.0
    lines: list[Line] = field(default_factory=list)
    has_text_layer: bool = False
    note: str = ""

    def to_dict(self):
        d = asdict(self)
        return d


# ---------------------------------------------------------------- calidad

_WORD = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+")
_COMMON = set("""de la que el en y a los se del las un por con no una su para es al lo
como más mas pero sus le ya o este sí si porque esta entre cuando muy sin sobre también
me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso ante
ellos e esto mí antes algunos qué unos yo otro otras otra él tanto esa estos mucho quienes
nada muchos cual poco ella estar estas algunas algo nosotros mi mis tú te ti tu tus ellas
os ha he has hemos han soy eres es somos son era fue sea señor señora don doña acto escena""".split())


def text_quality(text: str) -> float:
    """Estimación barata de la calidad de un texto (0 = basura, 1 = limpio).

    Combina: proporción de caracteres alfabéticos, longitud media de palabra,
    proporción de 'palabras' de una letra y presencia de palabras funcionales
    del español (aproximación a un modelo de lengua)."""
    t = text.strip()
    if len(t) < 20:
        return 0.0 if not t else 0.3
    words = _WORD.findall(t)
    if not words:
        return 0.0
    alpha = sum(c.isalpha() for c in t) / max(1, sum(not c.isspace() for c in t))
    single = sum(len(w) == 1 and w.lower() not in ("a", "y", "e", "o", "u") for w in words) / len(words)
    common = sum(w.lower() in _COMMON for w in words) / len(words)
    avg = statistics.mean(len(w) for w in words)
    s = 0.0
    s += min(alpha / 0.85, 1.0) * 0.35
    s += (1 - min(single / 0.25, 1.0)) * 0.25
    s += min(common / 0.25, 1.0) * 0.25
    s += (0.15 if 3.0 <= avg <= 9 else 0.0)
    return round(max(0.0, min(1.0, s)), 3)


_TOKEN_OK = re.compile(r"^[¡¿(«\"“'—–-]*(?:[A-ZÁÉÍÓÚÜÑ]?[a-záéíóúüñ]+|[A-ZÁÉÍÓÚÜÑ]{2,}|[aeoyuAEOYU]|\d{1,4})"
                       r"(?:-[a-záéíóúüñ]+)?[.,;:!?»\"”')…—–-]*$")


def word_plausibility(text: str) -> float:
    """Proporción de palabras bien formadas (sin mezclas de mayúsculas, dígitos o
    símbolos dentro de la palabra, con alguna vocal): distingue una capa de OCR
    antigua y defectuosa («Te eeperabaaoB. R03Y») de un texto limpio."""
    toks = text.split()
    if not toks:
        return 0.0
    ok = 0
    for w in toks:
        if _TOKEN_OK.match(w) and (re.search(r"[aeiouyáéíóúü\d]", w, re.I)) and not re.search(r"(.)\1\1", w):
            ok += 1
    return ok / len(toks)


# ---------------------------------------------------------------- PDF

def _pdf_text_lines(page, pno: int) -> list[Line]:
    d = page.get_text("dict")
    out: list[Line] = []
    for b in d.get("blocks", []):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            spans = [s for s in ln.get("spans", []) if s.get("text", "").strip()]
            if not spans:
                continue
            text = "".join(s["text"] for s in ln["spans"]).strip()
            text = re.sub(r"\s+", " ", text)
            if not text:
                continue
            x0 = min(s["bbox"][0] for s in spans)
            x1 = max(s["bbox"][2] for s in spans)
            y = min(s["bbox"][1] for s in spans)
            chars = sum(len(s["text"]) for s in spans) or 1
            size = sum(s["size"] * len(s["text"]) for s in spans) / chars
            italic = sum(len(s["text"]) for s in spans if s["flags"] & 2) / chars > 0.6
            bold = sum(len(s["text"]) for s in spans if s["flags"] & 16) / chars > 0.6
            out.append(Line(text, pno, round(x0, 1), round(x1, 1), round(y, 1), round(size, 1), bold, italic))
    # Se respeta el orden de bloques de PyMuPDF (orden del flujo de contenido),
    # que en las capas OCR de las bibliotecas digitales sigue las columnas.
    # Solo se reordena si el orden original es claramente caótico.
    if _chaotic(out):
        out = _column_sort(out, float(page.rect.width))
    return out


def _chaotic(lines: list[Line]) -> bool:
    """¿El orden del flujo salta arriba y abajo de forma incoherente?"""
    if len(lines) < 6:
        return False
    back = sum(1 for a, b in zip(lines, lines[1:]) if b.y < a.y - 30 and abs(b.x0 - a.x0) < 40)
    return back > len(lines) * 0.25


def _column_sort(lines: list[Line], width: float) -> list[Line]:
    """Ordena por columnas (izquierda → derecha) y dentro de cada una por y."""
    mid = width / 2
    left = [l for l in lines if l.x1 <= mid + 10]
    right = [l for l in lines if l.x0 >= mid - 10]
    if len(left) > 3 and len(right) > 3 and len(left) + len(right) >= len(lines) * 0.8:
        rest = [l for l in lines if l not in left and l not in right]
        return sorted(rest + left, key=lambda l: l.y) + sorted(right, key=lambda l: l.y)
    return sorted(lines, key=lambda l: (round(l.y / 3), l.x0))


def render_page_image(pdf_path: Path, pno: int, dpi: int = 300, gray: bool = True) -> Image.Image:
    doc = fitz.open(str(pdf_path))
    page = doc[pno - 1]
    pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY if gray else fitz.csRGB)
    return Image.open(io.BytesIO(pix.tobytes("png")))


def save_thumbnail(src: Path, pno: int, out: Path, dpi: int = 140):
    if src.suffix.lower() == ".pdf":
        img = render_page_image(src, pno, dpi=dpi, gray=False)
    else:
        img = Image.open(src)
        img.thumbnail((1400, 2000))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, "JPEG", quality=82)


def extract(
    src: Path,
    *,
    force_ocr: bool = False,
    ocr_engine: str = "tesseract",
    ocr_lang: str = "spa",
    min_quality: float = 0.55,
    dpi: int = 300,
    vlm: Optional[dict] = None,
    progress: Optional[Callable[[int, int, str], None]] = None,
    thumbs_dir: Optional[Path] = None,
    pages_subset: Optional[list[int]] = None,
) -> list[Page]:
    """Extrae todas las páginas de *src*. Devuelve una lista de Page."""
    ext = src.suffix.lower()
    pages: list[Page] = []

    if ext in TEXT_EXT:
        raw = src.read_text(encoding="utf-8", errors="replace")
        chunks = re.split(r"\f", raw)  # salto de página opcional
        for i, ch in enumerate(chunks, 1):
            lines = [Line(t.strip(), i) for t in ch.splitlines() if t.strip()]
            # Sin geometría: usamos longitud en caracteres como 'anchura'
            for l in lines:
                l.x1 = float(len(l.text))
            pages.append(Page(i, "txt", text_quality(ch), float(max((len(l.text) for l in lines), default=0)), lines, True))
        return pages

    if ext in IMAGE_EXT:
        img = Image.open(src)
        if progress:
            progress(0, 1, "OCR de la imagen")
        try:
            pg = _ocr_page(img, 1, ocr_engine, ocr_lang, vlm)
        except Exception as e:
            pg = Page(1, "ocr", 0.0, float(img.width), [], note=f"OCR no disponible: {e}")
        if thumbs_dir:
            save_thumbnail(src, 1, thumbs_dir / "p0001.jpg")
        return [pg]

    if ext != ".pdf":
        raise ValueError(f"Formato no admitido: {ext}")

    doc = fitz.open(str(src))
    total = doc.page_count
    for i in range(total):
        pno = i + 1
        if pages_subset and pno not in pages_subset:
            continue
        if progress:
            progress(i, total, f"Página {pno} de {total}")
        page = doc[i]
        if thumbs_dir:
            try:
                save_thumbnail(src, pno, thumbs_dir / f"p{pno:04d}.jpg")
            except Exception:
                pass
        lines = _pdf_text_lines(page, pno)
        text = "\n".join(l.text for l in lines)
        q = text_quality(text)
        has_layer = bool(text.strip())
        if not force_ocr and has_layer and q >= min_quality:
            pg = Page(pno, "text", q, float(page.rect.width), lines, True)
        else:
            img = render_page_image(src, pno, dpi=dpi)
            try:
                pg = _ocr_page(img, pno, ocr_engine, ocr_lang, vlm)
            except Exception as e:  # el fallo de una página no detiene la obra
                pg = Page(pno, "text" if has_layer else "ocr", q, float(page.rect.width), lines, has_layer,
                          note=f"OCR no disponible: {e}")
                pages.append(pg)
                continue
            pg.has_text_layer = has_layer
            # Si el OCR es peor que la capa existente, nos quedamos con la capa
            if has_layer and not force_ocr and q >= pg.quality:
                pg = Page(pno, "text", q, float(page.rect.width), lines, True,
                          note="capa de texto conservada (el OCR no mejoraba)")
            elif has_layer:
                pg.note = f"capa de texto descartada (calidad {q:.2f})"
        pages.append(pg)
    if not force_ocr and ocr_engine == "tesseract" and not pages_subset:
        _recheck_text_layer(src, pages, ocr_lang, dpi, progress)
    if progress:
        progress(total, total, "Extracción terminada")
    return pages


def _recheck_text_layer(src: Path, pages: list[Page], lang: str, dpi: int, progress=None,
                        margin: float = 0.05):
    """Muchas capas de texto de las bibliotecas digitales son OCR antiguos que
    pasan el control de calidad pero tienen muchas palabras deformadas. Se
    hace OCR de tres páginas de muestra; si Tesseract da un texto claramente
    más limpio, se repite el OCR de toda la obra y en cada página se conserva
    la versión más limpia."""
    layer = [p for p in pages if p.method == "text" and len(p.lines) >= 8]
    if len(layer) < 3:
        return
    mid = sorted(layer, key=lambda p: -sum(len(l.text) for l in p.lines))[:max(3, len(layer) // 3)]
    sample = sorted(mid, key=lambda p: p.n)
    sample = [sample[0], sample[len(sample) // 2], sample[-1]]
    gains = []
    cache = {}
    for p in sample:
        try:
            o = _ocr_page(render_page_image(src, p.n, dpi=dpi), p.n, "tesseract", lang, None)
        except Exception:
            return
        cache[p.n] = o
        a = word_plausibility(" ".join(l.text for l in p.lines))
        b = word_plausibility(" ".join(l.text for l in o.lines))
        gains.append(b - a)
    if statistics.mean(gains) < margin:
        return
    for k, p in enumerate(pages):
        if p.method != "text":
            continue
        if progress:
            progress(k, len(pages), f"OCR de comprobación: página {p.n}")
        try:
            o = cache.get(p.n) or _ocr_page(render_page_image(src, p.n, dpi=dpi), p.n, "tesseract", lang, None)
        except Exception:
            continue
        if word_plausibility(" ".join(l.text for l in o.lines)) > word_plausibility(" ".join(l.text for l in p.lines)):
            o.has_text_layer = True
            o.note = "capa de texto sustituida por OCR (más palabras bien formadas)"
            pages[k] = o


def _ocr_page(img: Image.Image, pno: int, engine: str, lang: str, vlm: Optional[dict]) -> Page:
    img = ImageOps.autocontrast(img.convert("L"))
    if engine == "ollama" and vlm:
        lines_txt = ocr_mod.ocr_vlm(img, **vlm)
        lines = [Line(t, pno, 0.0, float(len(t)), float(k)) for k, t in enumerate(lines_txt) if t.strip()]
        width = float(max((len(t) for t in lines_txt), default=0))
        txt = "\n".join(lines_txt)
        return Page(pno, "ocr-vlm", text_quality(txt), width, lines)
    rows = ocr_mod.ocr_tesseract(img, lang=lang)
    lines = [Line(r["text"], pno, r["x0"], r["x1"], r["y"], r["h"]) for r in rows]
    txt = "\n".join(r["text"] for r in rows)
    return Page(pno, "ocr", text_quality(txt), float(img.width), lines)
