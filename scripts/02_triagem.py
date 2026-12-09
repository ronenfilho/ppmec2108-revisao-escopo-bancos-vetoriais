"""Etapa 2: triagem por título, resumo e palavras-chave (critérios PCC).

Elegível (I): o trabalho propõe, avalia ou compara um índice de busca por vizinhos
aproximados, um motor/banco vetorial, uma métrica ou um procedimento de ajuste
dessas estruturas, com avaliação empírica.

Exclusões:
  X1 aplicação: usa busca vetorial ou kNN só como componente (RAG, classificação,
     recomendação, domínio específico), sem contribuição sobre o índice/motor;
  X2 representação: a contribuição é o modelo que gera o vetor ou o código
     (hashing aprendido, embeddings, pré-treino visão-linguagem);
  X3 fora do tema: kNN em outro sentido (geometria, grafos kNN para clustering etc.);
  X4 tipo: revisões sem componente experimental não são excluídas, mas marcadas.

A regra produz uma decisão provisória; as decisões revisadas manualmente estão em
../dados/triagem_revisao_manual.csv (id, decisao, motivo) e prevalecem.
Saída: ../dados/triagem.csv e ../dados/contagens_triagem.json
"""
import csv, json, os, re

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(AQUI, "..", "dados")

IDX = [r"\bindex(es|ing)?\b", r"\bindic(es)?\b", r"graph-based", r"proximity graph", r"\bhnsw\b",
       r"navigable", r"quantiz", r"inverted (file|index)", r"\bivf", r"vector database", r"vector search",
       r"vector data management", r"approximate nearest neighbo", r"\bann\b", r"\banns\b",
       r"similarity search", r"nearest neighbo(u)?r search", r"\blsh\b", r"locality.sensitive",
       r"\bk-?nn search", r"benchmark", r"search engine"]
CONTRIB = [r"we (propose|present|introduce|design|develop)", r"\bthis paper (proposes|presents|introduces)",
           r"experimental (evaluation|study|comparison)", r"benchmark", r"\bsurvey\b", r"empirical"]
APP = [r"retrieval.augmented", r"\brag\b", r"large language model", r"\bllms?\b", r"chatbot",
       r"question answering", r"recommend", r"classif", r"diagnos", r"medical", r"clinical",
       r"intrusion", r"malware", r"fault", r"anomaly", r"face recognition", r"person re-identification",
       r"plagiarism", r"patent", r"e-commerce", r"legal", r"education"]
REP = [r"hashing", r"hash code", r"binary code", r"contrastive", r"pre-?train", r"representation learning",
       r"embedding learning", r"metric learning", r"vision.language model", r"image captioning",
       r"cross-modal retrieval", r"image-text matching", r"text-to-image retrieval"]
REP_IDX = [r"approximate nearest neighbo", r"\bann(s)?\b", r"graph-based", r"proximity graph", r"\bhnsw\b",
           r"vector database", r"vector search", r"inverted (file|index)", r"\bindex(ing)? (structure|method)"]
FORA = [r"point cloud", r"\bk-?nn graph construction", r"clustering", r"trajectory", r"spatial (join|database)",
        r"road network", r"time series"]


def tem(padroes, txt):
    return sum(1 for p in padroes if re.search(p, txt))


# No título: hashing/quantização aprendidos com rótulos (avaliados por mAP de classe)
REP_TIT = r"(hash|quantiz|binary cod).*|.*(hash|quantiz|binary cod)"
REP_SUP = [r"deep", r"supervis", r"multi-?label", r"cross-?modal", r"cross-?media", r"cross-?view",
           r"semantic", r"zero-?shot", r"\blabel", r"fine-grained", r"class-specific", r"triplet",
           r"remote sensing", r"histopatholog", r"medical", r"adversarial", r"distillation", r"incomplete"]
APP_TIT = [r"retrieval.augmented", r"\brag\b", r"\bllms?\b", r"language model", r"chatbot", r"recommend",
           r"classif", r"knowledge graph", r"security", r"anomaly", r"intrusion", r"vulnerab", r"medical",
           r"patient", r"face", r"educat", r"fault", r"corpora", r"action recognition", r"tracking",
           r"molecular", r"music", r"manga", r"trajector", r"spatial keyword", r"road network", r"curves",
           r"time warping", r"localization", r"feature selection", r"label inference", r"fuzzy", r"octree"]
IDX_TIT = [r"approximate nearest", r"\banns?\b", r"vector (search|database|data|similarity|index|quer)",
           r"graph-based", r"proximity graph", r"\bhnsw\b", r"nearest neighbo(u)?r search", r"similarity search",
           r"\bindex(es|ing)?\b", r"quantiz", r"\blsh\b", r"locality.sensitive"]


def regra(r):
    t = " ".join([r["titulo"], r["resumo"], r["palavras_chave"]]).lower()
    tit = r["titulo"].lower()
    idx, app, rep = tem(IDX, t), tem(APP, t), tem(REP, t)
    rep_idx = tem(REP_IDX, t)
    if rep >= 1 and rep_idx == 0:
        return "excluir", "X2 representação"
    if re.search(r"hash|binary cod|quantiz", tit) and tem(REP_SUP, tit) and not re.search(r"approximate nearest|\bann\b", tit):
        return "excluir", "X2 representação"
    if tem(APP_TIT, tit) and not tem(IDX_TIT, tit):
        return "excluir", "X1 aplicação"
    if app >= 2 and tem(IDX, tit) == 0 and tem(CONTRIB, t) == 0:
        return "excluir", "X1 aplicação"
    if idx == 0:
        return "excluir", "X3 fora do tema"
    if tem(FORA, tit) and rep_idx == 0:
        return "excluir", "X3 fora do tema"
    if idx >= 2 or tem(IDX, tit):
        return "incluir", "I índice/motor"
    return "incerto", "verificar"


def main():
    R = list(csv.DictReader(open(os.path.join(DADOS, "registros.csv"), encoding="utf-8")))
    man = {}
    p = os.path.join(DADOS, "triagem_revisao_manual.csv")
    if os.path.exists(p):
        man = {x["chave"]: x for x in csv.DictReader(open(p, encoding="utf-8"))}
    out, cont = [], {}
    for r in R:
        chave = r["doi"] or r["titulo"].lower()[:60]
        d, m = regra(r)
        origem = "regra"
        if chave in man:
            d, m, origem = man[chave]["decisao"], man[chave]["motivo"], "manual"
        # Adições dirigidas (C) foram lidas no texto completo: elegibilidade já verificada
        if r["rotulo"]:
            d, m, origem = "incluir", "I índice/motor", "leitura"
        out.append({"chave": chave, "decisao": d, "motivo": m, "origem": origem,
                    "fonte": r["fonte"], "ano": r["ano"], "titulo": r["titulo"]})
        cont[f"{d} | {m}"] = cont.get(f"{d} | {m}", 0) + 1
    with open(os.path.join(DADOS, "triagem.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    cont["revisados_manualmente"] = sum(1 for o in out if o["origem"] == "manual")
    json.dump(dict(sorted(cont.items())), open(os.path.join(DADOS, "contagens_triagem.json"), "w"),
              indent=1, ensure_ascii=False)
    print(json.dumps(dict(sorted(cont.items())), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
