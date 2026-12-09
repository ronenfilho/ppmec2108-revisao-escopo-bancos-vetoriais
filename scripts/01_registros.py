"""Etapa 1 da revisão de escopo: identificação dos registros.

Junta três fontes, remove duplicatas e completa os metadados (resumo,
palavras-chave, tipo) pelo OpenAlex:
  A. busca estruturada B1 AND (B2 OR B3) NOT ruído (busca-bases/, 879 registros);
  B. consultas temáticas do ranqueamento (ranqueamento-artigos/, 86 + 9 excluídos);
  C. adições dirigidas: estudos lidos no texto completo ou por trechos na
     Atividade 4 da PPMEC2007 e na dissertação (bola de neve e busca de refutação).

Saída: ../dados/registros.csv (um registro por trabalho) e ../dados/cache_openalex.json.
Rodar de dentro de scripts/: python3 01_registros.py
Variáveis opcionais: OPENALEX_MAILTO (contato do "polite pool") e OPENALEX_API_KEY.
"""
import csv, json, os, re, time, urllib.parse, urllib.request
import xlsx

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(AQUI, "..", "dados")
BUSCA = os.path.join(AQUI, "..", "..", "busca-bases", "busca_openalex.csv")
RANK = os.path.join(DADOS, "ranqueamento.xlsx")
CACHE = os.path.join(DADOS, "cache_openalex.json")
MAILTO = os.environ.get("OPENALEX_MAILTO")
KEY = os.environ.get("OPENALEX_API_KEY")

# Adições dirigidas (fonte C): (rótulo, DOI ou None, título para busca)
ADICOES = [
    ("wolverine", "10.14778/3734839.3734860", None),
    ("semanticrecall", "10.1145/3805712.3809894", None),
    ("ramasubbareddy", "10.3389/fcomp.2026.1819991", None),
    ("turan", "10.1142/s0218194026500130", None),
    ("freshdiskann", None, "FreshDiskANN: A Fast and Accurate Graph-Based ANN Index for Streaming Similarity Search"),
    ("spfresh", "10.1145/3600006.3613166", None),
    ("diskann", None, "DiskANN: Fast Accurate Billion-point Nearest Neighbor Search on a Single Node"),
    ("bigann23", None, "Results of the Big ANN: NeurIPS'23 competition"),
    ("pqr", None, "Per-query recall guarantees for approximate nearest neighbor search in dynamic vector databases"),
    ("candor", "10.1145/3786630", None),
    ("iceberg", "10.1145/3786690", None),
    ("dimitropoulos", None, "ANN search: recall what matters"),
    ("elliott", "10.1145/3664190.3672512", None),
    ("must", "10.1109/icde60146.2024.00361", None),
    ("roargraph", "10.14778/3681954.3681959", None),
    ("acorn", "10.1145/3654923", None),
    ("vdtuner", "10.1109/icde60146.2024.00332", None),
    ("pgtuner", None, "PGTuner: An Efficient Framework for Automatic and Transferable Configuration Tuning of Proximity Graphs"),
    ("fastpgt", None, "Fast Tuning the Index Construction Parameters of Proximity Graphs in Vector Databases"),
    ("esmat", None, "LLM-Guided ANN Index Optimization for Human-Object Interaction Retrieval"),
    ("wang2021survey", "10.14778/3476249.3476255", None),
    ("pan2024survey", "10.1007/s00778-024-00864-x", None),
    ("milvus", "10.1145/3448016.3457550", None),
    ("ung", "10.1145/3698822", None),
    ("attrfilter", "10.1145/3769763", None),
    ("pdx", "10.1145/3725333", None),
    ("annbenchmarks", "10.1016/j.is.2019.02.006", None),
    ("faiss", "10.1109/tbdata.2019.2921572", None),
    ("hnsw", "10.1109/tpami.2018.2889473", None),
    ("azizi", "10.1145/3709693", None),
    ("gaussdb", "10.14778/3750601.3750619", None),
    ("digra", "10.1145/3725399", None),
    # Busca de refutação da rodada 1 do comitê (08/12/2026): manutenção adaptativa de índices sob atualização
    ("quake", "10.48550/arxiv.2506.03437", None),
    ("adaivf", "10.48550/arxiv.2411.00970", None),
    ("deg", "10.1145/3709679", None),
]



# Registros de C sem entrada no OpenAlex: metadados transcritos do arXiv (consultado em 08/12/2026),
# para que todo estudo central passe pelo mesmo funil (triagem e mapa).
MANUAIS = {
    "pgtuner": {"id": "arXiv:2508.17886", "titulo": "PGTuner: An Efficient Framework for Automatic and Transferable Configuration Tuning of Proximity Graphs",
                "ano": "2025", "veiculo": "arXiv", "tipo_doc": "preprint", "tipo_veiculo": "repository", "citacoes": "",
                "doi": "", "palavras_chave": "", "autores": "Hao Duan; Yitong Song; Bin Yao; Anqi Liang",
                "resumo": ("Approximate Nearest Neighbor Search (ANNS) plays a crucial role in many key areas. Proximity graphs (PGs) are the leading method for ANNS, offering the best balance between query efficiency and accuracy. However, their performance heavily depends on various construction and query parameters, which are difficult to optimize due to their complex inter-dependencies. Given that users often prioritize specific accuracy levels, efficiently identifying the optimal PG configurations to meet these targets is essential. Although some studies have explored automatic configuration tuning for PGs, they are limited by inefficiencies and suboptimal results. These issues stem from the need to construct numerous PGs for searching and re-tuning from scratch whenever the dataset changes, as well as the failure to capture the complex dependencies between configurations, query performance, and tuning objectives. To address these challenges, we propose PGTuner, an efficient framework for automatic PG configuration tuning leveraging pre-training knowledge and model transfer techniques. PGTuner improves efficiency through a pre-trained query performance prediction (QPP) model, eliminating the need to build multiple PGs. It also features a deep reinforcement learning-based parameter configuration recommendation (PCR) model to recommend optimal configurations for specific datasets and accuracy targets. Additionally, PGTuner incorporates out-of-distribution detection and deep active learning for efficient tuning in dynamic scenarios and transferring to new datasets. Extensive experiments demonstrate that PGTuner can stably achieve the top-level tuning effect across different datasets while significantly improving tuning efficiency by up to 14.69X, with a 14.64X boost in dynamic scenarios.")},
}

def get(url):
    if MAILTO:
        url += "&" + urllib.parse.urlencode({"mailto": MAILTO})
    if KEY:
        url += f"&api_key={KEY}"
    err = None
    for i in range(6):
        try:
            return json.load(urllib.request.urlopen(url, timeout=40))
        except Exception as e:  # 429 e falhas de rede: backoff exponencial
            err = e
            time.sleep(2 ** i)
    raise err


def norm_doi(d):
    d = (d or "").strip().lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d)


def norm_tit(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def resumo(w):
    inv = w.get("abstract_inverted_index") or {}
    pos = sorted((p, k) for k, ps in inv.items() for p in ps)
    return " ".join(k for _, k in pos)


def de_openalex(w, fonte, rotulo=""):
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    return {
        "id": w["id"].rsplit("/", 1)[-1],
        "fonte": fonte,
        "rotulo": rotulo,
        "titulo": w.get("title") or w.get("display_name") or "",
        "ano": w.get("publication_year") or "",
        "veiculo": src.get("display_name") or "",
        "tipo_doc": w.get("type") or "",
        "tipo_veiculo": src.get("type") or "",
        "citacoes": w.get("cited_by_count") or 0,
        "doi": norm_doi(w.get("doi")),
        "resumo": resumo(w),
        "palavras_chave": "; ".join(k["display_name"] for k in w.get("keywords") or []),
        "autores": "; ".join(a["author"]["display_name"] for a in w.get("authorships") or []),
    }


def main():
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

    def por_doi(dois):
        falta = [d for d in dois if d and f"doi:{d}" not in cache]
        for i in range(0, len(falta), 40):
            lote = falta[i:i + 40]
            f = "doi:" + "|".join(lote)
            r = get(f"https://api.openalex.org/works?filter={urllib.parse.quote(f)}&per_page=50")
            achados = {norm_doi(w["doi"]): w for w in r["results"]}
            for d in lote:
                cache[f"doi:{d}"] = achados.get(d)
            time.sleep(0.3)
        return {d: cache.get(f"doi:{d}") for d in dois if d}

    def por_titulo(t):
        k = f"tit:{norm_tit(t)}"
        if k not in cache:
            q = urllib.parse.quote(re.sub(r"[:,']", " ", t))
            r = get(f"https://api.openalex.org/works?search={q}&per_page=5")
            hit = [w for w in r["results"] if norm_tit(w.get("title"))[:30] == norm_tit(t)[:30]]
            cache[k] = hit[0] if hit else None
            time.sleep(0.3)
        return cache[k]

    regs = {}

    def add(r):
        # dedup por DOI, depois por título normalizado
        for v in regs.values():
            if (r["doi"] and v["doi"] == r["doi"]) or norm_tit(v["titulo"]) == norm_tit(r["titulo"]):
                if r["fonte"] not in v["fonte"]:
                    v["fonte"] += "+" + r["fonte"]
                if r["rotulo"] and not v["rotulo"]:
                    v["rotulo"] = r["rotulo"]
                for c in ("resumo", "palavras_chave", "autores", "doi"):
                    if not v[c] and r[c]:
                        v[c] = r[c]
                return
        regs[r["doi"] or norm_tit(r["titulo"])] = r

    # Fonte A: busca estruturada
    n_a = 0
    for x in csv.DictReader(open(BUSCA, encoding="utf-8-sig")):
        n_a += 1
        add({
            "id": x["OpenAlex ID"].rsplit("/", 1)[-1], "fonte": "A", "rotulo": "",
            "titulo": x["Title"], "ano": x["Year"], "veiculo": x["Source title"],
            "tipo_doc": x["Document Type"], "tipo_veiculo": x["Source type"],
            "citacoes": x["Cited by"], "doi": norm_doi(x["DOI"]), "resumo": x["Abstract"],
            "palavras_chave": x["Author Keywords"], "autores": x["Authors"],
        })

    # Fonte B: ranqueamento (86) e excluídos da triagem dele (9)
    abas = xlsx.ler(RANK)
    rk = [r for r in abas["Ranking"] if any(r)]
    cab = rk.index(next(r for r in rk if r and r[0] == "Pos."))
    hdr = rk[cab]
    linhas_b = [dict(zip(hdr, r)) for r in rk[cab + 1:] if r and r[0].isdigit()]
    excl_b = [dict(zip(abas["Excluídos"][0], r)) for r in abas["Excluídos"][1:] if any(r)]
    dois_b = [norm_doi(x["DOI / link"]) for x in linhas_b if "doi.org" in x["DOI / link"]]
    mapa = por_doi(dois_b)
    n_b = 0
    for x in linhas_b + excl_b:
        n_b += 1
        link = x.get("DOI / link", "")
        d = norm_doi(link) if "doi.org" in link else ""
        w = mapa.get(d) if d else por_titulo(x["Título"])
        if w:
            add(de_openalex(w, "B"))
        else:
            add({"id": "", "fonte": "B", "rotulo": "", "titulo": x["Título"], "ano": x.get("Ano", ""),
                 "veiculo": x.get("Veículo", ""), "tipo_doc": "", "tipo_veiculo": "", "citacoes": "",
                 "doi": d, "resumo": "", "palavras_chave": "", "autores": ""})

    # Fonte C: adições dirigidas
    mapa_c = por_doi([d for _, d, _ in ADICOES if d])
    nao = []
    for rot, d, t in ADICOES:
        w = mapa_c.get(d) if d else por_titulo(t)
        if w:
            add(de_openalex(w, "C", rot))
        elif rot in MANUAIS:
            add(dict(MANUAIS[rot], fonte="C", rotulo=rot))
        else:
            nao.append(rot)

    json.dump(cache, open(CACHE, "w"))
    campos = ["id", "fonte", "rotulo", "titulo", "ano", "veiculo", "tipo_doc", "tipo_veiculo",
              "citacoes", "doi", "resumo", "palavras_chave", "autores"]
    with open(os.path.join(DADOS, "registros.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, campos)
        wr.writeheader()
        for r in regs.values():
            wr.writerow({c: r.get(c, "") for c in campos})
    cont = {"A": n_a, "B": n_b, "C": len(ADICOES), "C_nao_encontradas": nao, "C_manuais": [r for r, _, _ in ADICOES if r in MANUAIS],
            "total_bruto": n_a + n_b + len(ADICOES), "unicos": len(regs),
            "duplicatas": n_a + n_b + len(ADICOES) - len(nao) - len(regs)}
    json.dump(cont, open(os.path.join(DADOS, "contagens_identificacao.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(cont, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
