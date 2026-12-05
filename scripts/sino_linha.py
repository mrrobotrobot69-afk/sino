import urllib.request, urllib.parse, json, os, math, time

CORE = "https://core.cittamobi.com.br"
TOK = "$2a$10$aGN1MBopPjiM/97AzcG28ugrkNejBLKz8sJ/.vJ3RNDRENgyUX1t6"
H = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "username": TOK}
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


def get(p, params=None, tout=30):
    u = CORE + p + (("?" + urllib.parse.urlencode(params)) if params else "")
    for tent in range(2):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=tout)
            return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if tent == 1:
                raise
            time.sleep(3)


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
        try:
            it = get("/stops/service/v2/" + REG, tout=40)
            paradas = it.get("stops", [])
        except Exception:
            paradas = []
        if not r and not paradas:
            tg("\U0001f68c Nenhum veiculo ativo nessa linha agora.")
            return
        linhas = []
        kb = []
        if r:
            linhas.append("\U0001f68c FROTA AO VIVO \u2014 %d veiculos na rua:" % len(r))
            for v in r[:10]:
                vel = round(float(v.get("averageSpeed") or 0))
                pref = v.get("prefix", "?")
                lat = v.get("lat") or v.get("latitude")
                lng = v.get("lng") or v.get("longitude")
                linhas.append("\u2022 %s (%s km/h)" % (pref, vel))
                if lat and lng:
                    kb.append([{"text": "\U0001f4cd %s (%s km/h)" % (pref, vel),
                                "url": "https://maps.google.com/?q=%s,%s" % (lat, lng)}])
            kb.append([{"text": "\U0001f504 Atualizar frota", "callback_data": "cln:" + REG}])
        else:
            import datetime
            agora = datetime.datetime.now().strftime("%H:%M")
            linhas.append("\U0001f68c FROTA AO VIVO (GPS %s): nenhum veiculo na rua agora." % agora)
        if paradas:
            linhas.append("\n\U0001f68c ITINERARIO (%d paradas):" % len(paradas))
            for p in paradas:
                linhas.append("  \u2022 %s" % (p.get("mnemonic") or "?")[:70])
            while len("\n".join(linhas)) > 3500 and len(linhas) > 3:
                removida = linhas.pop(-2)
                linhas.insert(-1, "  ... (%d paradas restantes)" % (len(paradas) - (len(linhas) - 2)))
            wps = "/".join("%s,%s" % ((p.get("location") or {}).get("lat"), (p.get("location") or {}).get("lng"))
                           for p in paradas[:9] if p.get("location"))
            if wps:
                kb.insert(0, [{"text": "\U0001f5fa Ver rota no Maps",
                               "url": "https://www.google.com/maps/dir/" + wps}])
        tg("\n".join(linhas), kb)
        return
    g = geo(REG)
    if not g:
        tg("ca\u00e7ando a linha %s...\n(use com a localiza\u00e7\u00e3o \U0001f4cd pra regiao)" % NUM)
        return
    lat, lng = g
    d = 600 / 111320.0
    stops = get("/stops/viewport/v2", {
        "nelat": lat + d, "nelng": lng + d * 1.4,
        "swlat": lat - d, "swlng": lng - d * 1.4})
    log("stops: %d" % len(stops))
    matches = {}
    for s in stops[:40]:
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
    kb = [[{"text": "\U0001f68c %s \u2014 %s (frota + itinerario)" % (rc, str(v["mn"])[:30]),
            "callback_data": "cln:" + str(v["sid"])}] for rc, v in matches.items()]
    tg("\U0001f68c Linhas %s em %s \u2014 toque pra ver a frota:" % (NUM, REG), kb)


try:
    main()
except Exception as e:
    log("ERRO: " + repr(e)[:200])
    tg("\U0001f68c falhou: " + str(e)[:90])
