"""Shorts de tendencia: los numeros salen en vivo de Roblox y Steam; los textos y chistes estan escritos a mano.
La IA solo resume en espanol de que trata cada juego."""
import copy, datetime, json, random, re
import tendencia as td
VUELTA = ["nuevo", "adivina", "banco", "top3", "nuevo", "versus", "banco", "top5"]
c = td.c
CACHE = {}
def red(x):  # 83,611 -> 83,000 ; 1,140,000 -> 1.1 millones ; 95,540,000 -> 95 millones ; 2.8e9 -> 2,800 millones
    x = int(x)
    if x >= 1e9: return f"{int(x // 1e8) * 100:,} millones"
    if x >= 1e7: return f"{int(x // 1e6)} millones"
    if x >= 1e6: v = int(x // 1e5) / 10; return f"{v:g} millones" if v != 1 else "un millón"
    k = 1000 if x >= 10000 else 100; return c(x // k * k)
def val(x):
    x = int(x); k = 10 ** 8 if x >= 1e9 else 10 ** 6 if x >= 1e7 else 10 ** 5 if x >= 1e6 else 1000; return x // k * k
def de(s): return s + (" de" if "mill" in s else "")
R = lambda tipo, cartel, icono, texto, **k: dict(quien="R", tipo=tipo, cartel=cartel.upper(), icono=icono, texto=texto, **k)
H = lambda icono, texto: dict(quien="H", tipo="", cartel="", icono=icono, texto=texto)
REA = ["Suena a mi casa un domingo.", "¿Y eso lo dejan jugar en el trabajo?", "Mi mamá diría: suelta ese aparato.", "Lo jugaría, pero mi celular se derrite.", "Eso es mi lunes, pero con gráficos.", "¿Y dónde firmo?", "Perfecto. Otra cosa para no dormir.", "Ya me dio ansiedad.", "Yo ahí duro cuatro segundos.", "Suena fácil. Voy a perder.", "Mi primo ya es nivel cien. Seguro.", "¿Y uno puede llevar merienda?"]
NUM = ["A mí no me visita ni mi abuela.", "Yo tengo tres amigos. Y uno es la nevera.", "Con esa fila, yo me devuelvo.", "Eso es más gente que en mi barrio.", "¿Y todos caben? ¿Quién limpia?", "Imagínate repartir refresco ahí.", "Yo me pierdo con cinco personas.", "Y a mí me dejan en visto."]
FIN = ["Yo jugué una vez. Me hicieron tortilla.", "Voy a jugarlo. Si no vuelvo, es la yema.", "Yo comento desde la nevera.", "Me voy, que dejé la sartén prendida.", "Yo no opino. Soy un huevo.", "Que gane el que no me fría.", "Yo voto por dormir.", "Rulo me debe dinero. Nada más digo."]
DUR = ["Ahora viene lo difícil: que la gente vuelva mañana.", "La pregunta es si dura, o si en un mes nadie se acuerda.", "En Roblox subes en una semana. Y te olvidan en otra.", "Hoy todos lo juegan. Mañana, quién sabe."]
EDAD = ["En {d} días, yo ni el cuarto recogí.", "Yo llevo {d} días para empezar el gimnasio.", "En {d} días, yo sigo cargando la actualización.", "Hace {d} días que no lavo ese plato."]

def resumir(preguntar, L, iconos):
    """Pide a la IA una descripcion corta de cada juego y la valida. -> {nombre: {...}}"""
    r = preguntar("Traduces y resumes descripciones de juegos para un público latino. Respondes solo JSON.",
        "De cada juego de Roblox escribe, SOLO con lo que dice su descripción:\n- \"que\": qué haces en el juego, una frase natural en español que empiece con un verbo en segunda persona (Construyes..., Te escondes..., Robas...), de 6 a 13 palabras, sin el nombre del juego, sin cifras, sin exagerar ni agregar nada, en palabras que entienda un niño.\n- \"extra\": otra cosa curiosa o graciosa que se puede hacer o que tiene, una frase de 5 a 12 palabras que empiece con 'Puedes' o 'Hay', sin cifras. Vacía si la descripción no dice más.\n- \"decir\": pronunciación figurada: el nombre escrito como suena para un hispano, solo letras (Steal a Brainrot -> Estil a Breinrot; Thrift Off -> Zrift Of; Blox Fruits -> Blocs Fruts; Chop a Tree -> Chop a Trii). Obligatorio si el nombre está en inglés.\n- \"icono\": el que más se parezca al tema, de: " + ", ".join(iconos)
        + ".\n- \"apto\": false si trata de armas realistas, sangre, terror fuerte, romance, apuestas, drogas o burlas a personas.\n\n" + "\n\n".join(f"{k}. {x['nombre']}: {x['desc'][:600]}" for k, x in enumerate(L))
        + '\n\nDevuelve {"juegos": [{"n": 0, "que": "...", "extra": "...", "decir": "...", "icono": "...", "apto": true}]}', 0.3)
    sal = {}
    for j in r.get("juegos", []):
        try: x = L[int(j["n"])]
        except Exception: continue
        q = str(j.get("que", "")).strip().rstrip("."); e = str(j.get("extra") or "").strip().rstrip("."); d = str(j.get("decir", "")).strip()
        if not j.get("apto") or not 4 <= len(q.split()) <= 16 or re.search(r"\d|[\[\]{}<>@#]", q): continue
        if not 3 <= len(e.split()) <= 15 or re.search(r"\d|[\[\]{}<>@#]", e) or e.lower() == q.lower(): e = ""
        sal[x["nombre"]] = dict(que=q[0].upper() + q[1:], extra=e, icono=j.get("icono") if j.get("icono") in iconos else "mando",
                                decir=d if re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' -]{2,60}", d) and len(d.split()) == len(x["nombre"].split()) else x["nombre"])
    return sal

def armar(titulo, desc, tags, m1, m2, tomas, clave, nombre, decir):
    return dict(titulo=titulo, descripcion=desc, hashtags=tags.split(), mini1=m1.upper(), mini2=m2.upper(), tomas=[t for t in tomas if t], clave=clave, nombre=nombre, decir=decir)

def hacer(modo, n, usados, ayer, preguntar, iconos):
    """-> (guion, foto de hoy)"""
    G, foto = copy.deepcopy(CACHE.setdefault("j", None) or CACHE.update(j=td.juegos(ayer)) or CACHE["j"]); az = random.Random(n * 7919)
    def saca(L): return az.choice(L)
    rea = az.sample(REA, 4); num = az.sample(NUM, 3); fin = saca(FIN)
    libre = [g for g in G if f"roblox:{g['id']}" not in usados and g["ok"]]
    conocidos = sorted((g for g in G if g["visitas"] > 3e9), key=lambda g: -g["jug"])
    nuevos = sorted((g for g in libre if g["dias"] <= 90 and g["jug"] >= 30000 and g["visitas"] >= 1e6), key=lambda g: -g["jug"])
    subio = sorted((g for g in libre if g["sube"] and g["sube"] >= 1.8 and g["jug"] >= 40000 and g["hace"] <= 3), key=lambda g: -g["sube"])
    if subio and modo in ("nuevo", "adivina"): modo = "subio"
    print("  formato:", modo, "| nuevos:", [(g["nombre"], g["dias"], g["jug"]) for g in nuevos[:6]], "| subieron:", [(g["nombre"], round(g["sube"], 1)) for g in subio[:3]])
    tags = "#roblox #robloxespañol #gaming #videojuegos"
    if modo in ("nuevo", "subio"):
        L = (subio if modo == "subio" else nuevos)[:6]; I = resumir(preguntar, L, iconos); g = next(x for x in L if x["nombre"] in I); i = I[g["nombre"]]
        N, J, d, ic = g["nombre"], red(g["jug"]), g["dias"], i["icono"]; fam = next((f for f in conocidos if f["jug"] < g["jug"] * .97 and f["id"] != g["id"]), None); est = int(g["jug"] // 50000)
        if modo == "nuevo":
            ini = [R("gancho", f"{d} días", ic, saca([f"Hace {d} días este juego no existía. Ahora mismo lo juegan más de {de(J)} personas.", f"Más de {de(J)} personas están jugando esto ahora. Y lo crearon hace {d} días.", f"Este juego de Roblox tiene {d} días de creado. Y ya hay más de {de(J)} personas adentro."])),
                   H("reloj", saca(EDAD).format(d=d))]
            tit = saca([f"{N}: {d} días y ya es una LOCURA 😳", f"¿Por qué TODOS juegan {N}? 🤯", f"{N} salió de la NADA 🚀"]); m2 = f"{d} DÍAS"
        else:
            cu = "ayer" if g["hace"] <= 1 else f"hace {g['hace']} días"
            ini = [R("gancho", "explotó", ic, f"Este juego de Roblox acaba de explotar. Y te lo digo con números."), H("fuego", "Yo no fui."),
                   R("comparar", "jugando a la vez", ic, f"{cu.capitalize()} tenía unas {red(g['antes'])} personas a la vez. Hoy tiene más de {J}.", a=dict(nombre="ANTES", valor=g["antes"]), b=dict(nombre="HOY", valor=g["jug"]))]
            tit = f"{N} acaba de EXPLOTAR en Roblox 🚀"; m2 = "¡EXPLOTÓ!"
        T = ini + [R("cartel", N, ic, f"Se llama {N}."), R("persona" if n % 2 else "misterio", "¿de qué trata?", ic, i["que"] + "."), H(ic, rea[0]),
             i["extra"] and R("cartel", "y hay más", ic, i["extra"] + "."),
             R("numero", "", ic, f"Y ya suma más de {de(red(g['visitas']))} visitas.", valor=val(g["visitas"]), unidad="VISITAS"),
             3 < d <= 120 and R("subida", "cada día", "reloj", f"Eso es como {de(red(g['visitas'] / d))} visitas por día. Todos los días."), H("casa", num[0]),
             fam and R("comparar", "ahora mismo", ic, f"En este momento tiene más gente que {fam['nombre']}, que es de los famosos.", a=dict(nombre=fam["nombre"][:14].upper(), valor=fam["jug"]), b=dict(nombre=N[:14].upper(), valor=g["jug"])),
             est >= 2 and R("victoria", "estadios llenos", "pelota", f"Con esa gente llenas {est} estadios de 50,000 personas."),
             R("misterio" if n % 2 else "caida", "¿y mañana?", "reloj", saca(DUR)), R("pregunta", "¿y tú?", ic, saca(["¿Ya lo jugaste, o te enteraste aquí? Te leo en los comentarios.", "¿Del uno al diez, cuánto le das? Te leo en los comentarios.", "¿Dura un año, o se muere en un mes? Te leo en los comentarios."])), H("corazon", fin)]
        dec = {N: i["decir"]}
        if fam: dec[fam["nombre"]] = fam["nombre"]
        return armar(tit, f"{N} está en tendencia en Roblox con más de {de(J)} personas a la vez. ¿Ya lo jugaste? 👇", tags, N[:22], m2, T, f"roblox:{g['id']}", N, dec), foto
    if modo == "adivina":
        L = [g for g in G if g["ok"] and g["visitas"] > 1e9 and g["jug"] > 25000 and f"adivina:{g['id']}" not in usados and len(g["desc"]) > 120]; az.shuffle(L); L = L[:6]
        I = resumir(preguntar, L, iconos); g = next(x for x in L if x["nombre"] in I and not any(w.lower() in I[x["nombre"]]["que"].lower() for w in x["nombre"].split() if len(w) > 3)); i = I[g["nombre"]]; N = g["nombre"]
        T = [R("gancho", "¿cuál es?", "lupa", saca(["Adivina el juego de Roblox con tres pistas. A ver si lo sacas en la primera.", "Si adivinas este juego de Roblox en la primera pista, eres una leyenda.", "Tres pistas. Un juego de Roblox. A ver si es verdad que sabes."])), H("idea", saca(["Es ajedrez. Siempre digo ajedrez.", "Yo ya sé. Mentira.", "¿Hay premio?"])),
             R("anio", "pista 1", "lupa", f"Pista uno: existe desde {g['creado'][:4]}.", anio=int(g["creado"][:4])), H("reloj", saca(["Ni había nacido. Yo nací ayer.", "Con eso no saco nada.", "Sigo diciendo ajedrez."])),
             R("numero", "", "mando", f"Pista dos: ahora mismo lo juegan más de {de(red(g['jug']))} personas.", valor=val(g["jug"]), unidad="JUGANDO AHORA"), H("casa", num[0]),
             R("misterio", "pista 3", i["icono"], "Pista tres, la buena. " + i["que"] + "."), i["extra"] and R("cartel", "pista extra", i["icono"], "Y te regalo otra: " + i["extra"][0].lower() + i["extra"][1:] + "."),
             R("pasos", "¿ya?", "reloj", "Tienes tres segundos. Tres, dos, uno.", pasos=["TRES", "DOS", "UNO"]), H("fuego", saca(["¡No me presiones!", "¡AJEDREZ!", "¡Me sudan las claras!"])),
             R("victoria", N, i["icono"], f"¡Es {N}!"), R("subida", "una locura", i["icono"], f"Y ya pasó de {de(red(g['visitas']))} visitas en total."),
             R("pregunta", "sin mentir", "lupa", "¿En cuál pista lo sacaste? Te leo en los comentarios."), H("corazon", saca(["Yo todavía creo que era ajedrez.", "Yo lo sabía. No pregunten cuándo.", fin]))]
        return armar(f"Adivina el juego de ROBLOX en 3 pistas 🔍", "¿En cuál pista lo sacaste? Sin mentir 👇", tags, "¿CUÁL ES?", "3 PISTAS", T, f"adivina:{g['id']}", "Adivina el juego", {N: i["decir"]}), foto
    if modo == "top3":
        L = nuevos[:9]; I = resumir(preguntar, L, iconos); L = [x for x in L if x["nombre"] in I][:3]; assert len(L) == 3, "pocos juegos nuevos"
        T = [R("gancho", "tres nuevos", "cohete", saca(["Estos tres juegos nuevos de Roblox están explotando hoy. Y el primero es una locura.", "Tres juegos nuevos de Roblox que hoy están llenísimos. Te los digo antes que tu primo."])), H("reloj", "Apúrate, que tengo la sartén puesta.")]
        for k, g in enumerate(L[::-1]):
            i = I[g["nombre"]]; p = 3 - k
            T += [R("cartel", g["nombre"], i["icono"], f"Número {['tres', 'dos', 'uno'][k]}: {g['nombre']}."), R(["misterio", "persona", "cartel"][k], f"puesto {p}", i["icono"], i["que"] + "."),
                  H(i["icono"], rea[k]), R("numero", "", i["icono"], f"Tiene {g['dias']} días de creado, y ahora mismo lo juegan más de {de(red(g['jug']))} personas.", valor=val(g["jug"]), unidad="JUGANDO AHORA")]
        T += [R("pregunta", "elige uno", "mando", "¿Cuál vas a probar primero? Te leo en los comentarios."), H("corazon", fin)]
        return armar("3 juegos NUEVOS de Roblox que están explotando 🚀", "Los datos son de hoy mismo. ¿Cuál vas a probar primero? 👇", tags, "3 NUEVOS", "¡JUÉGALOS YA!", T, "top3:" + L[0]["nombre"], "3 juegos nuevos", {g["nombre"]: I[g["nombre"]]["decir"] for g in L}), foto
    top = sorted((g for g in G if g["puesto"]), key=lambda g: g["puesto"])
    if modo == "top5":
        L = top[:5]; assert [x["puesto"] for x in L] == [1, 2, 3, 4, 5], "lista incompleta"; I = resumir(preguntar, L, iconos); ic = lambda g: I.get(g["nombre"], {}).get("icono", "mando"); N1, N2 = L[0], L[1]
        T = [R("gancho", "los 5 de hoy", "trofeo", "Estos son los cinco juegos más jugados de Roblox ahora mismo. ¿Está el tuyo?"), H("lupa", "Si no está ajedrez, me voy."),
             R("pasos", "del 5 al 3", ic(L[2]), f"Quinto, {L[4]['nombre']}. Cuarto, {L[3]['nombre']}. Y tercero, {L[2]['nombre']}.", pasos=[x["nombre"][:18].upper() for x in (L[4], L[3], L[2])]),
             R("numero", "", ic(L[2]), f"Ese tercero ya tiene más de {de(red(L[2]['jug']))} personas jugando a la vez.", valor=val(L[2]["jug"]), unidad="EL TERCERO"), H("casa", num[0]),
             R("cartel", N2["nombre"], ic(N2), f"Segundo lugar: {N2['nombre']}."), R("subida", "casi", ic(N2), f"Con más de {de(red(N2['jug']))} personas. Y ni así gana."), H("reloj", "El segundo es el primero de los tristes."),
             R("victoria", N1["nombre"], ic(N1), f"Y el número uno de hoy es {N1['nombre']}."), N1["nombre"] in I and R("persona", "¿qué es?", ic(N1), I[N1["nombre"]]["que"] + "."),
             R("comparar", "el 1 contra el 2", ic(N1), f"Le saca {de(red(N1['jug'] - N2['jug']))} personas al segundo." if N1["jug"] - N2["jug"] > 3000 else "Y están casi empatados.", a=dict(nombre="2DO", valor=N2["jug"]), b=dict(nombre="1RO", valor=N1["jug"])),
             R("misterio", "ojo", "reloj", "Y mañana esta lista puede ser otra."), R("pregunta", "¿y el tuyo?", "mando", "¿Cuál juego falta en la lista? Te leo en los comentarios."), H("corazon", fin)]
        return armar(f"Los 5 juegos MÁS JUGADOS de Roblox HOY 🏆", "Datos de hoy mismo. ¿Está tu favorito? 👇", tags, "TOP 5", "DE HOY", T, "top5:" + str(n), "Top 5 de Roblox", {k: v["decir"] for k, v in I.items()}), foto
    if modo == "versus":
        A, s = top[0], td.steam(); assert [x["puesto"] for x in top[:2]] == [1, 2], "lista incompleta"
        T = [R("gancho", "¿quién gana?", "fuego", "El juego más jugado de Roblox, contra el más jugado de Steam. ¿Quién gana?"), H("pelota", "¡Pelea! Yo llevo las palomitas."),
             R("cartel", "las reglas", "contrato", "La regla es simple: cuánta gente juega a la vez."), R("persona", "esquina azul", "computadora", f"De un lado, Steam, con {s['nombre']}."),
             R("numero", "", "computadora", f"Su último pico fue de más de {de(red(s['pico']))} jugadores a la vez.", valor=val(s["pico"]), unidad="EN STEAM"), H("casa", num[0]),
             R("misterio", "esquina roja", "bloques", f"Del otro lado, Roblox, con {A['nombre']}."), R("cartel", "ojo con esto", "lupa", f"Y no son todos sus jugadores. Son los de este momento: más de {red(A['jug'])}."),
             R("comparar", "el resultado", "trofeo", (f"Gana Roblox." if A["jug"] > s["pico"] else f"Gana Steam.") + (" Y casi empatan." if abs(A["jug"] - s["pico"]) < .12 * s["pico"] else " Y no fue tan cerrado."), a=dict(nombre="STEAM", valor=s["pico"]), b=dict(nombre="ROBLOX", valor=A["jug"])),
             H("fuego", "¡Revancha! Ya compré las palomitas."), R("victoria", "pero…", "trofeo", "Pero espera. Lo de Steam es su mejor momento. Lo de Roblox es ahorita, un rato cualquiera."),
             R("numero", "", "bloques", f"Y detrás viene {top[1]['nombre']}, también de Roblox, con más de {de(red(top[1]['jug']))}.", valor=val(top[1]["jug"]), unidad="EL SEGUNDO"),
             R("pregunta", "tu equipo", "mando", "¿Tú eres de Roblox, o de Steam? Te leo en los comentarios."), H("corazon", fin)]
        return armar("ROBLOX vs STEAM: ¿quién tiene MÁS gente? 🥊", "El más jugado de Roblox contra el más jugado de Steam, con datos de hoy. ¿De qué equipo eres? 👇", "#roblox #steam #gaming #videojuegos", "ROBLOX VS", "STEAM", T, "versus:" + str(n), "Roblox contra Steam", {}), foto
    raise ValueError(modo)
