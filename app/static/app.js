/* Marcador TEI-DraCor · interfaz (JavaScript sin dependencias) */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const h = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };

const APP_VERSION = "1.0.3";
const S = { sys: null, p: null, tab: "estructura", sel: new Set(), cur: null, filters: { label: "", doubt: false, q: "" }, pendingLines: new Map(), dirtyPages: false, teiEditing: false };

const KEYS = { h: "personaje", t: "texto", v: "verso", a: "acotacion", e: "escena", c: "acto", r: "ruido", p: "paratexto", l: "reparto", g: "reparto_grupo", d: "reparto_titulo", k: "actor" };
const KEY_OF = Object.fromEntries(Object.entries(KEYS).map(([k, v]) => [v, k]));
const SEX = { FEMALE: "Femenino", MALE: "Masculino", UNKNOWN: "Desconocido" };
const ROLE = { obra: "Obra", front: "Preliminares", back: "Apéndices", excluir: "Excluir" };

// ------------------------------------------------------------------ utilidades
async function api(path, opt = {}) {
  const o = { headers: {}, ...opt };
  if (o.body && !(o.body instanceof FormData)) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(o.body); }
  const r = await fetch(path, o);
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).detail || msg; } catch (_) {}
    throw new Error(msg);
  }
  const ct = r.headers.get("content-type") || "";
  return ct.includes("json") ? r.json() : r.text();
}
function toast(msg, err = false) {
  const t = h(`<div class="toast ${err ? "err" : ""}">${esc(msg)}</div>`);
  document.body.append(t);
  setTimeout(() => t.remove(), err ? 6000 : 2600);
}
function lc(label) { return `var(--c-${label})`; }
function labName(l) { return (S.sys?.labels || {})[l] || l; }
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
function confColor(c) { return c >= 0.85 ? "#cfe8db" : c >= 0.7 ? "#e8e1c4" : "#f1b8bb"; }

// visor ampliado de una página (clic en cualquier imagen grande)
document.addEventListener("click", (e) => {
  const img = e.target.closest("img.big");
  if (!img) return;
  const m = h(`<div class="modal lightbox"><div class="lb"><img src="${img.src}"><div class="row" style="margin-top:8px"><span class="muted small">Clic fuera de la imagen o Esc para cerrar · rueda para desplazarse</span><span class="spacer"></span><a class="btn sm" href="${img.src}" target="_blank" rel="noopener">Abrir en otra pestaña</a></div></div></div>`);
  m.onclick = (ev) => { if (!ev.target.closest(".lb img, .lb a")) m.remove(); };
  document.body.append(m);
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape") $$(".lightbox").forEach((x) => x.remove()); });

// ------------------------------------------------------------------ enrutado
window.addEventListener("hashchange", route);
async function boot() {
  try { S.sys = await api("/api/sistema"); } catch (e) { toast("No se pudo contactar con el servidor: " + e.message, true); }
  if (S.sys && S.sys.version !== APP_VERSION) {
    document.body.prepend(h(`<div class="banner" style="margin:0;border-radius:0;justify-content:center;background:#fbeced;border-color:#f1c7ca;color:#7a0d12">
      <b>El servidor en marcha es la versión ${esc(S.sys.version || "anterior")} y esta interfaz es la ${APP_VERSION}.</b>
      Cierra la ventana negra del servidor antiguo (o reinicia el ordenador) y vuelve a abrir <code>iniciar.bat</code> / <code>iniciar.sh</code>.</div>`));
  }
  if (!S.sys) document.body.prepend(h(`<div class="banner" style="margin:0;border-radius:0">No se puede contactar con el servidor. ¿Está abierta la ventana de <code>iniciar.bat</code>?</div>`));
  if (S.sys?.schema_version) $("#schema-v").textContent = "(ODD " + S.sys.schema_version.slice(0, 7) + ", " + S.sys.schema_version.split(" ").slice(2, 5).join(" ") + ")";
  $("#nav-ajustes").onclick = () => openSettings();
  adaptLLM();
  route();
}
async function route() {
  const m = location.hash.match(/^#\/p\/([^/]+)(?:\/(\w+))?/);
  closePop();
  if (m) {
    S.tab = m[2] || "estructura";
    if (!S.p || S.p.id !== m[1]) {
      try { S.p = await api(`/api/proyectos/${m[1]}`); } catch (e) { toast(e.message, true); location.hash = "#/"; return; }
      S.sel.clear(); S.cur = null; S.dirtyPages = false; S.teiEditing = false;
    }
    renderProject();
  } else {
    S.p = null;
    renderHome();
  }
}

// ------------------------------------------------------------------ portada
async function renderHome() {
  const app = $("#app");
  const sys = S.sys || {};
  const langs = sys.tesseract_langs || [];
  const def = sys.defaults || {};
  app.innerHTML = `
  <section class="hero">
    <div>
      <h1>Del PDF al TEI de DraCor</h1>
      <p class="lede">Sube una obra de teatro —impresa, mecanografiada, con o sin capa de texto— y obtén una edición en XML-TEI conforme al esquema de DraCor, lista para revisar. Todo el proceso se ejecuta en este ordenador con software libre y, si se desea, con un modelo de lenguaje de pesos abiertos servido en local.</p>
      <ol class="steps-mini">
        <li><b>Texto.</b> Se lee la capa de texto del PDF; las páginas sin texto o con texto defectuoso pasan por OCR (Tesseract).</li>
        <li><b>Estructura.</b> Reglas para el teatro impreso en español detectan actos, escenas, reparto, hablantes, acotaciones, prosa y verso. Opcionalmente, un modelo abierto revisa los tramos dudosos.</li>
        <li><b>Revisión.</b> Corriges etiquetas con el teclado, fusionas variantes de personajes y completas los metadatos.</li>
        <li><b>TEI.</b> El XML se genera de forma determinista y se valida con el Relax NG y el Schematron oficiales de DraCor.</li>
      </ol>
    </div>
    <div class="card">
      <h2>Nueva obra</h2>
      <div class="drop" id="drop">
        <b>Arrastra aquí el PDF</b>
        <span class="muted small">o haz clic para elegirlo · también TXT o imágenes (JPG, PNG, TIFF)</span>
        <div class="file" id="drop-file"></div>
        <input type="file" id="file" accept=".pdf,.txt,.md,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp" hidden>
      </div>
      <div class="grid2" style="margin-top:16px">
        <div><label class="f">Idioma(s) del OCR</label>
          <select id="o-lang">${["spa", "spa+eng", "spa+tgl", "spa+lat", "spa+fra", ...langs.filter((l) => !["spa", "osd"].includes(l))].filter((v, i, a) => a.indexOf(v) === i).map((l) => `<option value="${l}" ${l === (def.ocr_lang || "spa") ? "selected" : ""}>${l}${l.split("+").every((x) => langs.includes(x)) ? "" : " (se descargará)"}</option>`).join("")}</select></div>
        <div><label class="f">Motor de OCR <span class="tiny">(solo para páginas sin texto o con texto defectuoso)</span></label>
          <select id="o-engine">${ocrEngineOptions()}</select></div>
        <div><label class="f">Análisis de la estructura</label>
          <select id="o-mode">${modeOptions()}</select>
          <div class="tiny muted" style="margin-top:4px">${sys.llm_ok ? `IA local con <b>${esc(loadLLM().model || sys.llm_suggest || "")}</b> (se cambia en Ajustes). También se puede lanzar después desde «Estructura».` : "Para usar IA hace falta Ollama en marcha con al menos un modelo (ver Ajustes)."}</div></div>
        <div><label class="f">Forma de la obra</label>
          <select id="o-form"><option value="auto">Detectar prosa / verso</option><option value="prosa">Prosa</option><option value="verso">Verso</option></select></div>
      </div>
      <label class="check" style="margin-top:4px"><input type="checkbox" id="o-force"> Forzar OCR en todas las páginas (ignorar la capa de texto)</label>
      <div class="row" style="margin-top:18px"><button class="primary" id="go" disabled>Procesar obra</button><span class="spacer"></span>
        <label class="btn" style="cursor:pointer">Importar proyecto…<input type="file" id="imp" accept=".json" hidden></label></div>
    </div>
  </section>

  <div class="section-title">Estado del sistema</div>
  <div class="status-line">
    <span><i class="dot ${sys.tesseract ? ((sys.tesseract_langs || []).includes("spa") ? "ok" : "warn") : "err"}"></i> Tesseract ${sys.tesseract ? "(" + ((sys.tesseract_langs || []).join(", ") || "sin idiomas") + ")" + ((sys.tesseract_langs || []).includes("spa") ? "" : " · falta «spa»: se descargará al procesar") : "no instalado"}</span>
    <span><i class="dot ${sys.java ? "ok" : "warn"}"></i> Java ${sys.java ? "(validación Relax NG con jing)" : "no instalado: sin validación Relax NG · se instala desde Ajustes"}</span>
    <span><i class="dot ${sys.saxon ? "ok" : "warn"}"></i> SaxonC-HE ${sys.saxon ? "(Schematron)" : "no instalado"}</span>
    <span><i class="dot ${sys.llm_ok ? "ok" : "warn"}"></i> IA local ${sys.llm_ok ? "· Ollama: " + esc((sys.llm_models || []).join(", ") || "sin modelos") : "no detectada (opcional)"}</span>
  </div>

  <div class="section-title">Obras</div>
  <div class="projects" id="projects"><span class="muted">Cargando…</span></div>`;

  let file = null;
  const drop = $("#drop"), inp = $("#file");
  drop.onclick = () => inp.click();
  drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("over"); };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove("over"); if (e.dataTransfer.files[0]) pick(e.dataTransfer.files[0]); };
  inp.onchange = () => inp.files[0] && pick(inp.files[0]);
  function pick(f) { file = f; $("#drop-file").textContent = f.name + " · " + (f.size / 1048576).toFixed(1) + " MB"; $("#go").disabled = false; }
  $("#go").onclick = async () => {
    const fd = new FormData();
    fd.append("fichero", file);
    const eng = $("#o-engine").value, llmCfg = loadLLM();
    if (eng.startsWith("vlm:")) llmCfg.vlm_model = eng.slice(4);
    fd.append("ajustes", JSON.stringify({ ocr_lang: $("#o-lang").value, ocr_engine: eng.startsWith("vlm:") ? "ollama" : "tesseract", mode: $("#o-mode").value, form: $("#o-form").value, force_ocr: $("#o-force").checked, llm: llmCfg }));
    $("#go").disabled = true; $("#go").textContent = "Subiendo…";
    try { const r = await api("/api/proyectos", { method: "POST", body: fd }); location.hash = `#/p/${r.id}/paginas`; }
    catch (e) { toast(e.message, true); $("#go").disabled = false; $("#go").textContent = "Procesar obra"; }
  };
  $("#imp").onchange = async (e) => {
    const fd = new FormData(); fd.append("fichero", e.target.files[0]);
    try { const r = await api("/api/importar", { method: "POST", body: fd }); location.hash = `#/p/${r.id}`; } catch (er) { toast(er.message, true); }
  };

  const list = await api("/api/proyectos").catch(() => []);
  const box = $("#projects");
  box.innerHTML = list.length ? "" : `<span class="muted">Todavía no hay obras. Sube la primera.</span>`;
  for (const p of list) {
    const el = h(`<div class="proj"><h3>${esc(p.title || p.name)}</h3>
      <div class="muted small">${esc(p.source)} · ${p.pages} págs.</div>
      <div class="tiny muted" style="margin-top:6px">${esc(p.updated || p.created)} · <span class="pill">${esc(p.status)}</span></div>
      <button class="ghost sm del" title="Borrar">✕</button></div>`);
    el.onclick = () => (location.hash = `#/p/${p.id}`);
    $(".del", el).onclick = async (e) => { e.stopPropagation(); if (confirm(`¿Borrar «${p.title || p.name}» y todos sus datos? No se puede deshacer.`)) { await api(`/api/proyectos/${p.id}`, { method: "DELETE" }); renderHome(); } };
    box.append(el);
  }
}

// ------------------------------------------------------------------ ajustes (IA local)
function loadLLM() {
  try { return JSON.parse(localStorage.getItem("marcador.llm")) || S.sys?.defaults?.llm || {}; } catch (_) { return S.sys?.defaults?.llm || {}; }
}
function saveLLM(v) { try { localStorage.setItem("marcador.llm", JSON.stringify(v)); } catch (_) {} }
function ocrEngineOptions() {
  const sys = S.sys || {}, models = sys.llm_models || [];
  const vis = sys.vlm_models || [];
  const cur = loadLLM().vlm_model;
  let o = `<option value="tesseract">Tesseract (rápido, sin IA)</option>`;
  for (const m of vis) o += `<option value="vlm:${esc(m)}" ${m === cur ? "" : ""}>IA de visión: ${esc(m)}</option>`;
  if (!vis.length) o += `<option value="" disabled>IA de visión: no hay modelos de visión en Ollama</option>`;
  return o;
}
function modeOptions() {
  const ok = S.sys?.llm_ok && (S.sys?.llm_models || []).length;
  const m = esc(loadLLM().model || S.sys?.llm_suggest || "");
  return `<option value="reglas">Solo reglas (sin IA, inmediato)</option>
    <option value="hibrido" ${ok ? "" : "disabled"}>Reglas + IA en las líneas dudosas${ok ? " (" + m + ")" : " — requiere Ollama"}</option>
    <option value="ia" ${ok ? "" : "disabled"}>Reglas + IA en toda la obra (lento)${ok ? " (" + m + ")" : " — requiere Ollama"}</option>`;
}
// Si el modelo configurado no está descargado, se propone uno de los instalados
function adaptLLM() {
  const sys = S.sys || {}, models = sys.llm_models || [];
  if (!sys.llm_ok || !models.length) return;
  const llm = loadLLM();
  const has = (m) => m && (models.includes(m) || models.includes(m + ":latest"));
  let changed = false;
  if (!has(llm.model) && sys.llm_suggest) { llm.model = sys.llm_suggest; changed = true; }
  if (!has(llm.vlm_model) && sys.vlm_suggest) { llm.vlm_model = sys.vlm_suggest; changed = true; }
  if (changed) saveLLM(llm);
}
async function openSettings() {
  try { S.sys = await api("/api/sistema"); } catch (_) {}
  adaptLLM();
  const llm = loadLLM(), sys = S.sys || {};
  const models = sys.llm_models || [];
  const opts = (sel, list) => [...new Set([sel, ...list].filter(Boolean))].map((m) => `<option value="${esc(m)}" ${m === sel ? "selected" : ""}>${esc(m)}${list.includes(m) ? "" : " (no descargado)"}</option>`).join("");
  const m = h(`<div class="modal"><div class="box">
    <h2>Ajustes</h2>
    <div class="section-title" style="margin-top:6px">OCR (Tesseract)</div>
    <p class="small muted">${sys.tesseract ? `Idiomas disponibles: <b>${esc((sys.tesseract_langs || []).join(", ") || "ninguno")}</b>. Si falta uno, la aplicación lo descarga del repositorio oficial de Tesseract a <code>${esc(sys.tessdata_local || "")}</code> (no hacen falta permisos de administrador).` : `<span style="color:var(--err)">Tesseract no está instalado.</span> En Windows: instalador de UB Mannheim (ver README).`}</p>
    ${sys.tesseract ? `<div class="row"><select id="s-lang" style="width:auto">${["spa", "tgl", "lat", "eng", "fra", "ita", "por", "deu"].map((l) => `<option value="${l}">${l}${(sys.tesseract_langs || []).includes(l) ? " ✓" : ""}</option>`).join("")}</select><button id="s-lang-dl">Instalar idioma</button><span id="s-lang-res" class="small muted"></span></div>` : ""}
    <div class="section-title">Validación Relax NG (Java)</div>
    <p class="small muted">${sys.java ? `Java disponible: <code>${esc(sys.java_path || "java")}</code>` : "Java no está instalado: el TEI se valida con el Schematron de DraCor, pero no con el Relax NG."}</p>
    ${sys.java ? "" : javaWidget()}
    <div class="section-title">IA local (opcional)</div>
    <p class="muted small">La aplicación funciona sin IA. Para que un modelo revise las etiquetas dudosas hace falta <a href="https://ollama.com" target="_blank" rel="noopener">Ollama</a> (u otro servidor local compatible con la API de OpenAI) y un modelo de pesos abiertos. Nada sale de este ordenador.</p>
    <div class="grid2">
      <div><label class="f">Tipo de servidor</label><select id="s-prov"><option value="ollama">Ollama</option><option value="openai">Compatible con OpenAI (llama.cpp, LM Studio, vLLM…)</option></select></div>
      <div><label class="f">Dirección</label><input type="url" id="s-url" value="${esc(llm.base_url || "http://localhost:11434")}"></div>
      <div><label class="f">Modelo para etiquetar (texto)</label><select id="s-model">${opts(llm.model || sys.llm_suggest || "gemma4:26b", models)}</select></div>
      <div><label class="f">Modelo de visión (OCR con IA)</label><select id="s-vlm">${opts(llm.vlm_model || sys.vlm_suggest || "gemma4:e4b", models)}</select></div>
      <div><label class="f">Ventana de contexto (tokens)</label><input type="number" id="s-ctx" value="${llm.num_ctx || 16384}"></div>
      <div></div>
    </div>
    <div class="row"><button id="s-test">Probar conexión</button><span id="s-res" class="small muted">${sys.llm_ok ? `Ollama responde · ${models.length} modelos instalados` : "Ollama no responde en esa dirección"}</span></div>
    <div class="section-title">Descargar un modelo en Ollama</div>
    <div class="row"><input type="text" id="s-pull" list="s-sug" placeholder="p. ej. gemma4:e4b" style="width:240px"><datalist id="s-sug"><option value="gemma4:e4b"><option value="gemma4:26b"><option value="qwen2.5:7b"><option value="qwen2.5vl:7b"><option value="qwen2.5:3b"></datalist>
      <button id="s-pull-go">Descargar</button><span id="s-pull-res" class="small muted"></span></div>
    <div class="bar hidden" id="s-pull-bar"><i></i></div>
    <p class="tiny muted">Orientación: <code>qwen2.5:3b</code> / <code>qwen2.5vl:3b</code> (≈2–3 GB, equipos modestos), <code>gemma4:e4b</code> (≈10 GB de RAM), <code>gemma4:26b</code> (≈18 GB, mejor calidad). Los modelos pequeños aciertan menos: revisa siempre el resultado.</p>
    <div class="actions"><button id="s-cancel">Cancelar</button><button class="primary" id="s-save">Guardar</button></div>
  </div></div>`);
  document.body.append(m);
  $("#s-prov", m).value = llm.provider || "ollama";
  const cur = () => ({ provider: $("#s-prov", m).value, base_url: $("#s-url", m).value.trim(), model: $("#s-model", m).value, vlm_model: $("#s-vlm", m).value, num_ctx: +$("#s-ctx", m).value || 16384 });
  const refill = (list) => {
    if (!list) return;
    $("#s-model", m).innerHTML = opts($("#s-model", m).value, list);
    $("#s-vlm", m).innerHTML = opts($("#s-vlm", m).value, list);
  };
  $("#s-test", m).onclick = async () => {
    $("#s-res", m).textContent = "Probando…";
    const r = await api("/api/llm/probar", { method: "POST", body: cur() }).catch((e) => ({ ok: false, error: e.message }));
    refill(r.modelos);
    if (r.ok && r.modelo) $("#s-model", m).innerHTML = opts(r.modelo, r.modelos || []);
    $("#s-res", m).innerHTML = r.ok ? `<span style="color:var(--ok)">✓ ${esc(r.modelo)} responde: «${esc(r.respuesta)}»</span>${r.aviso ? " · " + esc(r.aviso) : ""}` : `<span style="color:var(--err)">✗ ${esc(r.error)}</span>`;
  };
  if ($("#s-lang-dl", m)) $("#s-lang-dl", m).onclick = async () => {
    $("#s-lang-res", m).textContent = "Descargando…";
    try { const r = await api("/api/tesseract/idioma", { method: "POST", body: { lang: $("#s-lang", m).value } }); $("#s-lang-res", m).innerHTML = `<span style="color:var(--ok)">✓ ${esc(r.msg)}</span>`; S.sys.tesseract_langs = r.langs; }
    catch (e) { $("#s-lang-res", m).innerHTML = `<span style="color:var(--err)">✗ ${esc(e.message)}</span>`; }
  };
  $("#s-pull-go", m).onclick = async () => {
    const model = $("#s-pull", m).value.trim();
    if (!model) { $("#s-pull-res", m).innerHTML = `<span style="color:var(--err)">Escribe el nombre del modelo, p. ej. gemma4:e4b</span>`; $("#s-pull", m).focus(); return; }
    if (!confirm(`Se descargará «${model}» en Ollama (puede ocupar varios GB). ¿Continuar?`)) return;
    $("#s-pull-go", m).disabled = true;
    $("#s-pull-res", m).textContent = "Conectando con Ollama…";
    try { await api("/api/llm/descargar", { method: "POST", body: { model, base_url: cur().base_url } }); }
    catch (e) { $("#s-pull-go", m).disabled = false; const msg = /not found/i.test(e.message) ? "El servidor en marcha es antiguo: ciérralo y vuelve a abrir iniciar.bat" : e.message; $("#s-pull-res", m).innerHTML = `<span style="color:var(--err)">✗ ${esc(msg)}</span>`; toast(msg, true); return; }
    const bar = $("#s-pull-bar", m); bar.classList.remove("hidden");
    const t = setInterval(async () => {
      const st = await api("/api/llm/descarga").catch(() => null);
      if (!st) return;
      $("i", bar).style.width = st.total ? Math.round((100 * st.done) / st.total) + "%" : "5%";
      $("#s-pull-res", m).textContent = st.error ? "Error: " + st.error : `${st.status}${st.total ? " · " + (st.done / 1e9).toFixed(2) + " / " + (st.total / 1e9).toFixed(2) + " GB" : ""}`;
      if (!st.running) {
        clearInterval(t);
        $("#s-pull-go", m).disabled = false;
        if (st.error) toast("No se pudo descargar: " + st.error, true);
        if (!st.error) { const r = await api("/api/llm/probar", { method: "POST", body: cur() }).catch(() => ({})); refill(r.modelos); toast(`Modelo ${model} descargado`); }
      }
    }, 1000);
  };
  $("#s-cancel", m).onclick = () => m.remove();
  $("#s-save", m).onclick = async () => {
    saveLLM(cur());
    if (S.p) { S.p = await api(`/api/proyectos/${S.p.id}/ajustes`, { method: "PATCH", body: { llm: cur() } }); }
    m.remove(); toast("Ajustes guardados");
  };
}

// ------------------------------------------------------------------ proyecto
const TABS = [["paginas", "Páginas"], ["estructura", "Estructura"], ["personajes", "Personajes"], ["metadatos", "Metadatos"], ["tei", "TEI"]];
function renderProject() {
  const p = S.p;
  const app = $("#app");
  app.innerHTML = `
    <div class="phead"><div><div class="muted small">${esc(p.source)} · ${p.pages.length} páginas</div><h1>${esc(p.meta?.title || p.name)}</h1></div>
      <span class="spacer"></span>
      <a class="btn sm" href="/api/proyectos/${p.id}/texto.txt">Texto plano</a>
      <a class="btn sm" href="/api/proyectos/${p.id}/proyecto.json" title="Guardar el proyecto completo para retomarlo en otro ordenador">Exportar proyecto</a>
      <a class="btn sm primary" href="/api/proyectos/${p.id}/tei.xml">Descargar TEI</a></div>
    ${(p.log || []).filter((x) => x.startsWith("AVISO")).slice(-2).map((x) => `<div class="banner">${esc(x)}</div>`).join("")}
    <nav class="tabs">${TABS.map(([k, t], i) => `<a href="#/p/${p.id}/${k}" class="${S.tab === k ? "on" : ""}"><span class="n">${i + 1}</span>${t}</a>`).join("")}</nav>
    <div id="view"></div>`;
  const v = $("#view");
  ({ paginas: viewPages, estructura: viewStructure, personajes: viewCharacters, metadatos: viewMeta, tei: viewTEI }[S.tab] || viewStructure)(v);
  if (p.job?.running) watchJob();
}

async function reloadProject() { S.p = await api(`/api/proyectos/${S.p.id}`); renderProject(); }

let jobTimer = null;
function watchJob() {
  let ov = $("#progress");
  if (!ov) {
    ov = h(`<div class="progress" id="progress"><div class="box"><b id="j-title">Procesando…</b><div class="bar" id="j-bar"><i></i></div><div class="small muted" id="j-msg"></div></div></div>`);
    document.body.append(ov);
  }
  clearInterval(jobTimer);
  jobTimer = setInterval(async () => {
    const j = await api(`/api/proyectos/${S.p.id}/trabajo`).catch(() => null);
    if (!j) return;
    $("#j-title").textContent = { extraccion: "Extrayendo el texto (capa del PDF y OCR)", analisis: "Analizando la estructura" }[j.name] || "Procesando…";
    $("#j-msg").textContent = j.message || "";
    const bar = $("#j-bar");
    if (j.total) { bar.classList.remove("indet"); $("i", bar).style.width = Math.round((100 * j.done) / j.total) + "%"; } else bar.classList.add("indet");
    if (!j.running) {
      clearInterval(jobTimer); ov.remove();
      if (j.error) toast("Error: " + j.error, true); else toast("Hecho");
      S.dirtyPages = false;
      await reloadProject();
    }
  }, 900);
}

async function analyze(mode) {
  await flushLines();
  try {
    await api(`/api/proyectos/${S.p.id}/analizar`, { method: "POST", body: { mode, settings: { llm: loadLLM() } } });
    watchJob();
  } catch (e) { toast(e.message, true); }
}

// ------------------------------------------------------------------ 1. páginas
function viewPages(v) {
  const p = S.p;
  const nOcr = p.pages.filter((x) => x.method.startsWith("ocr")).length;
  v.innerHTML = `
    ${S.dirtyPages ? `<div class="banner">Has cambiado páginas. Vuelve a analizar la estructura para aplicar los cambios (se conservan tus correcciones de etiquetas en las líneas que no han cambiado). <span class="spacer"></span><button class="primary sm" id="re">Reanalizar</button></div>` : ""}
    <p class="muted small">${p.pages.length} páginas · ${p.pages.length - nOcr} con capa de texto · ${nOcr} leídas con OCR. Marca como <b>Preliminares</b> las páginas de portada, prólogo o dedicatoria (<code>&lt;front&gt;</code>), como <b>Apéndices</b> lo que sigue al final de la obra —críticas, notas— (<code>&lt;back&gt;</code>) y <b>Excluir</b> lo que no debe entrar en el TEI (anuncios, retratos, páginas en blanco). La barra indica la calidad estimada del texto.</p>
    <div class="pages-wrap"><div class="thumbs" id="thumbs"></div><aside class="sidepanel" id="pside"><p class="muted">Selecciona una página para ver la imagen, corregir su texto o repetir el OCR.</p></aside></div>`;
  if ($("#re")) $("#re").onclick = () => analyze("reglas");
  const box = $("#thumbs");
  for (const pg of p.pages) {
    const q = pg.quality;
    const el = h(`<div class="thumb ${pg.role}" data-n="${pg.n}">
      <img loading="lazy" src="/api/proyectos/${p.id}/pagina/${pg.n}.jpg" alt="Página ${pg.n}" onerror="this.style.opacity=0">
      <div class="q"><i style="width:${Math.round(q * 100)}%;background:${q > 0.75 ? "#8cc7a6" : q > 0.5 ? "#e3c77d" : "#e99a9e"}"></i></div>
      <div class="meta"><span>p. ${pg.n}</span><span class="badge ${pg.method.startsWith("ocr") ? "ocr" : ""}">${pg.method === "text" ? "texto" : pg.method}</span>${pg.role !== "obra" ? `<span class="badge ${pg.role}">${ROLE[pg.role]}</span>` : ""}</div></div>`);
    el.onclick = () => { $$(".thumb", box).forEach((t) => t.classList.remove("sel")); el.classList.add("sel"); pageSide(pg); };
    box.append(el);
  }
}
function pageSide(pg) {
  const p = S.p, side = $("#pside");
  side.innerHTML = `
    <div class="row"><b>Página ${pg.n}</b><span class="badge ${pg.method.startsWith("ocr") ? "ocr" : ""}">${pg.method}</span><span class="small muted">calidad ${(pg.quality * 100).toFixed(0)} %</span><span class="spacer"></span>
      <select id="role" style="width:auto">${Object.entries(ROLE).map(([k, t]) => `<option value="${k}" ${pg.role === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
    ${pg.note ? `<p class="tiny muted">${esc(pg.note)}</p>` : ""}
    <img class="big" style="margin:10px 0" src="/api/proyectos/${p.id}/pagina/${pg.n}.jpg">
    <label class="f">Texto de la página (una línea por renglón; puedes corregirlo)</label>
    <textarea id="ptext" rows="16">${esc(pg.lines.map((l) => l.text).join("\n"))}</textarea>
    <div class="row" style="margin-top:10px"><button id="psave" class="primary sm">Guardar texto</button>
      <button id="pocr" class="sm">Repetir OCR (Tesseract)</button><button id="pvlm" class="sm" title="Usa el modelo de visión configurado en Ajustes">OCR con modelo de visión</button></div>`;
  $("#role").onchange = async (e) => { S.p = await api(`/api/proyectos/${p.id}/paginas`, { method: "PATCH", body: { [pg.n]: { role: e.target.value } } }); S.dirtyPages = true; renderProject(); };
  $("#psave").onclick = async () => { S.p = await api(`/api/proyectos/${p.id}/paginas`, { method: "PATCH", body: { [pg.n]: { text: $("#ptext").value } } }); S.dirtyPages = true; toast("Texto guardado"); renderProject(); };
  const reocr = async (engine) => {
    toast("Leyendo la página…");
    try { S.p = await api(`/api/proyectos/${p.id}/ocr/${pg.n}`, { method: "POST", body: { engine } }); S.dirtyPages = true; renderProject(); pageSide(S.p.pages.find((x) => x.n === pg.n)); }
    catch (e) { toast(e.message, true); }
  };
  $("#pocr").onclick = () => reocr("tesseract");
  $("#pvlm").onclick = () => reocr("ollama");
}

// ------------------------------------------------------------------ 2. estructura
function viewStructure(v) {
  const p = S.p;
  const labels = S.sys?.labels || {};
  const counts = {};
  p.lines.forEach((l) => (counts[l.label] = (counts[l.label] || 0) + 1));
  const doubt = p.lines.filter((l) => l.conf < 0.7 && l.label !== "ruido").length;
  v.innerHTML = `
    <div class="toolbar">
      <select id="f-label"><option value="">Todas las etiquetas</option>${Object.entries(labels).map(([k, t]) => `<option value="${k}" ${S.filters.label === k ? "selected" : ""}>${t} (${counts[k] || 0})</option>`).join("")}</select>
      <label class="check"><input type="checkbox" id="f-doubt" ${S.filters.doubt ? "checked" : ""}> Solo dudosas (${doubt})</label>
      <input type="text" id="f-q" placeholder="Buscar texto…" value="${esc(S.filters.q)}" style="width:200px">
      <span class="spacer"></span>
      <button id="b-rules" title="Vuelve a aplicar las reglas (conserva tus correcciones)">Reanalizar con reglas</button>
      <button id="b-hyb" title="Un modelo abierto local revisa los tramos con etiquetas dudosas">Revisar dudosas con IA</button>
      <button id="b-ia" title="El modelo revisa la obra completa (más lento)">Revisar todo con IA</button>
    </div>
    <div class="legend">${Object.entries(labels).map(([k, t]) => `<span class="chip" data-l="${k}" style="--lc:${lc(k)}" title="Asignar a la selección">${t}${KEY_OF[k] ? ` <kbd>${KEY_OF[k]}</kbd>` : ""}</span>`).join("")}</div>
    <div class="struct-wrap"><div class="lines" id="lines"></div>
      <aside class="sidepanel" id="sside"></aside></div>`;
  $("#f-label").onchange = (e) => { S.filters.label = e.target.value; drawLines(); };
  $("#f-doubt").onchange = (e) => { S.filters.doubt = e.target.checked; drawLines(); };
  $("#f-q").oninput = debounce((e) => { S.filters.q = e.target.value.toLowerCase(); drawLines(); }, 250);
  $("#b-rules").onclick = () => analyze("reglas");
  $("#b-hyb").onclick = () => analyze("hibrido");
  $("#b-ia").onclick = () => { if (confirm("La revisión completa puede tardar bastante con modelos grandes. ¿Continuar?")) analyze("ia"); };
  $$(".legend .chip").forEach((c) => (c.onclick = () => setLabel(c.dataset.l)));
  drawLines();
  sideStructure();
}
function visibleLines() {
  const f = S.filters;
  return S.p.lines.filter((l) => (!f.label || l.label === f.label) && (!f.doubt || (l.conf < 0.7 && l.label !== "ruido")) && (!f.q || l.text.toLowerCase().includes(f.q)));
}
function showStage(text) {
  return esc(text).replace(/\([^()]*\)/g, part => '<mark title="Acotación interna en TEI">' + part + '</mark>');
}
function lineHTML(l) {
  let tx;
  if (l.label === "personaje") {
    const split = l.split ?? null;
    const spkEnd = split != null ? split : l.text.length;
    tx = `<b class="spk">${esc(l.text.slice(0, spkEnd))}</b>${showStage(l.text.slice(spkEnd))}`;
  } else tx = ["texto","verso"].includes(l.label) ? showStage(l.text) : esc(l.text);
  const src = l.source === "ia" ? "IA" : l.source === "usuario" ? "✎" : "";
  return `<div class="ln ${l.label} ${S.sel.has(l.id) ? "sel" : ""} ${S.cur === l.id ? "cur" : ""}" data-id="${l.id}" style="--lc:${lc(l.label)}">
    <span class="lab">${esc(labName(l.label))}${src ? `<span class="src">${src}</span>` : ""}</span><span class="tx">${tx}</span><i class="cf" style="background:${confColor(l.conf)}" title="confianza ${Math.round(l.conf * 100)} %"></i></div>`;
}
function drawLines() {
  const box = $("#lines");
  if (!box) return;
  const ls = visibleLines();
  let html = "", page = null;
  const MAX = 4000;
  for (const l of ls.slice(0, MAX)) {
    if (l.page !== page) { page = l.page; html += `<div class="pg"><span>Página ${page}</span><a href="#" data-pg="${page}">ver imagen</a></div>`; }
    html += lineHTML(l);
  }
  if (ls.length > MAX) html += `<div class="pg">… ${ls.length - MAX} líneas más: usa los filtros</div>`;
  if (!ls.length) html = `<div class="pg">No hay líneas con estos filtros.</div>`;
  box.innerHTML = html;
  box.onclick = (e) => {
    const a = e.target.closest("a[data-pg]");
    if (a) { e.preventDefault(); showPage(+a.dataset.pg); return; }
    const row = e.target.closest(".ln");
    if (!row) return;
    selectLine(row.dataset.id, e.shiftKey, e.metaKey || e.ctrlKey);
  };
  box.ondblclick = (e) => { const row = e.target.closest(".ln"); if (row) editText(row.dataset.id); };
}
function byId(id) { return S.p.lines.find((l) => l.id === id); }
function refreshRow(id) {
  const old = $(`.ln[data-id="${id}"]`);
  if (old) old.replaceWith(h(lineHTML(byId(id))));
}
function selectLine(id, range = false, add = false) {
  const prev = [...S.sel];
  if (range && S.cur) {
    const ids = visibleLines().map((l) => l.id);
    const [a, b] = [ids.indexOf(S.cur), ids.indexOf(id)].sort((x, y) => x - y);
    S.sel = new Set(ids.slice(a, b + 1));
  } else if (add) { S.sel.has(id) ? S.sel.delete(id) : S.sel.add(id); }
  else S.sel = new Set([id]);
  const oldCur = S.cur;
  S.cur = id;
  new Set([...prev, ...S.sel, oldCur, id].filter(Boolean)).forEach(refreshRow);
  sideStructure();
}
function sideStructure() {
  const side = $("#sside");
  if (!side) return;
  const l = S.cur && byId(S.cur);
  const help = `<div class="kbd-help"><b>Teclado</b><br>
    <kbd>↑</kbd> <kbd>↓</kbd> moverse · <kbd>Mayús</kbd>+clic seleccionar un tramo · <kbd>Ctrl</kbd>+clic añadir<br>
    ${Object.entries(KEYS).map(([k, v]) => `<kbd>${k}</kbd> ${esc(labName(v))}`).join(" · ")}<br>
    doble clic o <kbd>Intro</kbd> corregir el texto de la línea</div>`;
  if (!l) { side.innerHTML = `<p class="muted small">Selecciona una línea para ver su página y corregir la etiqueta.</p>${help}`; return; }
  const tei = (S.sys?.tei_of || {})[l.label] || "";
  side.innerHTML = `
    <div class="row"><b>${esc(labName(l.label))}</b><code class="tiny muted">${esc(tei)}</code></div>
    <div class="tiny muted">p. ${l.page} · confianza ${Math.round(l.conf * 100)} % · ${l.source === "ia" ? "propuesta de la IA" : l.source === "usuario" ? "corregida a mano" : "reglas"}${S.sel.size > 1 ? ` · <b>${S.sel.size} líneas seleccionadas</b>` : ""}</div>
    ${l.label === "personaje" ? `<div class="field" style="margin-top:10px"><label class="f">Nombre del hablante tal como aparece (el resto de la línea es parlamento)</label>
      <div class="row"><input type="text" id="spk" value="${esc(l.spk || "")}"><button class="sm" id="spk-ok">Aplicar</button></div></div>` : ""}
    <img class="big" style="margin:10px 0" src="/api/proyectos/${S.p.id}/pagina/${l.page}.jpg" onerror="this.remove()">
    ${help}`;
  if ($("#spk-ok")) $("#spk-ok").onclick = () => { queueLine({ id: l.id, label: "personaje", spk: $("#spk").value }); l.spk = $("#spk").value; l.split = null; flushLines(true); };
}
function showPage(n) {
  const side = $("#sside");
  side.innerHTML = `<b>Página ${n}</b><img class="big" style="margin-top:8px" src="/api/proyectos/${S.p.id}/pagina/${n}.jpg">`;
}
function queueLine(ch) { S.pendingLines.set(ch.id, { ...(S.pendingLines.get(ch.id) || {}), ...ch }); saveLinesSoon(); }
const saveLinesSoon = debounce(() => flushLines(), 600);
async function flushLines(reload = false) {
  if (!S.pendingLines.size) return;
  const body = [...S.pendingLines.values()];
  S.pendingLines.clear();
  try {
    await api(`/api/proyectos/${S.p.id}/lineas`, { method: "PATCH", body });
    if (reload) {
      const fresh = await api(`/api/proyectos/${S.p.id}`);
      const by = Object.fromEntries(fresh.lines.map((x) => [x.id, x]));
      body.forEach((b) => { const i = S.p.lines.findIndex((x) => x.id === b.id); if (i >= 0 && by[b.id]) { S.p.lines[i] = by[b.id]; refreshRow(b.id); } });
      S.p.tei = null;
      sideStructure();
    }
  } catch (e) { toast("No se guardó: " + e.message, true); }
}
function setLabel(label) {
  if (!S.sel.size) { toast("Selecciona antes una o varias líneas"); return; }
  for (const id of S.sel) {
    const l = byId(id);
    l.label = label; l.source = "usuario"; l.conf = 1;
    if (label === "personaje") { const m = l.text.match(/^(.{1,48}?)[.:]\s+(?=\S)/); l.spk = l.spk || (m ? m[1] : l.text.trim()); }
    else { delete l.spk; delete l.split; }
    queueLine({ id, label });
    refreshRow(id);
  }
  flushLines(true);
  sideStructure();
}
function editText(id) {
  const row = $(`.ln[data-id="${id}"]`), l = byId(id);
  if (!row) return;
  const tx = $(".tx", row);
  tx.innerHTML = `<input class="edit" type="text" value="${esc(l.text)}">`;
  const inp = $("input", tx);
  inp.focus();
  const done = (save) => {
    if (save && inp.value !== l.text) { l.text = inp.value; queueLine({ id, text: inp.value, label: l.label }); flushLines(true); }
    refreshRow(id);
  };
  inp.onkeydown = (e) => { if (e.key === "Enter") done(true); if (e.key === "Escape") done(false); e.stopPropagation(); };
  inp.onblur = () => done(true);
}
document.addEventListener("keydown", (e) => {
  if (S.tab !== "estructura" || !S.p || e.target.matches("input,textarea,select") || e.metaKey || e.ctrlKey || e.altKey) return;
  const ids = visibleLines().map((l) => l.id);
  if ((e.key === "ArrowDown" || e.key === "ArrowUp") && ids.length) {
    e.preventDefault();
    let i = ids.indexOf(S.cur);
    i = e.key === "ArrowDown" ? Math.min(ids.length - 1, i + 1) : Math.max(0, i - 1);
    selectLine(ids[i], e.shiftKey);
    $(`.ln[data-id="${ids[i]}"]`)?.scrollIntoView({ block: "nearest" });
    return;
  }
  if (e.key === "Enter" && S.cur) { e.preventDefault(); editText(S.cur); return; }
  const lab = KEYS[e.key.toLowerCase()];
  if (lab) { e.preventDefault(); setLabel(lab); }
});

// ------------------------------------------------------------------ 3. personajes
function viewCharacters(v) {
  const p = S.p;
  const chars = p.characters;
  const smap = p.speaker_map || {};
  const formsOf = (id) => [...new Set(Object.entries(smap).filter(([f, ids]) => ids.includes(id)).map(([f]) => f.replace(/[.:]+$/, "").trim()))];
  v.innerHTML = `
    <div class="toolbar">
      <span class="muted small">${chars.length} personajes · se generan <code>&lt;person&gt;</code> y <code>&lt;personGrp&gt;</code> en <code>particDesc</code> y los <code>@who</code> de cada parlamento. Pulsa una forma para asignarla a otro personaje.</span>
      <span class="spacer"></span>
      <button id="c-add">Añadir personaje</button>
      <button id="c-ia" title="Pregunta al modelo local el sexo de los personajes «Desconocido»">Sexo con IA</button>
      <button id="c-re" title="Rehace la tabla a partir de las etiquetas, conservando tus ediciones">Recalcular</button>
    </div>
    <table><thead><tr><th>Id (xml:id)</th><th>Nombre (persName)</th><th>Sexo</th><th title="personGrp">Grupo</th><th class="num">Parl.</th><th>Formas en el texto</th><th>Descripción en el reparto</th><th></th></tr></thead><tbody id="ctab"></tbody></table>`;
  const tb = $("#ctab");
  for (const c of chars) {
    const tr = h(`<tr class="${c.speeches ? "" : "nospeech"}" data-id="${esc(c.id)}">
      <td class="id"><input type="text" data-k="id" value="${esc(c.id)}" style="width:170px"></td>
      <td><input type="text" data-k="name" value="${esc(c.name)}"></td>
      <td><select data-k="sex" style="width:auto">${Object.entries(SEX).map(([k, t]) => `<option value="${k}" ${c.sex === k ? "selected" : ""}>${t}</option>`).join("")}</select>
        ${c.sex_reason ? `<div class="tiny muted">${esc(c.sex_reason)}</div>` : ""}</td>
      <td><input type="checkbox" data-k="group" ${c.group ? "checked" : ""}></td>
      <td class="num">${c.speeches || 0}${c.in_cast ? "" : `<div class="tiny muted" title="No figura en la lista de personajes">fuera del reparto</div>`}</td>
      <td>${formsOf(c.id).map((f) => `<span class="alias" data-f="${esc(f)}">${esc(f)}</span>`).join("") || `<span class="tiny muted">—</span>`}</td>
      <td class="small">${esc(c.role_desc || "")}${c.actor ? `<div class="tiny muted">Actor: ${esc(c.actor)}</div>` : ""}</td>
      <td><select data-merge style="width:auto"><option value="">Fusionar en…</option>${chars.filter((o) => o.id !== c.id).map((o) => `<option value="${esc(o.id)}">${esc(o.name)}</option>`).join("")}</select></td></tr>`);
    tb.append(tr);
  }
  tb.onchange = (e) => {
    const tr = e.target.closest("tr"), c = chars.find((x) => x.id === tr.dataset.id);
    if (e.target.dataset.merge !== undefined) { if (e.target.value) mergeChar(c.id, e.target.value); return; }
    const k = e.target.dataset.k;
    if (!k) return;
    if (k === "id") {
      const nv = e.target.value.trim();
      if (!/^[a-z]([-_a-z0-9]*[a-z0-9])?$/.test(nv)) { toast("Id no válido: minúsculas, números, - y _ (p. ej. dona_teodora)", true); e.target.value = c.id; return; }
      if (chars.some((o) => o.id === nv)) { toast("Ese id ya existe", true); e.target.value = c.id; return; }
      for (const f in smap) smap[f] = smap[f].map((i) => (i === c.id ? nv : i));
      c.id = nv; tr.dataset.id = nv;
    } else if (k === "group") c.group = e.target.checked;
    else c[k] = e.target.value;
    if (k === "sex") c.sex_reason = "editado";
    saveChars();
  };
  tb.onclick = (e) => { const a = e.target.closest(".alias"); if (a) aliasPop(a, a.dataset.f); };
  $("#c-add").onclick = () => {
    const name = prompt("Nombre del nuevo personaje:");
    if (!name) return;
    let id = name.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "personaje";
    if (!/^[a-z]/.test(id)) id = "p_" + id;
    while (chars.some((o) => o.id === id)) id += "_2";
    chars.push({ id, name, sex: "UNKNOWN", group: false, aliases: [], speeches: 0, in_cast: false, role_desc: "" });
    saveChars(true);
  };
  $("#c-re").onclick = async () => { S.p = await api(`/api/proyectos/${p.id}/personajes/recalcular`, { method: "POST", body: {} }); renderProject(); toast("Tabla recalculada"); };
  $("#c-ia").onclick = async () => { toast("Consultando al modelo…"); try { S.p = await api(`/api/proyectos/${p.id}/personajes/ia`, { method: "POST" }); renderProject(); } catch (e) { toast(e.message, true); } };
}
function canon(f) { return f.replace(/[.:]+$/, "").trim(); }
function mergeChar(from, to) {
  const p = S.p, smap = p.speaker_map;
  const a = p.characters.find((c) => c.id === from), b = p.characters.find((c) => c.id === to);
  if (!confirm(`¿Fusionar «${a.name}» en «${b.name}»? Todos sus parlamentos pasarán a ${b.id}.`)) { renderProject(); return; }
  for (const f in smap) smap[f] = [...new Set(smap[f].map((i) => (i === from ? to : i)))];
  b.aliases = [...new Set([...(b.aliases || []), ...(a.aliases || [])])];
  b.speeches = (b.speeches || 0) + (a.speeches || 0);
  if (!b.role_desc && a.role_desc) b.role_desc = a.role_desc;
  p.characters = p.characters.filter((c) => c.id !== from);
  saveChars(true);
}
function aliasPop(anchor, form) {
  closePop();
  const p = S.p, r = anchor.getBoundingClientRect();
  const pop = h(`<div class="pop" id="pop"><div class="small" style="margin-bottom:6px">Asignar «<b>${esc(form)}</b>» a:</div>
    <select size="8">${p.characters.map((c) => `<option value="${esc(c.id)}">${esc(c.name)} (${esc(c.id)})</option>`).join("")}<option value="__new">➕ Nuevo personaje…</option></select>
    <div class="tiny muted" style="margin-top:6px">Para varios hablantes a la vez («CABALLEROS 1º y 2º») elige con Ctrl+clic.</div>
    <div class="row" style="margin-top:8px"><span class="spacer"></span><button class="sm" id="pop-x">Cancelar</button><button class="sm primary" id="pop-ok">Asignar</button></div></div>`);
  pop.style.left = r.left + window.scrollX + "px";
  pop.style.top = r.bottom + window.scrollY + 4 + "px";
  document.body.append(pop);
  const sel = $("select", pop);
  sel.multiple = true;
  const cur = Object.entries(p.speaker_map).find(([f]) => canon(f) === form)?.[1] || [];
  [...sel.options].forEach((o) => (o.selected = cur.includes(o.value)));
  $("#pop-x", pop).onclick = closePop;
  $("#pop-ok", pop).onclick = () => {
    let ids = [...sel.selectedOptions].map((o) => o.value);
    if (ids.includes("__new")) {
      const name = prompt("Nombre del nuevo personaje:", form);
      if (!name) return;
      let id = name.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "personaje";
      if (!/^[a-z]/.test(id)) id = "p_" + id;
      while (p.characters.some((o) => o.id === id)) id += "_2";
      p.characters.push({ id, name, sex: "UNKNOWN", group: false, aliases: [form], speeches: 0, in_cast: false });
      ids = ids.filter((x) => x !== "__new").concat(id);
    }
    if (!ids.length) return;
    let n = 0;
    for (const f in p.speaker_map) if (canon(f) === form) { p.speaker_map[f] = ids; n++; }
    if (!n) p.speaker_map[form] = ids;
    p.characters.forEach((c) => { c.aliases = (c.aliases || []).filter((a) => canon(a) !== form); });
    if (ids.length === 1) p.characters.find((c) => c.id === ids[0]).aliases.push(form);
    closePop();
    saveChars(true);
  };
}
function closePop() { $("#pop")?.remove(); }
document.addEventListener("click", (e) => { if ($("#pop") && !e.target.closest("#pop") && !e.target.closest(".alias")) closePop(); });
const saveChars = async (rerender = false) => {
  try {
    S.p = await api(`/api/proyectos/${S.p.id}/personajes`, { method: "PUT", body: { characters: S.p.characters, speaker_map: S.p.speaker_map } });
    if (rerender) renderProject();
  } catch (e) { toast(e.message, true); }
};

// ------------------------------------------------------------------ 4. metadatos
function viewMeta(v) {
  const m = S.p.meta || {}, sys = S.sys || {};
  const au = (m.authors && m.authors.length ? m.authors : [{}]);
  const inp = (k, label, ph = "", type = "text") => `<div class="field"><label class="f">${label}</label><input type="${type}" data-m="${k}" value="${esc(m[k] ?? "")}" placeholder="${esc(ph)}"></div>`;
  v.innerHTML = `
  <form id="mform" onsubmit="return false">
  <div class="card"><h2>Obra</h2>
    <div class="grid2">${inp("title", "Título principal")}${inp("subtitle", "Subtítulo", "Drama lírico en tres actos")}</div>
    <div class="grid3">${inp("play_id", "Identificador DraCor (xml:id)", "fil000001")}${inp("lang", "Idioma principal (BCP 47)", "es")}
      <div class="field"><label class="f">Género (DraCor / Wikidata)</label><select data-m="genre">${Object.entries(sys.genres || {}).map(([k, t]) => `<option value="${k}" ${m.genre === k ? "selected" : ""}>${t || "— sin indicar —"}</option>`).join("")}</select></div></div>
    <div class="grid2">${inp("play_wikidata", "Wikidata de la obra (QID)", "Q…")}${inp("encoder", "Codificación TEI a cargo de", "Nombre Apellido")}</div>
  </div>
  <div class="card"><h2>Autoría</h2><div id="authors"></div><button type="button" class="sm" id="add-au">Añadir autor/a</button></div>
  <div class="card"><h2>Fuente digital</h2>
    <div class="grid2"><div class="field"><label class="f">Biblioteca o repositorio</label><select id="preset"><option value="">Elegir…</option>${(sys.sources || []).map((s) => `<option value="${s.id}">${esc(s.name)}</option>`).join("")}</select></div>${inp("digital_source_name", "Nombre de la fuente digital")}</div>
    <div class="grid2">${inp("digital_source_url", "URL del documento", "https://…", "url")}
      <div class="field"><label class="f">Licencia de la fuente digital</label><input type="text" data-m="digital_source_licence" list="lics" value="${esc(m.digital_source_licence || "")}" placeholder="Dominio público / CC BY 4.0 / texto libre"><datalist id="lics">${(sys.licences || []).map((l) => `<option value="${l}">`).join("")}<option value="Dominio público"></datalist></div></div>
  </div>
  <div class="card"><h2>Fuente original (impreso o manuscrito)</h2>
    <div class="grid2">${inp("original_title", "Título en el impreso", "si difiere del título principal")}${inp("original_place", "Lugar", "Manila")}</div>
    <div class="grid2">${inp("original_publisher", "Imprenta / editorial")}${inp("original_date", "Año", "1916")}</div>
    ${inp("original_source", "Nota o cita completa (opcional)")}
  </div>
  <div class="card"><h2>Fechas (listEvent)</h2><div class="grid3">${inp("date_written", "Escritura", "1915")}${inp("date_print", "Impresión", "1916")}${inp("date_premiere", "Estreno", "1915-12-30")}</div>
    <p class="tiny muted">Año (AAAA), fecha completa (AAAA-MM-DD) o intervalo (AAAA-AAAA).</p></div>
  <div class="card"><h2>Licencia y opciones</h2>
    <div class="grid2"><div class="field"><label class="f">Licencia del fichero TEI</label><select data-m="licence">${(sys.licences || []).map((l) => `<option ${m.licence === l ? "selected" : ""}>${l}</option>`).join("")}</select></div><div></div></div>
    <label class="check"><input type="checkbox" data-m="keep_parens" ${m.keep_parens !== false ? "checked" : ""}> Conservar los paréntesis dentro de <code>&lt;stage&gt;</code> (transcripción diplomática)</label><br>
    <label class="check"><input type="checkbox" data-m="page_breaks" ${m.page_breaks !== false ? "checked" : ""}> Marcar los saltos de página del original con <code>&lt;pb n="…"/&gt;</code></label>
  </div>
  <div class="row" style="margin-top:18px"><span class="spacer"></span><button class="primary" id="msave">Guardar metadatos</button></div>
  </form>`;
  const drawAuthors = () => {
    $("#authors").innerHTML = au.map((a, i) => `<div class="grid3" data-i="${i}">
      <div class="field"><label class="f">Nombre</label><input type="text" data-a="forename" value="${esc(a.forename || "")}"></div>
      <div class="field"><label class="f">Apellidos</label><input type="text" data-a="surname" value="${esc(a.surname || "")}"></div>
      <div class="field"><label class="f">Wikidata (QID)</label><input type="text" data-a="wikidata" value="${esc(a.wikidata || "")}" placeholder="Q3548400"></div></div>`).join("");
  };
  drawAuthors();
  $("#add-au").onclick = () => { au.push({}); drawAuthors(); };
  $("#preset").onchange = (e) => {
    const s = (sys.sources || []).find((x) => x.id === e.target.value);
    if (!s) return;
    $('[data-m="digital_source_name"]').value = s.name;
    const u = $('[data-m="digital_source_url"]');
    if (!u.value.trim() || sys.sources.some(x => x.url === u.value.trim())) u.value = s.url;
  };
  $("#msave").onclick = async () => {
    const body = {};
    $$("[data-m]").forEach((el) => (body[el.dataset.m] = el.type === "checkbox" ? el.checked : el.value.trim()));
    body.authors = $$("#authors [data-i]").map((row) => {
      const a = {}; $$("[data-a]", row).forEach((el) => (a[el.dataset.a] = el.value.trim()));
      a.name = [a.forename, a.surname].filter(Boolean).join(" ");
      return a;
    }).filter((a) => a.name || a.wikidata);
    for (const q of [body.play_wikidata, ...body.authors.map((a) => a.wikidata)]) if (q && !/^Q[1-9]\d*$/.test(q.split("/").pop())) { toast(`«${q}» no es un QID de Wikidata (p. ej. Q42)`, true); return; }
    if (body.play_id && !/^[a-z]+[0-9]{6}$/.test(body.play_id)) toast("Aviso: DraCor recomienda ids del tipo «fil000001»");
    try { S.p = await api(`/api/proyectos/${S.p.id}/metadatos`, { method: "PUT", body }); toast("Metadatos guardados"); renderProject(); } catch (e) { toast(e.message, true); }
  };
}

// ------------------------------------------------------------------ 5. TEI
function hl(xml) {
  return esc(xml)
    .replace(/(&lt;\?[\s\S]*?\?&gt;)/g, '<span class="pi">$1</span>')
    .replace(/(&lt;!--[\s\S]*?--&gt;)/g, '<span class="c">$1</span>')
    .replace(/(&lt;\/?)([\w:.-]+)/g, '$1<span class="t">$2</span>')
    .replace(/([\w:.-]+)=(&quot;[^&]*?&quot;)/g, '<span class="a">$1</span>=<span class="v">$2</span>');
}
async function viewTEI(v) {
  v.innerHTML = `<div class="toolbar"><button class="primary" id="t-gen">Generar y validar</button>
    <button id="t-edit">Editar a mano</button><button id="t-save" class="hidden">Guardar y validar</button><button id="t-cancel" class="hidden">Descartar edición</button>
    <span class="spacer"></span><a class="btn" href="/api/proyectos/${S.p.id}/tei.xml">Descargar .xml</a></div>
    <div id="t-manual"></div><div class="stats" id="t-stats"></div>
    <div class="tei-wrap"><div id="t-code"><pre class="code">Generando…</pre></div><aside class="vres" id="t-val"><span class="muted small">Validando…</span></aside></div>`;
  const run = async (body) => {
    $("#t-val").innerHTML = `<span class="muted small">Validando con el esquema DraCor…</span>`;
    try { showTEI(await api(`/api/proyectos/${S.p.id}/tei`, { method: "POST", body })); } catch (e) { toast(e.message, true); }
  };
  $("#t-gen").onclick = () => { if (S.p.tei_manual && !confirm("Hay una edición manual del XML. ¿Regenerarlo desde las etiquetas y perder esa edición?")) return; run({ regenerar: true }); };
  $("#t-edit").onclick = () => {
    S.teiEditing = true;
    $("#t-code").innerHTML = `<textarea class="xml" id="t-area" spellcheck="false"></textarea>`;
    $("#t-area").value = S.lastXML || "";
    ["#t-save", "#t-cancel"].forEach((s) => $(s).classList.remove("hidden")); $("#t-edit").classList.add("hidden");
  };
  $("#t-cancel").onclick = () => { S.teiEditing = false; run({}); ["#t-save", "#t-cancel"].forEach((s) => $(s).classList.add("hidden")); $("#t-edit").classList.remove("hidden"); };
  $("#t-save").onclick = async () => {
    try { showTEI(await api(`/api/proyectos/${S.p.id}/tei`, { method: "PUT", body: { xml: $("#t-area").value } })); S.p.tei_manual = true; S.teiEditing = false;
      ["#t-save", "#t-cancel"].forEach((s) => $(s).classList.add("hidden")); $("#t-edit").classList.remove("hidden"); toast("Edición guardada"); }
    catch (e) { toast(e.message, true); }
  };
  await flushLines();
  run({});
}
function javaWidget() {
  return `<div class="java-w"><button class="sm primary" data-java>Instalar Java portátil</button>
    <div class="bar hidden"><i></i></div><div class="tiny muted jmsg">Eclipse Temurin 21 (JRE de código abierto) se guarda en la carpeta <code>datos/java</code> de la aplicación; no se modifica el sistema.</div></div>`;
}
async function installJava(btn, onDone) {
  const w = btn.closest(".java-w") || btn.parentElement;
  const bar = $(".bar", w), msg = $(".jmsg", w);
  btn.disabled = true;
  try { await api("/api/java/instalar", { method: "POST" }); } catch (e) { btn.disabled = false; msg.innerHTML = `<span style="color:var(--err)">✗ ${esc(e.message)}</span>`; return; }
  bar?.classList.remove("hidden");
  const t = setInterval(async () => {
    const st = await api("/api/java").catch(() => null);
    if (!st) return;
    const j = st.job || {};
    if (bar) $("i", bar).style.width = j.total ? Math.round((100 * j.done) / j.total) + "%" : "8%";
    msg.textContent = (j.message || "") + (j.total > 1 ? ` · ${(j.done / 1048576).toFixed(0)} / ${(j.total / 1048576).toFixed(0)} MB` : "");
    if (!j.running) {
      clearInterval(t); btn.disabled = false;
      if (j.error) { msg.innerHTML = `<span style="color:var(--err)">✗ ${esc(j.error)}</span>`; toast("No se pudo instalar Java: " + j.error, true); }
      else { toast(`Java ${st.version || ""} instalado`); if (S.sys) S.sys.java = true; onDone && onDone(); }
    }
  }, 900);
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-java]");
  if (!b) return;
  installJava(b, () => { if (S.tab === "tei" && S.p) $("#t-gen")?.click(); });
});

function showTEI(r) {
  S.lastXML = r.xml;
  $("#t-manual").innerHTML = r.manual ? `<div class="banner">Estás viendo una versión del XML editada a mano. Si cambias etiquetas o personajes, pulsa «Generar y validar» para rehacerlo (se perderá la edición manual).</div>` : "";
  if (!S.teiEditing) $("#t-code").innerHTML = `<pre class="code">${hl(r.xml.length > 2500000 ? r.xml.slice(0, 2500000) + "\n…" : r.xml)}</pre>`;
  const st = r.stats || {};
  const names = { actos: "actos", escenas: "escenas", parlamentos: "parlamentos", acotaciones: "acotaciones", parrafos: "párrafos", versos: "versos", personajes: "personajes", paginas: "saltos de página" };
  $("#t-stats").innerHTML = Object.entries(names).map(([k, t]) => `<span class="pill"><b>${st[k] ?? 0}</b> ${t}</span>`).join("");
  const v = r.validation || {};
  const sec = (title, res, extra = "") => {
    if (!res) return "";
    if (res.skipped) return `<h3><i class="dot warn"></i>${title}</h3><p class="small muted">${esc(res.skipped)}</p>${res.need_java ? javaWidget() : ""}`;
    const msgs = res.messages || [];
    const errs = msgs.filter((m) => m.level !== "warning" && m.level !== "info");
    const ok = res.ok;
    return `<h3><i class="dot ${ok ? "ok" : "err"}"></i>${title}: ${ok ? "válido" : errs.length + " errores"}${msgs.length - errs.length ? ` · ${msgs.length - errs.length} avisos` : ""}</h3>${extra}
      ${msgs.length ? `<ul>${msgs.slice(0, 60).map((m) => `<li class="${m.level === "warning" ? "muted" : ""}">${m.line ? `<code>l. ${m.line}</code> ` : ""}${esc(m.msg)}</li>`).join("")}${msgs.length > 60 ? `<li>… ${msgs.length - 60} más</li>` : ""}</ul>` : ""}`;
  };
  const q = v.quick || [];
  const qe = q.filter((m) => m.level === "error");
  $("#t-val").innerHTML =
    sec("Relax NG de DraCor (jing)", v.rng) +
    sec("Schematron de DraCor", v.schematron) +
    `<h3><i class="dot ${qe.length ? "err" : "ok"}"></i>Comprobaciones de coherencia</h3>${q.length ? `<ul>${q.slice(0, 40).map((m) => `<li class="${m.level !== "error" ? "muted" : ""}">${esc(m.msg)}</li>`).join("")}</ul>` : `<p class="small muted">Todo en orden: ids únicos, todos los <code>@who</code> apuntan a un personaje.</p>`}
    <p class="tiny muted" style="margin-top:14px">Esquema compilado desde el ODD oficial de DraCor (<a href="https://dracor.org/doc/odd" target="_blank" rel="noopener">dracor.org/doc/odd</a>)${S.sys?.schema_version ? ", commit " + esc(S.sys.schema_version.slice(0, 7)) : ""}.</p>`;
}

boot();
