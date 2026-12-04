          import urllib.request, urllib.parse, json, os, math, time
          CORE="https://api.cittamobi.com.br/m3p/js"
          H={"User-Agent":"sino/1.0","Accept":"application/json"}
          CHAT=os.environ["TG_CHAT"]
          def tg(t):
              d=json.dumps({"chat_id":CHAT,"text":t}).encode()
              urllib.request.urlopen(urllib.request.Request("https://api.telegram.org/bot"+os.environ["TG_TOKEN"]+"/sendMessage",data=d,headers={"Content-Type":"application/json"}),timeout=15)
          def get(p,params=None,tout=35):
              u=CORE+p+(("?"+urllib.parse.urlencode(params)) if params else "")
              for tent in range(2):
                  try:
                      return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=tout).read().decode())
                  except Exception:
                      if tent==1: raise
                      time.sleep(3)
          def hav(a,b,c,d):
              p1,p2=math.radians(a),math.radians(c);dp,dl=math.radians(c-a),math.radians(d-b)
              return 2*6371000*math.asin(math.sqrt(math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2))
          def geo(q):
              try:
                  u="https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode({"q":q+",Brasil","format":"json","limit":1})
                  j=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"sino/1.0"}),timeout=25).read().decode())
                  if j: return float(j[0]["lat"]),float(j[0]["lon"])
              except Exception: pass
              try:
                  u="https://photon.komoot.io/api/?"+urllib.parse.urlencode({"q":q+" Brasil","limit":1})
                  f=json.loads(urllib.request.urlopen(u,timeout=25).read().decode())["features"][0]
                  lng,lat=f["geometry"]["coordinates"];return lat,lng
              except Exception: return None
          def fmt_prev(prev):
              linhas=[]
              for s in prev.get("services",[])[:6]:
                  for v in s.get("vehicles",[])[:2]:
                      seg=int(v.get("prediction") or 0); m,s2=divmod(seg,60)
                      eta=(f"{m}min{s2:02d}" if m else f"{seg}s")
                      placa=v.get("plate") or "?"
                      linhas.append("→ %s | %s (%s) chega em %s"%(s.get("routeCode","?"),(s.get("routeMnemonic") or s.get("serviceMnemonic") or "")[:28],placa,eta))
              return linhas
          modo,q=os.environ["MODO"],os.environ["Q"]
          try:
              if modo=="endereco":
                  g=geo(q)
                  if not g: tg("⚠ Nao achei o endereco."); raise SystemExit
                  lat,lng=g
              elif modo=="localizacao":
                  lat,lng=[float(x) for x in q.split(",")]
              else:
                  prev=get("/prediction/stop/"+q)
                  linhas=fmt_prev(prev)
                  tg("📍 Previsao na parada "+q+":
"+("
".join(linhas[:10]) if linhas else "sem previsao agora.")); raise SystemExit
              d=600/111320.0
              stops=get("/stops/viewport",{"nelat":lat+d,"nelng":lng+d*1.4,"swlat":lat-d,"swlng":lng-d*1.4})
              perto=sorted(((s,hav(lat,lng,s["location"]["lat"],s["location"]["lng"])) for s in stops if s.get("location") and s.get("mnemonic")),key=lambda x:x[1])[:5]
              if not perto:
                  tg("⚠ Nenhuma parada num raio de 600m."); raise SystemExit
              out=["🚏 Paradas perto de voce:"]
              kb=[]
              for s,d2 in perto:
                  out.append("
● %s  (~%dm)"%(s["mnemonic"][:55],int(d2)))
                  try:
                      prev=get("/prediction/stop/"+str(s["id"]))
                      for l in fmt_prev(prev)[:4]: out.append("   "+l)
                  except Exception:
                      out.append("   (previsao indisponivel agora)")
              tg("
".join(out))
          except SystemExit: pass
          except Exception as e: tg("🚏 falhou: "+str(e)[:90])
