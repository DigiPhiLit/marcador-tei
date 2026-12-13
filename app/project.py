"""Persistencia de proyectos (una carpeta por obra) y trabajos en segundo plano."""
from __future__ import annotations

import json
import shutil
import threading
import time
import traceback
import uuid
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(__import__("os").environ.get("MARCADOR_DATOS", ROOT / "datos" / "proyectos"))
DATA.mkdir(parents=True, exist_ok=True)

_locks: dict[str, threading.Lock] = {}
_jobs: dict[str, dict] = {}


def new_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]


def pdir(pid: str) -> Path:
    p = (DATA / pid).resolve()
    if DATA.resolve() not in p.parents:
        raise ValueError("id no válido")
    return p


def lock(pid: str) -> threading.Lock:
    return _locks.setdefault(pid, threading.Lock())


def load(pid: str) -> dict:
    f = pdir(pid) / "proyecto.json"
    if not f.exists():
        raise FileNotFoundError(pid)
    return json.loads(f.read_text(encoding="utf-8"))


def save(state: dict):
    state["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    d = pdir(state["id"])
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "proyecto.json.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    tmp.replace(d / "proyecto.json")


def list_all() -> list[dict]:
    out = []
    for d in sorted(DATA.iterdir(), reverse=True):
        f = d / "proyecto.json"
        if f.exists():
            try:
                s = json.loads(f.read_text(encoding="utf-8"))
                out.append({k: s.get(k) for k in ("id", "name", "source", "created", "updated", "status")}
                           | {"pages": len(s.get("pages", [])), "title": s.get("meta", {}).get("title", "")})
            except Exception:
                pass
    return out


def delete(pid: str):
    shutil.rmtree(pdir(pid), ignore_errors=True)


def job_status(pid: str) -> dict:
    return _jobs.get(pid, {"running": False})


def run_job(pid: str, name: str, fn: Callable[[dict, Callable], None]):
    """Ejecuta fn(state, progress) en un hilo; el estado se guarda al final."""
    if _jobs.get(pid, {}).get("running"):
        raise RuntimeError("Ya hay un proceso en marcha para esta obra")
    job = {"running": True, "name": name, "done": 0, "total": 0, "message": "Iniciando…",
           "error": None, "started": time.time()}
    _jobs[pid] = job

    def progress(done, total, msg):
        job.update(done=done, total=total, message=msg)

    def target():
        try:
            with lock(pid):
                state = load(pid)
                fn(state, progress)
                save(state)
            job["message"] = "Terminado"
        except Exception as e:  # el error se muestra en la interfaz
            job["error"] = f"{type(e).__name__}: {e}"
            job["trace"] = traceback.format_exc()[-2000:]
        finally:
            job["running"] = False
            job["finished"] = time.time()

    threading.Thread(target=target, daemon=True).start()
    return job
