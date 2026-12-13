"""Validación del TEI generado.

1. Buena formación (lxml).
2. Relax NG de DraCor con *jing* (requiere Java; jing.jar va incluido).
   libxml2 no es capaz de compilar este esquema en un tiempo razonable.
3. Schematron de DraCor (reglas XPath 2) compilado a XSLT con los estilos
   ISO de referencia y ejecutado con SaxonC-HE (paquete pip, sin Java).
4. Comprobaciones propias rápidas (por si faltan 2 o 3).

El esquema se compiló desde el ODD oficial (github.com/dracor-org/dracor-schema);
``scripts/actualizar_esquema.py`` permite actualizarlo.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from lxml import etree

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schema"
RNG = SCHEMA_DIR / "dracor.rng"
SCH = SCHEMA_DIR / "dracor.sch"
SCH_XSL = SCHEMA_DIR / "dracor-schematron.xsl"
JING = SCHEMA_DIR / "jing.jar"
TEI = "{http://www.tei-c.org/ns/1.0}"
XMLID = "{http://www.w3.org/XML/1998/namespace}id"


def java_available() -> bool:
    from .java import find_java
    return find_java() is not None


def saxon_available() -> bool:
    try:
        import saxonche  # noqa
        return True
    except Exception:
        return False


def compile_schematron(force: bool = False) -> Path:
    """dracor.sch → dracor-schematron.xsl (una sola vez)."""
    if SCH_XSL.exists() and not force and SCH_XSL.stat().st_mtime >= SCH.stat().st_mtime:
        return SCH_XSL
    import lxml.isoschematron as iso
    sk = Path(iso.__file__).parent / "resources" / "xsl" / "iso-schematron-xslt1"
    src = SCH.read_text(encoding="utf-8").replace('queryBinding="xslt2"', 'queryBinding="xslt"')
    doc = etree.fromstring(src.encode())
    ns = "{http://purl.oclc.org/dsdl/schematron}"
    # El esqueleto XSLT1 no admite @role en <rule>: se traslada a assert/report
    for rule in doc.iter(ns + "rule"):
        role = rule.attrib.pop("role", None)
        rule.attrib.pop("see", None)
        for c in rule:
            if c.tag in (ns + "assert", ns + "report") and role and "role" not in c.attrib:
                c.set("role", role)
    for step in ("iso_dsdl_include.xsl", "iso_abstract_expand.xsl"):
        doc = etree.XSLT(etree.parse(str(sk / step)))(doc).getroot()
    xsl = etree.XSLT(etree.parse(str(sk / "iso_svrl_for_xslt1.xsl")))(doc, **{"allow-foreign": "'true'"})
    out = re.sub(r'(<xsl:stylesheet[^>]*?)version="1.0"', r'\1version="3.0"', str(xsl), count=1)
    SCH_XSL.write_text(out, encoding="utf-8")
    return SCH_XSL


def run_jing(xml: str) -> dict:
    from .java import find_java
    java = find_java()
    if not java:
        return {"ok": None, "need_java": True,
                "skipped": "Java no está instalado: no se ha podido validar con Relax NG. "
                           "Puede instalar un Java portátil con el botón de abajo (unos 50 MB, sin permisos de administrador)."}
    with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-8") as f:
        f.write(xml)
        tmp = f.name
    try:
        r = subprocess.run([java, "-jar", str(JING), str(RNG), tmp], capture_output=True, text=True, timeout=120,
                           **({"creationflags": 0x08000000} if os.name == "nt" else {}))
        msgs = []
        for line in (r.stdout + r.stderr).splitlines():
            if "Picked up" in line or not line.strip():
                continue
            m = re.match(r".*?:(\d+):(\d+): (error|warning|fatal): (.*)", line)
            if m:
                msgs.append({"line": int(m.group(1)), "col": int(m.group(2)), "level": m.group(3), "msg": m.group(4)})
            else:
                msgs.append({"line": 0, "col": 0, "level": "error", "msg": line})
        return {"ok": r.returncode == 0 and not msgs, "messages": msgs}
    except Exception as e:
        return {"ok": None, "skipped": f"No se pudo ejecutar jing: {e}"}
    finally:
        os.unlink(tmp)


_SAXON = {}


def run_schematron(xml: str) -> dict:
    if not saxon_available():
        return {"ok": None, "skipped": "SaxonC-HE no está instalado (pip install saxonche)."}
    try:
        from saxonche import PySaxonProcessor
        xsl = compile_schematron()
        if "proc" not in _SAXON:
            _SAXON["proc"] = PySaxonProcessor(license=False)
            _SAXON["exe"] = _SAXON["proc"].new_xslt30_processor().compile_stylesheet(stylesheet_file=str(xsl))
        proc, exe = _SAXON["proc"], _SAXON["exe"]
        node = proc.parse_xml(xml_text=xml)
        out = exe.transform_to_string(xdm_node=node)
    except Exception as e:
        return {"ok": None, "skipped": f"No se pudo ejecutar Schematron: {e}"}
    msgs = []
    for kind, attrs, text in re.findall(r"<svrl:(failed-assert|successful-report)([^>]*)>.*?<svrl:text>(.*?)</svrl:text>", out, re.S):
        t = re.sub(r"\s+", " ", etree.fromstring(f"<x>{text}</x>").xpath("string()")).strip()
        role = (re.search(r'role="(\w+)"', attrs) or [None, ""])[1] or "error"
        loc = (re.search(r'location="([^"]*)"', attrs) or [None, ""])[1]
        if role == "information" or t.startswith("Supported API feature"):
            continue
        msgs.append({"level": "warning" if role in ("warning", "nonfatal") else role, "msg": t, "location": loc})
    errs = [m for m in msgs if m["level"] not in ("warning",)]
    return {"ok": not errs, "messages": msgs}


def quick_checks(xml: str) -> list[dict]:
    """Comprobaciones propias (no sustituyen al esquema)."""
    out = []
    try:
        root = etree.fromstring(xml.encode("utf-8"))
    except etree.XMLSyntaxError as e:
        return [{"level": "error", "msg": f"XML mal formado: {e}"}]
    ids = {}
    for el in root.iter():
        i = el.get(XMLID)
        if i:
            if i in ids:
                out.append({"level": "error", "msg": f"xml:id duplicado: {i}"})
            ids[i] = el
    persons = {el.get(XMLID) for el in root.iter(TEI + "person", TEI + "personGrp")}
    used = set()
    for sp in root.iter(TEI + "sp"):
        who = sp.get("who")
        if not who:
            sp_t = sp.findtext(TEI + "speaker") or ""
            out.append({"level": "warning", "msg": f"<sp> sin @who: «{sp_t}»"})
            continue
        for w in who.split():
            used.add(w.lstrip("#"))
            if w.lstrip("#") not in persons:
                out.append({"level": "error", "msg": f"@who={w} no corresponde a ningún personaje"})
    for p in persons - used:
        out.append({"level": "info", "msg": f"El personaje «{p}» no tiene parlamentos"})
    for el in root.iter(TEI + "person", TEI + "personGrp"):
        if el.get("sex") not in ("FEMALE", "MALE", "UNKNOWN"):
            out.append({"level": "warning", "msg": f"sexo no admitido en {el.get(XMLID)}"})
        if not re.match(r"^[a-z]([-_a-z0-9]*[a-z0-9])?$", el.get(XMLID) or ""):
            out.append({"level": "warning", "msg": f"id con formato no recomendado: {el.get(XMLID)}"})
    if not re.match(r"^[a-z]+[0-9]{6}$", root.get(XMLID) or ""):
        out.append({"level": "warning", "msg": "El xml:id de la obra no sigue el patrón DraCor (p. ej. fil000001)"})
    if root.find(f".//{TEI}sourceDesc/{TEI}bibl[@type='originalSource']") is None:
        out.append({"level": "error", "msg": "Falta la fuente original (bibl type=originalSource)"})
    return out


def validate(xml: str, rng: bool = True, sch: bool = True) -> dict:
    res = {"wellformed": True, "quick": quick_checks(xml)}
    if any("mal formado" in m["msg"] for m in res["quick"]):
        res["wellformed"] = False
        return res
    if rng:
        res["rng"] = run_jing(xml)
    if sch:
        res["schematron"] = run_schematron(xml)
    return res


def stats(xml: str) -> dict:
    root = etree.fromstring(xml.encode("utf-8"))
    cnt = lambda t: sum(1 for _ in root.iter(TEI + t))
    return {"actos": len(root.findall(f".//{TEI}div[@type='act']")),
            "escenas": len(root.findall(f".//{TEI}div[@type='scene']")),
            "parlamentos": cnt("sp"), "acotaciones": cnt("stage"), "versos": cnt("l"),
            "parrafos": cnt("p"), "personajes": cnt("person") + cnt("personGrp"), "paginas": cnt("pb")}
