import urllib.request, urllib.parse, json, os, math, time, re

CORE = "https://api.cittamobi.com.br/m3p/js"
H = {"User-Agent": "sino/1.0", "Accept": "application/json"}
CHAT = os.environ["TG_CHAT"]


def log(m):
    print(m, flush=True)


def tg(t):
    d = json.dumps({"chat_id": CHAT, "text": t}).encode()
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


def parse_coord(q):
    nums = re.findall(r"-?\d+\.\d+", q)
    if len(nums) >= 2:
        return float(nums[0]), float(nums[1])
    return None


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


def prev_parada(stop_id):
    try:
        prev = get("/prediction/stop/" + str(stop_id), tout=30)
        linhas = []
        for s in prev.get("services", [])[:5]:
            seg = None
            for v in s.get("vehicles", [])[:1]:
                seg = int(v.get("prediction") or 0)
            if seg is not None and seg > 0:
                m, s2 = divmod(seg, 60)
                eta = ("%dmin%02d" % (m, s2)) if m else ("%ds" % seg)
                linhas.append("%s %s (%s)" % (
                    s.get("routeCode", "?"),
                    (s.get("routeMnemonic") or "")[:26], eta))
            else:
                linhas.append(s.get("routeCode", "?"))
        return linhas
    except Exception:
        return []


def main():
    modo, q = os.environ["MODO"], os.environ["Q"]
    log("MODO=%s Q=%s" % (modo, q[:60]))
    if modo == "endereco":
        g = geo(q)
        if not g:
            tg("\u26a0 Nao achei o endereco.")
            return
        lat, lng = g
    elif modo == "localizacao":
        g = parse_coord(q)
        if not g:
            tg("\u26a0 Coordenada invalida.")
            return
        lat, lng = g
    else:
        tg("\u26a0 Modo invalido.")
        return
    d = 600 / 111320.0
    stops = get("/stops/viewport", {
        "nelat": lat + d, "nelng": lng + d * 1.4,
        "swlat": lat - d, "swlng": lng - d * 1.4})
    log("stops: %d" % len(stops))
    if not stops:
        tg("\u26a0 Nenhuma parada num raio de 600m.")
        return
    perto = sorted(
        ((s, hav(lat, lng, s["location"]["lat"], s["location"]["lng"]))
         for s in stops if s.get("location") and s.get("mnemonic")),
        key=lambda x: x[1])[:5]
    out = ["\U0001f68c Paradas perto:"]
    for s, d2 in perto:
        out.append("\U0001f4cd %dm \u2014 %s" % (int(d2), s["mnemonic"][:50]))
        for l in prev_parada(s["id"])[:3]:
            out.append("    %s" % l)
    tg("\n".join(out))


try:
    main()
except Exception as e:
    log("ERRO: " + repr(e)[:200])
    tg("\U0001f68c falhou: " + str(e)[:90])
