"""Motores de OCR abiertos.

* Tesseract (Apache 2.0) mediante pytesseract: rápido, en CPU, con cajas
  por línea, que luego sirven para distinguir verso y prosa.
* Un modelo de visión de pesos abiertos servido localmente por Ollama
  (p. ej. gemma4, qwen2.5vl, granite3.2-vision). Más lento, pero suele
  leer mejor impresos degradados o mecanoscritos.
"""
from __future__ import annotations

import base64
import io
import shutil

from PIL import Image


import os
import re
import subprocess
import sys
import threading
from pathlib import Path

# Carpeta propia de idiomas (escribible sin permisos de administrador).
# Si el Tesseract del sistema no trae un idioma (p. ej. el instalador de Windows
# sin «spa»), la aplicación lo descarga aquí desde el repositorio oficial
# github.com/tesseract-ocr/tessdata y apunta TESSDATA_PREFIX a esta carpeta.
_ROOT = Path(__file__).resolve().parent.parent.parent
LOCAL_TESSDATA = Path(os.environ.get("MARCADOR_TESSDATA", _ROOT / "datos" / "tessdata"))
TESSDATA_URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata/main/{lang}.traineddata"
_lock = threading.Lock()

WINDOWS_PATHS = [r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                 r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                 os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
                 "/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"]


class OCRError(RuntimeError):
    pass


def tesseract_cmd() -> str | None:
    """Ruta del ejecutable (también si no está en el PATH, como pasa en Windows)."""
    exe = os.environ.get("TESSERACT_CMD") or shutil.which("tesseract")
    if not exe:
        exe = next((p for p in WINDOWS_PATHS if os.path.isfile(p)), None)
    if exe:
        try:
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = exe
        except Exception:
            pass
    return exe


def tesseract_available() -> bool:
    return tesseract_cmd() is not None


def system_tessdata() -> tuple[Path | None, list[str]]:
    """Carpeta tessdata del sistema e idiomas instalados en ella."""
    exe = tesseract_cmd()
    if not exe:
        return None, []
    env = {k: v for k, v in os.environ.items() if k != "TESSDATA_PREFIX"}
    try:
        out = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=20, env=env,
                             **({"creationflags": 0x08000000} if sys.platform == "win32" else {}))
    except Exception:
        return None, []
    txt = out.stdout + out.stderr
    m = re.search(r'languages in "(.+?)"', txt)
    folder = Path(m.group(1)) if m else None
    langs = [l.strip() for l in txt.splitlines()[1:] if re.fullmatch(r"[A-Za-z_]+", l.strip())]
    return folder, langs


def local_langs() -> list[str]:
    return sorted(p.stem for p in LOCAL_TESSDATA.glob("*.traineddata")) if LOCAL_TESSDATA.exists() else []


def tesseract_langs() -> list[str]:
    return sorted(set(system_tessdata()[1]) | set(local_langs()))


def download_lang(lang: str, progress=None) -> Path:
    """Descarga un modelo de idioma oficial a la carpeta propia."""
    import requests
    if not re.fullmatch(r"[A-Za-z_]{3,20}", lang):
        raise OCRError(f"Idioma no válido: {lang}")
    LOCAL_TESSDATA.mkdir(parents=True, exist_ok=True)
    dest = LOCAL_TESSDATA / f"{lang}.traineddata"
    tmp = dest.with_suffix(".part")
    url = TESSDATA_URL.format(lang=lang)
    try:
        with requests.get(url, stream=True, timeout=60) as r:
            if r.status_code == 404:
                raise OCRError(f"No existe el idioma «{lang}» en el repositorio de Tesseract")
            r.raise_for_status()
            total = int(r.headers.get("content-length") or 0)
            done = 0
            with tmp.open("wb") as f:
                for chunk in r.iter_content(1 << 16):
                    f.write(chunk)
                    done += len(chunk)
                    if progress and total:
                        progress(done, total, f"Descargando el idioma «{lang}» de Tesseract")
        tmp.replace(dest)
    except OCRError:
        raise
    except Exception as e:
        tmp.unlink(missing_ok=True)
        raise OCRError(f"No se pudo descargar el idioma «{lang}» de Tesseract ({e}). "
                       f"Descárguelo a mano desde {url} y cópielo en {LOCAL_TESSDATA}") from e
    return dest


def ensure_langs(lang: str, download: bool = True, progress=None) -> str:
    """Garantiza que Tesseract puede usar *lang* («spa», «spa+tgl»…).

    Si todos los idiomas están en el sistema, no se toca nada. Si falta alguno,
    se descarga a la carpeta propia, se copian allí los del sistema que hagan
    falta y se fija TESSDATA_PREFIX hacia ella. Devuelve un mensaje para el registro."""
    if not tesseract_available():
        raise OCRError("Tesseract no está instalado (ver README, §Instalación).")
    wanted = [l for l in lang.split("+") if l]
    with _lock:
        folder, sys_langs = system_tessdata()
        if all(l in sys_langs for l in wanted):
            os.environ.pop("TESSDATA_PREFIX", None) if os.environ.get("TESSDATA_PREFIX") == str(LOCAL_TESSDATA) else None
            return ""
        msgs = []
        have = set(local_langs())
        for l in wanted:
            if l in have:
                continue
            if l in sys_langs and folder and (folder / f"{l}.traineddata").exists():
                LOCAL_TESSDATA.mkdir(parents=True, exist_ok=True)
                shutil.copy(folder / f"{l}.traineddata", LOCAL_TESSDATA / f"{l}.traineddata")
            elif download:
                download_lang(l, progress)
                msgs.append(f"descargado el idioma «{l}» de Tesseract")
            else:
                raise OCRError(f"Tesseract no tiene el idioma «{l}».")
        # osd ayuda a la segmentación; se copia si existe
        if folder and (folder / "osd.traineddata").exists() and not (LOCAL_TESSDATA / "osd.traineddata").exists():
            shutil.copy(folder / "osd.traineddata", LOCAL_TESSDATA / "osd.traineddata")
        os.environ["TESSDATA_PREFIX"] = str(LOCAL_TESSDATA)
        return "; ".join(msgs)


def ocr_tesseract(img: Image.Image, lang: str = "spa", psm: int = 3) -> list[dict]:
    """Devuelve las líneas reconocidas con su caja: [{text,x0,x1,y,h}]."""
    import pytesseract
    from pytesseract import Output

    tesseract_cmd()
    try:
        data = pytesseract.image_to_data(img, lang=lang, config=f"--psm {psm}", output_type=Output.DICT)
    except pytesseract.TesseractError as e:
        if "traineddata" in str(e) or "load any languages" in str(e):
            ensure_langs(lang)            # descarga el idioma que falta y reintenta
            try:
                data = pytesseract.image_to_data(img, lang=lang, config=f"--psm {psm}", output_type=Output.DICT)
            except pytesseract.TesseractError as e2:
                raise OCRError(f"Tesseract sigue sin cargar «{lang}» (TESSDATA_PREFIX={os.environ.get('TESSDATA_PREFIX')}; "
                               f"en esa carpeta hay: {', '.join(local_langs()) or 'nada'}). Detalle: {e2}") from e2
        else:
            raise OCRError(f"Tesseract: {e}") from e
    rows: dict[tuple, dict] = {}
    n = len(data["text"])
    for i in range(n):
        word = (data["text"][i] or "").strip()
        conf = float(data["conf"][i]) if str(data["conf"][i]) not in ("", "-1") else -1
        if not word or conf < 0:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
        r = rows.setdefault(key, {"words": [], "x0": x, "x1": x + w, "y": y, "h": h})
        r["words"].append(word)
        r["x0"] = min(r["x0"], x)
        r["x1"] = max(r["x1"], x + w)
        r["y"] = min(r["y"], y)
        r["h"] = max(r["h"], h)
    out = []
    # Orden de Tesseract (bloque, párrafo, línea): respeta columnas
    for _, r in sorted(rows.items(), key=lambda kv: kv[0]):
        out.append({"text": " ".join(r["words"]), "x0": float(r["x0"]), "x1": float(r["x1"]),
                    "y": float(r["y"]), "h": float(r["h"])})
    return out


VLM_PROMPT = (
    "Transcribe exactamente el texto de esta página de una obra de teatro impresa. "
    "Respeta los saltos de línea del original, la ortografía y la puntuación de la época; "
    "no corrijas, no resumas, no traduzcas y no añadas comentarios. "
    "Si una palabra es ilegible escribe [ilegible]. Devuelve solo el texto."
)


def ocr_vlm(img: Image.Image, base_url: str = "http://localhost:11434", model: str = "gemma4:e4b",
            provider: str = "ollama", timeout: int = 600, **_) -> list[str]:
    """OCR con un modelo de visión abierto servido en local."""
    from .llm import LLMClient

    buf = io.BytesIO()
    im = img.convert("RGB")
    im.thumbnail((1600, 2200))
    im.save(buf, "PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    client = LLMClient(provider=provider, base_url=base_url, model=model, timeout=timeout, vision=True)
    client.require_model()
    text = client.chat([{"role": "user", "content": VLM_PROMPT}], images=[b64], temperature=0.0)
    return [t.rstrip() for t in text.splitlines()]
