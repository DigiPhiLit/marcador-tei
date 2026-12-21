"""Pruebas del proceso: python -m pytest -q"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from app.pipeline.analyze import build_characters  # noqa: E402
from app.pipeline.characters import extract_ordinals, guess_sex, make_id, match_score  # noqa: E402
from app.pipeline.classify import classify, is_act, is_scene  # noqa: E402
from app.pipeline.extract import extract  # noqa: E402
from app.pipeline.tei import build_tei  # noqa: E402
from app.pipeline.validate import quick_checks, run_jing, run_schematron  # noqa: E402

OBRA_EN_LINEA = """LA PRUEBA
Comedia en un acto
PERSONAJES
D.A ROSA (madre)
JUAN (su hijo)
I. ER CRIADO
ACTO ÚNICO
ESCENA I.a
Sala modesta. Salen Doña Rosa y Juan.
Doña Rosa. ¿Dónde estabas, hijo? Te he buscado por toda
la casa y no te encontraba.
Juan. (Turbado) En el jardín, madre.
Doña Rosa. No me mientas.
1.er Criado. Señora, la cena está servida.
Juan. Vamos, pues.
Doña Rosa. Vamos.
ESCENA 2.a
Juan solo.
Juan. Ay de mí, qué día.
Doña Rosa. (Dentro) ¡Juan!
TELÓN
"""

OBRA_PROPIA = """FLOR
DRAMATIS PERSONAE:
Sor Inés de Jesús
Sor Imelda
JORNADA PRIMERA
Escena 1
SOR INÉS
En la paz de vuestra celda,
lejos de todo rumor,
apareceis, Sor Imelda,
como una abeja de amor.
SOR IMELDA
Mil gracias, Reverenda Madre. Los leeré esta noche en la celda, despacio, como se
leen las cartas que llegan de muy lejos y que una no quiere que se terminen nunca.
SORI NES
Por nada.
TELON
"""


def pages_from(text: str):
    pages = []
    for i, ch in enumerate(text.split("\f"), 1):
        ls = [t for t in ch.splitlines() if t.strip()]
        width = max(len(t) for t in ls)
        pages.append({"n": i, "role": "obra", "width": width,
                      "lines": [{"text": t, "x0": 0.0, "x1": float(len(t)), "y": float(k)} for k, t in enumerate(ls)]})
    return pages


def test_ordinales_y_ids():
    assert extract_ordinals("1.er Segador") == ("Segador", [1])
    assert extract_ordinals("I. ER SEGADOR") == ("SEGADOR", [1])
    assert extract_ordinals("D.A TEODORA VDA. DE MONREAL")[1] == []   # «V» de «Vda.» no es ordinal
    assert extract_ordinals("CABALLEROS 1º y 2º")[1] == [1, 2]
    assert make_id("D.A TEODORA") == "dona_teodora"
    assert make_id("2.a Segadora") == "segadora_2"


def test_emparejamiento_de_hablantes():
    assert match_score("EL M. DE P. PLATA", "Marqués de Peña Plata") > 0.72
    assert match_score("EL VIEJO GRAL", "Un viejo General") > 0.9
    assert match_score("SORI NES", "Sor Ines de Jesus") > 0.72          # error de OCR
    assert match_score("1.a Segadora", "I. ER SEGADOR") == 0             # género y ordinal
    assert match_score("Plata", "Marqués de Peña Plata") == 0            # no se omiten palabras de contenido
    assert match_score("Y EL ORDENANZA", "El Ordenanza") == 0


def test_sexo():
    assert guess_sex("D.A TEODORA")[0] == "FEMALE"
    assert guess_sex("Sor Imelda")[0] == "FEMALE"
    assert guess_sex("EL ORDENANZA")[0] == "MALE"
    assert guess_sex("TODOS")[0] == "UNKNOWN"


def test_encabezados():
    for t in ("ACTO PRIMERO", "PRIMERA JORNDAD", "JORNADA FINAL", "ACTO ÚNICO"):
        assert is_act(t), t
    for t in ("ESCENA I.a", "ESCENA 11", "Escena 1", "ESCENA ÚLTIMA"):
        assert is_scene(t), t
    assert not is_act("ACTORES")


@pytest.mark.parametrize("texto,esperado", [(OBRA_EN_LINEA, 3), (OBRA_PROPIA, 2)])
def test_obra_completa_valida(texto, esperado):
    lines = classify(pages_from(texto))
    labs = [l["label"] for l in lines]
    assert labs.count("acto") == 1
    chars, cmap = build_characters(lines)
    assert len([c for c in chars if c["speeches"]]) == esperado
    xml = build_tei(lines, chars, cmap, {"title": "Prueba", "authors": [{"forename": "Ana", "surname": "Prueba"}]})
    errs = [m for m in quick_checks(xml) if m["level"] == "error"]
    assert not errs, errs
    rng = run_jing(xml)
    if rng.get("ok") is not None:
        assert rng["ok"], rng["messages"][:5]
    sch = run_schematron(xml)
    if sch.get("ok") is not None:
        assert sch["ok"], sch["messages"][:5]


def test_verso_y_acotacion_interna():
    lines = classify(pages_from(OBRA_PROPIA))
    assert any(l["label"] == "verso" for l in lines)
    lines = classify(pages_from(OBRA_EN_LINEA))
    chars, cmap = build_characters(lines)
    xml = build_tei(lines, chars, cmap, {"title": "Prueba"})
    assert "<stage>(Turbado)</stage>" in xml
    assert 'who="#dona_rosa"' in xml and 'who="#criado_1"' in xml


def test_extraccion_txt(tmp_path):
    f = tmp_path / "obra.txt"
    f.write_text(OBRA_EN_LINEA, encoding="utf-8")
    pages = extract(f)
    assert pages and pages[0].lines[0].text == "LA PRUEBA"


def test_java_extraccion_segura(tmp_path):
    import zipfile
    from app.pipeline.java import _safe_extract
    ok = tmp_path / "jre.zip"
    with zipfile.ZipFile(ok, "w") as z:
        z.writestr("jdk-21-jre/bin/java.exe", "x")
    _safe_extract(ok, tmp_path / "out")
    assert (tmp_path / "out" / "jdk-21-jre" / "bin" / "java.exe").exists()
    bad = tmp_path / "malo.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("../fuera.txt", "x")
    with pytest.raises(RuntimeError):
        _safe_extract(bad, tmp_path / "out2")
