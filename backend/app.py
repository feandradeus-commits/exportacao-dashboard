"""
ComexStat Dashboard — Backend v2
==================================
Adicionado filtro de mês inicial e final em todos os endpoints.
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

API_BASE = "https://api-comexstat.mdic.gov.br"

CATEGORIAS = {
    "suinos": {
        "label": "Carnes Suínas", "fluxo": "export",
        "ncms": ["02031100","02031200","02031900","02032100","02032200","02032900",
                 "16024900","02063000","02064100","02064900","02090011","02090019",
                 "02091011","02091019","02101100","02101200","02101900","05040013"]
    },
    "aves": {
        "label": "Carnes de Aves", "fluxo": "export",
        "ncms": ["16023200","16023290","02071100","02071200","02071210","02071220",
                 "02109911","02109919","16023210","16023220","16023230","02071300",
                 "02071411","02071412","02071413","02071419","02071421","02071422",
                 "02071423","02071424","02071429","02071431","02071432","02071433",
                 "02071434","02071439","02071400"]
    },
    "lacteos_exp": {
        "label": "Lácteos — Exportação", "fluxo": "export",
        "ncms": ["04011010","04011090","04012010","04013010","04013021","04013029",
                 "04021010","04021090","04022110","04022120","04022130","04022910",
                 "04022920","04022930","04029100","04029900","04031000","04032000",
                 "04039000","04041000","04049000","04051000","04059010","04061010",
                 "04061090","04062000","04063000","04064000","04069010","04069020",
                 "04069030","04069090","19011010","19019020"]
    },
    "lacteos_imp": {
        "label": "Lácteos — Importação", "fluxo": "import",
        "ncms": ["04011010","04011090","04012010","04012090","04013010","04013021",
                 "04013029","04021010","04021090","04022110","04022120","04022130",
                 "04022910","04022920","04022930","04029100","04029900","04031000",
                 "04032000","04039000","04041000","04049000","04051000","04059010",
                 "04059090","04061010","04061090","04062000","04063000","04064000",
                 "04069010","04069020","04069030","04069090","19011010","19019020"]
    },
}

MESES_PT = {
    "01":"Jan","02":"Fev","03":"Mar","04":"Abr","05":"Mai","06":"Jun",
    "07":"Jul","08":"Ago","09":"Set","10":"Out","11":"Nov","12":"Dez",
}

# ─────────────────────────────────────────────────────────────────────────────
# Busca na API — agora com mes_ini e mes_fim
# ─────────────────────────────────────────────────────────────────────────────

def buscar_comexstat(fluxo, ncms, ano_ini, ano_fim, details, mes_ini="01", mes_fim="12"):
    """Busca ano a ano respeitando o intervalo de meses."""
    todos = []
    for ano in range(int(ano_ini), int(ano_fim) + 1):
        # Para o primeiro ano, começa no mes_ini; para o último, termina no mes_fim
        m_de  = mes_ini if ano == int(ano_ini) else "01"
        m_ate = mes_fim if ano == int(ano_fim)  else "12"
        payload = {
            "flow":        fluxo,
            "monthDetail": True,
            "period":      {"from": f"{ano}-{m_de}", "to": f"{ano}-{m_ate}"},
            "filters":     [{"filter": "ncm", "values": ncms}],
            "details":     details,
            "metrics":     ["metricFOB", "metricKG"],
        }
        try:
            resp = requests.post(f"{API_BASE}/general", json=payload, timeout=60)
            resp.raise_for_status()
            lista = resp.json().get("data", {}).get("list", [])
            # Filtro local para garantir que só vêm os meses do intervalo
            for item in lista:
                m = item.get("monthNumber", "00")
                if m_de <= m <= m_ate:
                    todos.append(item)
        except Exception:
            continue
    return todos

# ─────────────────────────────────────────────────────────────────────────────
# Helpers para pegar params comuns
# ─────────────────────────────────────────────────────────────────────────────

def get_params():
    categoria = request.args.get("categoria", "suinos")
    ano_ini   = request.args.get("ano_ini",  "2020")
    ano_fim   = request.args.get("ano_fim",  "2024")
    mes_ini   = request.args.get("mes_ini",  "01").zfill(2)
    mes_fim   = request.args.get("mes_fim",  "12").zfill(2)
    return categoria, ano_ini, ano_fim, mes_ini, mes_fim

# ─────────────────────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/categorias")
def get_categorias():
    return jsonify([{"id": k, "label": v["label"], "fluxo": v["fluxo"]} for k, v in CATEGORIAS.items()])


@app.route("/api/resumo")
def get_resumo():
    categoria, ano_ini, ano_fim, mes_ini, mes_fim = get_params()
    cfg   = CATEGORIAS.get(categoria, CATEGORIAS["suinos"])
    dados = buscar_comexstat(cfg["fluxo"], cfg["ncms"], ano_ini, ano_fim,
                             ["ncm","country","state","urf"], mes_ini, mes_fim)
    total_fob = sum(float(d.get("metricFOB", 0) or 0) for d in dados)
    total_kg  = sum(float(d.get("metricKG",  0) or 0) for d in dados)
    preco_ton = (total_fob / (total_kg / 1000)) if total_kg > 0 else 0
    return jsonify({"total_fob": total_fob, "total_kg": total_kg,
                    "preco_ton": preco_ton, "registros": len(dados)})


@app.route("/api/evolucao")
def get_evolucao():
    categoria, ano_ini, ano_fim, mes_ini, mes_fim = get_params()
    cfg   = CATEGORIAS.get(categoria, CATEGORIAS["suinos"])
    dados = buscar_comexstat(cfg["fluxo"], cfg["ncms"], ano_ini, ano_fim,
                             ["ncm"], mes_ini, mes_fim)
    agrupado = {}
    for d in dados:
        chave = f"{d.get('year','')}-{d.get('monthNumber','')}"
        if chave not in agrupado:
            agrupado[chave] = {"fob":0,"kg":0,"ano":d.get("year",""),"mes":d.get("monthNumber","")}
        agrupado[chave]["fob"] += float(d.get("metricFOB", 0) or 0)
        agrupado[chave]["kg"]  += float(d.get("metricKG",  0) or 0)
    series = sorted(agrupado.values(), key=lambda x: (x["ano"], x["mes"]))
    labels = [f"{MESES_PT.get(x['mes'], x['mes'])}/{x['ano']}" for x in series]
    return jsonify({"labels": labels, "fob": [x["fob"] for x in series], "kg": [x["kg"] for x in series]})


@app.route("/api/paises")
def get_paises():
    categoria, ano_ini, ano_fim, mes_ini, mes_fim = get_params()
    top   = int(request.args.get("top", 10))
    cfg   = CATEGORIAS.get(categoria, CATEGORIAS["suinos"])
    dados = buscar_comexstat(cfg["fluxo"], cfg["ncms"], ano_ini, ano_fim,
                             ["ncm","country"], mes_ini, mes_fim)
    paises = {}
    for d in dados:
        p = d.get("country", "Não informado")
        if p not in paises: paises[p] = {"fob":0,"kg":0}
        paises[p]["fob"] += float(d.get("metricFOB", 0) or 0)
        paises[p]["kg"]  += float(d.get("metricKG",  0) or 0)
    ranking = sorted(paises.items(), key=lambda x: x[1]["fob"], reverse=True)[:top]
    return jsonify({"labels":[p[0] for p in ranking],"fob":[p[1]["fob"] for p in ranking],"kg":[p[1]["kg"] for p in ranking]})


@app.route("/api/estados")
def get_estados():
    categoria, ano_ini, ano_fim, mes_ini, mes_fim = get_params()
    cfg   = CATEGORIAS.get(categoria, CATEGORIAS["suinos"])
    dados = buscar_comexstat(cfg["fluxo"], cfg["ncms"], ano_ini, ano_fim,
                             ["ncm","state"], mes_ini, mes_fim)
    estados = {}
    for d in dados:
        e = d.get("state", "Não informado")
        if e not in estados: estados[e] = {"fob":0,"kg":0}
        estados[e]["fob"] += float(d.get("metricFOB", 0) or 0)
        estados[e]["kg"]  += float(d.get("metricKG",  0) or 0)
    ranking = sorted(estados.items(), key=lambda x: x[1]["fob"], reverse=True)
    return jsonify({"labels":[e[0] for e in ranking],"fob":[e[1]["fob"] for e in ranking],"kg":[e[1]["kg"] for e in ranking]})


@app.route("/api/portos")
def get_portos():
    categoria, ano_ini, ano_fim, mes_ini, mes_fim = get_params()
    cfg   = CATEGORIAS.get(categoria, CATEGORIAS["suinos"])
    dados = buscar_comexstat(cfg["fluxo"], cfg["ncms"], ano_ini, ano_fim,
                             ["ncm","urf"], mes_ini, mes_fim)
    portos = {}
    for d in dados:
        p = d.get("urf", "Não informado")
        if p not in portos: portos[p] = {"fob":0,"kg":0}
        portos[p]["fob"] += float(d.get("metricFOB", 0) or 0)
        portos[p]["kg"]  += float(d.get("metricKG",  0) or 0)
    ranking = sorted(portos.items(), key=lambda x: x[1]["fob"], reverse=True)[:15]
    return jsonify({"labels":[p[0] for p in ranking],"fob":[p[1]["fob"] for p in ranking],"kg":[p[1]["kg"] for p in ranking]})


@app.route("/api/preco_mensal")
def get_preco_mensal():
    categoria, ano_ini, ano_fim, mes_ini, mes_fim = get_params()
    cfg   = CATEGORIAS.get(categoria, CATEGORIAS["suinos"])
    dados = buscar_comexstat(cfg["fluxo"], cfg["ncms"], ano_ini, ano_fim,
                             ["ncm"], mes_ini, mes_fim)
    agrupado = {}
    for d in dados:
        chave = f"{d.get('year','')}-{d.get('monthNumber','')}"
        if chave not in agrupado:
            agrupado[chave] = {"fob":0,"kg":0,"ano":d.get("year",""),"mes":d.get("monthNumber","")}
        agrupado[chave]["fob"] += float(d.get("metricFOB", 0) or 0)
        agrupado[chave]["kg"]  += float(d.get("metricKG",  0) or 0)
    series = sorted(agrupado.values(), key=lambda x: (x["ano"], x["mes"]))
    labels = [f"{MESES_PT.get(x['mes'], x['mes'])}/{x['ano']}" for x in series]
    precos = [(x["fob"]/(x["kg"]/1000)) if x["kg"] > 0 else 0 for x in series]
    return jsonify({"labels": labels, "precos": precos})


@app.route("/")
def health():
    return jsonify({"status": "ok", "message": "ComexStat Dashboard API v2"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
