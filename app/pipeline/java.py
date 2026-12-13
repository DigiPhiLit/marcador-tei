"""Java para la validación Relax NG (jing).

1. Se busca un Java ya instalado: JAVA_HOME, PATH, la carpeta propia de la
   aplicación y las rutas habituales de Windows y macOS (aunque no estén en el PATH).
2. Si no hay ninguno, se puede instalar un Java *portátil* (Eclipse Temurin 21,
   JRE de código abierto, GPLv2 + Classpath Exception) en ``datos/java/``:
   sin permisos de administrador y sin tocar el sistema. La descarga se hace
   desde la API oficial de Adoptium o, si no responde, desde las versiones
   publicadas en github.com/adoptium/temurin21-binaries, y se comprueba su SHA-256.
"""
from __future__ import annotations

import glob
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from typing import Callable, Optional

_ROOT = Path(__file__).resolve().parent.parent.parent
LOCAL_JAVA = Path(os.environ.get("MARCADOR_JAVA_DIR", _ROOT / "datos" / "java"))
EXE = "java.exe" if sys.platform == "win32" else "java"
_cache: dict = {}


def _candidates() -> list[str]:
    c = []
    local = sorted(glob.glob(str(LOCAL_JAVA / "*" / "bin" / EXE)), reverse=True) + \
        sorted(glob.glob(str(LOCAL_JAVA / "*" / "Contents" / "Home" / "bin" / EXE)), reverse=True)
    if os.environ.get("MARCADOR_SOLO_JAVA_PORTATIL"):   # pruebas o para forzar el Java propio
        return local
    if os.environ.get("JAVA_HOME"):
        c.append(os.path.join(os.environ["JAVA_HOME"], "bin", EXE))
    c += local
    w = shutil.which("java")
    if w:
        c.append(w)
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", ""),
                     os.path.expandvars(r"%LOCALAPPDATA%\Programs")):
            if not base:
                continue
            for pat in (r"Eclipse Adoptium\*\bin", r"Java\*\bin", r"Microsoft\jdk-*\bin", r"Zulu\*\bin",
                        r"Amazon Corretto\*\bin", r"BellSoft\*\bin", r"Common Files\Oracle\Java\javapath"):
                c += sorted(glob.glob(os.path.join(base, pat, EXE)), reverse=True)
    elif sys.platform == "darwin":
        c += sorted(glob.glob("/Library/Java/JavaVirtualMachines/*/Contents/Home/bin/java"), reverse=True)
        c += ["/opt/homebrew/opt/openjdk/bin/java", "/usr/local/opt/openjdk/bin/java"]
    return c


def _works(exe: str) -> Optional[str]:
    try:
        r = subprocess.run([exe, "-version"], capture_output=True, text=True, timeout=20,
                           **({"creationflags": 0x08000000} if sys.platform == "win32" else {}))
        if r.returncode == 0:
            m = re.search(r'version "([^"]+)"', r.stderr + r.stdout)
            return m.group(1) if m else "?"
    except Exception:
        pass
    return None


def find_java(refresh: bool = False) -> Optional[str]:
    if "java" in _cache and not refresh:
        return _cache["java"]
    found = None
    for exe in dict.fromkeys(_candidates()):
        if os.path.isfile(exe) and _works(exe):
            found = exe
            break
    _cache["java"] = found
    return found


def java_info() -> dict:
    exe = find_java()
    return {"ok": bool(exe), "path": exe, "version": _works(exe) if exe else None,
            "local": bool(exe and str(LOCAL_JAVA) in exe)}


# --------------------------------------------------------------- instalación

def _platform() -> tuple[str, str]:
    osn = {"win32": "windows", "darwin": "mac"}.get(sys.platform, "linux")
    m = platform.machine().lower()
    arch = "aarch64" if m in ("arm64", "aarch64") else "x64"
    return osn, arch


def resolve_download() -> dict:
    """{url, name, sha256} del JRE Temurin 21 para este sistema."""
    import requests
    if os.environ.get("MARCADOR_JAVA_URL"):          # réplica institucional o descarga sin conexión
        url = os.environ["MARCADOR_JAVA_URL"]
        return {"url": url, "name": url.rsplit("/", 1)[-1], "sha256": os.environ.get("MARCADOR_JAVA_SHA256")}
    osn, arch = _platform()
    errors = []
    try:
        r = requests.get("https://api.adoptium.net/v3/assets/latest/21/hotspot",
                         params={"architecture": arch, "image_type": "jre", "os": osn, "vendor": "eclipse"}, timeout=20)
        r.raise_for_status()
        pkg = r.json()[0]["binary"]["package"]
        return {"url": pkg["link"], "name": pkg["name"], "sha256": pkg.get("checksum"), "size": pkg.get("size")}
    except Exception as e:
        errors.append(f"Adoptium: {e}")
    try:
        r = requests.get("https://api.github.com/repos/adoptium/temurin21-binaries/releases",
                         params={"per_page": 6}, timeout=20, headers={"Accept": "application/vnd.github+json"})
        r.raise_for_status()
        pat = re.compile(rf"^OpenJDK21U-jre_{arch}_{osn}_hotspot_[\d_.]+\.(zip|tar\.gz)$")
        for rel in r.json():
            if rel.get("prerelease") or rel.get("draft"):
                continue
            assets = {a["name"]: a for a in rel.get("assets", [])}
            for name, a in assets.items():
                if pat.match(name):
                    sha = None
                    if name + ".sha256.txt" in assets:
                        t = requests.get(assets[name + ".sha256.txt"]["browser_download_url"], timeout=20).text
                        sha = t.split()[0] if t else None
                    return {"url": a["browser_download_url"], "name": name, "sha256": sha, "size": a.get("size")}
        errors.append("GitHub: no se encontró un JRE para este sistema")
    except Exception as e:
        errors.append(f"GitHub: {e}")
    raise RuntimeError("No se pudo localizar la descarga de Java (" + "; ".join(errors) + ")")


def _safe_extract(archive: Path, dest: Path):
    dest = dest.resolve()
    if archive.name.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            for n in z.namelist():
                if not (dest / n).resolve().is_relative_to(dest):
                    raise RuntimeError("Archivo comprimido no seguro")
            z.extractall(dest)
    else:
        with tarfile.open(archive) as t:
            for m in t.getmembers():
                if not (dest / m.name).resolve().is_relative_to(dest) or m.islnk() and not (dest / m.linkname).resolve().is_relative_to(dest):
                    raise RuntimeError("Archivo comprimido no seguro")
            if hasattr(tarfile, "data_filter"):
                t.extractall(dest, filter="tar")
            else:
                t.extractall(dest)


def install_java(progress: Optional[Callable[[int, int, str], None]] = None, info: Optional[dict] = None) -> str:
    """Descarga, verifica e instala un JRE portátil en datos/java/. Devuelve la ruta de java."""
    import requests
    info = info or resolve_download()
    LOCAL_JAVA.mkdir(parents=True, exist_ok=True)
    archive = LOCAL_JAVA / (info["name"] + ".part")
    h = hashlib.sha256()
    with requests.get(info["url"], stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length") or info.get("size") or 0)
        done = 0
        with archive.open("wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total, "Descargando Java (Temurin 21)")
    if info.get("sha256") and h.hexdigest() != info["sha256"].lower():
        archive.unlink(missing_ok=True)
        raise RuntimeError("La suma SHA-256 de la descarga no coincide: se ha descartado")
    final = LOCAL_JAVA / info["name"]
    archive.replace(final)
    if progress:
        progress(1, 1, "Descomprimiendo…")
    tmp = LOCAL_JAVA / "_extraer"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    try:
        _safe_extract(final, tmp)
        for d in tmp.iterdir():
            target = LOCAL_JAVA / d.name
            shutil.rmtree(target, ignore_errors=True)
            shutil.move(str(d), str(target))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        final.unlink(missing_ok=True)
    exe = find_java(refresh=True)
    if not exe or str(LOCAL_JAVA) not in exe and not _works(exe):
        raise RuntimeError("Java se ha descargado pero no se puede ejecutar")
    return exe
