#!/usr/bin/env python3
# VIDEO LARGO para YouTube (1920x1080, 4 a 6 minutos): la historia completa del tema del short de la mañana.
#   1. escoge el tema del día (o usa el que se le pase) y revisa que el artículo dé para un video largo
#   2. guion capítulo por capítulo, cada uno verificado contra SU parte del artículo (respeta el límite gratis de Groq)
#   3. voz, escenas, fotos y clips con el mismo estilo del short (estilo.py), pero diseñado para horizontal
#   4. miniatura 1280x720, título, descripción con capítulos y minutos, etiquetas
# Resultado en salida_largo/. Si el artículo no da para tanto, el video sale más corto: nunca se rellena.
import asyncio, datetime, json, os, pathlib, re, sys, time, traceback

os.environ.setdefault("PRIORIDAD", "largo")  # el largo usa primero los modelos de respaldo: el mejor se guarda para los shorts
import hacer_video as hv
import estilo
import intro
from PIL import Image, ImageDraw, ImageFilter

SAL = hv.RAIZ / "salida_largo"
W, H = 1920, 1080
INICIO = time.time()
LIMITE_MIN = float(os.environ.get("LIMITE_MIN", "40"))  # si se pasa de esto, se para: el short no se atrasa


def a_tiempo(paso):
    m = (time.time() - INICIO) / 60
    print(f"[{m:.1f} min] {paso}", flush=True)
    if m > LIMITE_MIN:
        raise SystemExit(f"Se pasó del tiempo ({m:.0f} min): hoy no hay video largo")


# ---------- 1. tema ----------
def secciones(texto):
    """Parte el artículo en secciones: [(título, texto)]. La primera es la introducción."""
    partes = re.split(r"\n={2,}\s*(.+?)\s*={2,}\n", "\n" + texto)
    out = [("Introduction", partes[0].strip())]
    for k in range(1, len(partes) - 1, 2):
        cuerpo = partes[k + 1].strip()
        if len(cuerpo) > 200:
            out.append((partes[k].strip(), cuerpo))
    return out


def escoger(usados, categoria):
    """Un tema con material de sobra (para el largo y para el short)."""
    for intento in range(3):
        art = hv.escoger_tema(categoria, usados)
        if len(art["texto"]) >= 9000 and len(secciones(art["texto"])) >= 4:
            return art
        print(f"  {art['titulo']}: muy poco material para un video largo, se busca otro")
        usados = usados + [art["titulo"]]
    return art  # el último que encontró: el video saldrá más corto


# ---------- 2. guion por capítulos ----------
SISTEMA_INDICE = """You plan a 4 to 6 minute YouTube documentary-style video for a channel about the surprising origin stories of everyday things.
I give you the SECTIONS of a Wikipedia article (title + beginning). Choose 4 or 5 chapters (3 if the article is short) that tell the story in order,
each one built from 1 or 2 sections. Chapter titles: 2 to 4 catchy words (like "The Kitchen Accident", "Brothers At War").
Reply ONLY JSON: {"capitulos": [{"titulo": "...", "secciones": ["exact section title", "..."]}]}"""

SISTEMA_CAPITULO = """You write ONE chapter of a YouTube documentary-style video for an American audience, USING ONLY the article text I give you.
Never add facts, numbers, names or dates that are not in that text. Numbers always in DIGITS ("1906", "120,000 cases", "$15").
Talk to the viewer ("you"), casual American English, sentences of 18 words max, no lists, no filler sentences, no Latin names.
110 to 160 words. Start strong, end the chapter with a sentence that makes people want the next chapter (but do not invent what comes next).
Do NOT repeat the sentences I give you as ALREADY TOLD.
Reply ONLY JSON: {"narracion": "..."}"""

SISTEMA_VERIFICAR_CAP = """You are a very strict fact-checker. I give you an ARTICLE TEXT and a CHAPTER of a script.
For every fact, number, name, date and comparison in the chapter, check the article text supports it EXACTLY.
If something is not supported, rewrite ONLY those sentences so every claim is supported (keep the same tone and length, numbers in digits).
Reply ONLY JSON: {"ok": true or false, "problemas": ["..."], "narracion": "the full chapter, fixed if needed"}"""

SISTEMA_CIERRE = """I give you the chapters of a YouTube video about the origin story of one thing. Write:
- "gancho": 2 or 3 short sentences (max 40 words) that open the video with the most surprising fact FROM THESE CHAPTERS and make people stay.
- "pregunta": one final question for the comments, about this story.
- "titulo": a YouTube title (max 70 characters), curiosity style, different from "{titulo_short}", no clickbait lies.
- "miniatura": 2 to 4 HUGE words for the thumbnail (different from the title), and "resaltar": 1 of those words.
- "descripcion": 2 sentences for the YouTube description (only facts from the chapters).
- "etiquetas": 12 YouTube tags (lowercase, no #).
Use ONLY facts that are in the chapters. Numbers in digits.
Reply ONLY JSON: {{"gancho": "...", "pregunta": "...", "titulo": "...", "miniatura": "...", "resaltar": "...", "descripcion": "...", "etiquetas": ["..."]}}"""


def guion_largo(art, ya_contado=""):
    secs = secciones(art["texto"])
    resumen = [{"titulo": t, "inicio": c[:300]} for t, c in secs]
    r, quien = hv.preguntar(SISTEMA_INDICE, f"ARTICLE: {art['titulo']}\n\nSECTIONS:\n{json.dumps(resumen, ensure_ascii=False)}", temperatura=0.4)
    print(f"Índice ({quien}): {[c.get('titulo') for c in r.get('capitulos', [])]}")
    por_titulo = {t.lower(): c for t, c in secs}
    capitulos = []
    contado = ya_contado
    for c in (r.get("capitulos") or [])[:5]:
        a_tiempo(f"capítulo {len(capitulos) + 1}")
        texto = "\n\n".join(por_titulo.get(str(x).lower(), "") for x in c.get("secciones", []))[:5500].strip()
        if len(texto) < 400:
            continue
        g, quien = hv.preguntar(SISTEMA_CAPITULO, f"ARTICLE TEXT:\n{texto}\n\nCHAPTER TITLE: {c.get('titulo')}\n\nALREADY TOLD (do not repeat):\n{contado[-1500:]}",
                                temperatura=0.5)
        narr = str(g.get("narracion", "")).strip()
        if len(narr.split()) < 60:
            continue
        for _ in range(2):  # verificación contra SU parte del artículo
            v, quien_v = hv.preguntar(SISTEMA_VERIFICAR_CAP, f"ARTICLE TEXT:\n{texto}\n\nCHAPTER:\n{narr}", temperatura=0.2)
            if v.get("ok") is True or not v.get("problemas"):
                break
            print(f"  verificación corrigió: {v.get('problemas')}")
            if len(str(v.get("narracion", "")).split()) >= 60:
                narr = str(v["narracion"]).strip()
        else:
            print(f"  el capítulo '{c.get('titulo')}' no pasó la verificación: se quita")
            continue
        titulo = re.sub(r"[^\w' &-]", "", str(c.get("titulo") or f"Part {len(capitulos) + 1}")).strip()[:40]
        capitulos.append({"titulo": titulo, "narracion": hv.limpiar({"narracion": narr})["narracion"]})
        contado += " " + narr
        print(f"  capítulo {len(capitulos)}: {titulo} ({len(narr.split())} palabras, {quien})")
    if len(capitulos) < 3:
        raise SystemExit("El artículo no dio para 3 capítulos verificados: hoy no hay video largo")
    a_tiempo("gancho, título y descripción")
    cuerpo = "\n\n".join(f"CHAPTER {k + 1}: {c['titulo']}\n{c['narracion']}" for k, c in enumerate(capitulos))
    f, _ = hv.preguntar(SISTEMA_CIERRE.format(titulo_short=art.get("titulo_short", "")), cuerpo, temperatura=0.6)
    for k in ("gancho", "pregunta", "titulo", "miniatura", "descripcion"):
        if not str(f.get(k) or "").strip():
            raise SystemExit(f"Falta '{k}' en el cierre del video largo")
    return {"capitulos": capitulos, **{k: hv.limpiar({"narracion": str(f[k])})["narracion"] if isinstance(f.get(k), str) else f.get(k)
                                       for k in ("gancho", "pregunta", "titulo", "miniatura", "resaltar", "descripcion", "etiquetas")}}


def texto_hablado(g):
    """Gancho + 'Chapter 1: ...' + capítulos + pregunta + invitación. Las frases 'Chapter N:' son las portadas de capítulo."""
    partes = [g["gancho"].strip()]
    for k, c in enumerate(g["capitulos"]):
        partes.append(f"Chapter {k + 1}: {c['titulo']}.")
        partes.append(c["narracion"].strip())
    partes.append(g["pregunta"].strip())
    partes.append("Subscribe for a new origin story every day.")
    return " ".join(partes)


# ---------- 3. voz ----------
def narrar_largo(texto, numero):
    mp3 = SAL / "voz_largo.mp3"
    for voz in hv.voces_del_dia(numero):
        try:
            palabras = asyncio.run(hv._narrar(hv.para_hablar(texto), voz, mp3, "+0%"))
            if mp3.stat().st_size > 50_000:
                print(f"Voz: {voz}")
                return mp3, palabras
        except Exception as e:
            print(f"  voz {voz} falló: {e}")
    raise SystemExit("No se pudo hacer la voz del video largo")


# ---------- 4. miniatura, descripción ----------
def miniatura(foto, palabras, resaltar, numero, L):
    TW, TH = 1280, 720
    img = estilo.cubrir(Image.open(foto).convert("RGB"), TW, TH)
    sombra = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    d = ImageDraw.Draw(sombra)
    for x in range(TW):  # oscuro a la izquierda, donde va el texto
        d.line([(x, 0), (x, TH)], fill=estilo.NOCHE + (int(235 * max(0, 1 - x / (TW * 0.72)) ** 1.2),))
    img = Image.alpha_composite(img.convert("RGBA"), sombra)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, TW - 1, TH - 1], outline=estilo.MENTA, width=14)
    pal = str(palabras).upper().split()[:4]
    res = {w.upper() for w in str(resaltar or "").split()}
    tam = 150
    while tam > 70:
        f = hv.fuente(tam)
        if max(d.textlength(w, font=f) for w in pal) <= TW * 0.58 and len(pal) * tam * 1.05 <= TH * 0.78:
            break
        tam -= 8
    y = (TH - len(pal) * tam * 1.02) / 2
    for w in pal:
        clave = re.sub(r"[^\w']", "", w) in res
        if clave:
            l, t, r, b = d.textbbox((60, y), w, font=f)
            d.rounded_rectangle([l - 16, t - 8, r + 16, b + 10], radius=18, fill=estilo.MENTA)
            d.text((60, y), w, font=f, fill=estilo.NOCHE)
        else:
            d.text((60, y + 6), w, font=f, fill=estilo.NOCHE, stroke_width=10, stroke_fill=estilo.NOCHE)
            d.text((60, y), w, font=f, fill=(255, 255, 255), stroke_width=10, stroke_fill=estilo.NOCHE)
        y += tam * 1.02
    m = L.mascota.abierta.resize((int(L.mascota.abierta.width * 0.75), int(L.mascota.abierta.height * 0.75)), Image.LANCZOS)
    img.paste(m, (TW - m.width - 40, TH - m.height - 30), m)
    fb = hv.fuente(40)
    l, t, r, b = d.textbbox((60, 44), f"#{numero:03d}", font=fb)
    d.rounded_rectangle([l - 14, t - 8, r + 14, b + 8], radius=12, fill=estilo.MENTA)
    d.text((60, 44), f"#{numero:03d}", font=fb, fill=estilo.NOCHE)
    ruta = SAL / "miniatura.jpg"
    img.convert("RGB").save(ruta, quality=92)
    return ruta


def mmss(seg):
    seg = int(seg)
    return f"{seg // 60}:{seg % 60:02d}"


# ---------- 5. todo junto ----------
def main():
    SAL.mkdir(exist_ok=True)
    (SAL / "tmp").mkdir(exist_ok=True)
    hv.TMP = SAL / "tmp"  # los archivos del largo no se mezclan con los del short
    reg = hv.registro()
    numero = len(reg) + 1  # el número que va a tener el short de la mañana
    categoria = hv.CATEGORIAS[(numero - 1) % len(hv.CATEGORIAS)]
    usados = [l.split("|")[3].strip() for l in reg]
    a_tiempo(f"tema para el #{numero:03d} ({categoria})")
    art = escoger(usados, categoria)
    g = guion_largo(art)
    hablado = texto_hablado(g)
    print(f"Guion largo: {len(hablado.split())} palabras, {len(g['capitulos'])} capítulos")
    a_tiempo("voz")
    mp3, palabras = narrar_largo(hablado, numero)
    dur = hv.duracion(mp3)
    print(f"Voz: {dur / 60:.1f} min")
    tokens = estilo.alinear(palabras, hablado)
    esc = estilo.planear(tokens, dur, max_anios=12)
    a_tiempo(f"plan de {len(esc)} escenas")
    cat = estilo.plan_ia(hv, esc, art["titulo"], hv.CATEGORIAS) or categoria
    a_tiempo("fotos y clips")
    creditos = estilo.elegir(hv, esc, art["titulo"], hv.TMP)
    print("Escenas:", " | ".join(f"{e['i']}:{e['tipo']}" for e in esc))
    a_tiempo("dibujo del video")
    estilo.set_fps(24)
    L = estilo.Lienzo(W, H, hv.fuente, numero, cat, "NEW ORIGIN STORY EVERY DAY", hv.USUARIO)
    L.boton = "SUBSCRIBE"
    L.titular = g["miniatura"].upper()
    L.resaltar = {w for w in L.titular.split() if re.sub(r"[^\w']", "", w) in {x.upper() for x in str(g.get("resaltar") or "").split()}}
    video = SAL / "largo.mp4"
    estilo.renderizar(esc, L, mp3, dur, 3.0, video, hv.TMP, "NEW ORIGIN STORY EVERY DAY",
                      x264=("-crf", "25", "-maxrate", "1900k", "-bufsize", "3800k"))
    foto_mini = next((e["foto"] for e in esc if e.get("foto")), None)
    # intro animada delante (si falla, el video sale sin intro)
    extra = 0.0
    try:
        print("Haciendo la intro...", flush=True)
        x264 = ("-crf", "25", "-maxrate", "1900k", "-bufsize", "3800k")
        sin_intro = SAL / "largo_sin_intro.mp4"
        video.replace(sin_intro)
        extra = intro.hacer_intro(L, foto_mini, g["miniatura"], g.get("resaltar"), numero, hv.TMP / "intro.mp4", hv.TMP, 24, x264)
        intro.pegar_delante(hv.TMP / "intro.mp4", sin_intro, video, x264)
        sin_intro.unlink()
        print(f"Intro lista ({extra:.1f} s)")
    except Exception:
        traceback.print_exc()
        print("La intro falló: el video sale sin intro")
        extra = 0.0
        if (SAL / "largo_sin_intro.mp4").exists():
            (SAL / "largo_sin_intro.mp4").replace(video)
    estilo.set_fps(30)
    print(f"Video largo: {hv.duracion(video) / 60:.1f} min, {video.stat().st_size / 1e6:.0f} MB")
    # capítulos con minutos (YouTube los pide desde 0:00)
    marcas = ["0:00 Intro"] + [f"{mmss(e['ini'] + extra)} {e['cap_titulo']}" for e in esc if e["tipo"] == "capitulo"]
    if foto_mini:
        miniatura(foto_mini, g["miniatura"], g.get("resaltar"), numero, L)
    etiquetas = [str(t).strip().lstrip("#") for t in (g.get("etiquetas") or []) if str(t).strip()][:15]
    desc = (f"{g['descripcion']}\n\nChapters:\n" + "\n".join(marcas) + "\n\n"
            "A new surprising origin story every day. Subscribe so you don't miss the next one.\n\n"
            + " ".join("#" + t.replace(" ", "") for t in etiquetas[:3]))
    (SAL / "titulo.txt").write_text(g["titulo"].strip()[:100] + "\n", encoding="utf-8")
    (SAL / "descripcion.txt").write_text(desc + "\n", encoding="utf-8")
    (SAL / "etiquetas.txt").write_text(", ".join(etiquetas) + "\n", encoding="utf-8")
    (SAL / "guion.txt").write_text(f"Fuente: {art['titulo']} — {art['url']}\n\n{hablado}\n\nCréditos:\n" + "\n".join(creditos) + "\n", encoding="utf-8")
    hoy = os.environ.get("FECHA_TURNO") or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-4))).strftime("%Y-%m-%d")
    (SAL / "tema.json").write_text(json.dumps({"fecha": hoy, "articulo": art["titulo"], "numero": numero, "categoria": cat,
                                                "titulo": g["titulo"].strip(), "descripcion": desc, "etiquetas": etiquetas,
                                                "minutos": round(dur / 60, 1)}, ensure_ascii=False, indent=1), encoding="utf-8")
    a_tiempo("listo")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit("El video largo falló")
