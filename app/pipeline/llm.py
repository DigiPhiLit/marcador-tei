"""Cliente mínimo para modelos de lenguaje de pesos abiertos servidos en local.

Admite dos tipos de servidor, ambos ejecutables sin conexión:

* ``ollama``  – API nativa de Ollama (``/api/chat``), con salida JSON
  restringida por esquema (``format``).
* ``openai``  – cualquier servidor compatible con la API de OpenAI que corra en
  local: llama.cpp (``llama-server``), LM Studio, vLLM, LocalAI, Jan…

No se usa ningún servicio comercial: la URL por defecto es localhost.
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

import requests


class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, provider: str = "ollama", base_url: str = "http://localhost:11434",
                 model: str = "gemma4:26b", timeout: int = 600, num_ctx: int = 16384, vision: bool = False, **_):
        self.vision = vision
        self.provider = provider
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.num_ctx = num_ctx

    # ------------------------------------------------------------ utilidades
    def list_models(self) -> list[str]:
        try:
            if self.provider == "ollama":
                r = requests.get(self.base_url + "/api/tags", timeout=5)
                r.raise_for_status()
                return sorted(m["name"] for m in r.json().get("models", []))
            r = requests.get(self.base_url + "/v1/models", timeout=5)
            r.raise_for_status()
            return sorted(m["id"] for m in r.json().get("data", []))
        except Exception:
            return []

    def has_model(self, name: str | None = None) -> bool:
        name = name or self.model
        models = self.list_models()
        return name in models or f"{name}:latest" in models or (name.endswith(":latest") and name[:-7] in models)

    def require_model(self):
        """Si el modelo configurado no está descargado, usa el mejor instalado o
        da un error claro (en lugar del 404 de Ollama)."""
        if self.provider != "ollama" or self.has_model():
            return
        models = self.list_models()
        alt = pick_model(models, vision=getattr(self, "vision", False))
        if alt:
            self.model = alt
            return
        raise LLMError(f"El modelo «{self.model}» no está descargado en Ollama y no hay otro instalado. "
                       f"Descárguelo desde Ajustes o con: ollama pull {self.model}")

    def available(self) -> bool:
        try:
            url = self.base_url + ("/api/tags" if self.provider == "ollama" else "/v1/models")
            return requests.get(url, timeout=3).ok
        except Exception:
            return False

    # ------------------------------------------------------------ llamadas
    def chat(self, messages: list[dict], *, schema: Optional[dict] = None,
             images: Optional[list[str]] = None, temperature: float = 0.0) -> str:
        if self.provider == "ollama":
            msgs = [dict(m) for m in messages]
            if images:
                msgs[-1]["images"] = images
            payload: dict[str, Any] = {
                "model": self.model, "messages": msgs, "stream": False,
                "think": False,
                "options": {"temperature": temperature, "num_ctx": self.num_ctx},
            }
            if schema:
                payload["format"] = schema
            r = requests.post(self.base_url + "/api/chat", json=payload, timeout=self.timeout)
            if r.status_code == 400 and "think" in r.text:
                payload.pop("think", None)  # modelos sin modo de razonamiento
                r = requests.post(self.base_url + "/api/chat", json=payload, timeout=self.timeout)
            if not r.ok:
                raise LLMError(f"Ollama respondió {r.status_code}: {r.text[:300]}")
            return r.json()["message"]["content"]

        # Servidor compatible con OpenAI
        msgs = [dict(m) for m in messages]
        if images:
            content = [{"type": "text", "text": msgs[-1]["content"]}]
            content += [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + b}} for b in images]
            msgs[-1]["content"] = content
        payload = {"model": self.model, "messages": msgs, "temperature": temperature}
        if schema:
            payload["response_format"] = {"type": "json_schema",
                                          "json_schema": {"name": "salida", "schema": schema, "strict": True}}
        r = requests.post(self.base_url + "/v1/chat/completions", json=payload, timeout=self.timeout)
        if not r.ok:
            raise LLMError(f"El servidor respondió {r.status_code}: {r.text[:300]}")
        return r.json()["choices"][0]["message"]["content"]

    def chat_json(self, messages: list[dict], schema: dict, retries: int = 2) -> Any:
        last = None
        for _ in range(retries + 1):
            txt = self.chat(messages, schema=schema)
            try:
                return parse_json_loose(txt)
            except ValueError as e:
                last = e
        raise LLMError(f"El modelo no devolvió JSON válido: {last}")


VISION_HINTS = ("vl", "vision", "llava", "minicpm-v", "moondream", "gemma3", "gemma4", "llama4", "mistral-small3")
TEXT_PREF = ("gemma4", "qwen3", "qwen2.5", "gemma3", "mistral", "llama3", "phi4")


def is_vision(name: str) -> bool:
    n = name.lower()
    return any(h in n for h in VISION_HINTS)


def _size(name: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)b\b", name.lower())
    return float(m.group(1)) if m else 0.0


def pick_model(models: list[str], vision: bool = False) -> str | None:
    """Elige el modelo instalado más adecuado (texto o visión)."""
    if not models:
        return None
    cands = [m for m in models if not any(x in m.lower() for x in ("embed", "bge", "minilm"))]
    if vision:
        cands = [m for m in cands if is_vision(m)]
    else:
        # para etiquetar, mejor un modelo de texto puro si lo hay
        text_only = [m for m in cands if not re.search(r"vl|vision|llava|moondream", m.lower())]
        cands = text_only or cands
    if not cands:
        return None
    def score(m):
        fam = next((i for i, f in enumerate(TEXT_PREF) if f in m.lower()), len(TEXT_PREF))
        return (fam, -_size(m))
    return sorted(cands, key=score)[0]


def parse_json_loose(txt: str) -> Any:
    """Extrae el primer objeto JSON de una respuesta (tolerante a ```json …```)."""
    txt = txt.strip()
    txt = re.sub(r"^```(?:json)?|```$", "", txt, flags=re.M).strip()
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", txt, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    raise ValueError(txt[:200])
