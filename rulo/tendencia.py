"""Lo que esta de moda HOY: juegos de Roblox y de Steam con sus numeros en vivo."""
import datetime, json, re, time, urllib.error, urllib.request, uuid
UA = {"User-Agent": "Mozilla/5.0 (compatible; RuloYYema/1.0; +https://github.com/Cheloelmele17/historias-rd)"}
AHORA = datetime.datetime.now(datetime.timezone.utc)
MALO = re.compile(r"kidnap|suicid|murder|shooting|rape|sex|nsfw|hitler|nazi|terror|war crime|lawsuit|sued|arrest|layoff|dies|died|death of|abuse|trump|gambl|casino|blood|gun|purge|auntie|blackhead|pregnan", re.I)
def leer(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or k == 4: raise
            time.sleep(20 * (k + 1))
def limpio(n):
    n = re.sub(r"\[[^\]]*\]|\([^)]*\)|【[^】]*】", " ", n); n = re.sub(r"[^\w\s'&!:.\-]", " ", n)
    return re.sub(r"\s+", " ", re.sub(r"\b(RP|UPD|UPDATE|NEW|ALPHA|BETA|RELEASE)\b", " ", n)).strip(" -!:.") or n.strip()
c = lambda x: f"{int(x):,}"

def juegos(ayer):
    """-> (juegos de moda con sus datos, foto de hoy). ayer = {"fecha": "...", "j": {id: jugadores}}"""
    s = str(uuid.uuid4()); J = json.loads(leer(f"https://apis.roblox.com/explore-api/v1/get-sorts?sessionId={s}&device=computer&country=all"))
    L = {x["sortId"]: x["games"] for x in J["sorts"] if x.get("games")}
    top = sorted({g["universeId"]: g for g in L["top-playing-now"]}.values(), key=lambda g: -g["playerCount"])
    todo = {g["universeId"]: g for k in ("top-playing-now", "top-trending", "up-and-coming") for g in L.get(k, []) if not g.get("isSponsored")}
    aptos = {i for i, g in todo.items() if g.get("contentMaturity") in ("minimal", "mild")}
    ids = sorted(todo, key=lambda i: -todo[i]["playerCount"])[:150]; det = []
    for k in range(0, len(ids), 50): det += json.loads(leer("https://games.roblox.com/v1/games?universeIds=" + ",".join(map(str, ids[k:k + 50]))))["data"]
    puesto = {g["universeId"]: i + 1 for i, g in enumerate(top)}; hoy = (AHORA - datetime.timedelta(hours=4)).date(); A = ayer.get("j", {}); sal = []
    # solo se compara con una medicion hecha a la misma hora (1 o 2 dias antes): segun la hora cambian los paises conectados
    hr = (AHORA - datetime.datetime.fromisoformat(ayer["h"])).total_seconds() / 3600 if ayer.get("h") else 999
    hace = round(hr / 24) if 20 < hr < 50 and abs(hr - round(hr / 24) * 24) <= 1.5 else 99
    for d in det:
        nom = limpio(d["name"]); desc = re.sub(r"\s+", " ", d.get("description") or ""); antes = A.get(str(d["id"]))
        ok = d["id"] in aptos and 3 <= len(nom) <= 28 and not MALO.search(nom + " " + desc)
        sal.append(dict(ok=ok, id=d["id"], nombre=nom, desc=desc, jug=d["playing"], visitas=d["visits"], creado=d["created"], puesto=puesto.get(d["id"], 0), antes=antes, hace=hace,
                        dias=(AHORA - datetime.datetime.fromisoformat(re.sub(r"\.\d+Z$|Z$", "+00:00", d["created"]))).days, sube=d["playing"] / antes if antes and antes > 2000 and hace <= 2 else None))
    return sal, dict(fecha=hoy.isoformat(), h=AHORA.isoformat(), j={str(d["id"]): d["playing"] for d in det})

def steam():
    for r in json.loads(leer("https://api.steampowered.com/ISteamChartsService/GetMostPlayedGames/v1/"))["response"]["ranks"]:
        x = json.loads(leer(f"https://store.steampowered.com/api/appdetails?appids={r['appid']}&filters=basic"))[str(r["appid"])].get("data") or {}
        if x.get("type") == "game": return dict(nombre=limpio(x["name"]), pico=r["peak_in_game"])

