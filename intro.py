"""Intro animada del video largo de YouTube (≈5 s), diseño propio de Daily Fact Drop.

Cae la gota (Drip), choca y hace ondas que abren la foto del tema; aparece el nombre del canal
letra por letra; después entra el título del episodio palabra por palabra y un barrido menta
pasa al video. Sonido hecho aquí mismo (caída, golpe, ondas, golpes del título y barrido).
"""
import math
import random
import subprocess
import wave

from PIL import Image, ImageDraw, ImageFilter

import estilo
from estilo import MENTA, NOCHE, VIOLETA, BLANCO, ease_out, ease_io, resorte

DUR = 5.2
CANAL = "DAILY FACT DROP"


def _c(x):
    return max(0.0, min(1.0, x))


def _foto_fondo(foto, W, H):
    if foto:
        try:
            img = estilo.cubrir(Image.open(foto).convert("RGB"), int(W * 1.12), int(H * 1.12))
            img = img.filter(ImageFilter.GaussianBlur(W // 260))
            tinte = Image.new("RGB", img.size, NOCHE)
            return Image.blend(img, tinte, 0.55)
        except Exception:
            pass
    return None


def _anillo(d, cx, cy, r, ancho, color, alfa):
    if r <= 1 or alfa <= 0.02:
        return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (int(255 * alfa),), width=max(1, int(ancho)))


def _titulo_palabras(L, palabras, resaltar, tam, ancho_max):
    """Cada palabra como imagen aparte (para que entren una por una) y sus posiciones en líneas centradas."""
    f = L.fuente(tam)
    prueba = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    esp = prueba.textlength(" ", font=f) - L.px(18)
    borde = L.px(10)
    imgs = []
    for w in palabras:
        clave = estilo.norm(w) in resaltar
        l, t, r, b = prueba.textbbox((0, 0), w, font=f, stroke_width=borde)
        pad = L.px(18)
        im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x, y = pad - l, pad - t
        if clave:
            l0, t0, r0, b0 = d.textbbox((x, y), w, font=f)
            d.rounded_rectangle([l0 - L.px(14), t0 - L.px(8), r0 + L.px(14), b0 + L.px(10)], radius=L.px(16), fill=MENTA)
            d.text((x, y), w, font=f, fill=NOCHE)
        else:
            d.text((x, y + L.px(6)), w, font=f, fill=NOCHE, stroke_width=borde, stroke_fill=NOCHE)
            d.text((x, y), w, font=f, fill=BLANCO, stroke_width=borde, stroke_fill=NOCHE)
        imgs.append(im)
    lineas, actual, ancho = [], [], 0
    for k, im in enumerate(imgs):
        if actual and ancho + esp + im.width > ancho_max:
            lineas.append(actual)
            actual, ancho = [], 0
        ancho += (esp if actual else 0) + im.width
        actual.append(k)
    if actual:
        lineas.append(actual)
    alto = max(im.height for im in imgs) * 0.92
    pos = [None] * len(imgs)
    for j, l in enumerate(lineas):
        an = sum(imgs[k].width for k in l) + esp * (len(l) - 1)
        x = -an / 2
        for k in l:
            pos[k] = (x + imgs[k].width / 2, (j - (len(lineas) - 1) / 2) * alto)
            x += imgs[k].width + esp
    return imgs, pos


def _sonidos(sr=44100):
    import numpy as np
    n = int(DUR * sr)
    p = np.zeros(n, dtype=np.float32)
    rnd = np.random.default_rng(5)

    def poner(seg, s):
        i = int(seg * sr)
        j = min(n, i + len(s))
        if i < n:
            p[i:j] += s[: j - i]

    # caída: silbido que baja
    tt = np.arange(int(0.55 * sr)) / sr
    f = 1800 - 1300 * (tt / 0.55)
    caida = np.sin(2 * np.pi * np.cumsum(f) / sr) * (tt / 0.55) ** 2 * 0.10
    poner(0.0, caida)
    # golpe del aterrizaje: bombo grave + chasquido
    tb = np.arange(int(0.7 * sr)) / sr
    bombo = np.sin(2 * np.pi * (55 * tb + 90 * (1 - np.exp(-tb * 30)) / 30)) * np.exp(-tb * 6) * 0.55
    poner(0.55, bombo)
    poner(0.55, rnd.standard_normal(int(0.03 * sr)) * np.exp(-np.arange(int(0.03 * sr)) / sr * 120) * 0.25)
    # ondas: tres "gotas" que suben
    for k, s0 in enumerate((0.62, 0.82, 1.02)):
        to = np.arange(int(0.18 * sr)) / sr
        poner(s0, np.sin(2 * np.pi * (700 + k * 260) * to * (1 + to * 3)) * np.exp(-to * 22) * 0.12)
    # letras del canal: clic cortito
    for k in range(len(CANAL.replace(" ", ""))):
        tc = np.arange(int(0.025 * sr)) / sr
        poner(1.05 + k * 0.045, np.sin(2 * np.pi * 2200 * tc) * np.exp(-tc * 240) * 0.06)
    # subida (riser) antes del título
    tr = np.arange(int(1.0 * sr)) / sr
    ruido = rnd.standard_normal(len(tr)).astype(np.float32)
    ruido = np.convolve(ruido, np.ones(30) / 30, mode="same")
    poner(1.5, ruido * (tr / 1.0) ** 2.5 * 0.9)
    # golpes del título
    for k in range(6):
        tg = np.arange(int(0.25 * sr)) / sr
        poner(2.5 + k * 0.17, np.sin(2 * np.pi * (90 + k * 8) * tg) * np.exp(-tg * 14) * 0.30)
    # barrido final
    tw = np.arange(int(0.5 * sr)) / sr
    ruido = np.convolve(rnd.standard_normal(len(tw)), np.ones(40) / 40, mode="same")
    poner(4.55, ruido * np.sin(np.pi * tw / 0.5) ** 2 * 1.2)
    return np.clip(p, -1, 1)


def hacer_intro(L, foto, titular, resaltar, numero, salida, tmp, fps, x264, sr=44100, canales=2):
    """Dibuja la intro y la guarda en 'salida' (mismo tamaño, cuadros y códec que el video largo)."""
    W, H = L.W, L.H
    cx, cy = W / 2, H / 2
    fondo_foto = _foto_fondo(foto, W, H)
    res = {estilo.norm(w) for w in str(resaltar or "").split()}
    palabras = str(titular or "").upper().split()[:7]
    tit_imgs, tit_pos = _titulo_palabras(L, palabras, res, L.px(150), int(W * 0.84)) if palabras else ([], [])
    canal_f = L.fuente(L.px(58))
    letras = []
    pr = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    x = 0
    for ch in CANAL:
        an = pr.textlength(ch, font=canal_f)
        if ch != " ":
            im = Image.new("RGBA", (int(an + L.px(20)), int(L.px(90))), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((L.px(10), 0), ch, font=canal_f, fill=BLANCO, stroke_width=L.px(4), stroke_fill=NOCHE)
            letras.append((x + an / 2, im))
        x += an + L.px(6)
    ancho_canal = x
    chica = L.pastilla(CANAL, L.px(36), fondo=MENTA, color=NOCHE)
    episodio = L.pastilla(f"EPISODE #{numero:03d}  ·  ORIGIN STORY", L.px(34), fondo=NOCHE, color=MENTA)
    rnd = random.Random(numero)
    gotitas = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0.6, 1.0), rnd.uniform(5, 11)) for _ in range(14)]
    n = int(round(DUR * fps))
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", *x264, "-pix_fmt", "yuv420p", str(tmp / "intro_video.mp4")],
        stdin=subprocess.PIPE)
    for k in range(n):
        t = k / fps
        img = L.fondo(t).convert("RGB")
        # 1) la foto del tema se abre en un círculo que crece desde el punto del choque
        if fondo_foto is not None and t > 0.55:
            r = (ease_out((t - 0.55) / 1.1)) * math.hypot(W, H) * 0.62
            z = 1 + 0.06 * (t / DUR)
            fw, fh = int(fondo_foto.width / z), int(fondo_foto.height / z)
            ox, oy = (fondo_foto.width - fw) // 2, (fondo_foto.height - fh) // 2
            capa = fondo_foto.crop((ox, oy, ox + fw, oy + fh)).resize((W, H), Image.BILINEAR)
            masc = Image.new("L", (W, H), 0)
            ImageDraw.Draw(masc).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
            img.paste(capa, (0, 0), masc)
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        # 2) estela de la caída
        if t < 0.6:
            y_g = -H * 0.2 + (cy + H * 0.2) * ease_io(t / 0.55)
            d.line([(cx, max(0, y_g - H * 0.35)), (cx, y_g)], fill=MENTA + (int(160 * (1 - t / 0.6)),), width=L.px(10))
        # 3) ondas del choque y gotitas que saltan
        for j, s0 in enumerate((0.55, 0.75, 0.95)):
            u = (t - s0) / 1.3
            if 0 < u < 1:
                _anillo(d, cx, cy, ease_out(u) * W * (0.42 + j * 0.1), L.px(14) * (1 - u), MENTA if j != 1 else VIOLETA, 1 - u)
        u = (t - 0.55) / 0.7
        if 0 < u < 1:
            for ang, vel, tam in gotitas:
                dist = ease_out(u) * W * 0.22 * vel
                gx, gy = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist * 0.8 + u * u * L.px(160)
                rr = L.px(tam) * (1 - u)
                d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], fill=MENTA + (230,))
        img.paste(capa, (0, 0), capa)
        # 4) la gota: cae, aplasta al chocar, rebota y luego sube a la esquina
        if t < 0.55:
            esc, my, sx = 1.0, -H * 0.2 + (cy + H * 0.2) * ease_io(t / 0.55), 1.0
        else:
            esc, my, sx = 1.0, cy, 1.0
            g = (t - 0.55) / 0.35
            if g < 1:  # aplastada y recuperándose
                sx = 1 + 0.35 * math.sin(g * math.pi) * (1 - g)
        sube = ease_io((t - 1.9) / 0.6)
        esc = esc * (1 - 0.5 * sube)
        mx = cx + (-W * 0.36) * sube
        my = my + (-H * 0.30) * sube
        m = L.mascota.cuadro(t, esc)
        if abs(sx - 1) > 0.01:
            m = m.resize((int(m.width * sx), int(m.height / sx)), Image.BILINEAR)
        salida_m = 1 - ease_io((t - 4.5) / 0.4)
        L.pegar(img, m, mx, my, 1.0, salida_m)
        # 5) nombre del canal, letra por letra, con raya menta que se dibuja debajo
        base_y = cy + L.px(230)
        base_x = cx - ancho_canal / 2
        alfa_c = 1 - ease_io((t - 4.5) / 0.4)
        for j, (lx, im) in enumerate(letras):
            a = ease_out((t - 1.05 - j * 0.045) / 0.25) * (1 - sube)
            if a > 0:
                sc = 0.75 + 0.25 * resorte((t - 1.05 - j * 0.045) / 0.6)
                L.pegar(img, im, base_x + lx, base_y + (1 - a) * L.px(40) - sube * L.px(60), sc, a)
        if sube > 0:
            L.pegar(img, chica, mx + L.px(70) + chica.width / 2, my, 1.0, ease_out((t - 2.2) / 0.3) * alfa_c)
        raya = ease_out((t - 1.6) / 0.5) * (1 - sube)
        if raya > 0:
            dd = ImageDraw.Draw(img)
            y0 = base_y + L.px(62)
            dd.rectangle([cx - ancho_canal / 2, y0, cx - ancho_canal / 2 + ancho_canal * raya, y0 + L.px(8)], fill=MENTA)
        # 6) pastilla del episodio y el título, palabra por palabra con golpe
        a = ease_out((t - 2.2) / 0.35) * alfa_c
        if a > 0:
            L.pegar(img, episodio, cx, H * 0.30 + (1 - a) * L.px(-30), 1.0, a)
        if tit_imgs:
            ab = ease_out((t - 2.35) / 0.3) * alfa_c
            if ab > 0:
                alto_b = (max(p[1] for p in tit_pos) - min(p[1] for p in tit_pos)) + tit_imgs[0].height * 1.25
                banda = Image.new("RGBA", (W, int(alto_b)), NOCHE + (int(170 * ab),))
                img.paste(banda, (0, int(cy + L.px(60) - alto_b / 2)), banda)
        for j, (im, (px, py)) in enumerate(zip(tit_imgs, tit_pos)):
            tj = t - 2.5 - j * 0.17
            if tj > 0:
                sc = 1 + 0.6 * (1 - ease_out(tj / 0.22))
                L.pegar(img, im, cx + px, cy + L.px(60) + py, sc, ease_out(tj / 0.12) * alfa_c)
        # brillo que pasa por el título
        tb = (t - 3.7) / 0.6
        if 0 < tb < 1 and tit_imgs:
            br = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            xb = -W * 0.2 + tb * W * 1.4
            ImageDraw.Draw(br).polygon([(xb, 0), (xb + L.px(120), 0), (xb - L.px(180), H), (xb - L.px(300), H)], fill=BLANCO + (40,))
            img.paste(br, (0, 0), br)
        # 7) barrido menta en diagonal que pasa al video
        tw = _c((t - 4.55) / (DUR - 4.55 - 1 / fps))
        if tw > 0:
            bw = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            db = ImageDraw.Draw(bw)
            x1 = -H * 0.4 + ease_io(tw) * (W + H * 0.4 + L.px(60))
            x0 = -W
            db.polygon([(x0 + H * 0.4, 0), (x1 + H * 0.4, 0), (x1, H), (x0, H)], fill=MENTA + (255,))
            db.polygon([(x1 + H * 0.4, 0), (x1 + H * 0.4 + L.px(40), 0), (x1 + L.px(40), H), (x1, H)], fill=NOCHE + (255,))
            img.paste(bw, (0, 0), bw)
        img.paste(L.vineta, (0, 0), L.vineta)
        img.paste(L.grano[(k // 2) % 3], (0, 0), L.grano[(k // 2) % 3])
        dd = ImageDraw.Draw(img)
        g = L.px(14)
        dd.rectangle([0, 0, W - 1, H - 1], outline=MENTA, width=g)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    import numpy as np
    pista = _sonidos(sr)
    ruta = tmp / "intro.wav"
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((pista * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "intro_video.mp4"), "-i", str(ruta),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(sr), "-ac", str(canales),
                    "-t", f"{DUR:.2f}", str(salida)], check=True)
    return DUR


def pegar_delante(intro, video, salida, x264):
    """Une intro + video (se vuelve a codificar para que el corte quede limpio)."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(intro), "-i", str(video), "-filter_complex",
                    "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", *x264, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(salida)], check=True)
