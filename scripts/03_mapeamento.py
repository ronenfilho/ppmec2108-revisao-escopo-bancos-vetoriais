"""Etapa 3: extração (charting) e mapa de evidências dos registros incluídos.

Cada registro incluído é codificado por dicionários de termos aplicados a título,
resumo e palavras-chave (as categorias estão em DIM). A codificação foi conferida
contra uma amostra codificada manualmente (../dados/validacao_manual.csv);
a concordância (kappa de Cohen) é calculada em 04_validacao.py.

Saídas em ../dados/: codificacao.csv, mapa.json; figuras em ../figuras/.
"""
import csv, json, os, re
from collections import Counter
from itertools import combinations

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(AQUI, "..", "dados")
FIG = os.path.join(AQUI, "..", "figuras")

# Família de índice
FAM = {
    "grafo": r"graph-based|proximity graph|\bhnsw\b|navigable|small.world|\bnsg\b|vamana|diskann|k-?nn graph|neighbou?rhood graph|graph index|graph-index|routing on .*graph",
    "partição": r"inverted (file|index|multi-index)|\bivf|clustering-based|cluster-based|partition|k-means|bucket",
    "quantização": r"quantiz|\bpq\b|codebook|rabitq",
    "hashing": r"hash|\blsh\b|locality.sensitive|binary cod",
    "árvore": r"\btrees?\b|kd-tree|k-d tree|cover tree|r-tree|\bsr-tree|\btrie\b",
}
# Eixos conceituais da revisão (perguntas QR2 a QR5)
# "motor" e "atualização" exigem que o estudo trate do tema, e não só o cite como
# motivação (calibrado na amostra 1; ver 04_validacao.py)
MOTOR_TIT = r"vector database|vector data management|\bdbms|database|vector (search )?engine|search engine|query engine|vector search system|data management system|serverless"
MOTOR_TXT = (r"milvus|qdrant|pgvector|postgresql|elasticsearch|opensearch|lucene|weaviate|singlestore|analyticdb|"
             r"presto|cosmos db|chroma\b|"
             r"(we|this paper|this work|this study) (build|implement|present|propose|design|develop|evaluate|benchmark|analy[sz]e)s?"
             r".{0,60}(vector database|data management system|\bdbms|search engine|vector search system|database system)")
DIM = {
    "motor": None,  # regra composta em codificar()
    "atualização": r"insertions?,? (and|or) deletions?|deletions?|in-place update|index updates?|updates? (to|of) the index|"
                   r"update-friendly|updat(e|ing) (the )?(vectors|index|graph)|dynamic (index|indexing|vector|dataset|data|workload|setting|scenario|binary data)|"
                   r"large and dynamic|streaming (data|vector|ann|setting|workload|similarity)|incremental (index|update|construction|insertion)|"
                   r"fresh|sliding window|real-time (update|insert)|online (update|insertion)|built for change|data churn",
    "multimodal": r"multi-?modal|cross-?modal|text-to-image|image-text|text-image|vision.language|\bclip\b|multi-vector|image and text|text and image|out-of-distribution|\bood\b",
    "filtro": r"filter|attribute|predicate|range-filter|label-hybrid|hybrid quer|structured data|constraint",
    "relevância": r"semantic recall|relevan(ce|t) (judg|label|assess)|ground.truth label|mean average precision|\bmap@|\bndcg|user relevance|semantic (relevance|quality)|task-centric",
    "ajuste": r"tuning|auto-?tun|\btune|parameter (selection|configuration|setting|optimi)|configuration (tuning|optimi|space)|hyper-?parameter|bayesian optimi|cost model|learned (query|cost)",
    "imagem": r"\bimages?\b|visual|photo|video|sift\b|gist\b|deep1b|cifar",
    "hardware": r"\bgpus?\b|\bssd|disk|fpga|cxl|persistent memory|rdma|near-storage|accelerat|heterogeneous memory|distributed",
}
TIPO = {
    "revisão": r"\bsurvey\b|\breview\b|tutorial|overview",
    "benchmark": r"benchmark|experimental (evaluation|study|comparison|analysis)|empirical (study|evaluation|comparison)|in-depth study|comparative (study|analysis)",
}


def escala(t):
    if re.search(r"billion|\b10\s*\^?\s*9|\b1b\b|deep1b|sift1b|bigann|\b10b\b|trillion", t):
        return 9
    if re.search(r"hundred.million|\b100\s?m\b|\b10\s*\^?\s*8", t):
        return 8
    if re.search(r"ten.million|\b10\s?m\b|\b10\s*\^?\s*7|tens of millions", t):
        return 7
    if re.search(r"million|\b1\s?m\b|\b10\s*\^?\s*6", t):
        return 6
    return 0


def codificar(r):
    t = " ".join([r["titulo"], r["resumo"], r["palavras_chave"]]).lower()
    c = {"chave": r["doi"] or r["titulo"].lower()[:60], "ano": r["ano"], "titulo": r["titulo"],
         "fonte": r["fonte"], "rotulo": r["rotulo"], "tem_resumo": int(len(r["resumo"]) > 50)}
    for k, p in FAM.items():
        c["fam_" + k] = int(bool(re.search(p, t)))
    for k, p in DIM.items():
        if k == "motor":
            c[k] = int(bool(re.search(MOTOR_TIT, r["titulo"].lower()) or re.search(MOTOR_TXT, t)))
        else:
            c[k] = int(bool(re.search(p, t)))
    for k, p in TIPO.items():
        c["tipo_" + k] = int(bool(re.search(p, t)))
    c["escala_log10"] = escala(t)
    return c


def main():
    R = {(r["doi"] or r["titulo"].lower()[:60]): r
         for r in csv.DictReader(open(os.path.join(DADOS, "registros.csv"), encoding="utf-8"))}
    tri = list(csv.DictReader(open(os.path.join(DADOS, "triagem.csv"), encoding="utf-8")))
    inc = [R[t["chave"]] for t in tri if t["decisao"] == "incluir"]
    cod = [codificar(r) for r in inc]
    with open(os.path.join(DADOS, "codificacao.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(cod[0]))
        w.writeheader()
        w.writerows(cod)

    n = len(cod)
    eixos = ["atualização", "multimodal", "motor", "relevância", "ajuste"]
    mapa = {"n_incluidos": n,
            "familias": {k: sum(c["fam_" + k] for c in cod) for k in FAM},
            "dimensoes": {k: sum(c[k] for c in cod) for k in DIM},
            "tipos": {k: sum(c["tipo_" + k] for c in cod) for k in TIPO},
            "escala": dict(Counter(c["escala_log10"] for c in cod)),
            "por_ano": dict(sorted(Counter(int(c["ano"]) for c in cod if c["ano"]).items())),
            "com_resumo": sum(c["tem_resumo"] for c in cod)}
    # coocorrência par a par entre os eixos e combinações exatas (estilo UpSet)
    mapa["pares"] = {f"{a}+{b}": sum(1 for c in cod if c[a] and c[b]) for a, b in combinations(eixos, 2)}
    mapa["triplas"] = {"+".join(t): sum(1 for c in cod if all(c[x] for x in t)) for t in combinations(eixos, 3)}
    combos = Counter(tuple(x for x in eixos if c[x]) for c in cod)
    mapa["combinacoes"] = {("+".join(k) or "nenhum"): v for k, v in combos.most_common()}
    mapa["titulos_tripla_ou_mais"] = [c["titulo"] for c in cod if sum(c[x] for x in eixos) >= 3]
    # evolução temporal dos eixos (períodos)
    per = {"2016-2019": range(2016, 2020), "2020-2022": range(2020, 2023), "2023-2024": range(2023, 2025),
           "2025-2026": range(2025, 2027)}
    mapa["periodos"] = {p: {"n": sum(1 for c in cod if c["ano"] and int(c["ano"]) in anos),
                            **{e: sum(1 for c in cod if c["ano"] and int(c["ano"]) in anos and c[e])
                               for e in eixos + ["filtro", "hardware"]}}
                        for p, anos in per.items()}
    json.dump(mapa, open(os.path.join(DADOS, "mapa.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in mapa.items() if k != "titulos_tripla_ou_mais"}, indent=1, ensure_ascii=False))
    print("\n".join(mapa["titulos_tripla_ou_mais"]))


if __name__ == "__main__":
    main()
