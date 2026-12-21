"""Reglas añadidas en la versión 1.1.0 (python -m pytest -q)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.pipeline.analyze import build_characters  # noqa: E402
from app.pipeline.characters import resolve_speakers, split_cast_entry  # noqa: E402
from app.pipeline.classify import (_is_reply_word, _junk_name, _scene_cast_line, _strip_dash,  # noqa: E402
                                   classify, inline_candidates, is_act, is_cast_header, is_scene,
                                   is_web_noise)
from app.pipeline.extract import word_plausibility  # noqa: E402


def test_encabezados_con_adornos_y_erratas():
    assert is_act("=ACTO UNICO=") and is_scene("=ESCENA PRIMERA=")
    assert is_act("ACTO I,") and is_act("EFUNDO ACTO") and is_scene("ESCENA FIBAL")
    assert is_scene("ESCENA. TERCERA") and is_act("JORNADA SEGUNDA,")
    for no in ("(Aparte)", "cuándo!", "Acto seguido", "ACTORES", "Actos de fe"):
        assert not is_act(no) and not is_scene(no)


def test_ruido_de_paginas_web_impresas():
    for t in ("Accesibilidad", "19/12/26, 1:34", "1/21", "(feebe506-82b1-11df-acc7-002185ce6064.html)",
              "https://www.cervantesvirtual.com/obra-visor/x", "Casandra : drama | Biblioteca Virtual Miguel de Cervantes"):
        assert is_web_noise(t), t
    assert not is_web_noise("ACTORES (ff6aad64-82b1-11df-acc7-002185ce6064_1.html#N_1_)")
    assert is_cast_header("ACTORES (ff6aad64-82b1-11df-acc7-002185ce6064_1.html#N_1_)")
    assert not is_cast_header("personajes (Escena séptima)")


def test_hablantes_con_guion_y_replicas():
    assert _strip_dash("AMELIA. -") == "AMELIA."
    assert _strip_dash("DON MIGUEL, -") == "DON MIGUEL."
    assert ("DON MIGUEL", 14) in [(s, j) for s, j in inline_candidates("DON MIGUEL, - Pues hoy a comer.")]
    assert _is_reply_word("Sí.") and _is_reply_word("No") and not _is_reply_word("Plácido")


def test_personajes_en_escena_y_basura():
    assert _scene_cast_line("DOÑA CONCEPCIÓN y DON JUSTO.")
    assert _scene_cast_line("MATILDE y DON JUSTO. MATILDE, en primer término, se sienta")
    assert not _scene_cast_line("BLANCA y PLÁCIDO.- ¡Hola!")
    assert _junk_name("GORE XSCNORMONCRNSSSCES") and _junk_name("YR") and not _junk_name("Susana")


def test_reparto_con_puntos_edades_y_colectivos():
    assert split_cast_entry("AMELIA.............. ., 28 años") == ("AMELIA", "28 años")
    chars, mp = resolve_speakers([], {"BLANCA": 20, "PLÁCIDO": 30, "BLANCA y PLÁCIDO": 2, "AMIGO 1º": 5, "AMIGO 19": 3})
    ids = {c.id for c in chars}
    assert mp["BLANCA y PLÁCIDO"] == [mp["BLANCA"][0], mp["PLÁCIDO"][0]]
    assert mp["AMIGO 19"] == mp["AMIGO 1º"] and "amigo_19" not in ids


def test_capa_de_texto_defectuosa():
    assert word_plausibility("Te esperábamos. Qué bonita estás") > word_plausibility("Te eeperabaaoB. R03Y Quo toni ta estás•")


def _pages(rows):
    """rows: [(texto, x0, ancho)] en una sola página"""
    lines = [{"text": t, "x0": x, "x1": x + w, "y": 20.0 * i, "size": 10.0} for i, (t, x, w) in enumerate(rows)]
    return [{"n": 1, "role": "obra", "width": 600, "lines": lines}]


def test_relacion_de_personajes_tras_escena_es_acotacion():
    rows = [("ACTO PRIMERO", 250, 100), ("Escena I", 260, 60), ("JUANA y PEDRO.", 220, 120)]
    for k in range(4):
        rows += [("JUANA.- Hola, Pedro, ¿qué tal estás hoy por la mañana?", 60, 450),
                 ("PEDRO.- Muy bien, Juana, gracias por preguntar tan amable.", 60, 450)]
    lines = classify(_pages(rows))
    lab = {l["text"]: l["label"] for l in lines}
    assert lab["JUANA y PEDRO."] == "acotacion"
    chars, _ = build_characters(lines)
    assert sorted(c["id"] for c in chars) == ["juana", "pedro"]
