"""Auditoria dos números do artigo: recalcula cada valor a partir dos dados e compara com o que o texto afirma.
Escopo: famílias, eixos, tipos, pares, triplas e períodos são recontados a partir das linhas de codificacao.csv (não dos agregados);
os kappas e as contagens da validação são lidos de validacao.json (gerado por 04_validacao.py a partir dos CSVs manuais);
a triagem usa contagens_triagem.json, conferido com o número de linhas de triagem_revisao_manual.csv.
Uso (dentro de scripts/): python3 06_auditoria.py  ->  ../dados/auditoria_numeros.csv"""
import csv, json, os
AQUI = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(AQUI, "..", "dados")
ident = json.load(open(f"{D}/contagens_identificacao.json"))
tri = json.load(open(f"{D}/contagens_triagem.json"))
mapa = json.load(open(f"{D}/mapa.json"))
val = json.load(open(f"{D}/validacao.json"))
cod = list(csv.DictReader(open(f"{D}/codificacao.csv")))
ver = list(csv.DictReader(open(f"{D}/verificacao_atualizacao_relevancia.csv")))
var = list(csv.DictReader(open(f"{D}/varredura_atualizacao_complementar.csv")))
rev_manual = list(csv.DictReader(open(f"{D}/triagem_revisao_manual.csv")))
soma_c = lambda col: sum(int(c[col]) for c in cod)

eixos5 = ["atualização", "multimodal", "motor", "relevância", "ajuste"]
def soma(prefixo):
    return sum(v for k, v in tri.items() if k.replace(" ", "").startswith(prefixo))
x1, x2, x3 = soma("excluir|X1"), soma("excluir|X2"), soma("excluir|X3")
triplo = sum(1 for c in cod if sum(int(c[e]) for e in eixos5) >= 3)
triplo_f = sum(1 for c in cod if sum(int(c[e]) for e in eixos5 + ["filtro"]) >= 3)
def _per(a,b):
    sel=[c for c in cod if c["ano"] and a<=int(c["ano"])<=b]
    return dict(n=len(sel),**{e:sum(int(c[e]) for c in sel) for e in eixos5})
per = {"2016-2019":_per(2016,2019),"2020-2022":_per(2020,2022),"2023-2024":_per(2023,2024),"2025-2026":_per(2025,2026)}
pct = lambda p, e: round(100 * per[p][e] / per[p]["n"])
a2 = val["amostra2_validacao"]
linhas = [
 # (descrição, valor no texto, valor recalculado, origem)
 ("Fonte A (busca estruturada)", 879, ident["A"], "contagens_identificacao.json:A"),
 ("Fonte B (consultas temáticas)", 95, ident["B"], "contagens_identificacao.json:B"),
 ("Fonte C (adições dirigidas)", 35, ident["C"], "contagens_identificacao.json:C"),
 ("Entradas das três fontes", 1009, ident["total_bruto"], "contagens_identificacao.json:total_bruto"),
 ("Duplicatas removidas", 78, ident["duplicatas"], "contagens_identificacao.json:duplicatas"),
 ("Registros únicos triados", 931, ident["unicos"], "contagens_identificacao.json:unicos"),
 ("Excluídos X1 aplicação", 221, x1, "contagens_triagem.json:excluir|X1*"),
 ("Excluídos X2 representação", 175, x2, "contagens_triagem.json:excluir|X2*"),
 ("Excluídos X3 fora do tema", 167, x3, "contagens_triagem.json:excluir|X3*"),
 ("Excluídos (total)", 563, x1 + x2 + x3, "soma de X1, X2 e X3"),
 ("Incluídos no mapa", 368, len(cod), "mapa.json:n_incluidos"),
 ("Funil fecha (únicos - excluídos = incluídos)", 368, ident["unicos"] - (x1 + x2 + x3), "aritmética"),
 ("Incluídos com resumo", 294, sum(1 for c in cod if c["tem_resumo"]=="1"), "mapa.json:com_resumo"),
 ("Fonte C entre os incluídos", 35, sum(1 for c in cod if c["rotulo"]), "codificacao.csv:rotulo"),
 ("Fonte C também recuperados pela fonte A", 19, sum(1 for c in cod if c["rotulo"] and "A" in c["fonte"]), "codificacao.csv:fonte"),
 ("Famílias: grafo", 139, soma_c("fam_grafo"), "mapa.json:familias"),
 ("Famílias: quantização", 107, soma_c("fam_quantização"), "mapa.json:familias"),
 ("Famílias: partição", 82, soma_c("fam_partição"), "mapa.json:familias"),
 ("Famílias: hashing", 77, soma_c("fam_hashing"), "mapa.json:familias"),
 ("Famílias: árvore", 47, soma_c("fam_árvore"), "mapa.json:familias"),
 ("Eixo filtro", 81, soma_c("filtro"), "mapa.json:dimensoes"),
 ("Eixo motor completo", 55, soma_c("motor"), "mapa.json:dimensoes"),
 ("Eixo atualização", 40, soma_c("atualização"), "mapa.json:dimensoes"),
 ("Eixo ajuste", 29, soma_c("ajuste"), "mapa.json:dimensoes"),
 ("Eixo multimodal", 25, soma_c("multimodal"), "mapa.json:dimensoes"),
 ("Eixo relevância", 5, soma_c("relevância"), "mapa.json:dimensoes"),
 ("Dados de imagem", 75, soma_c("imagem"), "mapa.json:dimensoes"),
 ("Hardware específico", 134, soma_c("hardware"), "mapa.json:dimensoes"),
 ("Estudos de avaliação ou benchmark", 81, soma_c("tipo_benchmark"), "mapa.json:tipos"),
 ("Revisões", 15, soma_c("tipo_revisão"), "mapa.json:tipos"),
 ("Registros de 2025-2026", 162, sum(1 for c in cod if c["ano"] in ("2025", "2026")), "codificacao.csv:ano"),
 ("Registros de 2016-2019", 77, per["2016-2019"]["n"], "mapa.json:periodos"),
 ("Registros de 2012-2015", 7, sum(1 for c in cod if c["ano"] and int(c["ano"]) < 2016), "codificacao.csv:ano"),
 ("Escala de bilhões no resumo (>=10^9)", 39, sum(1 for c in cod if c["escala_log10"] and float(c["escala_log10"]) >= 9), "codificacao.csv:escala_log10"),
 ("Atualização x motor", 6, sum(1 for c in cod if c["atualização"]=="1" and c["motor"]=="1"), "mapa.json:pares"),
 ("Atualização x multimodal", 2, sum(1 for c in cod if c["atualização"]=="1" and c["multimodal"]=="1"), "mapa.json:pares"),
 ("Atualização x relevância", 0, sum(1 for c in cod if c["atualização"]=="1" and c["relevância"]=="1"), "mapa.json:pares"),
 ("Registros com 3 ou mais dos 5 eixos", 4, triplo, "codificacao.csv"),
 ("Registros com 3 ou mais eixos (com filtro como 6º)", 13, triplo_f, "codificacao.csv"),
 ("Período 2016-19: motor (%)", 1, pct("2016-2019", "motor"), "mapa.json:periodos"),
 ("Período 2025-26: motor (%)", 24, pct("2025-2026", "motor"), "mapa.json:periodos"),
 ("Período 2016-19: atualização (%)", 4, pct("2016-2019", "atualização"), "mapa.json:periodos"),
 ("Período 2025-26: atualização (%)", 18, pct("2025-2026", "atualização"), "mapa.json:periodos"),
 ("Período 2016-19: ajuste (%)", 1, pct("2016-2019", "ajuste"), "mapa.json:periodos"),
 ("Período 2025-26: ajuste (%)", 14, pct("2025-2026", "ajuste"), "mapa.json:periodos"),
 ("Período 2025-26: multimodal (%)", 12, pct("2025-2026", "multimodal"), "mapa.json:periodos"),
 ("Período 2025-26: relevância (%)", 3, pct("2025-2026", "relevância"), "mapa.json:periodos"),
 ("Ajuste em 2025-26 (de 29)", 22, per["2025-2026"]["ajuste"], "mapa.json:periodos"),
 ("Amostra 1: inclusões corretas", 37, val["amostra1_calibracao"]["inclusao_correta"], "validacao.json"),
 ("Amostra 2: inclusões corretas", 35, a2["inclusao_correta"], "validacao.json"),
 ("Kappa motor (amostra 2)", 0.80, round(a2["motor"]["kappa"], 2), "validacao.json"),
 ("Kappa ajuste (amostra 2)", 0.68, round(a2["ajuste"]["kappa"], 2), "validacao.json"),
 ("Kappa multimodal (amostra 2)", 0.66, round(a2["multimodal"]["kappa"], 2), "validacao.json"),
 ("Kappa atualização (amostra 2)", 0.55, round(a2["atualização"]["kappa"], 2), "validacao.json"),
 ("Atualização: positivos manual/regra", "5/8", f'{a2["atualização"]["manual"]}/{a2["atualização"]["auto"]}', "validacao.json"),
 ("Decisões manuais de triagem (linhas do CSV)", 320, len(rev_manual), "triagem_revisao_manual.csv"),
 ("Decisões manuais de triagem (contagem do pipeline)", 320, tri["revisados_manualmente"], "contagens_triagem.json:revisados_manualmente"),
 ("Varredura complementar: candidatos de atualização fora dos 40", 18, len(var), "varredura_atualizacao_complementar.csv"),
 ("Varredura: que medem relevância além do vizinho exato", 0, sum(1 for r in var if r["mede_relevancia_alem_do_vizinho_exato"]!="0"), "varredura_atualizacao_complementar.csv"),
 ("Verificação manual: registros de atualização", 40, len(ver), "verificacao_atualizacao_relevancia.csv"),
 ("Verificação: que medem relevância além do vizinho exato", 0, sum(int(r["mede_relevancia_alem_do_vizinho_exato"]) for r in ver), "verificacao_atualizacao_relevancia.csv"),
 ("Verificação: base = resumo", 25, sum(1 for r in ver if r["base_da_verificacao"] == "resumo"), "verificacao_atualizacao_relevancia.csv"),
 ("Verificação: base = texto completo ou trechos", 12, sum(1 for r in ver if r["base_da_verificacao"].startswith("texto")), "verificacao_atualizacao_relevancia.csv"),
 ("Verificação: base = título e palavras-chave", 3, sum(1 for r in ver if r["base_da_verificacao"].startswith("título")), "verificacao_atualizacao_relevancia.csv"),
]
with open(f"{D}/auditoria_numeros.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "valor_no_texto", "valor_recalculado", "confere", "origem"])
    for d, t, r, o in linhas:
        w.writerow([d, t, r, "sim" if str(t) == str(r) else "NÃO", o])
bad = [(d, t, r) for d, t, r, o in linhas if str(t) != str(r)]
print(f"{len(linhas)} valores auditados; divergências: {len(bad)}")
for b in bad: print("  DIVERGE:", b)
