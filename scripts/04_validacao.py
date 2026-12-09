"""Etapa 4: concordância entre a codificação automática e a manual.

Amostra 1 (validacao_manual.csv, semente 2108): usada para calibrar as regras.
Amostra 2 (validacao_manual_2.csv, semente 2026): independente, sorteada depois da
calibração e fora da amostra 1; é a que se reporta como validação.
Cada amostra tem 40 registros incluídos com resumo, codificados manualmente por
título e resumo com as definições estritas dos eixos.

Saída: ../dados/validacao.json
"""
import csv, importlib, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
DADOS = os.path.join(AQUI, "..", "dados")
EIXOS = ["atualização", "multimodal", "motor", "relevância", "ajuste"]


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return round(po, 3), (round((po - pe) / (1 - pe), 3) if pe < 1 else None)


def main():
    # codifica direto dos registros: inclui os que a própria validação mandou excluir
    mapeamento = importlib.import_module("03_mapeamento")
    C = {}
    for r in csv.DictReader(open(os.path.join(DADOS, "registros.csv"), encoding="utf-8")):
        c = mapeamento.codificar(r)
        C[c["chave"]] = c
    out = {}
    for nome, arq in [("amostra1_calibracao", "validacao_manual.csv"), ("amostra2_validacao", "validacao_manual_2.csv")]:
        p = os.path.join(DADOS, arq)
        if not os.path.exists(p):
            continue
        M = list(csv.DictReader(open(p, encoding="utf-8")))
        res = {"n": len(M), "inclusao_correta": sum(int(m["inclusao_correta"]) for m in M)}
        for e in EIXOS:
            a = [int(m[e]) for m in M]
            b = [int(C[m["chave"]][e]) for m in M]
            po, k = kappa(a, b)
            res[e] = {"manual": sum(a), "auto": sum(b), "acordo": po, "kappa": k,
                      "divergencias": [i for i, (x, y) in enumerate(zip(a, b)) if x != y]}
        out[nome] = res
    json.dump(out, open(os.path.join(DADOS, "validacao.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
