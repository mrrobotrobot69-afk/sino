import urllib.request, urllib.parse, json, os, math, time, re

CORE = "https://core.cittamobi.com.br"
TOK = "$2a$10$aGN1MBopPjiM/97AzcG28ugrkNejBLKz8sJ/.vJ3RNDRENgyUX1t6"
H = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "username": TOK}
CHAT = os.environ["TG_CHAT"]


def log(m):
    print(m, flush=True)


def tg(t, kb=None, parse_mode=None):
    b = {"chat_id": CHAT, "text": t[:3600]}
    if parse_mode:
        b["parse_mode"] = parse_mode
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


def fmt_previsoes(stop_id):
    prev = get("/prediction/stop/" + str(stop_id), tout=30)
    linhas = []
    botoes = []
    for s in prev.get("services", [])[:8]:
        sid = s.get("serviceId")
        for v in s.get("vehicles", [])[:1]:
            seg = int(v.get("prediction") or 0)
            m, s2 = divmod(seg, 60)
            eta = ("%dmin%02d" % (m, s2)) if m else ("%ds" % seg)
            ex = ""
            if v.get("wheelchair"):
                ex += " \u267f"
            if v.get("climatized"):
                ex += " \u2744"
            pref = v.get("prefix")
            px = (" (%s)" % pref) if pref else ""
            linhas.append("\U0001f68c %s \u2192 %s %s%s%s" % (
                s.get("routeCode", "?"),
                (s.get("routeMnemonic") or "")[:30],
                eta, px, ex))
            if sid and len(botoes) < 10:
                botoes.append([{"text": "\U0001f68c %s \u2014 \U0001f4cd no Maps" % s.get("routeCode", "?"),
                                "callback_data": "cln:" + str(sid)}])
    txt = "\n".join(linhas) if linhas else "Sem previsao ativa agora (fora de operacao ou GPS offline). Aperte \U0001f504 pra tentar no pico."
    return txt, botoes


def main():
    modo, q = os.environ["MODO"].lower(), os.environ["Q"]
    log("MODO=%s Q=%s" % (modo, q[:60]))
    if modo in ("previsao", "cmbus", "prever"):
        # modo "ao vivo" da parada (toque no botao verde) — q = stopId
        import html as _html
        nome = "Parada " + q[:8]
        try:
            det = get("/stop/" + q, tout=25)
            if det.get("mnemonic"):
                nome = det["mnemonic"]
        except Exception:
            pass
        try:
            txt, bts = fmt_previsoes(q)
        txt = "\U0001f68f <b>%s</b>\n\n%s" % (_html.escape(nome[:60]), txt)
        kb = [[{"text": "\U0001f504 Atualizar", "callback_data": "cbp:" + q}]] + bts
        tg(txt, [[{"text": "\U0001f504 Atualizar", "callback_data": "cbp:" + q}]], parse_mode="HTML")
        return
    g = parse_coord(q)
    if g:
        lat, lng = g
        log("coordenadas no Q -> localizacao")
    else:
        g2 = geo(q)
        if not g2:
            tg("\u26a0 Nao achei: " + q[:40])
            return
        lat, lng = g2
    d = 600 / 111320.0
    stops = get("/stops/viewport/v2", {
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
    kb = [[{"text": "\U0001f9cd voce esta aqui",
            "url": "https://maps.google.com/?q=%s,%s" % (lat, lng)}]]
    vistos = set()
    for s, d2 in perto:
        out.append("\U0001f4cd %dm \u2014 %s" % (int(d2), s["mnemonic"][:50]))
        loc = s.get("location") or {}
        if loc.get("lat") and loc.get("lng"):
            kb.append([{"text": "\U0001f4cd %dm \u2014 %s" % (int(d2), s["mnemonic"][:40]),
                        "url": "https://maps.google.com/?q=%s,%s" % (loc["lat"], loc["lng"])}])
        kb.append([{"text": "\U0001f7e2 %dm \u2014 %s (ao vivo)" % (int(d2), s["mnemonic"][:36]),
                    "callback_data": "cbp:" + str(s["id"])}])
    tg("\n".join(out), kb)
    log("fim ok, botoes=%d" % len(kb))


try:
    main()
except Exception as e:
    log("ERRO: " + repr(e)[:200])
    tg("\U0001f68c falhou: " + str(e)[:90])
