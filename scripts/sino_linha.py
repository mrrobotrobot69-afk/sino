import urllib.request, urllib.parse, json, os, math, time

CORE = "https://api.cittamobi.com.br/m3p/js"
H = {"User-Agent": "sino/1.0", "Accept": "application/json"}
CHAT = os.environ["TG_CHAT"]
NUM = os.environ["NUM"]
REG = os.environ["REG"]
MODO = os.environ["MODO"]


def log(m):
    print(m, flush=True)


def tg(t, kb=None):
    b = {"chat_id": CHAT, "text": t[:3600]}
    if kb:
        b["reply_markup"] = {"inline_keyboard": kb}
    d = json.dumps(b).encode()
    urllib.request.urlopen(urllib.request.Request(
        "https://api.telegram.org/bot" + os.environ["TG_TOKEN"] + "/sendMessage",
        data=d, headers={"Content-Type": "application/json"}), timeout=15)


def get(p, params=None, tout=35):
    u = CORE + p + (("?" + urllib.parse.urlencode(params)) if params else "")
    for tent in range(2):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=tout)
            return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if tent == 1:
                raise
            time.sleep(3)


def hav(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = math.radians(c - a), math.radians(d - b)
    return 2 * 6371000 * math.asin(math.sqrt(
        math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))


def geo(q):
    try:
        u = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
            {"q": q + ",Brasil", "format": "json", "limit": 1})
        j = json.loads(urllib.request.urlopen(urllib.request.Request(
            u, headers={"User-Agent": "sino/1.0"}), timeout=25).read().decode())
        if j:
            return float(j[0]["lat"]), float(j[0]["lon"])
    except Exception:
        pass
    try:
        u = "https://photon.komoot.io/api/?" + urllib.parse.urlencode(
            {"q": q + " Brasil", "limit": 1})
        f = json.loads(urllib.request.urlopen(u, timeout=25).read().decode())["features"][0]
        lng, lat = f["geometry"]["coordinates"]
        return lat, lng
    except Exception:
        return None


def main():
    if MODO == "frota":
        r = get("/vehicles/service/" + REG)
        if not r:
            tg("\U0001f68c Nenhum veiculo ativo nessa linha agora.")
            return
        linhas = ["\U0001f68c FROTA AO VIVO \u2014 %d veiculos na rua:" % len(r)]
        kb = []
        for v in r[:12]:
            vel = v.get("averageSpeed") or 0
            linhas.append("\u2022 %s (%s km/h)" % (v.get("prefix", "?"), vel))
            if v.get("lat") and v.get("lng"):
                kb.append([{"text": "\U0001f4cd %s (%s km/h)" % (v.get("prefix", "?"), vel),
                            "url": "https://maps.google.com/?q=%s,%s" % (v["lat"], v["lng"])}])
        kb.append([{"text": "\U0001f504 Atualizar frota", "callback_data": "cln:" + REG}])
        tg("\n".join(linhas), kb)
        return
    g = geo(REG)
    if not g:
        tg("\u26a0 Nao achei a regiao.")
        return
    lat, lng = g
    d = 1200 / 111320.0
    stops = get("/stops/viewport", {
        "nelat": lat + d, "nelng": lng + d * 1.4,
        "swlat": lat - d, "swlng": lng - d * 1.4})
    log("stops: %d" % len(stops))
    matches = {}
    for s in stops[:60]:
        try:
            prev = get("/prediction/stop/" + str(s["id"]), tout=30)
            for sv in prev.get("services", []):
                rc = sv.get("routeCode") or ""
                if NUM.lower() in rc.lower() and rc not in matches:
                    matches[rc] = {"sid": sv.get("serviceId"),
                                   "mn": sv.get("routeMnemonic") or sv.get("serviceMnemonic") or ""}
        except Exception:
            pass
    if not matches:
        tg("\U0001f68c Linha %s nao apareceu perto de %s." % (NUM, REG))
        return
    kb = [[{"text": "\U0001f68c %s \u2014 %s (frota ao vivo)" % (rc, str(v["mn"])[:32]),
            "callback_data": "cln:" + str(v["sid"])}] for rc, v in matches.items()]
    tg("\U0001f68c Linhas %s em %s \u2014 toque pra ver a frota:" % (NUM, REG), kb)


try:
    main()
except Exception as e:
    log("ERRO: " + repr(e)[:200])
    tg("\U0001f68c falhou: " + str(e)[:90])
