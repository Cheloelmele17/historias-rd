#!/usr/bin/env python3
# Estilo nuevo de Daily Fact Drop: una escena por frase (2 a 4 s), gráficos animados, subtítulos arriba,
# mascota "Drip" (una gota menta) y sonidos suaves. Lo usa hacer_video.py; si algo falla, sale el estilo viejo.
#   planear()   -> divide la narración en escenas con los tiempos reales de cada palabra
#   elegir()    -> la IA busca y escoge una foto o clip que corresponda a CADA frase (o ninguna -> escena gráfica)
#   renderizar()-> dibuja cuadro por cuadro con Pillow y lo pasa directo a ffmpeg
import difflib, json, math, random, re, subprocess, time, wave
from PIL import Image, ImageDraw, ImageFilter, ImageOps

MENTA = (46, 242, 194)
NOCHE = (20, 17, 43)
VIOLETA = (92, 64, 214)
BLANCO = (255, 255, 255)
FPS = 30


# =============================== utilidades ===============================
def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def resorte(t, desde=0.55):
    """Escala con rebote: empieza en 'desde', se pasa un poquito de 1 y se asienta."""
    if t <= 0:
        return desde
    return 1 + (desde - 1) * math.exp(-7 * t) * math.cos(13 * t)


# =============================== 1. palabras y escenas ===============================
UNIDADES_TXT = ("million|billion|trillion|thousand|percent|grams|kilograms|milligrams|millimeters|centimeters|meters|kilometers|miles|"
                "pounds|ounces|tons|feet|inches|gallons|liters|hours|minutes|days|years|people|employees|workers|copies|units|cents|dollars|"
                "degrees|stores|cars|planes|tickets|bars|coins|pieces|times|metres|centimetres|millimetres|micrometres|micrometers|kilometres|yards")
NUM_RE = re.compile(r"(\$)?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(\s*(?:%|(?:" + UNIDADES_TXT + r")\b))?", re.I)
UNIDAD = {"%": "PERCENT"}


def alinear(palabras_tts, texto):
    """Pone a cada palabra del texto (con su puntuación) el tiempo que dijo edge-tts.
    Así los subtítulos nunca juntan el final de una frase con el comienzo de otra."""
    tokens = texto.split()
    if not tokens:
        return []
    if not palabras_tts:
        return None
    a = [norm(t) for t in tokens]
    b = [norm(p[2]) for p in palabras_tts]
    tiempos = [None] * len(tokens)
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            ini, fin, _ = palabras_tts[blk.b + k]
            tiempos[blk.a + k] = (ini, fin)
    # lo que no coincidió (unidades, números escritos distinto) se reparte entre los vecinos
    i = 0
    while i < len(tokens):
        if tiempos[i] is not None:
            i += 1
            continue
        j = i
        while j < len(tokens) and tiempos[j] is None:
            j += 1
        ant = tiempos[i - 1][1] if i > 0 else 0.0
        sig = tiempos[j][0] if j < len(tokens) else (palabras_tts[-1][1] + 0.4)
        paso = max(sig - ant, 0.05) / (j - i)
        for k in range(i, j):
            tiempos[k] = (ant + paso * (k - i), ant + paso * (k - i + 1))
        i = j
    return [(tiempos[k][0], tiempos[k][1], tokens[k]) for k in range(len(tokens))]


def es_anio(tok_num, unidad, dolar):
    tok_num = tok_num.rstrip("s")
    return not dolar and not unidad and re.fullmatch(r"1[0-9]{3}|20[0-9]{2}", tok_num) is not None


def numeros_de(texto):
    """Números que dice la frase (salen de la narración ya verificada; nada inventado)."""
    out = []
    for m in NUM_RE.finditer(texto):
        dolar, n, uni = m.group(1), m.group(2), (m.group(3) or "").strip().lower()
        try:
            valor = float(n.replace(",", ""))
        except ValueError:
            continue
        anio = es_anio(n, uni, dolar)
        if anio and texto[m.end():m.end() + 1] == "s":  # "the 1960s"
            n = n + "s"
        out.append({"texto": n, "valor": valor, "dolar": bool(dolar), "unidad": UNIDAD.get(uni, uni.upper()), "anio": anio})
    return out


def frases(tokens):
    """Agrupa las palabras alineadas en frases (termina en . ! ?)."""
    out, act = [], []
    abrev = {"mr.", "mrs.", "ms.", "dr.", "st.", "jr.", "sr.", "inc.", "co.", "corp.", "ltd.", "vs.", "u.s.", "no.", "mt.", "ft."}
    for k, t in enumerate(tokens):
        act.append(t)
        w = t[2]
        siguiente = tokens[k + 1][2] if k + 1 < len(tokens) else ""
        if w.endswith(".") and (w.lower() in abrev or re.fullmatch(r"[A-Z]\.", w) or (siguiente[:1].islower())):
            continue  # "Milton S. Hershey", "U.S. Army": no es fin de frase
        if re.search(r"[.!?][\"')\]]*$", w):
            out.append(act)
            act = []
    if act:
        out.append(act)
    return out


def partir(fr, maximo=4.2):
    """Una frase larga se parte en coma (o a la mitad) para que cada escena dure de 2 a 4 s."""
    dur = fr[-1][1] - fr[0][0]
    if dur <= maximo or len(fr) < 6:
        return [fr]
    medio = (fr[0][0] + fr[-1][1]) / 2
    validos = [k for k in range(2, len(fr) - 2) if fr[k][0] - fr[0][0] >= 1.8 and fr[-1][1] - fr[k][0] >= 1.8]
    # no cortar en medio de un nombre ("William F. | Semple", "Lopez de Santa | Anna")
    def _en_nombre(k):
        a, b = fr[k - 1][2], fr[k][2]
        if re.fullmatch(r"[A-Z]\.", a) or a.lower() in ("mr.", "mrs.", "ms.", "dr.", "st.", "gen.", "de", "da", "del", "van", "von", "la", "le"):
            return True
        c = fr[k + 1][2] if k + 1 < len(fr) else ""
        if a[:1].isupper() and b.lower() in ("de", "da", "del", "van", "von", "la", "le") and c[:1].isupper():
            return True
        return a[:1].isupper() and b[:1].isupper() and not re.search(r"[,;:.!?]$", a)
    validos = [k for k in validos if not _en_nombre(k)] or validos
    if not validos:
        return [fr]
    mejores = [k for k in validos if re.search(r"[,;:]$", fr[k - 1][2])]
    corte = min(validos, key=lambda k: abs(fr[k][0] - medio) - (0.8 if k in mejores else 0))
    return partir(fr[:corte], maximo) + partir(fr[corte:], maximo)


CAP_RE = re.compile(r"^Chapter (\d+)[:.]\s*(.*?)[.!]?$", re.I)


def set_fps(v):
    """El short va a 30 cuadros por segundo; el video largo a 24 (tarda menos y pesa menos)."""
    global FPS
    FPS = v


def planear(tokens, dur_voz, max_anios=4):
    """tokens: [(ini, fin, palabra)] de toda la narración + el cierre hablado. Devuelve escenas.
    En el video largo, las frases "Chapter 2: The Rivalry." son la portada de cada capítulo."""
    grupos = []
    lista = frases(tokens)
    for k, fr in enumerate(lista):
        partes = [fr] if k == len(lista) - 1 else partir(fr)
        grupos += [(p, k) for p in partes]
    # escenas muy cortas se juntan con la siguiente (sin pasar de 4.5 s ni juntar con el cierre)
    unidas = []
    for p, k in grupos:
        if unidas and k != len(lista) - 1:
            prev, kp = unidas[-1]
            es_cap = CAP_RE.match(" ".join(w for _, _, w in prev)) or CAP_RE.match(" ".join(w for _, _, w in p))
            if kp != len(lista) - 1 and not es_cap and (prev[-1][1] - prev[0][0] < 1.6 or p[-1][1] - p[0][0] < 1.0) \
                    and p[-1][1] - prev[0][0] <= 4.5 and not prev[-1][2].endswith("?"):
                unidas[-1] = (prev + p, k)
                continue
        unidas.append((p, k))
    escenas = []
    for idx, (p, k) in enumerate(unidas):
        ini = 0.0 if idx == 0 else p[0][0]
        escenas.append({"i": idx, "palabras": p, "texto": " ".join(w for _, _, w in p), "ini": ini,
                        "cierre": k == len(lista) - 1})
    for a, b in zip(escenas, escenas[1:]):
        a["fin"] = b["ini"]
    escenas[-1]["fin"] = dur_voz
    # tipo de cada escena (lo decide el programa con lo que dice la frase, no la IA)
    finales = [e["i"] for e in escenas[-5:] if "?" in e["texto"] and not e["cierre"]]
    ultima_pregunta = min(finales, default=None)  # desde la primera pregunta del final hasta el cierre
    for e in escenas:
        nums = numeros_de(e["texto"])
        anios = [n for n in nums if n["anio"]]
        grandes = [n for n in nums if not n["anio"] and (n["dolar"] or n["unidad"] or n["valor"] >= 100)]
        cap = CAP_RE.match(e["texto"])
        if e["cierre"]:
            e["tipo"] = "cierre"
        elif cap:
            e["tipo"], e["cap_n"], e["cap_titulo"] = "capitulo", int(cap.group(1)), cap.group(2).strip()
        elif e["i"] == 0:
            e["tipo"] = "gancho"
        elif ultima_pregunta is not None and e["i"] >= ultima_pregunta:
            e["tipo"] = "pregunta"
        elif len(grandes) == 2 and grandes[0]["unidad"] == grandes[1]["unidad"] and grandes[0]["valor"] != grandes[1]["valor"] \
                and grandes[0]["dolar"] == grandes[1]["dolar"]:
            e["tipo"], e["numeros"] = "barras", grandes
        elif grandes:
            e["tipo"], e["numero"] = "numero", grandes[0]
        elif anios:
            e["tipo"], e["anio"] = "anio", anios[0]["texto"]
        else:
            e["tipo"] = "medio"  # foto o clip; si no aparece nada que pegue, pasa a "texto"
    # pocas líneas de tiempo (máx. 4) y nunca dos seguidas: las demás vuelven a ser foto/clip
    usadas = 0
    for k, e in enumerate(escenas):
        if e["tipo"] != "anio":
            continue
        if usadas >= max_anios or (k > 0 and escenas[k - 1]["tipo"] == "anio"):
            e["tipo"] = "medio"
        else:
            usadas += 1
    # lo mismo con los números gigantes: nunca dos seguidos
    for k, e in enumerate(escenas[1:], 1):
        if e["tipo"] in ("numero", "barras") and escenas[k - 1]["tipo"] in ("numero", "barras"):
            e["tipo"] = "medio"
    return escenas


# =============================== 2. IA: búsquedas y elección de fotos/clips ===============================
SISTEMA_PLAN = """You plan the visuals of a vertical short video, scene by scene. Each scene is one sentence (or part of one) of the narration.
For EVERY scene give:
- "foto": a Wikimedia Commons search (2 to 6 English words) for a REAL photo of exactly what THIS sentence talks about (names of the company, person, place, object and era are welcome).
- "clip": a stock-video search (2 to 4 generic English words, things a camera can film today, no brand or people names) that shows what THIS sentence says
  AND includes the main object of the video when it fits (for a video about face masks: "person wearing face mask", not just "droplets"). If nothing filmable fits, use "".
- "clave": ONE word copied exactly from the scene text, the most important one (a number if there is one).
- "frase": 1 to 4 CONSECUTIVE words copied exactly from the scene text, the punchline to show huge on screen.
- "etiqueta": 1 to 3 words copied exactly from the scene text that say WHAT a number or year in it refers to ("" if none).
Also choose "categoria": the ONE label from this list that really fits the topic: {cats}.
And "fondo": a stock-video search (2 to 4 generic words) for a calm background video of the main topic (e.g. "sewing machine closeup").
Reply ONLY JSON: {{"categoria": "...", "fondo": "...", "escenas": [{{"i": 0, "foto": "...", "clip": "...", "clave": "...", "frase": "...", "etiqueta": "..."}}]}}"""

SISTEMA_ELEGIR = """You pick the picture for each scene of a short fact video. For every scene I give the sentence being spoken and a list of
candidate pictures (P = real photo from Wikimedia Commons with its file name and description, C = stock video with its description).
Pick the ONE candidate that best shows what THAT sentence is about. PREFER A VIDEO (C) whenever it really shows what the sentence says:
motion keeps people watching. Use a real photo (P) when the sentence is about a specific person, place, date, document or object that a generic video cannot show.
If the sentence talks about the topic in general (not about a specific different thing), a photo of the main subject of the video is a good pick.
A stock video is fine only if it literally shows the thing said (chocolate for chocolate, a factory for a factory). Never pick something unrelated
(no swans when the sentence is about chocolate). Sharing a word is not enough: an amethyst gem is NOT a "piezoelectric crystal",
a stock market chart is NOT "silver prices". Never pick videos with logos, apps, social media or brands. If no candidate clearly fits, answer "none". Do not use the same candidate twice.
Reply ONLY JSON: {"elecciones": [{"i": 0, "id": "P3"}, {"i": 1, "id": "none"}]}"""


def _en_texto(valor, texto, maximo=4):
    """Devuelve 'valor' solo si son palabras seguidas que de verdad están en la frase."""
    v = str(valor or "").strip().strip(".,!?\"'")
    if not v or len(v.split()) > maximo:
        return ""
    limpio = lambda x: re.sub(r"\s+", " ", re.sub(r"[^\w$%' ]", " ", x.lower())).strip()
    return v if f" {limpio(v)} " in f" {limpio(texto)} " else ""


def _clave_por_defecto(texto):
    nums = [m.group(0).strip() for m in NUM_RE.finditer(texto)]
    if nums:
        return nums[0].split()[0]
    vacias = {"the", "and", "that", "this", "with", "from", "they", "their", "there", "were", "was", "have", "your", "what",
              "when", "into", "just", "even", "here", "then", "than", "about", "would", "could", "which", "because"}
    pal = [re.sub(r"[^\w']", "", w) for w in texto.split()]
    pal = [p for p in pal if len(p) > 3 and p.lower() not in vacias]
    return max(pal, key=len) if pal else ""


def _frase_por_defecto(texto, clave):
    pal = [w.strip(".,!?;:\"'“”") for w in texto.split()]
    pal = [w for w in pal if w]
    if not pal:
        return ""
    k = next((j for j, w in enumerate(pal) if norm(w) == norm(clave)), len(pal) // 2)
    ini = max(0, min(k - 1, len(pal) - 3))
    return " ".join(pal[ini:ini + 3])


def plan_ia(hv, escenas, titulo, categorias):
    lista = [{"i": e["i"], "texto": e["texto"]} for e in escenas if not e["cierre"] and e["tipo"] != "capitulo"]
    por_i, r = {}, {}
    for k in range(0, len(lista), 30):  # el video largo tiene muchas escenas: se planean de 30 en 30
        r1, quien = hv.preguntar(SISTEMA_PLAN.format(cats=", ".join(sorted(set(categorias)))),
                                 f"TOPIC (Wikipedia article): {titulo}\n\nSCENES:\n{json.dumps(lista[k:k + 30], ensure_ascii=False)}", temperatura=0.3)
        print(f"Plan de escenas {k // 30 + 1} ({quien})")
        if not r:
            r = r1
        por_i.update({int(x.get("i", -1)): x for x in r1.get("escenas", []) if isinstance(x, dict) and str(x.get("i", "")).lstrip("-").isdigit()})
    for e in escenas:
        x = por_i.get(e["i"], {})
        e["foto_q"] = str(x.get("foto") or "")[:80]
        e["clip_q"] = str(x.get("clip") or "")[:40]
        e["clave"] = _en_texto(x.get("clave"), e["texto"], 1) or _clave_por_defecto(e["texto"])
        e["frase"] = _en_texto(x.get("frase"), e["texto"], 4)
        if len(e["frase"].split()) < 2:
            e["frase"] = _frase_por_defecto(e["texto"], e["clave"])
        e["etiqueta"] = _en_texto(x.get("etiqueta"), e["texto"], 3)
        if re.search(r"\d", e["etiqueta"]):  # la etiqueta dice QUÉ es el número, no el número otra vez
            e["etiqueta"] = ""
    cat = str(r.get("categoria") or "").strip().upper()
    escenas[0]["fondo_q"] = str(r.get("fondo") or titulo)[:50]
    return cat if cat in categorias else None


def _desc_commons(f):
    t = re.sub(r"^File:", "", f["titulo"])
    t = re.sub(r"\.(jpe?g|png)$", "", t, flags=re.I).replace("_", " ")
    return (t + (" — " + f["desc"] if f.get("desc") else ""))[:150]


def _commons_con_desc(hv, busqueda, limite=8):
    import urllib.parse
    q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrnamespace": 6, "gsrsearch": busqueda,
                                "gsrlimit": limite, **hv.IIPROP})
    paginas = hv.bajar_json(f"https://commons.wikimedia.org/w/api.php?{q}").get("query", {}).get("pages", [])
    out = hv._filtrar(paginas)
    descs = {}
    for p in paginas:
        meta = ((p.get("imageinfo") or [{}])[0]).get("extmetadata", {})
        descs[p.get("title")] = re.sub(r"<[^>]+>", "", meta.get("ImageDescription", {}).get("value", "")).strip()[:90]
    for f in out:
        f["desc"] = descs.get(f["titulo"], "")
    return out


MARCAS = re.compile(r"facebook|instagram|youtube|tiktok|twitter|whatsapp|logo|brand|social media|\bsocial\b|\bapp\b|apple|google|amazon|netflix|"
                    r"calendar|clock|countdown|newspaper|headline", re.I)  # calendarios y relojes muestran otra fecha u hora


def _clips_candidatos(hv, busqueda):
    import os, urllib.parse
    clave, clave_px = os.environ.get("PEXELS_API_KEY", "").strip(), os.environ.get("PIXABAY_API_KEY", "").strip()
    out = []
    if clave:
        try:
            vids = hv.bajar_json("https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
                {"query": busqueda, "per_page": 8, "size": "medium"}), headers={"Authorization": clave}, timeout=30).get("videos", [])
            for v in vids:
                arch = hv._elegir_archivo(v)
                slug = re.sub(r"[-/]+", " ", re.sub(r"^.*/video/|\d+/?$", "", v.get("url", ""))).strip()
                if arch and 3 <= (v.get("duration") or 0) <= 90 and not MARCAS.search(slug):
                    out.append({"link": arch["link"], "desc": slug or busqueda, "credito":
                                f"Video by {(v.get('user') or {}).get('name', 'Pexels')} on Pexels ({v.get('url', '')})", "fuente": "Pexels"})
        except Exception as e:
            print(f"  Pexels falló con '{busqueda}': {e}")
    if clave_px and len(out) < 4:
        try:
            r = hv.bajar_json("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
                {"key": clave_px, "q": busqueda[:100], "per_page": 8, "safesearch": "true"}), timeout=30)
            for h in r.get("hits", []):
                vs = [x for x in (h.get("videos") or {}).values() if isinstance(x, dict) and x.get("url")
                      and min(x.get("width") or 0, x.get("height") or 0) >= 720]
                if vs and not MARCAS.search(h.get("tags", "")):
                    v = min(vs, key=lambda x: (x.get("width") or 0) * (x.get("height") or 0))
                    out.append({"link": v["url"], "desc": h.get("tags", busqueda), "credito":
                                f"Video by {h.get('user', 'Pixabay')} on Pixabay ({h.get('pageURL', '')})", "fuente": "Pixabay"})
        except Exception as e:
            print(f"  Pixabay falló con '{busqueda}': {e}")
    return out[:5]


def elegir(hv, escenas, articulo_titulo, tmp):
    """Busca candidatos para cada escena y la IA escoge el que pega con ESA frase. Devuelve créditos."""
    try:
        del_articulo = hv._imagenes_articulo("en", articulo_titulo)
    except Exception as e:
        print(f"  fotos del artículo fallaron: {e}")
        del_articulo = []
    for f in del_articulo:
        f.setdefault("desc", "photo from the Wikipedia article about " + articulo_titulo)
    cands = {}
    pedido = []
    for e in escenas:
        if e["tipo"] not in ("medio", "gancho"):
            continue
        fotos = []
        for q in ([e["foto_q"], " ".join(e["foto_q"].split()[:3])] if e["foto_q"] else []):
            if len(fotos) >= 3:
                break
            try:
                vistos0 = {f["titulo"] for f in fotos}
                fotos += [f for f in _commons_con_desc(hv, q) if f["titulo"] not in vistos0]
            except Exception as ex:
                print(f"  Commons falló con '{q}': {ex}")
        vistos = {f["titulo"] for f in fotos}
        fotos += [f for f in del_articulo if f["titulo"] not in vistos]
        clips = _clips_candidatos(hv, e["clip_q"]) if e["clip_q"] and e["tipo"] == "medio" else []
        lista = [("C%d" % k, "clip", c) for k, c in enumerate(clips[:4])] + [("P%d" % k, "foto", f) for k, f in enumerate(fotos[:5])]
        cands[e["i"]] = {cid: (tipo, x) for cid, tipo, x in lista}
        pedido.append({"i": e["i"], "frase": e["texto"], "candidatos": {cid: (_desc_commons(x)[:90] if tipo == "foto" else "video: " + x["desc"][:60])
                                                                         for cid, tipo, x in lista}})
    elecciones = {}
    # en partes, para no pasar el límite de Groq (8000 palabras-token por minuto)
    for k in range(0, len(pedido), 9):
        parte = pedido[k:k + 9]
        r, quien = hv.preguntar(SISTEMA_ELEGIR, json.dumps({"tema": articulo_titulo, "escenas": parte}, ensure_ascii=False), temperatura=0.1)
        print(f"Elección de imágenes {k // 9 + 1} ({quien})")
        for x in r.get("elecciones", []):
            try:
                elecciones[int(x.get("i"))] = str(x.get("id") or "none")
            except (TypeError, ValueError):
                pass
    usados, creditos, ultimo_uso, veces = set(), [], {}, {}
    for e in escenas:
        if e["i"] not in cands:
            continue
        cid = elecciones.get(e["i"], "none")
        opcion = cands[e["i"]].get(cid)
        if e["tipo"] == "gancho" and not opcion:  # el gancho siempre lleva la foto principal del tema
            opcion = next((("foto", f) for f in del_articulo if f["titulo"] not in usados), None)
        if not opcion:
            print(f"  escena {e['i']} [{e['texto'][:60]}] -> nada pega: escena gráfica")
            e["tipo"] = "texto" if e["tipo"] == "medio" else e["tipo"]
            continue
        tipo, x = opcion
        print(f"  escena {e['i']} [{e['texto'][:60]}] -> {cid}: {(_desc_commons(x) if tipo == 'foto' else 'video ' + x['desc'])[:80]}")
        clave_uso = x.get("titulo") or x.get("link")
        if clave_uso in usados and (tipo == "clip" or veces.get(clave_uso, 0) >= 2 or e["i"] - ultimo_uso.get(clave_uso, -9) < 4):
            e["tipo"] = "texto" if e["tipo"] == "medio" else e["tipo"]
            continue
        if clave_uso in usados:  # la misma foto otra vez, lejos de la anterior: se reutiliza el archivo
            previa = next(o for o in escenas if o.get("_uso") == clave_uso)
            e["foto"], e["fuente"], e["_uso"] = previa["foto"], previa["fuente"], clave_uso
            veces[clave_uso] += 1
            ultimo_uso[clave_uso] = e["i"]
            continue
        try:
            if tipo == "foto":
                img = ImageOps.exif_transpose(Image.open(__import__("io").BytesIO(hv.bajar(x["url"], timeout=60)))).convert("RGB")
                ruta = tmp / f"e{e['i']}.jpg"
                img.save(ruta, quality=93)
                # crédito de la foto en pequeño dentro del video (autor y licencia), así la descripción queda limpia
                autor = re.sub(r"\s+", " ", str(x.get("autor") or "")).strip()[:40]
                e["foto"], e["fuente"] = ruta, ("Photo: " + (autor + " · " if autor else "") + str(x.get("licencia") or "Wikimedia Commons"))[:70]
                creditos.append(f"{x['titulo']} — {x['autor'] or 'Commons author'} ({x['licencia']})")
            else:
                ruta = tmp / f"e{e['i']}.mp4"
                ruta.write_bytes(hv.bajar(x["link"], timeout=120))
                hv.duracion(ruta)
                e["clip"], e["fuente"] = ruta, "Video: " + x["fuente"]
                creditos.append(x["credito"])
            usados.add(clave_uso)
            e["_uso"] = clave_uso
            veces[clave_uso] = 1
            ultimo_uso[clave_uso] = e["i"]
        except Exception as ex:
            print(f"  no se pudo bajar lo elegido para la escena {e['i']}: {ex}")
            if e["tipo"] == "medio":
                e["tipo"] = "texto"
    revisar_con_vista(hv, escenas, articulo_titulo)
    # video de fondo (borroso y oscuro) para que las escenas gráficas también tengan movimiento
    fondo_q = escenas[0].get("fondo_q") or articulo_titulo
    for c in _clips_candidatos(hv, fondo_q)[:3]:
        if c["link"] in usados:
            continue
        try:
            ruta = tmp / "fondo.mp4"
            ruta.write_bytes(hv.bajar(c["link"], timeout=120))
            hv.duracion(ruta)
            if not es_del_tema(ruta, articulo_titulo, fondo_q):
                print(f"  video de fondo descartado (no es del tema): {c['desc'][:60]}")
                continue
            escenas[0]["video_fondo"] = ruta
            creditos.append(c["credito"])
            print(f"  video de fondo: {c['desc'][:60]}")
            break
        except Exception as ex:
            print(f"  video de fondo falló: {ex}")
    # fotos vs. clips: las fotos alternan entre pantalla completa y tarjeta con marco
    k = kt = 0
    for e in escenas:
        if e["tipo"] == "texto":
            e["tipo"] = "texto" if kt % 2 == 0 else "aviso"
            kt += 1
        if e["tipo"] == "medio":
            if e.get("clip"):
                e["tipo"] = "clip"
            else:
                e["tipo"] = "foto" if k % 2 == 0 else "tarjeta"
                k += 1
        if e["tipo"] == "gancho" and not e.get("foto"):
            raise RuntimeError("el gancho se quedó sin foto")
    return creditos


def _miniatura_b64(e):
    import base64, io
    img = Image.open(_miniatura_ruta(e)).convert("RGB")
    img.thumbnail((512, 512))
    b = io.BytesIO()
    img.save(b, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def revisar_con_clip(escenas, titulo):
    """CLIP (modelo libre, corre en la misma máquina, sin clave): compara cada imagen con lo que dice su frase.
    Se descarta si se parece más a dibujos animados, logos o texto, o (los clips) si no se parece a su frase ni al tema."""
    try:
        import torch, open_clip
    except Exception:
        print("  CLIP no está instalado; se sigue sin revisión de imágenes")
        return
    t0 = time.time()
    try:
        modelo, _, prep = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
        tok = open_clip.get_tokenizer("ViT-B-32")
    except Exception as ex:
        print(f"  CLIP no cargó ({ex}); se sigue sin revisión de imágenes")
        return
    modelo.eval()
    malos, vistas = 0, 0
    for e in escenas:
        if not (e.get("foto") or e.get("clip")):
            continue
        q = (e.get("clip_q") if e.get("clip") else e.get("foto_q")) or titulo
        etiquetas = [f"a photo about {titulo}", e["texto"][:150], f"a photo about {titulo}: {e['texto'][:100]}",
                     "cartoon characters, animated movie characters", "a company logo or brand advertisement",
                     "a page of text, a document or a screenshot"]
        try:
            ruta = _miniatura_ruta(e)
            with torch.no_grad():
                im = modelo.encode_image(prep(Image.open(ruta).convert("RGB")).unsqueeze(0))
                tx = modelo.encode_text(tok(etiquetas))
                im /= im.norm(dim=-1, keepdim=True)
                tx /= tx.norm(dim=-1, keepdim=True)
                p = (100 * im @ tx.T).softmax(dim=-1)[0].tolist()
        except Exception as ex:
            print(f"  CLIP falló con la escena {e['i']}: {ex}")
            continue
        vistas += 1
        bien = p[0] + p[1] + p[2]
        malo = max(p[3:]) > max(p[:3]) or (e.get("clip") and bien < 0.55)
        print(f"  CLIP escena {e['i']}: pega {bien:.2f} · dibujos {p[3]:.2f} · logo {p[4]:.2f} · texto {p[5]:.2f}" + ("  -> DESCARTADA" if malo else ""))
        if malo and e["tipo"] != "gancho":
            malos += 1
            e.pop("foto", None)
            e.pop("clip", None)
            e["tipo"] = "texto"
    print(f"Revisión CLIP: {vistas} imágenes vistas, {malos} descartadas ({time.time() - t0:.0f} s)")


_CLIP = {}


def es_del_tema(ruta_video, titulo, q):
    """CLIP: ¿el video se parece más al tema que a cosas genéricas (calle, metro, paisaje, gente)?"""
    try:
        import torch, open_clip
        if "m" not in _CLIP:
            m, _, prep = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
            _CLIP.update(m=m.eval(), prep=prep, tok=open_clip.get_tokenizer("ViT-B-32"))
        jpg = ruta_video.with_suffix(".jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.5", "-i", str(ruta_video), "-frames:v", "1", str(jpg)], check=True)
        etiquetas = [f"a photo of {titulo}", f"a photo of {q}", "a city street or subway", "a landscape or nature",
                     "people walking", "abstract background", "an office or business people"]
        with torch.no_grad():
            im = _CLIP["m"].encode_image(_CLIP["prep"](Image.open(jpg).convert("RGB")).unsqueeze(0))
            tx = _CLIP["m"].encode_text(_CLIP["tok"](etiquetas))
            im /= im.norm(dim=-1, keepdim=True)
            tx /= tx.norm(dim=-1, keepdim=True)
            p = (100 * im @ tx.T).softmax(dim=-1)[0].tolist()
        return p[0] + p[1] > 0.5
    except Exception as ex:
        print(f"  no se pudo revisar el fondo con CLIP ({ex}); se usa el fondo de marca")
        return False


def _miniatura_ruta(e):
    if e.get("clip"):
        ruta = e["clip"].with_suffix(".jpg")
        if not ruta.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.5", "-i", str(e["clip"]), "-frames:v", "1", str(ruta)], check=True)
        return ruta
    return e["foto"]


def revisar_con_vista(hv, escenas, titulo):
    """Una IA que VE la imagen confirma que pega con la frase y que no tiene personajes, logos ni marcas.
    Si no hay modelo con vista disponible, se sigue sin esta revisión."""
    import os
    clave = os.environ.get("GROQ_API_KEY", "").strip()
    if not clave:
        return
    try:
        ids = [m["id"] for m in hv.bajar_json("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {clave}"})["data"]]
    except Exception as ex:
        print(f"  revisión con vista: no se pudo ver la lista de modelos ({ex})")
        revisar_con_clip(escenas, titulo)
        return
    modelos = [m for m in ids if "llama-4-scout" in m] + [m for m in ids if "llama-4-maverick" in m] + \
              [m for m in ids if "vision" in m and "guard" not in m]
    if not modelos:
        print("  revisión con vista: no hay modelo con vista en Groq; se usa CLIP")
        revisar_con_clip(escenas, titulo)
        return
    con_imagen = [e for e in escenas if e.get("foto") or e.get("clip")]
    malos = 0
    for k in range(0, len(con_imagen), 4):
        grupo = con_imagen[k:k + 4]
        contenido = [{"type": "text", "text":
                      f"Video topic: {titulo}. Below are {len(grupo)} images, each one for a sentence of the narration. For EACH image answer true only if: "
                      "(1) it really shows what its sentence talks about, or clearly shows the main topic of the video; and (2) it has NO cartoon or "
                      "movie characters, NO logos or brand names as the main element, NO app or social media icons, nothing gory. "
                      'Reply ONLY JSON: {"ok": [true, false, ...], "por_que": ["short reason", ...]}\n' +
                      "\n".join(f"Image {j + 1}: sentence: \"{e['texto']}\"" for j, e in enumerate(grupo))}]
        for e in grupo:
            contenido.append({"type": "image_url", "image_url": {"url": _miniatura_b64(e)}})
        r = None
        for m in modelos[:2]:
            try:
                resp = hv.bajar_json("https://api.groq.com/openai/v1/chat/completions",
                                     headers={"Authorization": f"Bearer {clave}", "Content-Type": "application/json"},
                                     data=json.dumps({"model": m, "temperature": 0.1, "response_format": {"type": "json_object"},
                                                      "messages": [{"role": "user", "content": contenido}]}).encode(), timeout=120)
                r = json.loads(re.search(r"\{.*\}", resp["choices"][0]["message"]["content"], re.S).group(0))
                break
            except Exception as ex:
                print(f"  revisión con vista ({m}) falló: {str(ex)[:200]}")
                time.sleep(20 if "429" in str(ex) else 2)
        if not r:
            continue
        oks, razones = r.get("ok") or [], r.get("por_que") or []
        for j, e in enumerate(grupo):
            if j < len(oks) and oks[j] is False:
                malos += 1
                print(f"  vista descartó la escena {e['i']} [{e['texto'][:50]}]: {razones[j] if j < len(razones) else ''}")
                if e["tipo"] == "gancho":
                    continue  # el gancho se queda con su foto (es la principal del artículo)
                e.pop("foto", None)
                e.pop("clip", None)
                e["tipo"] = "texto"
    print(f"Revisión con vista: {len(con_imagen)} imágenes vistas, {malos} descartadas")


# =============================== 3. dibujo ===============================
class Lienzo:
    """Todo lo que se dibuja; W x H puede ser vertical (short) u horizontal (video largo)."""

    def __init__(self, W, H, fuente, numero, categoria, siguiente_texto, usuario=""):
        self.W, self.H = W, H
        self.u = min(W, H) / 1080  # 1 en el short
        self.fuente = fuente
        self.numero, self.categoria, self.siguiente, self.usuario = numero, categoria, siguiente_texto, usuario
        self._cache = {}
        self._cajas = {}
        self._fondo_marca()
        self._efectos()
        self._capa_fija()
        self.mascota = Mascota(int(300 * self.u))

    def px(self, v):
        return int(round(v * self.u))

    # ---- fondo de marca en movimiento (se calcula una vez y se desplaza) ----
    def _fondo_marca(self):
        W, H = self.W, self.H
        BW, BH = int(W * 1.5), int(H * 1.3)
        base = Image.new("RGB", (BW, BH), NOCHE)
        d = ImageDraw.Draw(base)
        rnd = random.Random(7)
        for _ in range(9):
            r = rnd.randint(int(min(BW, BH) * 0.12), int(min(BW, BH) * 0.30))
            x, y = rnd.randint(0, BW), rnd.randint(0, BH)
            col = MENTA if rnd.random() < 0.45 else VIOLETA
            mezcla = tuple(int(NOCHE[k] + (col[k] - NOCHE[k]) * rnd.uniform(0.18, 0.32)) for k in range(3))
            d.ellipse([x - r, y - r, x + r, y + r], fill=mezcla)
        self.manchas = base.resize((BW // 4, BH // 4)).filter(ImageFilter.GaussianBlur(min(BW, BH) // 30)).resize((BW, BH), Image.BILINEAR)
        # puntos en diagonal (segunda capa: se mueve a otra velocidad)
        paso = self.px(54)
        puntos = Image.new("RGBA", (W + paso * 4, H + paso * 4), (0, 0, 0, 0))
        dp = ImageDraw.Draw(puntos)
        r0 = max(2, self.px(3))
        for yy in range(0, puntos.height, paso):
            for xx in range(((yy // paso) % 2) * paso // 2, puntos.width, paso):
                dp.ellipse([xx - r0, yy - r0, xx + r0, yy + r0], fill=MENTA + (38,))
        self.puntos, self.paso = puntos, paso

    def _efectos(self):
        """Grano de película y viñeta (bordes un poco más oscuros), como un acabado de After Effects."""
        import numpy as np
        W, H = self.W, self.H
        yy, xx = np.mgrid[0:H // 4, 0:W // 4]
        r = np.sqrt(((xx - W / 8) / (W / 8)) ** 2 + ((yy - H / 8) / (H / 8)) ** 2)
        vin = (np.clip((r - 0.62) / 0.75, 0, 1) ** 1.6 * 150).astype(np.uint8)
        alfa_v = Image.fromarray(vin, "L").resize((W, H), Image.BILINEAR)
        self.vineta = Image.new("RGBA", (W, H), NOCHE + (0,))
        self.vineta.putalpha(alfa_v)
        rnd = np.random.default_rng(11)
        self.grano = []
        for _ in range(3):
            ruido = (rnd.integers(0, 2, (H // 2, W // 2), dtype=np.uint8) * 9)
            capa = Image.new("RGBA", (W, H), (255, 255, 255, 0))
            capa.putalpha(Image.fromarray(ruido, "L").resize((W, H), Image.NEAREST))
            self.grano.append(capa)

    def fondo(self, t):
        W, H = self.W, self.H
        if getattr(self, "fondo_video", None) is not None:  # video del tema, borroso y teñido de noche
            img = self.fondo_video.cuadro_listo()
            off = int((t * 26 * self.u) % (self.paso * 2))
            pc = self.puntos.crop((off, off, off + W, off + H))
            img.paste(pc, (0, 0), pc)
            return img
        BW, BH = self.manchas.size
        x = int((BW - W) / 2 + math.sin(t * 0.21) * (BW - W) / 2.2)
        y = int((BH - H) / 2 + math.cos(t * 0.17) * (BH - H) / 2.2)
        img = self.manchas.crop((x, y, x + W, y + H))
        off = int((t * 26 * self.u) % (self.paso * 2))
        img.paste(self.puntos.crop((off, off, off + W, off + H)), (0, 0), self.puntos.crop((off, off, off + W, off + H)))
        return img

    # ---- marco menta, número de serie, categoría (fijo) ----
    def _capa_fija(self):
        W, H = self.W, self.H
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        g = self.px(14)
        d.rectangle([0, 0, W - 1, H - 1], outline=MENTA, width=g)
        f = self.fuente(self.px(46))
        x, y = self.px(58), self.px(150) if H > W else self.px(48)
        l, t, r, b = d.textbbox((x, y), f"#{self.numero:03d}", font=f)
        d.rounded_rectangle([l - self.px(16), t - self.px(8), r + self.px(16), b + self.px(8)], radius=self.px(14), fill=MENTA)
        d.text((x, y), f"#{self.numero:03d}", font=f, fill=NOCHE)
        fc = self.fuente(self.px(28))
        cx = r + self.px(36)
        cat = self.categoria
        l2, t2, r2, b2 = d.textbbox((cx, 0), cat, font=fc)
        cy = (t + b) / 2 - (b2 - t2) / 2 - t2
        d.rounded_rectangle([cx - self.px(14), (t + b) / 2 - (b2 - t2) / 2 - self.px(10), r2 + self.px(14), (t + b) / 2 + (b2 - t2) / 2 + self.px(10)],
                            radius=self.px(14), outline=MENTA, width=self.px(3), fill=NOCHE + (150,))
        d.text((cx, cy), cat, font=fc, fill=BLANCO)
        self.fija = capa
        # degradado oscuro arriba para que los subtítulos se lean sobre cualquier foto
        alto = int(H * (0.36 if H > W else 0.30))
        grad = Image.new("L", (1, alto))
        for k in range(alto):
            grad.putpixel((0, k), int(200 * (1 - k / alto) ** 1.4))
        self.sombra_arriba = Image.composite(Image.new("RGBA", (W, alto), NOCHE + (255,)), Image.new("RGBA", (W, alto), NOCHE + (0,)),
                                             grad.resize((W, alto)))

    # ---- texto con borde y sombra, recortado a su tamaño (se guarda) ----
    def bloque(self, partes, tam, ancho_max, color_clave=MENTA, alinear="c", borde=None, interlineado=1.12, marcador=False):
        """partes: [(palabra, es_clave)]. Devuelve RGBA con el texto en una o más líneas.
        marcador=True: la palabra clave va en letra oscura y se guardan sus cajas para pintarle detrás un marcador menta."""
        llave = ("b", tuple(partes), tam, ancho_max, color_clave, alinear, borde, marcador)
        if llave in self._cache:
            return self._cache[llave]
        borde = self.px(8) if borde is None else borde
        f = self.fuente(tam)
        prueba = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        esp = prueba.textlength(" ", font=f)
        lineas, actual, ancho = [], [], 0
        for w, k in partes:
            lw = prueba.textlength(w, font=f)
            if actual and ancho + esp + lw > ancho_max:
                lineas.append(actual)
                actual, ancho = [], 0
            ancho += (esp if actual else 0) + lw
            actual.append((w, k, lw))
        if actual:
            lineas.append(actual)
        asc, desc = f.getmetrics()
        alto_l = int((asc + desc) * interlineado)
        anchos = [sum(x[2] for x in l) + esp * (len(l) - 1) for l in lineas]
        Wb = int(max(anchos) + borde * 4)
        Hb = int(alto_l * len(lineas) + borde * 4)
        img = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        cajas = []
        y = borde * 2
        for l, an in zip(lineas, anchos):
            x = borde * 2 + ((Wb - borde * 4 - an) / 2 if alinear == "c" else 0)
            for w, k, lw in l:
                if marcador and k:
                    l0, t0, r0, b0 = d.textbbox((x, y), w, font=f)
                    cajas.append((l0 - self.px(14), t0 - self.px(10), r0 + self.px(14), b0 + self.px(12)))
                    d.text((x, y), w, font=f, fill=NOCHE)
                else:
                    d.text((x, y + self.px(6)), w, font=f, fill=NOCHE, stroke_width=borde, stroke_fill=NOCHE)  # sombra
                    d.text((x, y), w, font=f, fill=color_clave if k else BLANCO, stroke_width=borde, stroke_fill=NOCHE)
                x += lw + esp
            y += alto_l
        self._cache[llave] = img
        self._cajas[llave] = cajas
        return img

    def pegar(self, img, capa, cx, cy, escala=1.0, alfa=1.0):
        """Pega 'capa' (RGBA) centrada en (cx, cy) con escala y transparencia."""
        if escala <= 0.02 or alfa <= 0.02:
            return
        if abs(escala - 1) > 0.01:
            capa = capa.resize((max(1, int(capa.width * escala)), max(1, int(capa.height * escala))), Image.BILINEAR)
        if alfa < 0.99:
            capa = capa.copy()
            capa.putalpha(capa.getchannel("A").point(lambda v: int(v * alfa)))
        img.paste(capa, (int(cx - capa.width / 2), int(cy - capa.height / 2)), capa)

    def pastilla(self, texto, tam, fondo=MENTA, color=NOCHE):
        llave = ("p", texto, tam, fondo, color)
        if llave not in self._cache:
            f = self.fuente(tam)
            d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            l, t, r, b = d0.textbbox((0, 0), texto, font=f)
            pw, ph = self.px(26), self.px(14)
            img = Image.new("RGBA", (r - l + pw * 2, b - t + ph * 2), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=img.height // 2, fill=fondo)
            d.text((pw - l, ph - t), texto, font=f, fill=color)
            self._cache[llave] = img
        return self._cache[llave]


class FondoVideo:
    """Un video del tema, chiquito, borroso y oscuro, que corre detrás de las escenas gráficas."""

    def __init__(self, ruta, W, H, cuadros):
        self.W, self.H = W, H
        self.w, self.h = W // 4, H // 4
        vf = (f"fps={FPS},scale={self.w}:{self.h}:force_original_aspect_ratio=increase,crop={self.w}:{self.h},"
              "boxblur=5:1,eq=brightness=-0.10:saturation=0.75")
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(ruta), "-vf", vf, "-frames:v", str(cuadros),
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.crudo = None
        self.tinte = Image.new("RGB", (W, H), NOCHE)

    def avanzar(self):
        datos = self.p.stdout.read(self.w * self.h * 3)
        if len(datos) == self.w * self.h * 3:
            self.crudo = datos

    def cuadro_listo(self):
        if not self.crudo:
            return self.tinte.copy()
        im = Image.frombytes("RGB", (self.w, self.h), self.crudo).resize((self.W, self.H), Image.BILINEAR)
        return Image.blend(im, self.tinte, 0.52)

    def cerrar(self):
        try:
            self.p.stdout.close()
            self.p.wait(timeout=10)
        except Exception:
            self.p.kill()


class Mascota:
    """'Drip': una gota menta con cara (diseño propio de la marca). Parpadea y rebota."""

    def __init__(self, alto):
        self.alto = alto
        self.abierta = self._dibujar(alto, True)
        self.cerrada = self._dibujar(alto, False)

    @staticmethod
    def _dibujar(alto, ojos_abiertos):
        k = 3  # se dibuja 3 veces más grande y se reduce: bordes suaves
        A = alto * k
        Wm = int(A * 0.86)
        img = Image.new("RGBA", (Wm, A), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        cx = Wm / 2
        pts = []
        for j in range(181):
            t = 2 * math.pi * j / 180
            x = math.sin(t) * math.sin(t / 2) ** 1.0
            y = -math.cos(t)
            pts.append((cx + x * Wm * 0.47, A * 0.5 + y * A * 0.47))
        borde = A * 0.035
        d.polygon(pts, fill=NOCHE)
        # cuerpo menta un poco más chico que el borde oscuro
        pts2 = [(cx + (px - cx) * 0.92, A * 0.5 + (py - A * 0.5) * 0.93 + borde * 0.2) for px, py in pts]
        d.polygon(pts2, fill=MENTA)
        # brillo
        d.ellipse([cx - Wm * 0.30, A * 0.40, cx - Wm * 0.16, A * 0.58], fill=(200, 255, 240))
        # ojos
        oy, ox, rw, rh = A * 0.60, Wm * 0.15, Wm * 0.085, A * 0.075
        for s in (-1, 1):
            x0 = cx + s * ox
            if ojos_abiertos:
                d.ellipse([x0 - rw, oy - rh, x0 + rw, oy + rh], fill=BLANCO, outline=NOCHE, width=int(borde * 0.6))
                d.ellipse([x0 - rw * 0.55 + s * rw * 0.1, oy - rh * 0.35, x0 + rw * 0.55 + s * rw * 0.1, oy + rh * 0.75], fill=NOCHE)
                d.ellipse([x0 - rw * 0.15, oy - rh * 0.15, x0 + rw * 0.15, oy + rh * 0.12], fill=BLANCO)
            else:
                d.arc([x0 - rw, oy - rh * 0.6, x0 + rw, oy + rh * 0.9], 200, 340, fill=NOCHE, width=int(borde * 0.8))
        # sonrisa y cachetes
        d.arc([cx - Wm * 0.12, A * 0.66, cx + Wm * 0.12, A * 0.80], 20, 160, fill=NOCHE, width=int(borde * 0.8))
        for s in (-1, 1):
            x0 = cx + s * Wm * 0.27
            d.ellipse([x0 - Wm * 0.05, A * 0.70, x0 + Wm * 0.05, A * 0.75], fill=(255, 150, 190))
        return img.resize((Wm // k, A // k), Image.LANCZOS)

    def cuadro(self, t, escala=1.0):
        parpadeo = (t % 2.6) < 0.12
        img = self.cerrada if parpadeo else self.abierta
        sq = 1 + 0.04 * math.sin(t * 7)  # respira
        w, h = int(img.width * escala / sq), int(img.height * escala * sq)
        return img.resize((max(1, w), max(1, h)), Image.BILINEAR)


# =============================== 4. escenas ===============================
def cubrir(img, W, H):
    r = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * r + 0.5), int(img.height * r + 0.5)), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


class FotoMovil:
    """Foto a pantalla completa: si es vertical se acerca despacio; si es horizontal se recorre de lado a lado."""

    def __init__(self, ruta, W, H, dur, sentido):
        foto = Image.open(ruta).convert("RGB")
        self.W, self.H, self.dur, self.sentido = W, H, dur, sentido
        prop = foto.width / foto.height
        if prop > W / H * 1.25:  # mucho más ancha que la pantalla: paneo
            alto = int(H * 1.06)
            ancho = int(alto * prop)
            ancho = min(ancho, int(W * 2.6))  # si es una panorámica, no se recorre demasiado
            self.img = cubrir(foto, ancho, alto)
            self.modo = "paneo"
        else:
            self.img = cubrir(foto, int(W * 1.16), int(H * 1.16))
            self.modo = "zoom"

    def cuadro(self, t):
        W, H = self.W, self.H
        p = ease_io(t / max(self.dur, 0.1))
        golpe = 1 + 0.07 * math.exp(-9 * t)  # entrada con un pequeño golpe de zoom
        if self.modo == "paneo":
            rango = self.img.width - W
            x = rango * (p if self.sentido > 0 else 1 - p)
            cw, ch = W / golpe, H / golpe
            cx, cy = x + W / 2, self.img.height / 2
        else:
            z = (1.0 + 0.10 * p) if self.sentido > 0 else (1.10 - 0.10 * p)
            z *= golpe
            cw, ch = self.img.width / 1.16 / z, self.img.height / 1.16 / z
            cx, cy = self.img.width / 2, self.img.height / 2
        caja = (int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))
        return self.img.resize((W, H), Image.BILINEAR, box=caja)


class ClipMovil:
    """Lee un clip ya cortado y ajustado a la pantalla, cuadro por cuadro."""

    def __init__(self, ruta, W, H, cuadros):
        self.W, self.H, self.n = W, H, cuadros
        vf = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},eq=saturation=1.08"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(ruta), "-vf", vf,
                                   "-frames:v", str(cuadros), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE)
        self.ultimo = None

    def cuadro(self, _t):
        datos = self.p.stdout.read(self.W * self.H * 3)
        if len(datos) == self.W * self.H * 3:
            self.ultimo = Image.frombytes("RGB", (self.W, self.H), datos)
        return self.ultimo.copy() if self.ultimo else Image.new("RGB", (self.W, self.H), NOCHE)

    def cerrar(self):
        try:
            self.p.stdout.close()
            self.p.wait(timeout=10)
        except Exception:
            self.p.kill()


def formato_como(valor, ejemplo):
    """Escribe 'valor' con el mismo formato que el número del guion (comas y decimales)."""
    dec = len(ejemplo.split(".")[1]) if "." in ejemplo else 0
    txt = f"{valor:,.{dec}f}" if "," in ejemplo else f"{valor:.{dec}f}"
    return txt


def subtitulo_trozos(e):
    """De 1 a 3 palabras, sin cruzar frases ni escenas."""
    trozos, act = [], []
    for p in e["palabras"]:
        act.append(p)
        if len(act) == 3 or re.search(r"[.,;:?!]$", p[2]) or (len(act) == 2 and len(act[0][2]) + len(act[1][2]) > 15):
            trozos.append(act)
            act = []
    if act:
        trozos.append(act)
    return trozos


def renderizar(esc, lienzo, mp3, dur_voz, cierre_seg, salida, tmp, siguiente="", sfx=True, x264=("-crf", "21", "-maxrate", "7M", "-bufsize", "14M")):
    """Dibuja todo el video y lo codifica. esc: escenas con tipo, palabras, foto/clip."""
    L, W, H = lienzo, lienzo.W, lienzo.H
    total = dur_voz + cierre_seg
    esc[-1]["fin"] = total
    n_cuadros = int(round(total * FPS))
    sonidos = []  # (segundo, tipo)
    # cosas que se preparan por escena
    anios = [e["anio"] for e in esc if e["tipo"] == "anio"]
    cap = None
    for e in esc:
        if e["tipo"] == "capitulo":
            cap = e["cap_n"]
        e["cap_actual"] = cap if e["tipo"] not in ("capitulo", "pregunta", "cierre") else None
    sentido = 1
    for e in esc:
        e["n"] = int(round(e["fin"] * FPS)) - int(round(e["ini"] * FPS))
        e["trozos"] = subtitulo_trozos(e)
        if e["i"] > 0:
            sonidos.append((e["ini"], "zas"))
        if e["tipo"] in ("numero", "barras", "tarjeta", "pregunta", "cierre", "anio"):
            sonidos.append((e["ini"] + 0.05, "pop"))
        if e["tipo"] == "numero":
            sonidos += [(e["ini"] + 0.1 + k * 0.07, "tic") for k in range(14)]
    video = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", *x264, "-pix_fmt", "yuv420p", str(tmp / "solo_video.mp4")],
        stdin=subprocess.PIPE)
    t0 = time.time()
    hecho = 0
    L.fondo_video = FondoVideo(esc[0]["video_fondo"], W, H, n_cuadros) if esc[0].get("video_fondo") else None
    # barridos (transición tipo "wipe") en algunos cortes; en los demás, un golpe de color (glitch)
    cortes = [int(round(e["ini"] * FPS)) for e in esc[1:]]
    barridos = {c for j, c in enumerate(cortes) if j % 3 == 1 or esc[j + 1]["tipo"] in ("pregunta", "cierre")}
    for e in esc:
        fuente_medio = None
        if e["tipo"] in ("foto", "gancho") and e.get("foto"):
            fuente_medio = FotoMovil(e["foto"], W, H, e["fin"] - e["ini"], sentido)
            sentido = -sentido
        elif e["tipo"] == "clip":
            fuente_medio = ClipMovil(e["clip"], W, H, e["n"])
        tarjeta = None
        if e["tipo"] == "tarjeta":
            tarjeta = hacer_tarjeta(L, e["foto"])
        for k in range(e["n"]):
            t = k / FPS
            tg = e["ini"] + t
            gidx = hecho + k
            if L.fondo_video:
                L.fondo_video.avanzar()
            img = fuente_medio.cuadro(t) if fuente_medio else L.fondo(tg)
            dibujar_escena(L, img, e, t, tg, anios, tarjeta, siguiente)
            # subtítulos arriba (no en la pregunta final ni en el cierre: ahí el texto ya está en pantalla)
            if e["tipo"] not in ("pregunta", "cierre", "aviso", "capitulo"):
                dibujar_subtitulo(L, img, e, tg)
            if L.W > L.H and e.get("cap_actual"):
                insignia_capitulo(L, img, e["cap_actual"])
            img = efectos_de_camara(L, img, e, t, k, gidx, barridos)
            img.paste(L.vineta, (0, 0), L.vineta)
            img.paste(L.grano[(gidx // 2) % 3], (0, 0), L.grano[(gidx // 2) % 3])
            img.paste(L.fija, (0, 0), L.fija)
            # barrita de avance abajo
            d = ImageDraw.Draw(img)
            g = L.px(14)
            d.rectangle([g, H - g - L.px(9), g + (W - 2 * g) * (hecho + k) / n_cuadros, H - g], fill=MENTA)
            video.stdin.write(img.tobytes())
        hecho += e["n"]
        if isinstance(fuente_medio, ClipMovil):
            fuente_medio.cerrar()
    if L.fondo_video:
        L.fondo_video.cerrar()
    video.stdin.close()
    video.wait()
    print(f"  dibujo: {hecho} cuadros en {time.time() - t0:.0f} s")
    pista = tmp / "sonidos.wav"
    hacer_sonidos(sonidos if sfx else [], total, pista)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "solo_video.mp4"), "-i", str(mp3), "-i", str(pista),
                    "-filter_complex", f"[1:a]apad=whole_dur={total:.2f},volume=1.5[v];[2:a]volume=0.9[s];"
                    "[v][s]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[a]",
                    "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(salida)], check=True)


def efectos_de_camara(L, img, e, t, k, gidx, barridos):
    """Golpe de color al entrar a una escena, sacudida cuando cae un número y barridos menta en algunos cortes."""
    from PIL import ImageChops
    W, H = L.W, L.H
    if e["i"] > 0 and k < 3 and (gidx not in barridos):  # separación de colores (glitch) de 3 cuadros
        sh = L.px([16, 9, 4][k])
        r, g, b = img.split()
        img = Image.merge("RGB", (ImageChops.offset(r, sh, 0), g, ImageChops.offset(b, -sh, 0)))
    temblor = 0
    if e["tipo"] == "numero" and 1.15 <= t <= 1.45:
        temblor = (1.45 - t) / 0.3
    elif e["tipo"] in ("anio", "barras", "pregunta") and t <= 0.25:
        temblor = (0.25 - t) / 0.25 * 0.7
    if temblor > 0:
        rnd = random.Random(gidx)
        img = ImageChops.offset(img, int(rnd.uniform(-1, 1) * L.px(14) * temblor), int(rnd.uniform(-1, 1) * L.px(14) * temblor))
    for c in barridos:
        p = (gidx - (c - 5)) / 10
        if 0 <= p <= 1:
            d = ImageDraw.Draw(img)
            xc = -0.7 * W + ease_io(p) * 2.4 * W
            bw, sl = W * 0.42, H * 0.28
            d.polygon([(xc - bw / 2 + sl, 0), (xc + bw / 2 + sl, 0), (xc + bw / 2 - sl, H), (xc - bw / 2 - sl, H)], fill=MENTA)
            x2 = xc + bw / 2 + W * 0.08
            d.polygon([(x2 + sl, 0), (x2 + W * 0.10 + sl, 0), (x2 + W * 0.10 - sl, H), (x2 - sl, H)], fill=VIOLETA)
    return img


def hacer_tarjeta(L, ruta):
    """Foto dentro de una tarjeta con borde menta y sombra (para fotos horizontales o de detalle)."""
    foto = Image.open(ruta).convert("RGB")
    W, H = L.W, L.H
    maxw, maxh = (int(W * 0.86), int(H * 0.50)) if H > W else (int(W * 0.52), int(H * 0.56))
    r = min(maxw / foto.width, maxh / foto.height)
    fw, fh = int(foto.width * r), int(foto.height * r)
    foto = foto.resize((fw, fh), Image.LANCZOS)
    b = L.px(12)
    rad = L.px(30)
    card = Image.new("RGBA", (fw + b * 2 + L.px(40), fh + b * 2 + L.px(40)), (0, 0, 0, 0))
    som = Image.new("RGBA", card.size, (0, 0, 0, 0))
    ImageDraw.Draw(som).rounded_rectangle([L.px(20), L.px(34), L.px(20) + fw + b * 2, L.px(34) + fh + b * 2], radius=rad, fill=(0, 0, 0, 150))
    card = Image.alpha_composite(card, som.filter(ImageFilter.GaussianBlur(L.px(12))))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([L.px(20), L.px(20), L.px(20) + fw + b * 2, L.px(20) + fh + b * 2], radius=rad, fill=MENTA)
    masc = Image.new("L", (fw, fh), 0)
    ImageDraw.Draw(masc).rounded_rectangle([0, 0, fw - 1, fh - 1], radius=rad - b, fill=255)
    card.paste(foto, (L.px(20) + b, L.px(20) + b), masc)
    return {"img": card, "foto": Image.open(ruta).convert("RGB")}


def dibujar_subtitulo(L, img, e, tg):
    trozos = e["trozos"]
    actual = None
    for j, tr in enumerate(trozos):
        fin = trozos[j + 1][0][0] if j + 1 < len(trozos) else e["fin"]
        if tr[0][0] - 0.05 <= tg < fin or (j == 0 and tg < tr[0][0]):
            actual = tr
            break
    if not actual:
        return
    if e["tipo"] in ("foto", "clip", "gancho", "tarjeta"):
        if L.H > L.W:
            img.paste(L.sombra_arriba, (0, 0), L.sombra_arriba)
        else:  # en horizontal los subtítulos van abajo: la sombra también
            abajo = L.sombra_arriba.transpose(Image.FLIP_TOP_BOTTOM)
            img.paste(abajo, (0, L.H - abajo.height), abajo)
    clave = norm(e.get("clave", ""))
    partes = []
    for _, _, w in actual:
        limpio = w.upper().replace("{", "(").replace("}", ")")
        partes.append((limpio, bool(clave) and norm(w) == clave or bool(re.search(r"\d", w))))
    ancho = int(L.W * (0.86 if L.H > L.W else 0.70))
    bloque = L.bloque(tuple(partes), L.px(100), ancho, marcador=True)
    cajas = L._cajas.get(("b", tuple(partes), L.px(100), ancho, MENTA, "c", None, True), [])
    dt = tg - actual[0][0]
    esc = 0.82 + 0.18 * ease_out(dt / 0.12) if dt >= 0 else 0.82
    cy = L.H * (0.245 if L.H > L.W else 0.83)
    if cajas:  # marcador menta que se pinta de izquierda a derecha detrás de la palabra clave
        prog = 0.25 + 0.75 * ease_out(dt / 0.16)
        x0, y0 = L.W / 2 - bloque.width * esc / 2, cy - bloque.height * esc / 2
        d = ImageDraw.Draw(img)
        for (l, t_, r, b) in cajas:
            d.rounded_rectangle([x0 + l * esc, y0 + t_ * esc, x0 + (l + (r - l) * prog) * esc, y0 + b * esc], radius=L.px(14), fill=MENTA)
    L.pegar(img, bloque, L.W / 2, cy, esc)


def dibujar_escena(L, img, e, t, tg, anios, tarjeta, siguiente):
    W, H = L.W, L.H
    vertical = H > W
    tipo = e["tipo"]
    dur = e["fin"] - e["ini"]
    if tipo == "gancho":
        partes = tuple((w, w in L.resaltar) for w in L.titular.split())
        tam = 118
        while True:  # máximo 4 líneas, para no tapar los subtítulos
            b = L.bloque(partes, L.px(tam), int(W * 0.78), borde=L.px(10), interlineado=1.02)
            if b.height <= H * 0.30 or tam <= 70:
                break
            tam -= 8
        L.pegar(img, b, W / 2, H * (0.36 if vertical else 0.30) + b.height / 2 + L.px(60), resorte(t, 1.12))
        entra = ease_out((t - 0.45) / 0.4)
        if entra > 0:  # la mascota se asoma por la esquina (en el primer cuadro todavía no está)
            m = L.mascota.cuadro(tg, 0.9)
            img.paste(m, (int(W - m.width * 0.95), int(H - m.height * 0.82 * entra) - L.px(20)), m)
        if e.get("fuente"):
            credito(L, img, e["fuente"])
    elif tipo in ("foto", "clip"):
        if e.get("fuente"):
            credito(L, img, e["fuente"])
    elif tipo == "tarjeta":
        c = tarjeta["img"]
        ang = -3.0 + 1.5 * ease_out(t / 0.5)
        if t < 0.6:
            rot = c.rotate(ang, resample=Image.BILINEAR, expand=True)
        else:
            if "rot" not in tarjeta:
                tarjeta["rot"] = c.rotate(ang, resample=Image.BILINEAR, expand=True)
            rot = tarjeta["rot"]
        flota = math.sin(tg * 2.2) * L.px(10)
        L.pegar(img, rot, W / 2, H * (0.56 if vertical else 0.42) + flota, resorte(t, 0.5) * (1 + 0.03 * ease_io(t / dur)))
        if e.get("frase") and vertical:
            p = L.pastilla(e["frase"].upper(), L.px(44))
            L.pegar(img, p, W / 2, H * 0.56 + rot.height * 0.5 + L.px(10), resorte(t - 0.25, 0.3))
        credito(L, img, e.get("fuente", ""))
    elif tipo == "numero":
        n = e["numero"]
        p = ease_out((t - 0.08) / 1.1)
        txt = ("$" if n["dolar"] else "") + formato_como(n["valor"] * p, n["texto"])
        if p >= 1:
            txt = ("$" if n["dolar"] else "") + n["texto"]
        largo = len(txt)
        tam = L.px(250 if largo <= 4 else 210 if largo <= 6 else 165 if largo <= 9 else 130)
        b = L.bloque(((txt, True),), tam, int(W * 0.95), borde=L.px(12))
        cy = H * (0.52 if vertical else 0.36)
        L.pegar(img, b, W / 2, cy, resorte(t, 0.6) * (1 + 0.025 * math.sin(tg * 6) * (p >= 1)))
        abajo = n["unidad"] or (e.get("etiqueta") or "").upper()
        if abajo:
            u = L.pastilla(abajo, L.px(64))
            L.pegar(img, u, W / 2, cy + b.height * 0.5 + L.px(40), resorte(t - 0.3, 0.3))
        if n["unidad"] and e.get("etiqueta") and norm(e["etiqueta"]) != norm(n["unidad"]):
            lab = L.bloque(tuple((w.upper(), False) for w in e["etiqueta"].split()), L.px(56), int(W * 0.8), borde=L.px(6))
            L.pegar(img, lab, W / 2, cy + b.height * 0.5 + L.px(150), ease_out((t - 0.45) / 0.3), ease_out((t - 0.45) / 0.3))
    elif tipo == "barras":
        dibujar_barras(L, img, e, t)
    elif tipo == "anio":
        dibujar_linea_tiempo(L, img, e, t, anios)
    elif tipo == "texto":
        palabras = (e.get("frase") or e.get("clave") or e["texto"]).split()[:4]
        clave = norm(e.get("clave", ""))
        cy = H * (0.54 if vertical else 0.55)
        tam = L.px(150 if sum(len(w) for w in palabras) <= 14 else 120)
        f0 = L.fuente(tam)
        largo = max(ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(w.upper(), font=f0) for w in palabras)
        if largo > W * 0.84:  # una palabra muy larga: se achica para que no se salga
            tam = int(tam * W * 0.84 / largo)
        visibles = [(w.upper(), norm(w) == clave) for k, w in enumerate(palabras) if t >= k * 0.12]
        if visibles:
            b = L.bloque(tuple(visibles), tam, int(W * 0.88), borde=L.px(11), interlineado=1.0)
            L.pegar(img, b, W / 2, cy, resorte(t - 0.12 * (len(visibles) - 1), 0.85))
    elif tipo == "aviso":
        dibujar_aviso(L, img, e, t, tg)
    elif tipo == "capitulo":
        dibujar_capitulo(L, img, e, t, tg)
    elif tipo == "pregunta":
        q = L.bloque((("?", True),), L.px(330), W, borde=L.px(14))
        L.pegar(img, q.rotate(8 * math.sin(tg * 2.4), resample=Image.BILINEAR, expand=True), W / 2, H * (0.27 if vertical else 0.28),
                resorte(t, 0.4))
        partes = tuple((w.upper(), norm(w) == norm(e.get("clave", ""))) for w in e["texto"].split())
        b = L.bloque(partes, L.px(74 if len(e["texto"]) < 60 else 62), int(W * 0.84), borde=L.px(8))
        L.pegar(img, b, W / 2, H * (0.55 if vertical else 0.60), resorte(t - 0.1, 0.8))
        m = L.mascota.cuadro(tg, 0.75)
        img.paste(m, (int(W * 0.07), int(H - m.height * ease_out(t / 0.5)) - L.px(60)), m)
    elif tipo == "cierre":
        m = L.mascota.cuadro(tg, 1.55)
        salto = abs(math.sin(tg * 3.2)) * L.px(34)
        cy = H * (0.40 if vertical else 0.42)
        L.pegar(img, m, W / 2, cy - salto, resorte(t, 0.3))
        boton = L.pastilla(getattr(L, "boton", "FOLLOW"), L.px(84))
        L.pegar(img, boton, W / 2, cy + m.height * 0.62, resorte(t - 0.2, 0.4) * (1 + 0.05 * math.sin(tg * 6)))
        sub = L.bloque(tuple((w, False) for w in (siguiente or f"FOR FACT #{L.numero + 1:03d}").split()), L.px(64), int(W * 0.8), borde=L.px(7))
        L.pegar(img, sub, W / 2, cy + m.height * 0.62 + boton.height + L.px(40), ease_out((t - 0.35) / 0.3), ease_out((t - 0.35) / 0.3))
        if L.usuario:
            us = L.bloque(((L.usuario, True),), L.px(44), W, borde=L.px(5))
            L.pegar(img, us, W / 2, cy + m.height * 0.62 + boton.height + L.px(130))
        donde = L.bloque((("YOUTUBE", False), ("·", True), ("TIKTOK", False), ("·", True), ("FACEBOOK", False)), L.px(34), W, borde=L.px(4))
        L.pegar(img, donde, W / 2, cy + m.height * 0.62 + boton.height + L.px(200), ease_out((t - 0.5) / 0.3), ease_out((t - 0.5) / 0.3))


def circulo_numero(L, n, diam):
    llave = ("circ", n, diam)
    if llave not in L._cache:
        k = 3
        D = diam * k
        im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([0, 0, D - 1, D - 1], fill=NOCHE + (235,))
        d.ellipse([D * 0.04, D * 0.04, D * 0.96, D * 0.96], outline=MENTA, width=int(D * 0.07))
        f = L.fuente(int(D * 0.5))
        tw = d.textlength(str(n), font=f)
        asc, desc = f.getmetrics()
        d.text(((D - tw) / 2, (D - asc - desc) / 2 + D * 0.02), str(n), font=f, fill=MENTA)
        L._cache[llave] = im.resize((diam, diam), Image.LANCZOS)
    return L._cache[llave]


def dibujar_capitulo(L, img, e, t, tg):
    """Portada de capítulo (video largo): número en un círculo menta y el título grande."""
    W, H = L.W, L.H
    c = circulo_numero(L, e["cap_n"], L.px(260))
    L.pegar(img, c, W / 2, H * 0.36, resorte(t, 0.3))
    eti = L.pastilla(f"CHAPTER {e['cap_n']}", L.px(40))
    L.pegar(img, eti, W / 2, H * 0.36 + c.height / 2 + L.px(50), ease_out((t - 0.15) / 0.3), ease_out((t - 0.15) / 0.3))
    if e.get("cap_titulo"):
        b = L.bloque(tuple((w.upper(), False) for w in e["cap_titulo"].split()), L.px(96), int(W * 0.8), borde=L.px(9))
        dy = (1 - ease_out((t - 0.25) / 0.4)) * L.px(60)
        L.pegar(img, b, W / 2, H * 0.36 + c.height / 2 + L.px(110) + b.height / 2 + dy, 1.0, ease_out((t - 0.25) / 0.3))


def insignia_capitulo(L, img, n):
    """Circulito con el número del capítulo, arriba a la derecha, durante todo el capítulo."""
    c = circulo_numero(L, n, L.px(96))
    img.paste(c, (L.W - c.width - L.px(44), L.px(36)), c)


def dibujar_aviso(L, img, e, t, tg):
    """Tarjeta de dato tipo notificación: la mascota, "DID YOU KNOW?" y la frase completa."""
    W, H = L.W, L.H
    llave = ("aviso", e["i"])
    if llave not in L._cache:
        ancho = int(W * (0.88 if H > W else 0.62))
        clave = norm(e.get("clave", ""))
        partes = tuple((w.upper(), norm(w) == clave or bool(re.search(r"\d", w))) for w in e["texto"].split())
        cuerpo = L.bloque(partes, L.px(74 if len(e["texto"]) < 55 else 62), ancho - L.px(70), borde=L.px(5))
        mini = L.mascota.abierta.resize((int(L.mascota.abierta.width * 0.34), int(L.mascota.abierta.height * 0.34)), Image.LANCZOS)
        alto = cuerpo.height + mini.height + L.px(70)
        card = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
        d = ImageDraw.Draw(card)
        d.rounded_rectangle([0, 0, ancho - 1, alto - 1], radius=L.px(36), fill=(34, 29, 70, 240), outline=MENTA, width=L.px(6))
        card.paste(mini, (L.px(34), L.px(26)), mini)
        f = L.fuente(L.px(38))
        d.text((L.px(34) + mini.width + L.px(20), L.px(26) + mini.height / 2 - L.px(24)), "DID YOU KNOW?", font=f, fill=MENTA)
        card.paste(cuerpo, ((ancho - cuerpo.width) // 2, mini.height + L.px(40)), cuerpo)
        L._cache[llave] = card
    card = L._cache[llave]
    y = H * 0.48 - (1 - ease_out(t / 0.35)) * H * 0.25 + math.sin(tg * 2) * L.px(8)
    L.pegar(img, card, W / 2, y, resorte(t, 0.85), ease_out(t / 0.2))


def credito(L, img, texto):
    if not texto:
        return
    f = L.fuente(L.px(24))
    d = ImageDraw.Draw(img)
    d.text((L.px(40), L.H - L.px(66)), texto, font=f, fill=(235, 235, 235), stroke_width=L.px(2), stroke_fill=NOCHE)


def dibujar_barras(L, img, e, t):
    W, H = L.W, L.H
    a, b = e["numeros"]
    vmax = max(a["valor"], b["valor"])
    base = H * 0.78 if H > W else H * 0.82
    alto_max = H * (0.36 if H > W else 0.52)
    ancho = W * (0.26 if H > W else 0.14)
    d = ImageDraw.Draw(img)
    for k, n in enumerate((a, b)):
        cx = W * (0.32 if k == 0 else 0.68) if H > W else W * (0.40 if k == 0 else 0.60)
        p = ease_out((t - 0.1 - k * 0.15) / 0.9)
        h = max(alto_max * max(n["valor"] / vmax, 0.06) * p, 2)
        col = MENTA if n["valor"] == vmax else (150, 140, 230)
        d.rounded_rectangle([cx - ancho / 2, base - h, cx + ancho / 2, base], radius=L.px(22), fill=col, outline=NOCHE, width=L.px(5))
        txt = ("$" if n["dolar"] else "") + n["texto"] + (" " + n["unidad"].lower() if n["unidad"] else "")
        lab = L.bloque(((txt, n["valor"] == vmax),), L.px(64), int(W * 0.45), borde=L.px(7))
        L.pegar(img, lab, cx, base - h - L.px(60), ease_out(p * 1.5), ease_out(p * 1.5))


def dibujar_linea_tiempo(L, img, e, t, anios):
    W, H = L.W, L.H
    vertical = H > W
    actual = e["anio"]
    lista = sorted(set(anios), key=lambda a: int(a.rstrip("s")))
    k = lista.index(actual)
    ventana = lista[max(0, k - 2): k + 2] if len(lista) > 4 else lista
    y = H * (0.66 if vertical else 0.70)
    x0, x1 = W * 0.12, W * 0.88
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y - L.px(6), x1, y + L.px(6)], radius=L.px(6), fill=(70, 62, 120))
    n = len(ventana)
    pos = {a: (x0 + (x1 - x0) * (j + 0.5) / n) for j, a in enumerate(ventana)}
    ja = ventana.index(actual)
    anterior = ventana[ja - 1] if ja > 0 else None
    p = ease_out(t / 0.7)
    xa = pos[actual] if anterior is None else pos[anterior] + (pos[actual] - pos[anterior]) * p
    d.rounded_rectangle([x0, y - L.px(6), xa, y + L.px(6)], radius=L.px(6), fill=MENTA)
    f = L.fuente(L.px(44))
    for a, x in pos.items():
        activo = a == actual
        r = L.px(22 if activo else 14)
        d.ellipse([x - r, y - r, x + r, y + r], fill=MENTA if activo or ventana.index(a) < ja else (70, 62, 120), outline=NOCHE, width=L.px(5))
        if not activo:
            tw = d.textlength(a, font=f)
            d.text((x - tw / 2, y + L.px(36)), a, font=f, fill=(180, 175, 215), stroke_width=L.px(3), stroke_fill=NOCHE)
    grande = L.bloque(((actual, True),), L.px(240), W, borde=L.px(12))
    L.pegar(img, grande, xa if not vertical else W / 2, H * (0.48 if vertical else 0.45), resorte(t, 0.5))
    if e.get("etiqueta"):
        lab = L.pastilla(e["etiqueta"].upper(), L.px(46))
        L.pegar(img, lab, W / 2, y + L.px(130), ease_out((t - 0.3) / 0.3), ease_out((t - 0.3) / 0.3))


# =============================== 5. sonidos (generados aquí, sin licencias) ===============================
def hacer_sonidos(eventos, total, ruta, sr=44100):
    import numpy as np
    n = int(total * sr) + sr
    pista = np.zeros(n, dtype=np.float32)
    rnd = np.random.default_rng(3)
    largo = int(0.32 * sr)
    tt = np.arange(largo) / sr
    ruido = rnd.standard_normal(largo).astype(np.float32)
    # "zas": ruido que se abre y se cierra, filtrado suave (cambio de escena)
    k = 60
    suave = np.convolve(ruido, np.ones(k) / k, mode="same")
    zas = (suave * np.sin(np.pi * np.clip(tt / 0.32, 0, 1)) ** 2 * 1.4).astype(np.float32)
    # "pop": tono que sube rápido (algo aparece)
    tp = np.arange(int(0.09 * sr)) / sr
    pop = (np.sin(2 * np.pi * (500 * tp + 3500 * tp ** 2)) * np.exp(-tp * 40) * 0.22).astype(np.float32)
    # "tic": clic cortito (número contando)
    tc = np.arange(int(0.025 * sr)) / sr
    tic = (np.sin(2 * np.pi * 1800 * tc) * np.exp(-tc * 260) * 0.08).astype(np.float32)
    sonido = {"zas": zas * 0.22, "pop": pop, "tic": tic}
    for seg, tipo in eventos:
        s = sonido[tipo]
        i = int(seg * sr)
        if 0 <= i < n - len(s):
            pista[i:i + len(s)] += s
    pista = np.clip(pista, -1, 1)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((pista * 32767).astype(np.int16).tobytes())


# =============================== 6. todo junto ===============================
def hacer_short(hv, art, g, mp3, palabras_tts, hablado, numero, categorias, categoria, salida, cierre_seg=2.4, siguiente=""):
    """Devuelve (categoria_que_corresponde, creditos). Lanza excepción si algo no sale (entonces se usa el estilo viejo)."""
    tokens = alinear(palabras_tts, hablado)
    if not tokens:
        raise RuntimeError("edge-tts no dio los tiempos de las palabras")
    dur_voz = hv.duracion(mp3)
    esc = planear(tokens, dur_voz)
    cat = plan_ia(hv, esc, art["titulo"], categorias) or categoria
    print(f"Categoría que corresponde al tema: {cat}")
    creditos = elegir(hv, esc, art["titulo"], hv.TMP)
    print("Escenas:", " | ".join(f"{e['i']}:{e['tipo']}({e['fin'] - e['ini']:.1f}s)" for e in esc))
    L = Lienzo(1080, 1920, hv.fuente, numero, cat, siguiente, hv.USUARIO)
    L.titular = g["portada"].upper().translate(hv.RAROS)
    L.resaltar = set(re.sub(r"[^\w' ]", "", (g.get("resaltar") or "")).upper().split())
    L.titular = " ".join(w if re.sub(r"[^\w']", "", w) not in L.resaltar else w for w in L.titular.split())
    L.resaltar = {w for w in L.titular.split() if re.sub(r"[^\w']", "", w) in L.resaltar}
    renderizar(esc, L, mp3, dur_voz, cierre_seg, salida, hv.TMP, siguiente)
    return cat, creditos, esc
