"""Reglas y cambios de la versión 1.2.0 (python -m pytest -q)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.pipeline import analyze  # noqa: E402
from app.pipeline.analyze import _speaker_prefix, build_characters, sanitize_speakers  # noqa: E402
from app.pipeline.classify import (PAGENUM_RE, classify, has_letters, honorific_speaker,  # noqa: E402
                                   strip_web_fragments)


def test_hablante_con_tratamiento_al_principio_de_linea():
    assert honorific_speaker("D. RAFAEL. ¡Niña!") == ("D. RAFAEL", 11)
    assert honorific_speaker("D. RAFAEL, ¡Qué tontas!")[0] == "D. RAFAEL"
    assert honorific_speaker("D. RAFAEL.. Tanto como morirse, no")[0] == "D. RAFAEL"
    assert honorific_speaker("DOÑA CONCEPCIÓN.- Que entre.")[0] == "DOÑA CONCEPCIÓN"
    assert honorific_speaker("Don Rafael: Ya voy.")[0] == "Don Rafael"
    assert honorific_speaker("D. RAFAEL, i Que tontas!")[0] == "D. RAFAEL"       # ¡ leído como «i»
    # no: sigue en minúscula (relación de personajes en escena) o mención en el parlamento
    assert honorific_speaker("DOÑA CONCEPCIÓN, asomada a la galería") is None
    assert honorific_speaker("ya se lo dije a D. Rafael. Mañana") is None


def test_ruido_etapa_cero():
    assert strip_web_fragments("Retírate... Escena II (ff4f1496-82b1-11df-acc7-002185ce6064_1.html)") == "Retírate... Escena II"
    assert strip_web_fragments("ACTORES (ff6aad64-82b1-11df-acc7-002185ce6064_1.html#N_1_)") == "ACTORES"
    for n in ("41", "-41-", "[41]", "— 41 —", "Pág. 41", "p. 41"):
        assert PAGENUM_RE.match(n), n
    for n in ("19/12/26, 1:29", "-41-", "8/67", "***"):
        assert not has_letters(n), n
    assert has_letters("Ana")


def test_hablante_sin_letras_no_es_personaje():
    lines = [{"label": "personaje", "text": "19/12/26, 1:29", "spk": "19/12/26, 1:29", "conf": 0.75},
             {"label": "personaje", "text": "-41- Y entonces", "spk": "-41-", "split": 5, "conf": 0.75}]
    sanitize_speakers(lines)
    assert lines[0]["label"] == "ruido" and lines[1]["label"] == "texto"


def test_el_modelo_solo_marca_el_prefijo():
    chars = {"Don Lorenzo": {"name": "Don Lorenzo", "aliases": ["DON LORENZO"]}}
    assert _speaker_prefix("DON LORENZO.- ¡Lorenzo Tristán!", "Don Lorenzo", chars)[0] == "DON LORENZO"
    # la línea es diálogo: no empieza por un nombre conocido → se rechaza
    assert _speaker_prefix("día. Se marchó antes de que yo me levantase.", "Don Lorenzo", chars) is None
    assert _speaker_prefix("LORENZO por la galería.) ¡Mi querido don Lorenzo!", "Don Lorenzo", chars) is None


def test_el_modelo_no_cambia_el_ruido_ni_inventa_personajes(monkeypatch):
    class Fake:
        model = "falso"

        def __init__(self, **kw):
            pass

        def available(self):
            return True

        def require_model(self):
            pass

        def chat_json(self, msgs, schema):
            assert schema["properties"]["lineas"]["items"]["properties"]["hablante"]["enum"][0] == "Ana"
            return {"lineas": [{"n": 0, "etiqueta": "personaje", "hablante": "Ana"},
                               {"n": 1, "etiqueta": "personaje", "hablante": "Ana"},
                               {"n": 2, "etiqueta": "personaje", "hablante": "Ana"}]}

    monkeypatch.setattr(analyze, "LLMClient", Fake)
    lines = [{"label": "ruido", "text": "19/12/26, 1:29", "conf": 0.95, "noise": True, "source": "reglas"},
             {"label": "texto", "text": "y entonces le dije que no", "conf": 0.5, "source": "reglas"},
             {"label": "texto", "text": "ANA. ¡Qué tarde!", "conf": 0.5, "source": "reglas"}]
    analyze.llm_review(lines, {}, [{"name": "Ana", "aliases": ["ANA"]}], mode="ia")
    assert lines[0]["label"] == "ruido"
    assert lines[1]["label"] == "texto"
    assert lines[2]["label"] == "personaje" and lines[2]["spk"] == "ANA" and lines[2]["split"]


def _page(rows):
    lines = [{"text": t, "x0": x, "x1": x + w, "y": 20.0 * i, "size": 10.0} for i, (t, x, w) in enumerate(rows)]
    return [{"n": 1, "role": "obra", "width": 600, "lines": lines}]


def test_reparto_partido_tras_el_acto():
    rows = [("PERSONAJES", 40, 100), ("ACTORES", 40, 80), ("MATILDE.", 40, 60), ("SRTA. GUERRERO.", 40, 100),
            ("ACTO PRIMERO", 250, 100), ("Una sala lujosa con muchas puertas y ventanas al jardín, de día.", 40, 450),
            ("ENRIQUETA.", 40, 70), ("VALDIVIA.", 40, 60), ("DON JUSTO.", 40, 70), ("SR. CALVO.", 40, 70),
            ("FERNANDO.", 40, 70), ("SRA. DÍAZ.", 40, 70), ("Escena I", 260, 60)]
    for _ in range(4):
        rows += [("MATILDE.- Hola, Enriqueta, ¿qué tal estás hoy por la mañana?", 60, 450),
                 ("ENRIQUETA.- Muy bien, Matilde, gracias por preguntar tan amable.", 60, 450)]
    lines = classify(_page(rows))
    lab = {l["text"]: l["label"] for l in lines}
    assert lab["MATILDE."] == "reparto" and lab["SRTA. GUERRERO."] == "actor"
    assert lab["ENRIQUETA."] == "reparto" and lab["VALDIVIA."] == "actor" and lab["SRA. DÍAZ."] == "actor"
    chars, _ = build_characters(lines)
    assert {c["id"] for c in chars} >= {"matilde", "enriqueta"} and not any("valdivia" in c["id"] for c in chars)
