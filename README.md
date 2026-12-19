<p align="left"><img src="app/static/img/linhd-logo.png" alt="LINHD · UNED" height="56"></p>

# Marcador TEI-DraCor

**Aplicación local para etiquetar obras de teatro en XML-TEI conforme al esquema de [DraCor](https://dracor.org/doc/odd)**, a partir de PDF (con o sin capa de texto), imágenes o texto plano. Funciona sin servicios comerciales de inteligencia artificial: todo se ejecuta en el propio ordenador, con software libre y, solo si se quiere, con un modelo de lenguaje de pesos abiertos servido en local (por defecto, Gemma 4 a través de Ollama).

Desarrollada en el [LINHD · Laboratorio de Innovación en Humanidades Digitales](https://linhd.uned.es/) de la UNED, por Rocío Ortuño Casanova como continuación del experimento [DigiPhiLit/teatro-filipino](https://github.com/DigiPhiLit/teatro-filipino), ahora con interfaz.

![Pantalla de inicio](docs/capturas/01-inicio.png)

---

## Índice

1. [Qué hace](#1-qué-hace)
2. [Instalación](#2-instalación)
3. [Uso](#3-uso)
4. [Cómo se ha hecho](#4-cómo-se-ha-hecho)
5. [Resultados con las obras de prueba](#5-resultados-con-las-obras-de-prueba) · [Evaluación](#51-evaluación-cuantitativa-frente-al-estándar-de-referencia) · [Tiempos y equipo](#52-tiempos-de-proceso-modelos-y-equipo)
6. [Limitaciones y trabajo futuro](#6-limitaciones-y-trabajo-futuro)
7. [Estructura del código](#7-estructura-del-código)
8. [Licencias, créditos y referencias](#8-licencias-créditos-y-referencias)

---

## 1. Qué hace

| Paso | Qué ocurre | Herramienta |
|---|---|---|
| **1. Texto** | Lee la capa de texto del PDF y realiza un OCR para leer las páginas sin texto, o con texto de mala calidad | PyMuPDF · Tesseract. También se da la opción de descargar y usar un modelo de visión en local (VLM) para el OCR |
| **2. Estructura** | Etiqueta cada línea: acto, escena, reparto, hablante, parlamento en prosa o en verso, acotación, paratexto o ruido. | Reglas propias · opcionalmente un modelo abierto local |
| **3. Revisión** | La persona editora corrige etiquetas con el teclado, viendo la página original al lado; fusiona variantes de nombres de personaje; completa metadatos. | Interfaz web local |
| **4. TEI** | Se genera el XML basado en reglas (determinista) y se valida con el **Relax NG** y el **Schematron** oficiales de DraCor. | lxml · jing · SaxonC-HE |

Principios de diseño:

- **Sostenible y local.** Ningún dato sale del ordenador. Sin claves de API ni servicios de pago.
- **La IA es opcional y nunca escribe XML.** El modelo solo propone etiquetas (en JSON restringido por un esquema); el XML lo construye siempre el programa. Así se evitan los errores observados en el experimento anterior: `@who` inconsistentes, personajes duplicados, XML truncado o mal formado.
- **Siempre válido.** El TEI producido valida contra el esquema DraCor vigente (ODD de noviembre de 2026) sin intervención manual.
- **Revisión humana.** Cada etiqueta lleva una estimación de la confianza en su exactitud para revisar las que generan más dudas; los filtros llevan directamente a las líneas dudosas, y las correcciones manuales nunca se sobrescriben al reanalizar.

---

## 2. Instalación

### Requisitos

| Componente | Necesario | Para qué |
|---|---|---|
| Python ≥ 3.10 | sí | la aplicación |
| [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) con el idioma `spa` (y, si conviene, `tgl`, `lat`, `eng`) | sí, si hay páginas sin texto | OCR |
| Java (OpenJDK ≥ 11) | recomendado | validación Relax NG con jing (incluido) |
| [Ollama](https://ollama.com) y un modelo abierto | opcional | revisión con IA, OCR con modelo de visión |

**Linux (Debian/Ubuntu)**

```bash
sudo apt install python3-venv tesseract-ocr tesseract-ocr-spa tesseract-ocr-tgl tesseract-ocr-lat default-jre
./iniciar.sh            # crea .venv, instala dependencias y abre http://127.0.0.1:8000
```

**macOS** (con [Homebrew](https://brew.sh))

```bash
brew install python tesseract tesseract-lang openjdk
./iniciar.sh
```

**Windows**: instale Python desde python.org, Tesseract desde el [instalador de UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) (marque el idioma español y añada Tesseract al PATH) y un JRE (p. ej. [Adoptium](https://adoptium.net)). Después, doble clic en `iniciar.bat`.

**Docker** (todo incluido, también Ollama):

```bash
docker compose up --build
docker compose exec ollama ollama pull gemma4:26b    # opcional, para la IA
# → http://localhost:8000
```

### IA local (opcional)

```bash
# instale Ollama desde https://ollama.com y después:
ollama pull gemma4:26b     # recomendado (mezcla de expertos, ~4 B parámetros activos, ~18 GB)
ollama pull gemma4:e4b     # alternativa para equipos modestos; también sirve para OCR con visión
```

En la aplicación, **Ajustes** permite elegir el servidor (Ollama o cualquier servidor local compatible con la API de OpenAI: llama.cpp, LM Studio, vLLM), la dirección y el modelo, y probar la conexión. Variables de entorno equivalentes: `OLLAMA_HOST`, `MARCADOR_MODELO`, `MARCADOR_MODELO_VISION`. Los proyectos se guardan en `datos/proyectos/` (o en `MARCADOR_DATOS`).

### Instalación manual

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app                 # opciones: --port 8000 --host 127.0.0.1 --sin-navegador
python -m pytest -q           # pruebas (pip install -r requirements-dev.txt)
```

---

## 3. Uso

### 3.1 Subir una obra

En la portada hay un hueco al que se arrastra el PDF (o TXT, JPG, PNG, TIFF) y se eligen el idioma del OCR (`spa`, `spa+tgl` para obras con pasajes en tagalo, `spa+lat`…), el motor de OCR y la forma de la obra (detectar prosa y verso, o forzar una de las dos). El análisis inicial siempre es por reglas (instantáneo), pero se da la posibilidad de usar un modelo de IA en local después, si se quiere.

### 3.2 Páginas

![Páginas](docs/capturas/02-paginas.png)

Miniaturas con el método de lectura (capa de texto u OCR) y una barra de calidad estimada. Para cada página se puede:

- asignar su función: **Obra**, **Preliminares** (`<front>`), **Apéndices** (`<back>`: críticas, notas finales) o **Excluir** (anuncios, retratos, páginas en blanco). La aplicación propone ya una asignación: excluye páginas sin texto útil y manda a apéndices lo que sigue al «TELÓN» o «FIN» posterior a la última escena;
- corregir el texto a mano;
- repetir el OCR con Tesseract o con el modelo de visión configurado.

Tras cambiar páginas, un aviso invita a **reanalizar**; se conservan las etiquetas corregidas a mano en las líneas que no han cambiado.

### 3.3 Estructura

![Estructura](docs/capturas/03-estructura.png)

Todas las líneas de la obra, agrupadas por página, con su etiqueta en color, la confianza (punto a la derecha: verde, ámbar, rojo) y el origen (reglas, «IA» o «✎» corregida a mano). A la derecha, la imagen de la página (clic para ampliarla).

| Tecla | Etiqueta | TEI |
|---|---|---|
| `h` | Hablante | `sp[@who]/speaker` |
| `t` | Parlamento (prosa) | `sp/p` |
| `v` | Parlamento (verso) | `sp/l` (o `lg/l` fuera de un parlamento) |
| `a` | Acotación | `stage` |
| `c` | Acto / jornada | `div[@type='act']/head` |
| `e` | Escena / cuadro | `div[@type='scene']/head` |
| `p` | Paratexto | `front/div/p` o `back/div/p` |
| `d` | Encabezado del reparto | `castList/head` |
| `g` | Grupo del reparto | `castGroup/head` |
| `l` | Personaje del reparto | `castItem/role` + `roleDesc` |
| `k` | Actor/actriz | `castItem/actor` |
| `r` | Ruido (se ignora) | — |

`↑`/`↓` para moverse, `Mayús`+clic para seleccionar un tramo, `Ctrl`+clic para añadir líneas, doble clic o `Intro` para corregir el texto. En las líneas de hablante se puede ajustar qué parte es el nombre («Doña Teodora.») y cuál el parlamento. Los filtros permiten ver solo una etiqueta, solo las líneas dudosas (confianza < 70 %) o buscar texto.

Botones de análisis: **Reanalizar con reglas**, **Revisar dudosas con IA** (modo híbrido: el modelo solo ve los tramos con alguna línea dudosa) y **Revisar todo con IA**.

### 3.4 Personajes

![Personajes](docs/capturas/04-personajes.png)

Tabla editable de lo que irá a `particDesc/listPerson`: identificador (`xml:id`, validado con la regla de DraCor), nombre corto (`persName`), sexo (`FEMALE` / `MALE` / `UNKNOWN`, con el motivo de la propuesta), grupo (`personGrp`), número de parlamentos, formas en que aparece como hablante y descripción del reparto. Se puede:

- **fusionar** un personaje en otro (variantes de OCR como «Son Gonzaga» → «Sor Gonzaga», diminutivos);
- pulsar una **forma** para asignarla a otro personaje, a uno nuevo o a **varios a la vez** (p. ej. «CABALLEROS 1º y 2º» → `who="#caballero_1 #caballero_2"`);
- pedir al modelo local el sexo de los personajes «Desconocido».

### 3.5 Metadatos

![Metadatos](docs/capturas/05-metadatos.png)

Título y subtítulo, identificador DraCor (`fil000001`…), idioma, género (con el QID de Wikidata que admite la API de DraCor), Wikidata de la obra y de cada autor/a, fuente digital (con las bibliotecas habituales predefinidas: Biblioteca Virtual Miguel de Cervantes, Biblioteca Nacional de Filipinas, Biblioteca Nacional de Australia, BNE, Project Gutenberg), fuente original, fechas de escritura, impresión y estreno, licencia, y dos opciones de transcripción: conservar los paréntesis dentro de `<stage>` y marcar los saltos de página con `<pb n="…"/>`. Título, subtítulo, autoría, lugar, imprenta y año se proponen automáticamente a partir de las páginas preliminares.

### 3.6 TEI

![TEI](docs/capturas/06-tei.png)

**Generar y validar** produce el XML y lo valida en tres niveles (Relax NG, Schematron, coherencia interna), con recuento de actos, escenas, parlamentos, acotaciones, versos, personajes y saltos de página. El XML también puede **editarse a mano** y volver a validarse. Desde la cabecera del proyecto se descargan el TEI, el texto plano y el proyecto completo (`.marcador.json`, que se puede importar en otro ordenador).

### 3.7 Procesamiento por lotes (sin interfaz)

```bash
python scripts/procesar.py corpus/*.pdf --salida tei/ --prefijo fil
python scripts/procesar.py obra.pdf --modo hibrido --modelo gemma4:26b \
    --id fil000001 --titulo "El cablegrama fatal" --autor "Severino Reyes" \
    --wikidata-autor Q3548400 --impresion 1916 --estreno 1915-12-30 --fuente bvmc
```

Genera, por obra, el TEI y un `.marcador.json` que se puede importar en la interfaz para revisarla. La API REST del servidor está documentada en `http://127.0.0.1:8000/api/docs`.

---

## 4. Cómo se ha hecho

### 4.1 Punto de partida: el experimento anterior

Partimos del repositorio [teatro-filipino](https://github.com/DigiPhiLit/teatro-filipino) en el que comparábamos, sobre nueve obras filipinas en español, dos métodos de marcado TEI-DraCor: expresiones regulares y un modelo de lenguaje (`gemma-4-26b-a4b-it`, llamado por la API de Google) que recibía el texto completo y devolvía el XML. A partir de las conclusiones extraidas de la evaluación de ambos métodos, orientamos el diseño de esta aplicación:

- el modelo obtuvo mejor macro-F1 medio (0,818 frente a 0,596), pero sobreproducía parlamentos, duplicaba personajes y generaba `@who` inconsistentes, y necesitaba validación y posprocesado;
- las reglas eran deterministas y muy sólidas cuando la tipografía coincidía con aquella prevista, presente en las obras con las que se estaba trabajando, pero no funcionaba tan bien ante formatos distintos (incluía nombres de personaje sin mayúsculas, títulos de acto como hablantes, acotaciones cortas no detectadas, sin `<l>` ni `<roleDesc>`).

Además, aquel flujo partía de `.txt` ya transcritos, usaba una API comercial y no tenía interfaz de revisión. Y el propio estándar de referencia contenía un problema de validez: usaba el mismo `xml:id` en `<person>` y en `<role>` (lo que jing rechaza como «ID already defined»).

**Decisiones de diseño derivadas:**

1. Partimos del PDF, pero tenemos la opción de relectura con OCR solo donde haga falta, o de leer entero con OCR si es un PDF sin capa de texto.
2. Hemos integrado un sistema de reglas más robusto que el anterior generado con CODEX a partir del anterior, que es tolerante a errores de OCR, a dos estilos de hablante, a abreviaturas y ordinales, y que funciona tanto solo como de propuesta previa para una revisión con IA local.
3. La IA, local y de pesos abiertos, **solo corrige etiquetas línea a línea**, nunca escribe XML.
4. Un generador TEI por reglas (determinista) que revisa el xml y comprueba con el esquema de DRACOR que no haya errores (se asegura de que los ids sean diferentes para `castItem/role/@corresp` , y resuelve todos los `@who` contra `particDesc`).
5. Validación con el esquema oficial dentro de la propia aplicación.
6. Integra una interfaz pensada para la revisión filológica rápida.

### 4.2 Arquitectura

```
                     ┌──────────────── navegador (HTML + CSS + JS, sin dependencias) ───────────────┐
                     │  Inicio · Páginas · Estructura · Personajes · Metadatos · TEI · Créditos       │
                     └───────────────────────────────▲───────────────────────────────────────────────┘
                                                     │ JSON (FastAPI, 127.0.0.1)
 PDF / imagen / TXT ─► extract.py ─► classify.py ─► analyze.py ─► tei.py ─► validate.py ─► TEI-DraCor
                       │  PyMuPDF      reglas        personajes     lxml      jing (RNG)
                       │  Tesseract    + confianza   + IA opcional            SaxonC (Schematron)
                       └─ ocr.py ──────────────────── llm.py ──► Ollama / llama.cpp / LM Studio (local)
```

El servidor (FastAPI) guarda cada obra en una carpeta (`datos/proyectos/<id>/`: fuente, miniaturas de página y `proyecto.json` con páginas, líneas, personajes, metadatos y XML). Los procesos largos (extracción, OCR, análisis con IA) se ejecutan en segundo plano y la interfaz muestra su progreso.

### 4.3 Extracción del texto (`app/pipeline/extract.py`, `ocr.py`)

- **Capa de texto.** PyMuPDF devuelve, por línea, el texto, la caja (x0, x1, y), el cuerpo de letra y si es cursiva o negrita. Se respeta el orden del flujo de contenido, que en las capas OCR de las bibliotecas digitales sigue las columnas (importante en *Prisionera de amor*, digitalizada a doble página); solo si ese orden es caótico se reordena por columnas.
- **Calidad.** Cada página recibe una puntuación 0–1 que combina proporción de letras, palabras de una sola letra, longitud media de palabra y frecuencia de palabras funcionales del español. Por debajo de 0,55 (configurable) o sin texto, la página se rasteriza a 300 ppp, se normaliza el contraste y se pasa por OCR. Si el OCR no mejora la capa existente, se conserva la capa.
- **OCR con Tesseract** en modo de segmentación automática (`--psm 3`, que respeta columnas) y con `image_to_data`, para conservar también las cajas de línea: así el detector de verso funciona igual en páginas OCR que en páginas con capa.
- **OCR con modelo de visión** (opcional): la imagen se envía al modelo local con una instrucción de transcripción diplomática («no corrijas, no resumas»). Útil para mecanoscritos o impresos muy degradados.
- **TXT**: se admite texto plano (con `\f` como salto de página opcional); la «anchura» de línea es su longitud en caracteres.

### 4.4 Limpieza y función de las páginas

Se marcan como **ruido**: números de página; encabezados y pies corridos (texto que se repite en cabeza o pie de al menos tres páginas y casi nunca en otro sitio, para no confundirlo con un hablante que abre muchas páginas); restos de OCR (líneas de una letra, mayoría de símbolos); pies de ilustración («Caracterizado por el Sr. …», típicos de los impresos manileños) y páginas casi vacías entre páginas llenas. Al terminar la extracción se proponen funciones de página: *Excluir* si no hay texto útil; *Apéndices* para lo que sigue al primer «TELÓN»/«FIN» posterior a la última escena.

### 4.5 Clasificación por reglas (`app/pipeline/classify.py`)

1. **Encabezados.** Acto/jornada/cuadro y escena con comparación difusa (`difflib`), para aceptar erratas de OCR como «PRIMERA JORNDAD», «ESGENA» o «ESCENA 11» (por II), y ordinales en todas sus formas («I.a», «2.ª», «3.º», «ÚNICO», «FINAL», romanos). Se exige brevedad para no confundir con texto corrido; «ACTORES» queda excluido expresamente.
2. **Reparto.** Desde «PERSONAJES», «REPARTO», «DRAMATIS PERSONAE»… hasta el fin de la página (o la siguiente, si continúa con nombres). Distingue entradas, grupos («Hijos de María Luisa», «Sirvientes»: líneas en minúscula dentro de un reparto en mayúsculas, o terminadas en dos puntos), notas («La acción pasa en Madrid…», que cierran el reparto) y el formato de dos columnas **ACTORES / PERSONAJES** de *El cablegrama fatal*, donde cada actor se asocia al personaje que le sigue (`castItem/actor`).
3. **Paratexto.** Todo lo anterior al primer acto o escena.
4. **Vocabulario de hablantes.** Se reúnen (a) los nombres del reparto y (b) las formas candidatas que se repiten: en línea propia en mayúsculas (≥ 2 veces) o como prefijo «Nombre. Texto» / «NOMBRE.—Texto» (≥ 3 veces). Los candidatos en línea se calculan probando cada punto de los primeros 48 caracteres, de modo que «1.er Segador.», «D.a Teodora.» o «Dr. Katigbak.» se cortan bien; no se aceptan prefijos con comas ni sin parlamento detrás (evita «No.» o «Ave María.» como hablantes).
5. **Estilo dominante.** Si la obra pone el hablante en línea propia (como *Flor del Carmelo* o *El cablegrama fatal*), los hablantes «en línea» solo se aceptan si coinciden con el reparto; y una línea que sigue a un hablante en línea propia es siempre parlamento.
6. **Análisis secuencial del texto mediante reglas contextuales**. El programa recorre la obra línea por línea, teniendo en cuenta las etiquetas asignadas anteriormente para identificar la función de cada fragmento dentro de la estructura dramática. Así, por ejemplo, interpreta como acotaciones las descripciones situadas entre el encabezamiento de una escena y la primera intervención de un personaje.
7. **Verso o prosa.** Se distingue por bloques de parlamento: en prosa las líneas alcanzan el margen derecho del bloque (aunque haya sangría francesa); en verso terminan a alturas distintas. El cálculo se hace por página y por columna, y los bloques de dos líneas exigen además líneas cortas y mayúscula inicial. Un guion de corte de palabra descarta el verso. Se puede forzar prosa o verso para toda la obra.
8. **Confianza.** Cada decisión lleva una confianza (0,95 encabezados; 0,9 hablantes que casan con el reparto; 0,65–0,8 hablantes por frecuencia; 0,45–0,65 acotaciones por posición…). Es lo que usan el filtro «solo dudosas» y el modo híbrido de la IA.

### 4.6 Personajes (`app/pipeline/characters.py`, `analyze.py`)

- **Normalización de nombres**: mayúsculas sin tildes (conservando la Ñ), sin artículos, con abreviaturas desarrolladas («D.a»/«Dª» → Doña, «Gral.» → General, «Sra.», «Srta.», «Dr.»…) y **ordinales** separados («1.er», «I. ER», «2.o», «2.a», «Primer», «Segunda»), con cuidado de no confundir la «V» de «Vda.» con un romano.
- **Emparejamiento** de cada forma de hablante con el reparto: cada palabra del hablante debe ser prefijo de una palabra del nombre completo, en orden («EL M. DE P. PLATA» = «Marqués de Peña Plata»; «EL VIEJO GRAL» = «Un viejo General»), con tolerancia de una letra para palabras largas («GABALLERO»), comparación compacta para errores de segmentación («SORI NES» = «Sor Inés»), distinción de género («SEGADOR» ≠ «SEGADORA») y de ordinal. Solo se pueden omitir del nombre completo los **tratamientos** iniciales («Teodora» = «Doña Teodora»), no palabras de contenido («Plata» ≠ «Marqués de Peña Plata»).
- **Hablantes colectivos** con varios ordinales («CABALLEROS 1º y 2º») se resuelven en varios `@who`.
- **Identificadores** DraCor (`^[a-z]([-_a-z0-9]*[a-z0-9])?$`), sin tildes, con el ordinal al final (`segador_1`, `segadora_2`) y sin repetirse.
- **Nombre corto** para `persName`: si la forma usada como hablante es más breve y no está abreviada, se prefiere («Doña Teodora» en lugar de «D.ª Teodora Vda. de Monreal», que se conserva en `castItem/role`), tal como recomienda DraCor para la visualización de redes.
- **Sexo**: descripción del reparto («Hija de…», «esposo de…»), tratamientos (Doña, Sor, Madre / Don, Padre, General…), nombres propios frecuentes (incluidos filipinos), artículo y terminación del sustantivo («segadora», «criado»); grupos colectivos → `UNKNOWN` (o `FEMALE` para «Todas»). Siempre se muestra el motivo para que la persona editora lo confirme.
- **Tus decisiones se conservan**: al recalcular, se respetan ids, nombres, sexo y fusiones hechos a mano.

### 4.7 IA local opcional (`app/pipeline/llm.py`, `analyze.py`)

- **Servidores**: Ollama (API nativa `/api/chat`, con `format` = esquema JSON y `think: false` para los modelos con razonamiento) o cualquier servidor local compatible con OpenAI (`/v1/chat/completions` con `response_format: json_schema`).
- **Tarea**: el texto se divide en tramos de 40 líneas numeradas con 4 de contexto. Para cada línea, el modelo ve el texto, **la propuesta de las reglas** y la lista de personajes conocidos, y devuelve `{"lineas":[{"n", "etiqueta", "hablante"}]}`. Las etiquetas están restringidas a un `enum`; las respuestas fuera de rango se descartan. Dar la propuesta de las reglas mejora mucho a los modelos pequeños (corrigen en lugar de inventar).
- **Modos**: *híbrido* (solo los tramos con alguna línea de confianza < 0,7: rápido) y *completo*. Las líneas corregidas a mano nunca se envían a cambiar.
- **Personajes**: consulta aparte para el sexo y el carácter colectivo de los personajes `UNKNOWN`.
- **Trazabilidad**: las líneas cambiadas por la IA se marcan como tales en la interfaz, y el `revisionDesc` del TEI indica el método y el modelo usados.
- **Modelo por defecto**: `gemma4:26b` (Apache 2.0), de la misma familia que el modelo del experimento anterior, ahora ejecutado en local; `gemma4:e4b` para equipos con poca memoria y para OCR con visión.

### 4.8 Generación del TEI (`app/pipeline/tei.py`)

**Cabecera** (según las pautas del ODD de DraCor):

- `TEI/@xml:id` (patrón recomendado `^[a-z]+[0-9]{6}$`) y `@xml:lang`; instrucción `<?xml-model href="https://dracor.org/schema.rng"?>`.
- `titleStmt`: `title[@type='main']`, `title[@type='sub']`, `author/persName` (`forename`, `surname`) con `idno[@type='wikidata']` (solo el QID, como exige el Schematron), `respStmt` para la codificación.
- `publicationStmt`: `publisher[@xml:id='dracor']`, `idno[@type='URL']`, `availability/licence[@target]`.
- `sourceDesc`: `bibl[@type='digitalSource']` con `ref[@target]` y `availability`; `bibl[@type='originalSource']` (obligatorio) con `author`, `title`, `pubPlace`, `publisher`, `date[@when]`; `bibl[@type='wikidata']/idno`; `listEvent` con `event[@type='written'|'print'|'premiere']` (año, fecha o intervalo `notBefore`/`notAfter`, con `desc`).
- `profileDesc`: `particDesc/listPerson` con `person`/`personGrp`, `@xml:id`, `@sex` y `persName`/`name`; `textClass` con `keywords/term[@type='genreTitle']` y `classCode` del QID de Wikidata (Comedy Q40831, Tragedy Q80930, Libretto Q131084, Tragicomedy Q192881, Satyr play Q1050848).
- `revisionDesc/change[@when]` con el método.

**Texto**:

- `front`: `titlePage` (si se etiquetan título, subtítulo o autor), `div[@type='front']/p` para los paratextos y `castList` con `head`, `castGroup/head`, `castItem/role[@corresp='#id']`, `roleDesc` y `actor`.
- `body`: `div[@type='act'][@n]` › `div[@type='scene'][@n]` con `head`; `sp[@who]` › `speaker` (forma literal) + `p` / `l`; `stage` entre parlamentos o dentro de ellos (DraCor lo admite); `lg` para cantos sin hablante; numeración secuencial de actos y escenas (independiente de las erratas del original).
- `back`: `div[@type='back']/p` para lo que sigue al final de la obra.
- **Transcripción**: se resuelven los guiones de final de línea («cere-/monias», «desli¬/zando»), también entre páginas; los paréntesis de los parlamentos pasan a `<stage>` interno (conservando o no los paréntesis); los saltos de página del original se marcan con `<pb n="…"/>` dentro del elemento en que caen.
- Una acotación que está entre dos tramos del mismo parlamento se coloca dentro del `<sp>`; si va antes de otro hablante o de un encabezado, fuera.

### 4.9 Validación (`app/pipeline/validate.py`, `app/schema/`)

- **Esquema**: compilado desde el ODD oficial ([dracor-org/dracor-schema](https://github.com/dracor-org/dracor-schema), commit `a813454`, 19-11-2026) con la versión de TEI P5 que declara (4.12.0). Como no había `ant`, se reprodujo el *build* llamando directamente con Saxon a las XSLT de las TEI Stylesheets (`odd2odd.xsl` → `odd2relax.xsl`, `extract-isosch.xsl`), con una carpeta local que simula el servidor de la TEI para `p5subset.xml`. El procedimiento está en `scripts/actualizar_esquema.py --desde-odd`; sin argumentos, el script descarga `schema.rng` y `dracor.sch` de dracor.org.
- **Relax NG con jing** (Java). Se probó libxml2 (lxml): no logra compilar este esquema en más de cinco minutos; jing lo valida en menos de un segundo.
- **Schematron** sin Java: las reglas de DraCor usan XPath 2 (`every … satisfies`, `matches()`, `sch:let`, `current()`), así que se compilan a XSLT con el esqueleto ISO de referencia (incluido en lxml) —trasladando antes el `@role` de cada `rule` a sus `assert`/`report`, que el esqueleto XSLT 1 no admite— y el resultado se ejecuta con **SaxonC-HE** (paquete pip). Se probaron las fixtures del propio repositorio de DraCor (`tst000018-who-references`, `tst000013-sex`…): los errores esperados aparecen.
- **Comprobaciones propias**: buena formación, ids duplicados, `@who` sin personaje, personajes sin parlamentos, valores de sexo, patrón de ids y presencia de la fuente original.

### 4.10 Interfaz

FastAPI sirve una página única escrita en HTML, CSS y JavaScript sin bibliotecas ni CDN, de modo que funciona sin conexión. Fondo blanco, tipografía del sistema, serifa para el texto dramático, el rojo y el gris del logotipo del LINHD como únicos acentos, y un color por etiqueta. El logotipo se obtuvo de la web del LINHD (`linhd.uned.es`). La página **Créditos y referencias** (`/creditos`) recoge LINHD, DraCor, TEI, las bibliotecas de procedencia de los textos y todo el software usado.

### 4.11 Pruebas

`tests/test_pipeline.py` cubre ordinales e ids, emparejamiento de hablantes (incluidos los casos de OCR de las obras de prueba), sexo, encabezados, verso y acotaciones internas, extracción de TXT y la validez completa (jing + Schematron) de dos obras sintéticas, una con hablante en línea y otra con hablante en línea propia. La revisión con IA se probó de punta a punta con un servidor que imita la API de Ollama (esquema JSON, tramos, aplicación de cambios, sexo de personajes).

---

## 5. Resultados con las obras de prueba

Los TEI y proyectos resultantes están en [`ejemplos/`](ejemplos/) (solo reglas, sin IA ni revisión manual):

| Obra | Páginas | OCR | Actos | Escenas | Parlamentos | Versos | Acotaciones | Personajes con parlamento | Líneas dudosas | RNG | Schematron |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:-:|:-:|
| Severino Reyes, *El cablegrama fatal* (Manila, 1916) | 52 | 16 | 1 | 5 | 85 | 0 | 26 | 10 | 41 / 1 201 | ✔ | ✔ |
| Jesús Balmori, *Flor del Carmelo* | 64 | 2 | 4 | 19 | 408 | 87 | 62 | 11 | 69 / 1 492 | ✔ | ✔ |
| Rosa Sevilla de Alvero, *Prisionera de amor* (Manila, 1922) | 36 | 1 | 3 | 26 | 524 | 100 | 199 | 24 | 90 / 2 035 | ✔ | ✔ |

Las tres obras representan los casos que la aplicación debía resolver:

- ***El cablegrama fatal***: páginas con capa OCR y páginas escaneadas sin texto (retratos, críticas de prensa, anuncios), reparto a dos columnas actor/personaje, hablante en línea propia en mayúsculas con abreviaturas («EL M. DE P. PLATA») y erratas («GABALLERO 2º»), hablante colectivo («CABALLEROS 1º y 2º»), pies de foto y críticas de prensa tras el final (→ `back`). Unos 30 s por el OCR.
- ***Flor del Carmelo***: mecanoscrito con cubierta sin texto, jornadas con erratas («PRIMERA JORNDAD», «ESCENA 11»), prosa y verso alternos, versos sin mayúscula inicial, rezos a coro («TODAS»).
- ***Prisionera de amor***: digitalización a doble página (dos columnas), hablante en línea con punto («Doña Teodora. Venid amigos…»), ordinales («1.er Segador», «I. ER SEGADOR»), sangría francesa, canciones en español y en tagalo, acotaciones entre paréntesis dentro de los parlamentos.

Qué queda para la revisión humana (lo marcan los filtros de dudas y la tabla de personajes): variantes que conviene fusionar («En ordenanza»/«El Ordenanza», «Son Gonzaga»/«Sor Gonzaga», diminutivos como «Berting»/«Alberting»), acotaciones sin paréntesis dentro de un parlamento, un parlamento en prosa que sigue a un poema dentro del mismo `<sp>`, y algún hablante cuyo nombre el OCR ha deformado. Son exactamente los casos para los que está pensada la revisión con IA en modo híbrido.

### 5.1 Evaluación cuantitativa frente al estándar de referencia

**Las reglas obtuvieron un F1 de personajes superior en las siete obras que se procesaron también con IA.** Con el modelo local `qwen2.5:3b`, la revisión conservó la exhaustividad media de cada grupo, pero añadió numerosos falsos positivos. Para estas obras recomendamos comenzar con las reglas y revisar manualmente el reparto y las líneas dudosas.

Evaluamos **15 obras en 22 ejecuciones**, sin corrección manual. Comparamos seis obras de la Biblioteca Virtual Miguel de Cervantes y *Judas Macabeo* con sus ediciones en [DraCor](https://dracor.org) (corpus `span` y `cal`). Para las ocho obras filipinas, procesadas solo con reglas, utilizamos el [marcado manual del experimento anterior](https://github.com/DigiPhiLit/teatro-filipino/tree/main/data/tei_gold_standard).

#### Qué se mide

- **Personajes.** Emparejamos los nombres normalizados de los elementos `<person>` por igualdad o inclusión de una cadena en otra, sin reutilizar el mismo nombre generado. La precisión indica qué proporción de los nombres generados encuentra correspondencia. La exhaustividad indica qué proporción de los nombres de referencia se recupera. F1 es la media armónica de ambas.
- **Similitud textual.** El índice de Jaccard divide el número de palabras distintas comunes a ambas versiones entre el total de palabras distintas de su unión. Se toma todo el texto contenido en los elementos `<sp>` del cuerpo de la obra. La medida ignora orden, frecuencia y atribución a hablantes. Un valor alto puede coexistir con errores de segmentación.
- **Estructura.** Comparamos los recuentos de parlamentos, actos y escenas. La coincidencia de los totales por sí sola no garantiza que coincidan sus límites.

#### Comparación sobre las mismas obras

Cada par de filas presenta las medias de un mismo grupo. La revisión completa abarcó las cuatro primeras obras de la tabla individual y la híbrida se aplicó a los tramos dudosos de las tres siguientes. Los dos modos de IA se probaron en grupos distintos.

| Configuración | Obras | Precisión | Exhaustividad | F1 de personajes | Jaccard |
|---|---:|---:|---:|---:|---:|
| Solo reglas | 4 | 0,75 | 0,82 | 0,79 | 0,80 |
| Reglas + IA completa | 4 | 0,36 | 0,82 | 0,48 | 0,79 |
| Solo reglas | 3 | 0,60 | 0,96 | 0,73 | 0,97 |
| Reglas + IA híbrida | 3 | 0,15 | 0,96 | 0,26 | 0,96 |

#### Resultados por obra

Cada celda indica **F1 de personajes / Jaccard**. El guion señala que la configuración no se probó.

| Obra | Solo reglas | Reglas + IA completa | Reglas + IA híbrida |
|---|---:|---:|---:|
| Teresa (Clarín) | 0,84 / 0,97 | 0,37 / 0,97 | — |
| Asclepigenia (Valera) | 0,86 / 0,96 | 0,75 / 0,96 | — |
| La venganza de Atahualpa (Valera) | 0,92 / 0,95 | 0,52 / 0,94 | — |
| Judas Macabeo (Calderón) | 0,52 / 0,30 | 0,28 / 0,32 | — |
| Casandra (Galdós) | 0,75 / 0,98 | — | 0,29 / 0,97 |
| Mancha que limpia (Echegaray) | 0,59 / 0,96 | — | 0,16 / 0,95 |
| A fuerza de arrastrarse (Echegaray) | 0,83 / 0,97 | — | 0,33 / 0,96 |
| Alma Filipina | 0,36 / 0,69 | — | — |
| Brumas y voces | 0,41 / 0,64 | — | — |
| El Consejo de los Dioses (Rizal) | 0,27 / 0,26 | — | — |
| Filipinas: Auto histórico satírico | 0,73 / 0,73 | — | — |
| Filipinizad a los filipinos | 0,40 / 0,23 | — | — |
| Fortalezas | 0,67 / 0,47 | — | — |
| José, el carpintero | 0,57 / 0,45 | — | — |
| Solo entre las sombras | 0,77 / 0,55 | — | — |

En *Mancha que limpia*, el reparto pasó de 19 entradas con reglas a 94 tras la revisión híbrida. El modelo fragmentó parlamentos largos e interpretó las primeras palabras de algunos fragmentos como nombres de hablantes. En *Judas Macabeo*, la similitud textual mejoró ligeramente (de 0,30 a 0,32) mientras el F1 de personajes cayó de 0,52 a 0,28.

El formato de entrada también influyó. En *El Consejo de los Dioses*, las reglas no reconocieron encabezados como `=ACTO UNICO=` y clasificaron gran parte del texto como preliminares. En *Filipinizad a los filipinos* la capa de texto era deficiente. *Judas Macabeo* y *José, el carpintero* requirieron OCR por carecer de capa de texto. Conviene comprobar la transcripción y el inicio del cuerpo de la obra antes de revisar los personajes.

### 5.2 Tiempos de proceso, modelos y equipo

Las pruebas se realizaron en un portátil con Windows 11 de 64 bits, Intel Core Ultra 7 255H (16 núcleos, 2,0 GHz de base), 64 GB de RAM a 5600 MT/s, gráfica integrada Intel Arc 140T y 1,82 TB de almacenamiento. Ollama ejecutó `qwen2.5:3b` íntegramente en CPU. Se eligió este modelo pequeño para evaluar el uso local sin GPU dedicada.

Medimos el tiempo desde la carga del archivo hasta el fin del análisis, excluidas la generación y la validación del TEI. Entre paréntesis figuran las páginas con OCR cuando se desglosaron y, en las columnas de IA, los tramos de 40 líneas enviados al modelo.

| Obra | Páginas | Solo reglas | Reglas + IA completa | Reglas + IA híbrida |
|---|---:|---:|---:|---:|
| Teresa (Clarín) | 35 | 6 s | 3 h 44 min (24)¹ | — |
| Asclepigenia (Valera) | 29 | 4 s | 2 h 58 min (17)¹ | — |
| La venganza de Atahualpa (Valera) | 67 | 10 s | 3 h 31 min (42)¹ | — |
| Judas Macabeo (Calderón) | 40 | 1 min 3 s² | 1 h 57 min (85) | — |
| Casandra (Galdós) | 94 | 1 min 10 s² | — | 55 min (31 de 62) |
| Mancha que limpia (Echegaray) | 113 | 1 min 12 s² | — | 60 min (35 de 71)³ |
| A fuerza de arrastrarse (Echegaray) | 130 | 18 s | — | 1 h 20 min (48 de 77) |
| Alma Filipina | 32 (4) | 3 min 20 s⁴ | — | — |
| Brumas y voces | 53 | 3 min 38 s⁴ | — | — |
| El Consejo de los Dioses (Rizal) | 8 | 27 s⁴ | — | — |
| Filipinas: Auto histórico satírico | 30 (4) | 1 min 42 s⁴ | — | — |
| Filipinizad a los filipinos | 62 (4) | 3 min 8 s⁴ | — | — |
| Fortalezas | 60 | 3 min 9 s⁴ | — | — |
| José, el carpintero | 46 (46) | 5 min 56 s⁴ | — | — |
| Solo entre las sombras | 130 | 3 min 50 s⁴ | — | — |

- ¹ Estas tres pruebas compartieron Ollama con otras siete ejecuciones. La única medición de IA completa sin interferencias fue la de *Judas Macabeo*.
- ² Las tres ejecuciones con reglas se lanzaron en paralelo.
- ³ La revisión híbrida coincidió unos nueve minutos con el lote filipino.
- ⁴ Las ocho obras filipinas se procesaron simultáneamente y compartieron CPU con la revisión de *Mancha que limpia*.

Con capa de texto, las reglas tardaron alrededor de 0,1–0,2 s por página en pruebas como *Asclepigenia* y *A fuerza de arrastrarse*. La revisión con IA en CPU requirió unos 80–110 s por tramo en las pruebas sin competencia intensa. La carga simultánea y las necesidades de OCR limitan la comparación de tiempos entre obras.

---

## 6. Limitaciones y trabajo futuro

- Las reglas están pensadas para impresos teatrales en español de los siglos XIX–XX. Es probable que las obras en otras lenguas o tradiciones tipográficas funcionen peor sin IA (por eso se ofrece la opción).
- No se corrige el OCR para no introducir errores de normalización; se puede editar el texto por página o usar el OCR con modelo de visión.
- No se marcan aún `xml:lang` de pasajes en otras lenguas (y en las obras filipinas harían falta, por ejemplo, para marcar los cantos en tagalo de *Prisionera de amor*), ni `@part` de versos partidos (no hay una mayoría de parlamentos en verso en las obras que manejamos), ni relaciones entre personajes (`listRelation`). Son extensiones naturales: detección de lengua por parlamento y, con IA, relaciones a partir de `roleDesc`.
- La evaluación del apartado 5.1 se limita a un modelo pequeño y a salidas sin revisión humana. Queda por probar modelos mayores y medir el efecto de restringir la selección de hablantes al reparto conocido.
- El F1 de personajes evalúa el inventario de nombres. Queda pendiente evaluar la atribución de cada parlamento (`@who`) y las etiquetas línea a línea.
- La validación Relax NG necesita Java; sin él, se ejecutan el Schematron y las comprobaciones propias.

---

## 7. Estructura del código

```
marcador-tei/
├── app/
│   ├── main.py              # servidor FastAPI y API REST
│   ├── project.py           # proyectos en disco y trabajos en segundo plano
│   ├── __main__.py          # python -m app
│   ├── pipeline/
│   │   ├── extract.py       # PDF/imagen/TXT → páginas y líneas con geometría; calidad
│   │   ├── ocr.py           # Tesseract y OCR con modelo de visión
│   │   ├── classify.py      # clasificación de líneas por reglas
│   │   ├── characters.py    # normalización, emparejamiento, ids y sexo de personajes
│   │   ├── analyze.py       # orquestación, revisión con IA, metadatos sugeridos
│   │   ├── llm.py           # cliente para Ollama / servidores compatibles con OpenAI
│   │   ├── tei.py           # construcción del TEI-DraCor
│   │   └── validate.py      # jing, Schematron con SaxonC, comprobaciones propias
│   ├── schema/              # dracor.rng, dracor.sch, Schematron compilado, jing.jar
│   └── static/              # index.html, app.js, styles.css, creditos.html, logo LINHD
├── scripts/
│   ├── procesar.py          # modo por lotes
│   └── actualizar_esquema.py
├── tests/test_pipeline.py
├── ejemplos/                # TEI y proyectos de las tres obras de prueba
├── docs/capturas/
├── iniciar.sh · iniciar.bat · Dockerfile · docker-compose.yml · requirements.txt
```

---

## 8. Licencias, créditos y referencias

**Código**: AGPL-3.0 (ver `LICENSE`), por compatibilidad con PyMuPDF. Si se sustituye PyMuPDF por una biblioteca con licencia permisiva, el resto del código puede relicenciarse.
**Esquema DraCor** (`app/schema/dracor.*`): CC BY 4.0, © proyecto DraCor. **Jing**: BSD-3. **Logotipo del LINHD**: identificación institucional, © LINHD-UNED.
**Textos de prueba**: según las condiciones de las bibliotecas de procedencia.

### Créditos

- **LINHD · Laboratorio de Innovación en Humanidades Digitales**, UNED — <https://linhd.uned.es/>
- **DraCor · Drama Corpora Project** — <https://dracor.org> · pautas: <https://dracor.org/doc/odd> · esquema: <https://github.com/dracor-org/dracor-schema>
- **Biblioteca Virtual Miguel de Cervantes** — <https://www.cervantesvirtual.com/> (fuente de *El cablegrama fatal* y *Flor del Carmelo*)
- **Biblioteca Nacional de Filipinas** (National Library of the Philippines) — <https://web.nlp.gov.ph/>
- **Biblioteca Nacional de Australia** (National Library of Australia) — <https://www.nla.gov.au/>
- **Software**: Tesseract OCR, pytesseract, PyMuPDF, lxml (con el esqueleto ISO Schematron), SaxonC-HE, Jing, OpenJDK, FastAPI, Uvicorn, Pillow, Requests, Ollama, TEI Stylesheets; modelo Gemma 4 (Google DeepMind, Apache 2.0).

### Referencias

- Álvarez, Andrea, Cristina Jiménez y Rocío Ortuño Casanova. *Teatro filipino en español: corpus, marcado TEI-DraCor y evaluación de métodos automáticos*. Repositorio GitHub, 2026. <https://github.com/DigiPhiLit/teatro-filipino>
- Fischer, Frank, Ingo Börner, Mathias Göbel, Angelika Hechtl, Christopher Kittel, Carsten Milling y Peer Trilcke. «Programmable Corpora: Introducing DraCor, an Infrastructure for the Research on European Drama». *Proceedings of DH2019*, Utrecht, 2019. doi:[10.5281/zenodo.4284002](https://doi.org/10.5281/zenodo.4284002)
- TEI Consortium. *TEI P5: Guidelines for Electronic Text Encoding and Interchange*, versión 4.12.0. <https://tei-c.org/guidelines/p5/>
- Smith, Ray. «An Overview of the Tesseract OCR Engine». *Ninth International Conference on Document Analysis and Recognition (ICDAR 2007)*, 2007.

**Cómo citar**: Ortuño Casanova, Rocío. *Marcador TEI-DraCor: etiquetado de obras de teatro en XML-TEI con herramientas abiertas*, versión 1.0, 2026.

## Revisión 1.0.4

En el análisis por reglas de prosa o forma automática, el Marcador compara la sangría y el cuerpo de letra con los de las líneas largas de cada página. Si hay al menos tres líneas de referencia, propone como acotaciones los bloques estrechos desplazados a la derecha y en cuerpo menor. Para una línea aislada exige además una fórmula escénica como «Con ansiedad.» o «Mutis por la derecha.». Las propuestas reciben confianza 0,66 para facilitar el repaso. La regla necesita datos tipográficos y puede dejar fuera indicaciones cortas o en el margen habitual. En Estructura se resaltan también los paréntesis simples dentro de una misma línea de diálogo.

En Metadatos se puede elegir entre 20 fuentes o escribir otra. Al cambiar de biblioteca se actualiza la dirección genérica, conservando un enlace específico ya escrito. Sustituir siempre la portada institucional por la ficha del ejemplar si está disponible.

Las nuevas reglas se aplican al analizar obras. En un proyecto ya corregido, guardar antes una copia del JSON y evitar repetir el análisis completo si se quieren conservar los ajustes manuales.

## Declaración de uso de IA

Las modificaciones de las reglas de reconocimiento de acotaciones y las ampliaciones de la documentación de la versión 1.0.4 se realizaron con asistencia de Codex de OpenAI, identificado en la sesión como basado en GPT-6. El mismo modelo se ha utilizado para realizar un primer borrador de este READ.ME

