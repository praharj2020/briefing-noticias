#!/usr/bin/env python3
"""Vai buscar notícias (Brasil, Rio, Portugal, Santo Tirso, mundo, política, negócios, ciência,
esportes, tempestades e entretenimento) à API GNews e escreve JSON.
Uso: GNEWS_API_KEY=... python3 tools/gnews_fetch.py /caminho/saida.json
A chave NUNCA deve ser guardada no repositório."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

KEY = os.environ.get("GNEWS_API_KEY", "").strip()
if not KEY:
    sys.exit("GNEWS_API_KEY em falta")
OUT = sys.argv[1] if len(sys.argv) > 1 else "gnews.json"
PREF = ["folha.uol.com.br", "estadao.com.br", "oglobo.globo.com", "valor.globo.com", "valor.com.br"]
FROM = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
FROM2 = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
FROM30 = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
F1_OK = ["formula1.com", "autosport.com", "motorsport.com", "the-race.com", "racefans.net", "skysports.com",
         "bbc.com", "bbc.co.uk", "corrieredellosport.it", "formulapassion.it", "auto-motor-und-sport.de",
         "motorsport-total.com"]  # fontes de F1 aprovadas (EN/IT/DE)
BLOCK = ["instagram.com", "facebook.com", "youtube.com", "cmjornal.pt", "cnnportugal.iol.pt", "theportugalnews.com", "lusa.pt"]

QUERIES = [  # (rotulo, endpoint, parametros)
    ("brasil_top", "top-headlines", {"category": "general", "country": "br", "lang": "pt", "max": 10}),
    ("negocios_top", "top-headlines", {"category": "business", "country": "br", "lang": "pt", "max": 10}),
    ("rio", "search", {"q": '"Rio de Janeiro" OR carioca OR fluminense', "in": "title,description", "country": "br", "lang": "pt", "from": FROM, "sortby": "publishedAt", "max": 10}),
    ("folha", "search", {"q": "Folha de S Paulo", "country": "br", "lang": "pt", "from": FROM, "max": 10}),
    ("estadao", "search", {"q": "Estadão", "country": "br", "lang": "pt", "from": FROM, "max": 10}),
    ("oglobo", "search", {"q": "O Globo", "country": "br", "lang": "pt", "from": FROM, "max": 10}),
    ("valor", "search", {"q": "Valor Econômico", "country": "br", "lang": "pt", "from": FROM, "max": 10}),
    ("mundo_pt", "top-headlines", {"category": "world", "lang": "pt", "max": 10}),
    ("mundo_en", "top-headlines", {"category": "world", "lang": "en", "max": 10}),
    ("portugal_top", "top-headlines", {"category": "general", "country": "pt", "lang": "pt", "max": 10}),
    ("portugal_nacao", "top-headlines", {"category": "nation", "country": "pt", "lang": "pt", "max": 10}),
    ("portugal_busca", "search", {"q": "Público OR Expresso OR \"Jornal de Notícias\" OR \"Diário de Notícias\" OR \"Nascer do SOL\"", "country": "pt", "lang": "pt", "from": FROM2, "sortby": "publishedAt", "max": 10}),
    ("santo_tirso", "search", {"q": "\"Santo Tirso\"", "lang": "pt", "from": FROM30, "sortby": "publishedAt", "max": 10}),
    ("politica_br", "search", {"q": "Lula OR Congresso OR STF OR Planalto OR Câmara OR Senado", "country": "br", "lang": "pt", "from": FROM2, "sortby": "publishedAt", "max": 10}),
    ("ciencia", "top-headlines", {"category": "science", "lang": "pt", "max": 10}),
    ("ciencia_en", "top-headlines", {"category": "science", "lang": "en", "max": 10}),
    ("esportes", "top-headlines", {"category": "sports", "country": "br", "lang": "pt", "max": 10}),
    ("tempestades", "search", {"q": "tempestade OR ciclone OR furacão OR nevasca OR temporal OR \"storm\" OR hurricane OR flooding", "in": "title,description", "from": FROM2, "sortby": "publishedAt", "max": 10}),
    ("entretenimento_br", "top-headlines", {"category": "entertainment", "country": "br", "lang": "pt", "max": 10}),
    ("f1_en", "search", {"q": '"Formula 1" OR F1 OR "Grand Prix"', "lang": "en", "from": FROM2, "sortby": "publishedAt", "max": 10}),
    ("f1_it", "search", {"q": '"Formula 1" OR F1 OR "Gran Premio"', "lang": "it", "from": FROM2, "sortby": "publishedAt", "max": 10}),
    ("f1_de", "search", {"q": '"Formel 1" OR F1', "lang": "de", "from": FROM2, "sortby": "publishedAt", "max": 10}),
    ("entretenimento_en", "top-headlines", {"category": "entertainment", "lang": "en", "max": 10}),
]

def call(endpoint, params):
    p = dict(params, apikey=KEY)
    url = f"https://gnews.io/api/v4/{endpoint}?{urllib.parse.urlencode(p)}"
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and tentativa < 2:
                time.sleep(3 * (tentativa + 1))
                continue
            raise

res, seen, erros = {}, set(), []
for label, ep, params in QUERIES:
    try:
        data = call(ep, params)
    except Exception as e:
        erros.append(f"{label}: {e}")
        continue
    itens = []
    for a in data.get("articles", []):
        u = a.get("url", "")
        dom = urllib.parse.urlparse(u).netloc.lower()
        if not u.startswith("https://") or any(b in dom for b in BLOCK) or u in seen:
            continue
        seen.add(u)
        itens.append({"titulo": a.get("title"), "descricao": a.get("description"), "url": u,
                      "publicado": a.get("publishedAt"), "fonte": (a.get("source") or {}).get("name"),
                      "dominio": dom, "preferido": any(dom.endswith(d) for d in PREF),
                      "f1_aprovado": any(dom == d or dom.endswith("." + d) for d in F1_OK)})
    res[label] = itens
    time.sleep(2)  # respeitar limites por segundo

json.dump({"gerado": datetime.now(timezone.utc).isoformat(), "erros": erros, "resultados": res},
          open(OUT, "w"), ensure_ascii=False, indent=1)
print(f"{sum(len(v) for v in res.values())} artigos, {len(erros)} erros -> {OUT}")
