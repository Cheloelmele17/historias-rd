#!/usr/bin/env python3
"""Robot diario de Rulo y Yema: tema -> articulo de Wikipedia -> guion con IA gratis (Groq o Gemini) -> verificacion -> guion.json, guion.py, lista.json.
Cada dato del guion lleva una cita textual del articulo y aqui se comprueba que exista; los numeros tambien."""
import datetime, difflib, json, os, pathlib, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
AQUI = pathlib.Path(__file__).resolve().parent
UA = {"User-Agent": "RuloYYema/1.0 (https://github.com/Cheloelmele17/historias-rd)"}
TIPOS = "cartel gancho numero comparar anio pasos persona dinero misterio victoria subida caida pregunta".split()
ICONOS = re.findall(r"(\w+)=", re.search(r"ICONOS=dict\((.*?)\)\n", (AQUI / "iconos.py").read_text(encoding="utf-8")).group(1))

def bajar(url, datos=None, cab=None, seg=90):
    r = urllib.request.Request(url, data=json.dumps(datos).encode() if datos is not None else None,
                               headers={**UA, **({"Content-Type": "application/json"} if datos is not None else {}), **(cab or {})})
    return json.loads(urllib.request.urlopen(r, timeout=seg).read())

def proveedores():
    # Gemini primero: asi no se gasta el limite gratis de Groq que usa el otro canal
    g = os.environ.get("GEMINI_API_KEY", "").strip()
    if g:
        for m in ("gemini-3.5-flash", "gemini-flash-latest", "gemini-3.5-flash-lite", "gemini-flash-lite-latest"):
            yield "gemini:" + m, "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", m, g
    k = os.environ.get("GROQ_API_KEY", "").strip()
    if k:
        try:
            ids = [m["id"] for m in bajar("https://api.groq.com/openai/v1/models", cab={"Authorization": f"Bearer {k}"})["data"]]
        except Exception as e:
            print("  modelos de Groq:", e); ids = []
        pref = ["openai/gpt-oss-120b", "moonshotai/kimi-k2", "llama-3.3-70b", "qwen", "llama-4", "openai/gpt-oss-20b"]
        orden = [i for p in pref for i in ids if i.startswith(p) or p in i]
        for m in dict.fromkeys(orden or pref[:1]):
            yield "groq:" + m, "https://api.groq.com/openai/v1/chat/completions", m, k

def preguntar(sistema, usuario, temp=0.7, esfuerzo="low"):
    """Groq gratis tiene limite de tokens por minuto: si se llena, se espera y se sigue."""
    ult = None; provs = list(proveedores())
    for vuelta in range(4):
        espera = 65
        for nombre, url, modelo, clave in provs:
            cuerpo = {"model": modelo, "temperature": temp, "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}]}
            if "gpt-oss" in modelo: cuerpo.update(reasoning_effort=esfuerzo, max_completion_tokens=3600 if esfuerzo == "low" else 4600)
            try:
                t = bajar(url, cuerpo, {"Authorization": f"Bearer {clave}"}, 150)["choices"][0]["message"]["content"] or ""
                t = re.sub(r"<think>.*?</think>", "", t, flags=re.S)
                j = json.loads(t[t.index("{"):t.rindex("}") + 1])
                print("  respondió", nombre); return j
            except urllib.error.HTTPError as e:
                m = e.read().decode("utf-8", "ignore"); ult = f"{nombre}: {e.code} {m[:330]}"; print("  ", ult)
            except Exception as e:
                ult = f"{nombre}: {e}"; print("  ", ult)
        if vuelta < 3: print(f"   esperando {espera} s"); time.sleep(espera)
    raise SystemExit(f"Ninguna IA respondió: {ult}")

def recorte(t):
    """Lo esencial del articulo: el comienzo, como se creo y como le fue."""
    if len(t) < 9500: return t
    partes = re.split(r"\n(?=== [^=])", t); out = partes[0][:2600]
    def junta(pat, tope):
        r = ""
        for p in partes[1:]:
            if re.match(r"== [^=]*(" + pat + ")", p, re.I) and len(r) < tope: r += "\n" + p[:tope - len(r)]
        return r
    a = junta("history|development|creation|conception|background|design|origin|overview|concept|event", 4700)
    b = junta("reception|legacy|sales|impact|release|removal|aftermath|popularity|cultur|influence|reaction", 2200)
    return out + (a + b if len(a + b) > 2500 else "\n" + t[2600:9000])

def articulo(titulo):
    q = urllib.parse.urlencode(dict(action="query", prop="extracts", explaintext=1, redirects=1, titles=titulo, format="json", formatversion=2))
    p = bajar("https://en.wikipedia.org/w/api.php?" + q)["query"]["pages"][0]
    t = re.split(r"\n==+ (?:See also|References|Notes|Further reading|External links)", p.get("extract", ""))[0]
    return p.get("title", titulo), t

def norma(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9.]+", " ", re.sub(r"(?<=\d),(?=\d)", "", s)).strip()

def oraciones(t):
    return [o.strip() for l in t.split("\n") if l.strip() and not l.startswith("=") for o in re.split(r"(?<=[.!?])[\"”’']?\s+(?=[\"“A-Z0-9])", l) if len(o.split()) > 3]

def original(cita, orac):
    """Busca en el articulo la(s) oracion(es) de donde salio la cita y devuelve el texto REAL (o None si no existe)."""
    out = []
    for parte in re.split(r"\.\.\.|…|\[[^\]]*\]", cita):
        c = norma(parte).replace(".", " ").split()
        if len(c) < 3: continue
        mejor, q = 0, None
        for k in range(len(orac)):
            for w in (1, 2):
                o = " ".join(orac[k:k + w]); pal = norma(o).replace(".", " ").split()
                if len(set(c) & set(pal)) < .8 * len(set(c)): continue
                r = sum(b.size for b in difflib.SequenceMatcher(None, c, pal, False).get_matching_blocks()) / len(c)
                if r > mejor + .02: mejor, q = r, o
        if mejor < .82: return None
        if q not in out: out.append(q)
    return " ".join(out) or None

PAL = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100, "first": 1, "second": 2, "third": 3, "half": 50, "couple": 2, "dozen": 12}
def numeros_fuente(t):
    """Todos los valores numericos que aparecen en el texto en ingles (con million/billion/thousand aplicados tambien)."""
    t = norma(t); v = set()
    for m in re.finditer(r"\d+(?:\.\d+)?", t):
        x = float(m.group().rstrip(".")); v.add(x); r = t[m.end():m.end() + 10]
        for w, f in (("million", 1e6), ("billion", 1e9), ("thousand", 1e3)):
            if r.strip().startswith(w): v.add(x * f)
        if re.match(r"m\b", r): v.add(x * 1e6)
    for w in t.split():
        if w in PAL: v.add(float(PAL[w]))
    for a, b in re.findall(r"\b(" + "|".join(PAL) + r") (million|billion|thousand|hundred)", t): v.add(PAL[a] * dict(million=1e6, billion=1e9, thousand=1e3, hundred=100)[b])
    for d in re.findall(r"\b((?:19|20)\d)0s", t): v.add(float(d + "0"))
    return v

def numeros_es(t):
    out = []
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)
    for m in re.finditer(r"(\d+(?:\.\d+)?)(\s+mil millones|\s+mil\b|\s+mill[oó]n(?:es)?)?", t, re.I):
        x = float(m.group(1)); s = (m.group(2) or "").strip().lower()
        out.append(x * (1e9 if s.startswith("mil mill") else 1e6 if s.startswith("mill") else 1e3 if s == "mil" else 1))
    return out

def cerca(x, vs): return any(abs(x - y) <= max(1e-6, .02 * abs(y) if y >= 1000 and not 1900 <= y <= 2100 else 0) for y in vs)

SIS = """Eres guionista de un canal de YouTube Shorts en español latino para adolescentes y adultos: historias reales del mundo de los videojuegos.
Las cuentan Rulo (R), un mapache sarcástico y directo, y Yema (H), un huevo nervioso que interrumpe con chistes cortos.
Usas SOLO datos del artículo que te dan. Nunca inventas, exageras ni completas de memoria. Respondes solo JSON."""
def pedido(tit, ang, art, peros, previo=None):
    return f"""Artículo de Wikipedia (en inglés) "{tit}":
<<<
{art}
>>>
Ángulo sugerido (úsalo solo si el artículo lo respalda): {ang}

Escribe un Short de 40 a 55 segundos: entre 12 y 16 tomas, UNA frase corta por toma (4 a 14 palabras; total 105 a 145 palabras).
Estructura: 1) gancho con el dato más raro, sin saludar ni decir "hoy te cuento"; 2) desarrollo con giro o tensión, cada toma lleva a la siguiente; 3) remate; 4) penúltima toma: pregunta fácil al público que termine en "Te leo en los comentarios."; 5) última toma: chiste final de Yema.
Yema (H) habla en 3 o 4 tomas repartidas, máximo 8 palabras, chistes originales que reaccionan a lo que Rulo acaba de decir, sin datos ni cifras.
Español sencillo y natural, sin groserías. Cifras con dígitos ("14 millones", "1985"). No acuses a nadie. No des nombres de menores de edad. Evita tragedias, muertes y drogas.
Cada toma de Rulo con información lleva "prueba": una cita TEXTUAL y CONTINUA del artículo, en inglés, de 6 a 25 palabras, copiada letra por letra, que demuestre TODO lo que dice la frase. Si es opinión, chiste o pregunta sin datos, "prueba" va vacía (máximo 4 tomas de Rulo así).

Cuenta UNA sola historia con principio, problema y giro; no una lista de fechas ni un resumen de la empresa (máximo 2 tomas tipo anio). Los chistes de Yema son cortos y concretos (se queja, se asusta o se compara), nunca "yo solo...". "unidad" y carteles en español, sin palabras como CHISTE o INTERACCIÓN.
Ejemplo del tono (otra historia, no la copies): "GTA iba a ser cancelado. Lo salvó un error." / Yema: "¿Un error bueno? Preséntamelo." / "Y era un desastre. Se trababa, aburría, y casi lo botan." / "Hasta que un día, la policía del juego se volvió loca." / "Era una falla. Pero los creadores la probaron, y se estaban divirtiendo más que nunca." / "¿Cuál es tu GTA favorito? Te leo en los comentarios." / Yema: "Yo no sé manejar. Soy un huevo."

Campos de cada toma: "quien" ("R" o "H"), "texto", "prueba", "tipo", "cartel" (2 a 3 palabras en mayúsculas, máximo 16 letras, que complementa y no repite la frase), "icono" y los extras del tipo.
Tipos: {", ".join(TIPOS)}.
- gancho: solo la primera toma. pregunta: solo la penúltima.
- numero: "valor" (número completo, ej. 14000000) y "unidad" (en mayúsculas, máximo 18 letras). El valor debe ser el mismo de la frase.
- comparar: "a" y "b" con "nombre" (máximo 12 letras, mayúsculas), "valor" y "sufijo" (ej. "M" o ""). Mismas unidades, solo con cifras del artículo.
- anio: "anio" (ej. 1985).
- pasos: "pasos", lista de 3 textos en mayúsculas de máximo 16 letras.
- persona (alguien creando o decidiendo), dinero, misterio, victoria, subida (crecimiento), caida (fracaso), cartel (general).
Usa al menos 6 tipos distintos y no repitas el mismo tipo en tomas seguidas.
Iconos permitidos: {", ".join(ICONOS)}. Cambia de icono en casi todas las tomas.

Devuelve: {{"titulo": "máximo 70 letras, gancho verdadero, un emoji, sin hashtags", "descripcion": "1 o 2 frases y una pregunta, sin enlaces", "hashtags": ["#gaming", "..."], "mini1": "2 a 3 palabras en mayúsculas, máximo 14 letras", "mini2": "1 a 2 palabras en mayúsculas, máximo 13 letras", "tomas": [...]}}
{("Este fue tu guion anterior:" + chr(10) + json.dumps(previo, ensure_ascii=False, separators=(",", ":")) + chr(10) + "Problemas encontrados. Devuelve el guion COMPLETO corregido, cambiando solo lo necesario (si un dato no se puede probar, cámbialo por otro del artículo):" + chr(10) + chr(10).join("- " + p for p in peros[:14])) if peros and previo else ""}"""

def revisar(g, art, todo):
    p = []; T = g.get("tomas") or []
    if not 11 <= len(T) <= 17: p.append(f"hay {len(T)} tomas; deben ser de 12 a 16")
    if len(T) < 6: return p
    N = numeros_fuente(todo); vacias = 0
    for i, t in enumerate(T, 1):
        t["texto"] = re.sub(r"(?<=\d)[\s.](?=\d{3}(?!\d))", ",", re.sub(r"\s+", " ", str(t.get("texto", ""))).strip()).replace("\u2011", "-"); t["cartel"] = str(t.get("cartel") or "").upper().strip()
        t["quien"] = "H" if str(t.get("quien", "R")).upper().startswith(("H", "Y")) else "R"
        n = len(t["texto"].split())
        if not t["texto"] or n > 17: p.append(f"toma {i}: la frase tiene {n} palabras; máximo 14")
        if t.get("icono") not in ICONOS: t["icono"] = "mando"
        if t["quien"] == "H":
            if not all(cerca(x, [y for o in T if o.get("quien") != "H" for y in numeros_es(str(o.get("texto", "")))]) for x in numeros_es(t["texto"])): p.append(f"toma {i}: Yema dice una cifra que Rulo no ha dicho")
            if n > 10: p.append(f"toma {i}: el chiste de Yema es muy largo")
            continue
        if t.get("tipo") not in TIPOS: t["tipo"] = "cartel"
        if (t["tipo"] == "gancho") != (i == 1): t["tipo"] = "gancho" if i == 1 else "cartel"
        if len(t["cartel"]) > 20: p.append(f"toma {i}: el cartel pasa de 16 letras")
        pr = str(t.get("prueba") or "").strip(); nums = numeros_es(t["texto"])
        if pr:
            real = original(pr, art)
            if not real: p.append(f'toma {i}: la prueba no es una cita textual del artículo: "{pr[:70]}". Cópiala exacta, o cambia la frase por otro dato')
            else:
                t["prueba"] = pr = real; F = numeros_fuente(pr)
                for x in nums:
                    if not cerca(x, F) and not (1800 <= x <= 2100 and cerca(x, N)) and not (10 <= x <= 90 and x % 10 == 0 and re.search(r"a[nñ]os \d0|los \d0", t["texto"]) and cerca(1900 + x, F)): p.append(f"toma {i}: la cifra {x:g} no aparece en su prueba")
        else:
            vacias += 1
            if nums and i < len(T) - 1: p.append(f"toma {i}: tiene cifras y no trae prueba")
        k = t["tipo"]
        try:
            if k == "numero":
                t["valor"] = float(str(t["valor"]).replace(",", "")); t["unidad"] = str(t.get("unidad") or "")[:22].upper()
                if not cerca(t["valor"], nums) or 1800 <= t["valor"] <= 2100:
                    grandes = [x for x in nums if not 1800 <= x <= 2100]
                    if grandes: t["valor"] = max(grandes)
                    else: t["tipo"] = "cartel"
            elif k == "comparar":
                for z in ("a", "b"):
                    t[z]["valor"] = float(str(t[z]["valor"]).replace(",", "")); t[z]["nombre"] = str(t[z]["nombre"])[:14].upper(); t[z]["sufijo"] = str(t[z].get("sufijo") or "")[:3]
                    f = dict(M=1e6, B=1e9, K=1e3).get(t[z]["sufijo"].strip().upper(), 1)
                    if not (cerca(t[z]["valor"] * f, N)): raise ValueError("cifra")
            elif k == "anio":
                t["anio"] = int(t["anio"])
                if t["anio"] not in nums and not cerca(t["anio"], numeros_fuente(pr)): p.append(f"toma {i}: el año no sale en la prueba")
                if len(t["cartel"]) > 18: t["cartel"] = ""
            elif k == "pasos":
                t["pasos"] = [str(x).upper()[:20] for x in t["pasos"]][:3]; assert len(t["pasos"]) >= 2
        except Exception:
            t["tipo"] = "cartel"
    if T[-2]["quien"] == "R": T[-2]["tipo"] = "pregunta"
    if "?" not in T[-2]["texto"]: p.append("la penúltima toma debe ser la pregunta al público, dicha por Rulo")
    if T[-1]["quien"] != "H": p.append("la última toma es de Yema")
    h = sum(t["quien"] == "H" for t in T)
    if not 2 <= h <= 5: p.append(f"Yema habla {h} veces; deben ser 3 o 4")
    if vacias > 5: p.append(f"{vacias} tomas de Rulo sin prueba; máximo 4")
    w = sum(len(t["texto"].split()) for t in T)
    if not 88 <= w <= 160: p.append(f"el guion tiene {w} palabras; deben ser de 105 a 145")
    if len({t.get("tipo") for t in T if t["quien"] == "R"}) < 5: p.append("usa al menos 6 tipos de toma distintos")
    d = g.get("decir") if isinstance(g.get("decir"), dict) else {}
    g["decir"] = {str(k): str(v) for k, v in d.items() if 2 < len(str(k)) < 40 and re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' -]{2,60}", str(v)) and not str(k).isdigit()}
    for c, m in (("titulo", 84), ("mini1", 22), ("mini2", 22)):
        if not 2 < len(str(g.get(c) or "")) <= m: p.append(f"{c} falta o es muy largo")
    return p

def segundo_ojo(g, tit):
    """Otra lectura de la IA, como verificador: ¿cada frase dice exactamente lo que dice su prueba?"""
    L = [dict(n=i, frase=t["texto"], prueba=t.get("prueba", "")) for i, t in enumerate(g["tomas"], 1) if t["quien"] == "R" and t.get("prueba")]
    L0 = [dict(n=i, frase=t["texto"]) for i, t in enumerate(g["tomas"], 1) if t["quien"] == "R" and not t.get("prueba")]
    r = preguntar("Eres un verificador de datos estricto. Respondes solo JSON.",
        f"""Tema: {tit}. Título: "{g['titulo']}". Miniatura: "{g['mini1']} / {g['mini2']}".
A) Por cada elemento, ¿la prueba (en inglés) respalda TODO lo que afirma la frase (quién, qué, cuándo, cuánto), sin exagerar?
{json.dumps(L, ensure_ascii=False)}
B) Estas frases no tienen prueba. ¿Alguna afirma un hecho concreto que necesitaría prueba?
{json.dumps(L0, ensure_ascii=False)}
C) ¿El título o la miniatura prometen algo que el guion no cuenta?
Ignora el tono y los chistes. Señala solo errores reales. Devuelve {{"problemas": [{{"n": 3, "motivo": "..."}}]}} (lista vacía si todo está bien; n=0 para título o miniatura).""", 0.1)
    return [f"toma {x.get('n')}: {x.get('motivo')}" for x in r.get("problemas") or [] if isinstance(x, dict)]

DECIR = {"Roblox": "Róblox", "Fortnite": "Fórnait", "Minecraft": "Máincraft", "Nintendo": "Nintendo", "PlayStation": "Pleistéishon", "Xbox": "Equis box", "Steam": "Estim", "Twitch": "Tuich", "YouTube": "Yutub", "Game Boy": "Guéim Boi", "Creeper": "Críper", "Flappy Bird": "Flapi Berd", "Angry Birds": "Angri Berds", "Among Us": "Amóng As", "Street Fighter": "Estrit Fáiter", "Space Invaders": "Espéis Invéiders", "Pac-Man": "Pacman", "Stardew Valley": "Estárdiu Váli", "Rocket League": "Róquet Lig", "Undertale": "Ánderteil", "Donkey Kong": "Donki Kong", "Grand Theft Auto": "Gran Zef Oto", "GTA": "jeteá", "Counter-Strike": "Cáunter Estráik", "Half-Life": "Jaf Laif", "World of Warcraft": "Uérld of Guárcraft", "League of Legends": "Lig of Léyends", "Candy Crush": "Candi Crash", "Subway Surfers": "Sóbguei Sérfers", "The Sims": "Los Sims", "Sonic": "Sónic", "Vampire Survivors": "Vámpair Serváivors", "No Man's Sky": "Nou Mans Escái", "Hollow Knight": "Jólou Nait", "Geometry Dash": "Yiómetri Dash", "Pokémon Go": "Pokémon Gou", "PUBG": "pobyí", "Race'n'Chase": "Reis an Chéis", "GAME BOY": "Guéim Boi", "Contra": "Contra", "Gradius": "Grádius", "Konami": "Konami", "Philips": "Fílips", "Sony": "Soni", "Rovio": "Rovio", "Alexey Pajitnov": "Alexéi Páyitnov", "E.T.": "i ti", "Eric Barone": "Éric Baróun", "Capcom": "Cápcom", "streamers": "estrímers", "Corea": "Corea", "Tetra": "Tetra", "Wii": "Güi", "Wi-Fi": "güifi", "software": "sófgüer", "online": "onláin", "streamer": "estrímer", "Apple": "Ápol", "Google": "Gúgol", "Microsoft": "Máicrosoft", "Epic Games": "Épic Guéims", "Facebook": "Féisbuk", "iPhone": "aifón", "Android": "Ándroid", "Sega": "Sega", "Atari": "Atari", "Cuphead": "Cápjed", "Terraria": "Terraria", "Palworld": "Páluorld"}
def hablado(s, extra=None):
    for k, v in sorted((extra or {}).items(), key=lambda x: -len(x[0])):
        if k not in DECIR: s = re.sub(r"(?<!\w)" + re.escape(k) + r"(?!\w)", v, s, flags=re.I)
    for k in sorted(DECIR, key=len, reverse=True): s = re.sub(r"(?<!\w)" + re.escape(k) + r"(?!\w)", DECIR[k], s, flags=re.I if len(k) > 4 else 0)
    s = re.sub(r"(?<=\d),(?=\d{3})", "", s); s = re.sub(r"(\d)\.(\d)", r"\1 punto \2", s)
    if re.search(r"d[oó]lares", s): s = re.sub(r"(?:US)?\$\s*", "", s)
    else: s = re.sub(r"(?:US)?\$\s*(\d+(?: punto \d+)?)((?: mil\b)?(?: mill[oó]n(?:es)?)?)", lambda m: m.group(1) + m.group(2) + (" de" if "mill" in m.group(2) else "") + " dólares", s)
    return s.replace("%", " por ciento").replace("#", "número ").replace("&", " y ")

def guardar(g, n, idea, tit, temas, hoy, tipo="banco"):
    for c in ("mini1", "mini2"): g[c] = g[c].upper().strip(" .")
    g.update(n=n, articulo=idea); T = g["tomas"]
    pathlib.Path("guion.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
    L = [(i + 1, t["quien"], hablado(t["texto"], g.get("decir")), t["texto"], .16 if i < len(T) - 1 else .8) for i, t in enumerate(T)]
    ef = dict(numero=("ding", 1.3), comparar=("ding", 1.0), victoria=("ding", .5), dinero=("ding", .15), caida=("caida", .2), subida=("subida", .1), gancho=("golpe", .05), misterio=("golpe", .3))
    FX = [(ef[t["tipo"]][0], i, ef[t["tipo"]][1]) if t["quien"] == "R" and t["tipo"] in ef else ("pop", i, .1) for i, t in enumerate(T)]
    mudo = next((i for i, t in enumerate(T) if t["quien"] == "H" and i > 3), None)
    pathlib.Path("guion.py").write_text(f"L={L!r}\nFX={FX!r}\nSILENCIO={mudo!r}\nTEMA={('menor', 'alegre')[n % 2]!r}\n", encoding="utf-8")
    tags = [h for h in dict.fromkeys(re.sub(r"[^#\w]", "", str(h)) for h in g.get("hashtags", [])) if h.startswith("#") and len(h) > 2][:4] or ["#gaming"]
    titulo = re.sub(r"\s*#\w+", "", g["titulo"]).strip()
    lista = [dict(nombre=f"Short {n} - {tit.split(' (')[0][:40]}", video=f"short-{n}.mp4", miniatura=f"mini-{n}.jpg", titulo=titulo + " #shorts",
                  descripcion=re.sub(r"https?://\S+", "", g.get("descripcion", "")).strip() + "\n" + " ".join(tags), publico="No, no es contenido creado para niños")]
    pathlib.Path("lista.json").write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")
    temas.append(dict(n=n, fecha=hoy, tema=titulo, articulo=idea, tipo=tipo))
    pathlib.Path("temas.json").write_text("[\n " + ",\n ".join(json.dumps(t, ensure_ascii=False) for t in temas) + "\n]\n", encoding="utf-8")
    pathlib.Path("n.txt").write_text(str(n)); print(json.dumps(g, ensure_ascii=False, indent=1))

T0 = time.time()
def main():
    hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-4))).date().isoformat()
    temas = json.loads((AQUI / "temas.json").read_text(encoding="utf-8")); n = max(t["n"] for t in temas) + 1
    usados = {t.get("articulo", "") for t in temas}
    forzado = os.environ.get("TEMA_FORZADO", "").strip()
    ideas = [tuple(x.strip() for x in l.split("|", 1)) for l in (AQUI / "ideas.txt").read_text(encoding="utf-8").splitlines() if "|" in l and not l.startswith("#")]
    from banco import BANCO
    pathlib.Path("quedan.txt").write_text(str(sum(b["articulo"] not in usados for b in BANCO)))
    # turno del dia (formatos.VUELTA): tendencia en vivo o historia del banco. Si no hay historias o algo falla, sale otro formato de tendencia.
    import formatos
    hechos = [t["tipo"] for t in temas if "tipo" in t]; modo = os.environ.get("MODO", "").strip() or formatos.VUELTA[len(hechos) % len(formatos.VUELTA)]
    hay = any(b["articulo"] not in usados for b in BANCO)
    if not forzado and (modo != "banco" or not hay):
        f = AQUI / "datos.json"; ayer = json.loads(f.read_text()) if f.exists() else {}
        for m in dict.fromkeys([modo if modo != "banco" else ("adivina", "nuevo", "top3")[n % 3], "nuevo", "top3", "adivina", "top5", "versus"]):
            try:
                g, foto = formatos.hacer(m, n, usados, ayer, preguntar, ICONOS)
                for t in g["tomas"]:
                    assert t["texto"] and len(t["texto"].split()) <= 24 and "{" not in t["texto"] and "None" not in t["texto"], t
                pathlib.Path("datos.json").write_text(json.dumps(foto)); guardar(g, n, g["clave"], g["nombre"], temas, hoy, m); return
            except (SystemExit, Exception) as e: print("  no salió", m, repr(e)[:300])
    libres = [b for b in BANCO if b["articulo"] not in usados]
    if libres and (not forzado or any(b["articulo"] == forzado for b in libres)) and forzado != "IA":
        g = next((b for b in libres if b["articulo"] == forzado), libres[0])
        for t in g["tomas"]:
            if t["icono"] == "planta": t["icono"] = "zanahoria"
            if t["icono"] not in ICONOS: t["icono"] = "corazon"
        pathlib.Path("quedan.txt").write_text(str(len(libres) - 1)); print("Guion del banco; quedan", len(libres) - 1)
        guardar(g, n, g["articulo"], g["articulo"], temas, hoy); return
    if forzado == "IA": forzado = ""
    usados |= {b["articulo"] for b in BANCO}
    cola = [(forzado, "el dato más sorprendente")] if forzado else [(a, b) for a, b in ideas if a not in usados]
    if len(cola) < 3:
        r = preguntar("Respondes solo JSON.", "Dame 12 títulos EXACTOS de artículos existentes de en.wikipedia.org sobre videojuegos, consolas o sucesos de videojuegos con una historia real sorprendente (sin tragedias ni política). No uses: "
                      + ", ".join(sorted(usados | {a for a, _ in ideas})) + '. {"titulos": ["..."]}', 0.9)
        cola += [(t, "el dato más sorprendente") for t in r.get("titulos", []) if isinstance(t, str) and t not in usados]
    for idea, ang in cola[:2]:
        try: tit, todo = articulo(idea)
        except Exception as e: print("Wikipedia falló:", idea, e); continue
        if len(todo) < 2500: print("artículo corto:", idea); continue
        print(f"Tema: {tit} ({len(todo)} letras)"); corto = recorte(todo); art = oraciones(todo); peros = []; g = None
        for intento in range(1, 6):
            g = preguntar(SIS, pedido(tit, ang, corto, peros, g), 0.75 if intento < 3 else 0.45)
            try: peros = revisar(g, art, todo)
            except Exception as e: peros = [f"el JSON no tiene la forma pedida: {e}"]
            if not peros: peros = segundo_ojo(g, tit)
            if peros and intento >= 3:  # lo que no se pudo probar se quita, si la historia aguanta sin eso
                malas = {int(m.group(1)) if m else 0 for m in (re.match(r"toma (\d+):", x) for x in peros)}
                queda = [t for k, t in enumerate(g["tomas"], 1) if k not in malas]
                if 0 not in malas and len(malas) <= 2 and not malas & {1, len(g["tomas"]) - 1, len(g["tomas"])} and len(queda) >= 11:
                    print("   se quitan las tomas", sorted(malas), peros); g2 = {**g, "tomas": queda}
                    if not revisar(g2, art, todo): g, peros = g2, []
            print(f"  intento {intento}: {'APROBADO' if not peros else peros}", flush=True)
            if not peros: break
            time.sleep(45)
        if peros: continue
        guardar(g, n, idea, tit, temas, hoy); return
    raise SystemExit("No salió un guion que pasara la verificación; hoy no se publica nada dudoso")
if __name__ == "__main__": main()
