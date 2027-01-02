"""Pulido del guion antes de narrar: mejor gancho (primera frase) y mejor título, puntuados con
las herramientas de yt_tools (youtube-agent-skill, MIT). Si algo falla, el guion queda como estaba."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "yt_tools"))
import hookscore  # noqa: E402
import title as titulo_lint  # noqa: E402

FORMULAS = [f for f in json.load(open(Path(__file__).parent / "yt_tools" / "hooks.json"))["hooks"]
            if f["name"] in ("The Statistic", "The Impossible Claim", "The Origin", "The Question",
                             "The Direct Address", "The Mistake", "Contrarian Flip", "The Reveal")]

SISTEMA = """You improve the OPENING LINE and the TITLE of a 60-second fact video.
Write 5 alternative opening lines and 5 alternative titles.
Opening line rules: 9 to 20 words, spoken English, address the viewer as "you" in the first six words when natural,
include a concrete number, name or date FROM THE SCRIPT, raise a question it does not answer, and use ONLY facts that
are already in the script (never invent). Use a different formula for each one:
{formulas}
Title rules: under 60 characters, subject in the first 3 words, a number/name/date if the script has one, no words
like amazing/incredible/insane/secret/best, and it must NOT repeat the words of the cover text: "{portada}".
Reply ONLY JSON: {{"ganchos": ["...", "...", "...", "...", "..."], "titulos": ["...", "...", "...", "...", "..."]}}"""


def primera_frase(texto):
    m = re.match(r"\s*(.+?[.!?])(\s+|$)", texto, re.S)
    return (m.group(1), texto[m.end():]) if m else (texto, "")


def pulir(g, preguntar):
    try:
        fr = "\n".join(f"- {f['name']}: {f['shape']} Example: {f['example']}" for f in FORMULAS)
        r, quien = preguntar(SISTEMA.format(formulas=fr, portada=g.get("portada", "")),
                             "SCRIPT TITLE: " + g["titulo"] + "\n\nSCRIPT:\n" + g["narracion"], 0.7)
        gancho, resto = primera_frase(g["narracion"])
        _, actual, _, _ = hookscore.score(gancho)
        mejores = []
        for h in r.get("ganchos") or []:
            h = str(h).strip().strip('"')
            n = len(h.split())
            if not (6 <= n <= 24) or not h[-1:] in ".?!":
                continue
            # no aceptar cifras que el guion no tiene (que la IA no invente datos)
            if any(x not in g["narracion"] for x in re.findall(r"\d(?:[\d,.]*\d)?", h)):
                continue
            _, v, nombre, _ = hookscore.score(h)
            mejores.append((v, h, nombre))
        mejores.sort(reverse=True)
        print(f"Gancho actual: {actual}/100 — {gancho}")
        if mejores and mejores[0][0] >= actual + 8:
            v, h, nombre = mejores[0]
            g["narracion"] = h + " " + resto
            print(f"Gancho nuevo ({quien}, {nombre}): {v}/100 — {h}")
        base = titulo_lint.check(g["titulo"], g.get("portada"))["score"]
        tits = []
        for t in r.get("titulos") or []:
            t = str(t).strip().strip('"')
            if 10 <= len(t) <= 70 and all(x in g["narracion"] for x in re.findall(r"\d(?:[\d,.]*\d)?", t)):
                tits.append((titulo_lint.check(t, g.get("portada"))["score"], t))
        tits.sort(reverse=True)
        print(f"Título actual: {base}/100 — {g['titulo']}")
        if tits and tits[0][0] >= base + 10:
            g["titulo"] = tits[0][1]
            print(f"Título nuevo: {tits[0][0]}/100 — {g['titulo']}")
    except BaseException as e:  # noqa: BLE001 — nunca tumba el video
        print(f"  pulido omitido: {str(e)[:200]}")
    return g
