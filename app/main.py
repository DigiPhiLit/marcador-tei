"""Marcador TEI-DraCor · servidor web local (FastAPI).

Arranque:  python -m app   (o ./iniciar.sh)  →  http://127.0.0.1:8000
"""
from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from typing import Any, Optional

from fastapi import Body, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from . import project as P
from .pipeline import analyze as A
from .pipeline import extract as X
from .pipeline import ocr as O
from .pipeline import validate as V
from .pipeline.classify import LABELS, TEI_OF, classify
from .pipeline.llm import LLMClient, pick_model, is_vision
from .pipeline.tei import DEFAULT_META, GENRES, LICENCES, build_tei

VERSION = "1.0.4"
HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"

app = FastAPI(title="Marcador TEI-DraCor", version=VERSION, docs_url="/api/docs")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def no_cache(request, call_next):
    """Evita que el navegador conserve una interfaz de una versión anterior."""
    resp = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/") and not request.url.path.endswith(".png"):
        resp.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resp


@app.post("/api/apagar")
def apagar(request: Request):
    """Permite que una versión nueva cierre a esta al arrancar (solo desde este ordenador)."""
    if request.client and request.client.host not in ("127.0.0.1", "::1", "localhost"):
        raise HTTPException(403)
    import threading
    threading.Timer(0.3, lambda: os._exit(0)).start()
    return {"ok": True}

DEFAULT_SETTINGS = {
    "ocr_engine": "tesseract",        # tesseract | ollama
    "ocr_lang": "spa",
    "force_ocr": False,
    "min_quality": 0.55,
    "dpi": 300,
    "mode": "reglas",                 # reglas | hibrido | ia
    "form": "auto",                   # auto | prosa | verso
    "llm": {"provider": "ollama", "base_url": os.environ.get("OLLAMA_HOST", "http://localhost:11434"),
            "model": os.environ.get("MARCADOR_MODELO", "gemma4:26b"), "num_ctx": 16384},
    "vlm_model": os.environ.get("MARCADOR_MODELO_VISION", "gemma4:e4b"),
}

SOURCE_PRESETS = [
    {"id": "upd", "name": "University of the Philippines Diliman · Digital Archives", "url": "https://repository.mainlib.upd.edu.ph/"},
    {"id": "ust", "name": "University of Santo Tomas · Miguel de Benavides Library", "url": "https://library.ust.edu.ph/"},
    {"id": "fhl", "name": "Filipinas Heritage Library", "url": "https://www.filipinaslibrary.org.ph/"},
    {"id": "umich", "name": "University of Michigan Library · Digital Collections", "url": "https://quod.lib.umich.edu/"},
    {"id": "loc", "name": "Library of Congress · Digital Collections", "url": "https://www.loc.gov/collections/"},
    {"id": "ia", "name": "Internet Archive", "url": "https://archive.org/"},
    {"id": "hathi", "name": "HathiTrust Digital Library", "url": "https://www.hathitrust.org/"},
    {"id": "gallica", "name": "Gallica · Bibliothèque nationale de France", "url": "https://gallica.bnf.fr/"},
    {"id": "europeana", "name": "Europeana", "url": "https://www.europeana.eu/"},
    {"id": "bvph", "name": "Biblioteca Virtual de Prensa Histórica", "url": "https://prensahistorica.mcu.es/"},
    {"id": "bvpb", "name": "Biblioteca Virtual del Patrimonio Bibliográfico", "url": "https://bvpb.mcu.es/"},
    {"id": "bdpr", "name": "Biblioteca Digital Puertorriqueña", "url": "https://bibliotecadigital.uprrp.edu/"},
    {"id": "dloc", "name": "Digital Library of the Caribbean", "url": "https://dloc.com/"},
    {"id": "bne2", "name": "BNE Digital", "url": "https://bnedigital.bne.es/"},
    {"id": "google", "name": "Google Books", "url": "https://books.google.com/"},
    {"id": "bvmc", "name": "Biblioteca Virtual Miguel de Cervantes", "url": "https://www.cervantesvirtual.com/"},
    {"id": "nlp", "name": "National Library of the Philippines (Biblioteca Nacional de Filipinas)", "url": "https://nlpdl.nlp.gov.ph/"},
    {"id": "nla", "name": "National Library of Australia", "url": "https://catalogue.nla.gov.au/"},
    {"id": "bne", "name": "Biblioteca Nacional de España (Biblioteca Digital Hispánica)", "url": "https://bdh.bne.es/"},
    {"id": "gutenberg", "name": "Project Gutenberg", "url": "https://www.gutenberg.org/"},
]


# ------------------------------------------------------------------ páginas

@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC / "index.html").read_text(encoding="utf-8")


@app.get("/creditos", response_class=HTMLResponse)
def creditos():
    return (STATIC / "creditos.html").read_text(encoding="utf-8")


# ------------------------------------------------------------------ sistema

@app.get("/api/sistema")
def sistema(base_url: Optional[str] = None, provider: str = "ollama"):
    llm = DEFAULT_SETTINGS["llm"] | ({"base_url": base_url} if base_url else {}) | {"provider": provider}
    client = LLMClient(**llm)
    schema_v = (HERE / "schema" / "VERSION").read_text().strip() if (HERE / "schema" / "VERSION").exists() else ""
    models = client.list_models()
    return {
        "version": VERSION,
        "tesseract": O.tesseract_available(),
        "tesseract_langs": O.tesseract_langs(),
        "tessdata_local": str(O.LOCAL_TESSDATA),
        "llm_suggest": pick_model(models), "vlm_suggest": pick_model(models, vision=True),
        "vlm_models": [m for m in models if is_vision(m)],
        "java": V.java_available(),
        "java_path": __import__("app.pipeline.java", fromlist=["find_java"]).find_java(),
        "saxon": V.saxon_available(),
        "llm_ok": client.available(),
        "llm_models": models,
        "schema_version": schema_v,
        "labels": LABELS,
        "tei_of": TEI_OF,
        "defaults": DEFAULT_SETTINGS,
        "genres": {k: v[0] for k, v in GENRES.items()},
        "licences": list(LICENCES),
        "sources": SOURCE_PRESETS,
        "meta_defaults": DEFAULT_META,
    }


# ------------------------------------------------------------------ proyectos

@app.get("/api/proyectos")
def proyectos():
    return P.list_all()


def _public(state: dict) -> dict:
    s = dict(state)
    s["job"] = P.job_status(state["id"])
    return s


@app.post("/api/proyectos")
async def crear(fichero: UploadFile = File(...), ajustes: str = Form("{}")):
    try:
        settings = DEFAULT_SETTINGS | json.loads(ajustes or "{}")
    except json.JSONDecodeError:
        raise HTTPException(400, "Ajustes no válidos")
    name = Path(fichero.filename or "obra").name
    ext = Path(name).suffix.lower()
    if ext not in {".pdf", ".txt", ".md"} | X.IMAGE_EXT:
        raise HTTPException(400, f"Formato no admitido: {ext}. Use PDF, TXT o una imagen.")
    pid = P.new_id()
    d = P.pdir(pid)
    d.mkdir(parents=True)
    src = d / ("fuente" + ext)
    with src.open("wb") as f:
        shutil.copyfileobj(fichero.file, f)
    state = {"id": pid, "name": Path(name).stem, "source": name, "source_file": src.name,
             "created": __import__("time").strftime("%Y-%m-%d %H:%M:%S"), "status": "extrayendo",
             "settings": settings, "pages": [], "lines": [], "characters": [], "speaker_map": {},
             "meta": dict(DEFAULT_META), "log": [], "tei": None, "tei_manual": False}
    P.save(state)
    P.run_job(pid, "extraccion", _job_extract)
    return {"id": pid}


def _vlm_cfg(settings: dict) -> dict:
    llm = settings.get("llm", {})
    return {"base_url": llm.get("base_url"), "provider": llm.get("provider", "ollama"),
            "model": llm.get("vlm_model") or settings.get("vlm_model") or DEFAULT_SETTINGS["vlm_model"]}


def _job_extract(state: dict, progress):
    s = state["settings"]
    d = P.pdir(state["id"])
    if s.get("ocr_engine", "tesseract") == "tesseract":
        try:
            msg = O.ensure_langs(s.get("ocr_lang", "spa"), progress=progress)
            if msg:
                state["log"].append("Tesseract: " + msg + ".")
        except Exception as e:
            state["log"].append(f"AVISO OCR: {e} Se usará solo la capa de texto del PDF.")
    pages = X.extract(d / state["source_file"], force_ocr=s.get("force_ocr", False),
                      ocr_engine=s.get("ocr_engine", "tesseract"), ocr_lang=s.get("ocr_lang", "spa"),
                      min_quality=float(s.get("min_quality", 0.55)), dpi=int(s.get("dpi", 300)),
                      vlm=_vlm_cfg(s), progress=progress, thumbs_dir=d / "paginas")
    state["pages"] = [p.to_dict() | {"role": "obra"} for p in pages]
    _suggest_roles(state)
    guess = A.guess_metadata(state["pages"])
    m = state["meta"]
    for k in ("title", "subtitle", "original_date", "date_print", "original_place", "original_publisher"):
        if guess.get(k) and not m.get(k):
            m[k] = guess[k]
    if guess.get("author") and not any(a.get("name") or a.get("surname") for a in m.get("authors", [])):
        parts = guess["author"].split()
        k = 1
        while k < len(parts) - 1 and re.fullmatch(r"[A-ZÁÉÍÓÚ]\.", parts[k]):
            k += 1  # iniciales: «Rosa L.»
        m["authors"] = [{"forename": " ".join(parts[:k]), "surname": " ".join(parts[k:]), "name": guess["author"], "wikidata": ""}]
    state["log"].append(f"Extracción: {len(pages)} páginas "
                        f"({sum(p.method.startswith('ocr') for p in pages)} con OCR).")
    fails = [p.n for p in pages if p.note.startswith("OCR no disponible")]
    if fails:
        state["log"].append(f"AVISO: no se pudo hacer OCR en {len(fails)} páginas ({', '.join(map(str, fails[:12]))}"
                            f"{'…' if len(fails) > 12 else ''}): {pages[[p.n for p in pages].index(fails[0])].note}")
    progress(1, 1, "Analizando estructura…")
    mode = s.get("mode", "reglas")
    try:
        _analyze(state, mode, progress)
    except Exception as e:
        if mode == "reglas":
            raise
        state["log"].append(f"AVISO IA: {e} Se ha hecho el análisis solo con reglas.")
        _analyze(state, "reglas", progress)
    state["status"] = "analizado"


def _suggest_roles(state: dict):
    """Sugerencias de función de cada página (se pueden cambiar en «Páginas»):
    sin texto útil → excluir; tras el «TELÓN»/«FIN» final → apéndices (back)."""
    from .pipeline.classify import END_RE, is_act, is_scene
    pages = state["pages"]
    for p in pages:
        txt = " ".join(l["text"] for l in p["lines"])
        if not txt.strip() or p["quality"] < 0.25:
            p["role"] = "excluir"
    n = len(pages)
    # Fin de la obra: el primer «TELÓN»/«FIN» posterior al último acto o escena
    last_head = max((i for i, p in enumerate(pages) for l in p["lines"]
                     if is_act(l["text"]) or is_scene(l["text"])), default=None)
    last_end = None
    if last_head is not None:
        for i in range(last_head, n):
            if any(END_RE.match(l["text"].strip()) and len(l["text"].strip()) < 20 for l in pages[i]["lines"]):
                last_end = i
                break
    if last_end is not None and last_end >= n * 0.5:
        for p in pages[last_end + 1:]:
            if p["role"] == "obra":
                p["role"] = "back" if p["quality"] >= 0.6 else "excluir"


def _analyze(state: dict, mode: str, progress, keep_user: bool = True):
    s = state["settings"]
    old = {l["id"]: l for l in state.get("lines", []) if l.get("source") == "usuario"} if keep_user else {}
    lines = classify(state["pages"], form=s.get("form", "auto"))
    for l in lines:
        if l["id"] in old and old[l["id"]]["text"] == l["text"]:
            l.update({k: old[l["id"]][k] for k in ("label", "spk", "split", "source", "conf") if k in old[l["id"]]})
    chars, cmap = A.build_characters(lines)
    note = "Método: reglas."
    if mode in ("hibrido", "ia"):
        stats = A.llm_review(lines, s["llm"], chars, mode=mode, progress=progress)
        state["log"].append(f"Revisión IA ({stats['modelo']}): {stats['cambios']} cambios en "
                            f"{stats['tramos']} tramos; {stats['errores']} errores.")
        chars, cmap = A.build_characters(lines)
        try:
            A.llm_characters(chars, s["llm"])
        except Exception as e:
            state["log"].append(f"IA personajes: {e}")
        note = f"Método: reglas + revisión con {stats['modelo']} (local, pesos abiertos)."
    state["lines"] = lines
    state["characters"] = chars
    state["speaker_map"] = cmap
    state["method_note"] = note
    state["tei"] = None
    state["tei_manual"] = False


@app.get("/api/proyectos/{pid}")
def obtener(pid: str):
    try:
        return _public(P.load(pid))
    except FileNotFoundError:
        raise HTTPException(404, "No existe")


@app.delete("/api/proyectos/{pid}")
def borrar(pid: str):
    P.delete(pid)
    return {"ok": True}


@app.get("/api/proyectos/{pid}/trabajo")
def trabajo(pid: str):
    return P.job_status(pid)


@app.get("/api/proyectos/{pid}/pagina/{n}.jpg")
def miniatura(pid: str, n: int):
    f = P.pdir(pid) / "paginas" / f"p{n:04d}.jpg"
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f, media_type="image/jpeg", headers={"Cache-Control": "max-age=3600"})


@app.get("/api/proyectos/{pid}/fuente")
def fuente(pid: str):
    s = P.load(pid)
    return FileResponse(P.pdir(pid) / s["source_file"], filename=s["source"])


def _mutate(pid: str, fn):
    with P.lock(pid):
        s = P.load(pid)
        out = fn(s)
        P.save(s)
    return out if out is not None else _public(s)


@app.patch("/api/proyectos/{pid}/ajustes")
def ajustes(pid: str, body: dict = Body(...)):
    def f(s):
        for k, v in body.items():
            if k == "llm":
                s["settings"]["llm"] = s["settings"].get("llm", {}) | v
            else:
                s["settings"][k] = v
    return _mutate(pid, f)


@app.patch("/api/proyectos/{pid}/paginas")
def paginas(pid: str, body: dict = Body(...)):
    """{ "3": {"role": "excluir"}, "5": {"text": "…texto corregido…"} }"""
    def f(s):
        by = {str(p["n"]): p for p in s["pages"]}
        for n, ch in body.items():
            p = by.get(str(n))
            if not p:
                continue
            if "role" in ch and ch["role"] in ("obra", "front", "back", "excluir"):
                p["role"] = ch["role"]
            if "text" in ch:
                old = p["lines"]
                new = [t for t in ch["text"].splitlines() if t.strip()]
                width = max((len(t) for t in new), default=1)
                lines = []
                for i, t in enumerate(new):
                    o = old[i] if i < len(old) and old[i]["text"] == t else None
                    lines.append(o or {"text": t.strip(), "page": p["n"], "x0": 0.0, "x1": float(len(t)) / width * (p.get("width") or width),
                                       "y": float(i), "size": 0.0, "bold": False, "italic": False})
                p["lines"] = lines
                p["edited"] = True
        s["status"] = "paginas-editadas"
    return _mutate(pid, f)


@app.post("/api/proyectos/{pid}/ocr/{n}")
def reocr(pid: str, n: int, body: dict = Body(default={})):
    def f(s):
        src = P.pdir(pid) / s["source_file"]
        engine = body.get("engine", "tesseract")
        lang = body.get("lang") or s["settings"].get("ocr_lang", "spa")
        if src.suffix.lower() == ".pdf":
            img = X.render_page_image(src, n, dpi=int(s["settings"].get("dpi", 300)))
        else:
            from PIL import Image
            img = Image.open(src)
        pg = X._ocr_page(img, n, engine, lang, _vlm_cfg(s["settings"]))
        for i, p in enumerate(s["pages"]):
            if p["n"] == n:
                s["pages"][i] = pg.to_dict() | {"role": p.get("role", "obra")}
        s["log"].append(f"Página {n}: OCR repetido con {engine}.")
    return _mutate(pid, f)


@app.post("/api/proyectos/{pid}/analizar")
def analizar(pid: str, body: dict = Body(default={})):
    mode = body.get("mode", "reglas")
    keep = body.get("keep_user", True)
    if body.get("settings"):
        _mutate(pid, lambda s: s["settings"].update(body["settings"]) or None)

    def job(state, progress):
        progress(0, 1, "Clasificando líneas…")
        _analyze(state, mode, progress, keep_user=keep)
        state["status"] = "analizado"
    try:
        P.run_job(pid, "analisis", job)
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return {"ok": True}


@app.patch("/api/proyectos/{pid}/lineas")
def lineas(pid: str, body: list = Body(...)):
    """[{id, label?, spk?, split?, text?}] — correcciones manuales."""
    def f(s):
        by = {l["id"]: l for l in s["lines"]}
        for ch in body:
            l = by.get(ch.get("id"))
            if not l:
                continue
            for k in ("label", "text"):
                if k in ch:
                    l[k] = ch[k]
            if l["label"] == "personaje":
                spk = ch.get("spk", l.get("spk"))
                if spk is None or not l["text"].startswith(spk.rstrip(".")):
                    spk = None
                if not spk:
                    m = re.match(r"^(.{1,48}?)[.:]\s+(?=\S)", l["text"])
                    spk = m.group(1) if m else l["text"].strip()
                l["spk"] = spk.strip()
                if len(l["spk"]) < len(l["text"].strip()):
                    rest = l["text"][len(l["spk"]):]
                    mm = re.match(r"^\s*[.:]?\s*[—–-]?\s*", rest)
                    l["split"] = len(l["spk"]) + (mm.end() if mm else 0)
                    if l["split"] >= len(l["text"]):
                        l.pop("split")
                else:
                    l.pop("split", None)
            else:
                l.pop("spk", None)
                l.pop("split", None)
            l["source"] = "usuario"
            l["conf"] = 1.0
        s["tei"] = None
        s["tei_manual"] = False
        return {"ok": True, "n": len(body)}
    return _mutate(pid, f)


@app.post("/api/proyectos/{pid}/personajes/recalcular")
def recalcular(pid: str, body: dict = Body(default={})):
    def f(s):
        prev = None if body.get("desde_cero") else s.get("characters")
        s["characters"], s["speaker_map"] = A.build_characters(s["lines"], prev, s.get("speaker_map"))
        s["tei"] = None
    return _mutate(pid, f)


@app.put("/api/proyectos/{pid}/personajes")
def personajes(pid: str, body: dict = Body(...)):
    """{characters:[…], speaker_map:{forma:[ids]}} desde la tabla editable."""
    def f(s):
        chars = body.get("characters", [])
        ids = [c["id"] for c in chars]
        bad = [i for i in ids if not re.match(r"^[a-z]([-_a-z0-9]*[a-z0-9])?$", i)]
        if bad:
            raise HTTPException(400, f"Identificadores no válidos para DraCor: {', '.join(bad)}")
        if len(set(ids)) != len(ids):
            raise HTTPException(400, "Hay identificadores repetidos")
        s["characters"] = chars
        smap = body.get("speaker_map", s.get("speaker_map", {}))
        s["speaker_map"] = {k: [i for i in v if i in ids] for k, v in smap.items()}
        s["tei"] = None
    return _mutate(pid, f)


@app.post("/api/proyectos/{pid}/personajes/ia")
def personajes_ia(pid: str):
    def f(s):
        n = A.llm_characters(s["characters"], s["settings"]["llm"])
        s["log"].append(f"IA: sexo revisado en {n} personajes.")
    return _mutate(pid, f)


@app.put("/api/proyectos/{pid}/metadatos")
def metadatos(pid: str, body: dict = Body(...)):
    def f(s):
        s["meta"] = DEFAULT_META | s.get("meta", {}) | body
        s["tei"] = None
    return _mutate(pid, f)


def _build(s: dict) -> str:
    return build_tei(s["lines"], s["characters"], s.get("speaker_map", {}), s.get("meta", {}),
                     s.get("method_note", ""))


@app.post("/api/proyectos/{pid}/tei")
def generar_tei(pid: str, body: dict = Body(default={})):
    def f(s):
        if body.get("regenerar") or not s.get("tei") or not s.get("tei_manual"):
            s["tei"] = _build(s)
            s["tei_manual"] = False
        res = V.validate(s["tei"], rng=body.get("rng", True), sch=body.get("sch", True))
        try:
            st = V.stats(s["tei"])
        except Exception:
            st = {}
        s["validation"] = res
        s["status"] = "tei"
        return {"xml": s["tei"], "validation": res, "stats": st, "manual": s.get("tei_manual", False)}
    return _mutate(pid, f)


@app.put("/api/proyectos/{pid}/tei")
def guardar_tei(pid: str, body: dict = Body(...)):
    def f(s):
        s["tei"] = body["xml"]
        s["tei_manual"] = True
        res = V.validate(s["tei"])
        s["validation"] = res
        try:
            st = V.stats(s["tei"])
        except Exception:
            st = {}
        return {"xml": s["tei"], "validation": res, "stats": st, "manual": True}
    return _mutate(pid, f)


def _fname(s: dict, ext: str) -> str:
    base = s.get("meta", {}).get("play_id") or s["name"]
    t = s.get("meta", {}).get("title") or s["name"]
    slug = re.sub(r"[^a-z0-9]+", "-", A.make_id(t).replace("_", "-")).strip("-")[:40]
    return f"{base}-{slug}{ext}"


@app.get("/api/proyectos/{pid}/tei.xml")
def descargar_tei(pid: str):
    s = P.load(pid)
    xml = s.get("tei") or _build(s)
    return Response(xml, media_type="application/xml",
                    headers={"Content-Disposition": f'attachment; filename="{_fname(s, ".xml")}"'})


@app.get("/api/proyectos/{pid}/texto.txt")
def descargar_texto(pid: str):
    s = P.load(pid)
    out = []
    for p in s["pages"]:
        out.append(f"\f[p. {p['n']}]" if out else f"[p. {p['n']}]")
        out.extend(l["text"] for l in p["lines"])
    return PlainTextResponse("\n".join(out), headers={"Content-Disposition": f'attachment; filename="{_fname(s, ".txt")}"'})


@app.get("/api/proyectos/{pid}/proyecto.json")
def exportar(pid: str):
    s = P.load(pid)
    return Response(json.dumps(s, ensure_ascii=False, indent=1), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{_fname(s, ".marcador.json")}"'})


@app.post("/api/importar")
async def importar(fichero: UploadFile = File(...)):
    try:
        s = json.loads((await fichero.read()).decode("utf-8"))
        assert "lines" in s and "pages" in s
    except Exception:
        raise HTTPException(400, "No es un proyecto exportado por esta aplicación")
    s["id"] = P.new_id()
    s["source_file"] = s.get("source_file") or "fuente.txt"
    P.save(s)
    return {"id": s["id"]}


@app.post("/api/llm/probar")
def probar_llm(body: dict = Body(...)):
    c = LLMClient(**(DEFAULT_SETTINGS["llm"] | body))
    if not c.available():
        return {"ok": False, "error": f"Sin respuesta en {c.base_url}. ¿Está Ollama en marcha?"}
    pedido = c.model
    try:
        c.require_model()
        t = c.chat([{"role": "user", "content": "Responde solo con la palabra: listo"}])
        aviso = f"«{pedido}» no está descargado: se usará «{c.model}»." if c.model != pedido else ""
        return {"ok": True, "respuesta": t.strip()[:80], "modelo": c.model, "aviso": aviso, "modelos": c.list_models()}
    except Exception as e:
        return {"ok": False, "error": str(e), "modelos": c.list_models()}


_pull = {"running": False}


@app.post("/api/llm/descargar")
def descargar_modelo(body: dict = Body(...)):
    """Descarga un modelo en Ollama (/api/pull) en segundo plano."""
    import threading
    import requests
    model = (body.get("model") or "").strip()
    base = (body.get("base_url") or DEFAULT_SETTINGS["llm"]["base_url"]).rstrip("/")
    if not re.fullmatch(r"[\w./:-]{2,80}", model):
        raise HTTPException(400, "Nombre de modelo no válido")
    if _pull.get("running"):
        raise HTTPException(409, "Ya se está descargando un modelo")
    _pull.clear()
    _pull.update(running=True, model=model, status="iniciando", done=0, total=0, error=None)

    def run():
        try:
            with requests.post(base + "/api/pull", json={"model": model, "stream": True}, stream=True, timeout=None) as r:
                if not r.ok:
                    raise RuntimeError(r.text[:300])
                for line in r.iter_lines():
                    if not line:
                        continue
                    ev = json.loads(line)
                    if ev.get("error"):
                        raise RuntimeError(ev["error"])
                    _pull.update(status=ev.get("status", ""), done=ev.get("completed", _pull["done"]),
                                 total=ev.get("total", _pull["total"]))
            _pull["status"] = "terminado"
        except Exception as e:
            _pull["error"] = str(e)
        finally:
            _pull["running"] = False
    threading.Thread(target=run, daemon=True).start()
    return {"ok": True}


@app.get("/api/llm/descarga")
def estado_descarga():
    return _pull


_java_job = {"running": False}


@app.get("/api/java")
def java_estado():
    from .pipeline.java import java_info
    return java_info() | {"job": _java_job}


@app.post("/api/java/instalar")
def java_instalar():
    """Instala un Java portátil (Temurin 21) en datos/java/ para validar con jing."""
    import threading
    from .pipeline import java as J
    if _java_job.get("running"):
        raise HTTPException(409, "Ya se está instalando Java")
    _java_job.clear()
    _java_job.update(running=True, done=0, total=0, message="Buscando la versión adecuada…", error=None)

    def run():
        try:
            exe = J.install_java(progress=lambda d, t, m: _java_job.update(done=d, total=t, message=m))
            _java_job.update(message="Instalado", path=exe)
        except Exception as e:
            _java_job["error"] = str(e)
        finally:
            _java_job["running"] = False
    threading.Thread(target=run, daemon=True).start()
    return {"ok": True}


@app.post("/api/tesseract/idioma")
def idioma_tesseract(body: dict = Body(...)):
    try:
        msg = O.ensure_langs(body.get("lang", "spa"))
        return {"ok": True, "msg": msg or "ya estaba instalado", "langs": O.tesseract_langs()}
    except Exception as e:
        raise HTTPException(400, str(e))


@app.exception_handler(Exception)
async def errores(request, exc):
    return JSONResponse({"detail": f"{type(exc).__name__}: {exc}"}, status_code=500)

