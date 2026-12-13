"""python -m app  → arranca el servidor local y abre el navegador.

Si en el puerto ya hay otro Marcador en marcha (por ejemplo, la versión
anterior que quedó abierta), se le pide que se cierre; si no responde a esa
petición, se usa el siguiente puerto libre y se avisa. Así nunca se queda el
navegador hablando con un servidor antiguo.
"""
import argparse
import json
import socket
import sys
import threading
import time
import urllib.request
import webbrowser

import uvicorn


def port_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if sys.platform != "win32":   # como uvicorn: ignora conexiones en TIME_WAIT
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def other_marcador(host: str, port: int):
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/api/sistema", timeout=3) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def ask_shutdown(host: str, port: int) -> bool:
    try:
        req = urllib.request.Request(f"http://{host}:{port}/api/apagar", data=b"{}", method="POST",
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=3).read()
    except Exception:
        return False
    for _ in range(20):
        time.sleep(0.25)
        if port_free(host, port):
            return True
    return False


def main():
    from app.main import VERSION
    ap = argparse.ArgumentParser(description="Marcador TEI-DraCor (servidor local)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--sin-navegador", action="store_true", help="no abrir el navegador")
    a = ap.parse_args()
    port = a.port
    if not port_free(a.host, port):
        other = other_marcador(a.host, port)
        if other is not None:
            v = other.get("version", "?")
            print(f"  Ya hay un Marcador TEI (versión {v}) en el puerto {port}: se le pide que se cierre…")
            if ask_shutdown(a.host, port):
                print("  Cerrado.")
            else:
                print(f"  ATENCIÓN: la versión {v} sigue abierta en el puerto {port}. Cierre su ventana.")
        if not port_free(a.host, port):
            for p in range(port + 1, port + 20):
                if port_free(a.host, p):
                    print(f"  El puerto {port} está ocupado: se usará el {p}.")
                    port = p
                    break
    url = f"http://{a.host}:{port}"
    print(f"\n  Marcador TEI-DraCor {VERSION} en {url}  (Ctrl+C o cerrar esta ventana para salir)\n")
    if not a.sin_navegador:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run("app.main:app", host=a.host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
