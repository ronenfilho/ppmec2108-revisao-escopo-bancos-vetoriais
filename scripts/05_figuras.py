"""Etapa 5: figuras do mapa de evidências (PDF vetorial, largura de coluna IEEE).

fig_anos.pdf       registros incluídos por ano (série única)
fig_coocorrencia.pdf  coocorrência entre os eixos (matriz, rampa sequencial de um tom)
fig_periodos.pdf   proporção de registros por eixo e período (5 séries, rótulo direto)
"""
import csv, json, os
from itertools import product
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(AQUI, "..", "dados")
FIG = os.path.join(AQUI, "..", "figuras")

TEXTO, TEXTO2, GRADE = "#191919", "#666666", "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]  # validado (validate_palette.js)
AZUL = SERIES[0]
COL = 3.45  # polegadas (coluna IEEE ~ 88 mm)

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8, "axes.edgecolor": TEXTO2, "axes.labelcolor": TEXTO, "xtick.color": TEXTO2,
    "ytick.color": TEXTO2, "text.color": TEXTO, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "pdf.fonttype": 42,
})

ROT = {"atualização": "Atualização", "multimodal": "Multimodal", "motor": "Motor completo",
       "relevância": "Relevância", "ajuste": "Ajuste", "filtro": "Filtro", "imagem": "Dados de imagem"}


def anos(mapa):
    a = {int(k): v for k, v in mapa["por_ano"].items() if int(k) >= 2016}
    fig, ax = plt.subplots(figsize=(COL, 1.75))
    xs, ys = list(a), list(a.values())
    ax.bar(xs, ys, width=0.72, color=AZUL, edgecolor="white", linewidth=1)
    for x, y in zip(xs, ys):
        if x in (2016, 2022, 2025, 2026):
            ax.text(x, y + 1.5, str(y), ha="center", va="bottom", fontsize=7, color=TEXTO)
    ax.set_xticks(xs)
    ax.set_xticklabels([str(x)[2:] if x not in (2016, 2026) else str(x) for x in xs])
    ax.set_ylabel("Registros")
    ax.yaxis.grid(True, color=GRADE, linewidth=0.5)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(ys) * 1.18)
    fig.tight_layout(pad=0.3)
    fig.savefig(os.path.join(FIG, "fig_anos.pdf"))


def coocorrencia(cod):
    eixos = ["motor", "atualização", "multimodal", "filtro", "relevância", "ajuste", "imagem"]
    n = len(eixos)
    M = [[sum(1 for c in cod if int(c[a]) and int(c[b])) for b in eixos] for a in eixos]
    cmap = LinearSegmentedColormap.from_list("azul", ["#f4f8fd", "#c4dbf7", "#7fb0ec", "#257de0", "#0b4a91"])
    fig, ax = plt.subplots(figsize=(COL, 2.75))
    mascara = [[M[i][j] if j <= i else None for j in range(n)] for i in range(n)]
    vmax = max(M[i][j] for i in range(n) for j in range(n) if i != j)
    for i, j in product(range(n), range(n)):
        if j > i:
            continue
        v = M[i][j]
        diag = i == j
        cor = "#ffffff" if diag else cmap(min(v / vmax, 1.0))
        ax.add_patch(plt.Rectangle((j, n - 1 - i), 1, 1, facecolor=cor, edgecolor="white", linewidth=2))
        txt_cor = TEXTO if (diag or v / vmax < 0.55) else "#ffffff"
        ax.text(j + 0.5, n - 0.5 - i, str(v), ha="center", va="center", fontsize=7.5,
                fontweight="bold" if diag else "normal", color=txt_cor)
    ax.set_xlim(0, n)
    ax.set_ylim(0, n)
    ax.set_xticks([k + 0.5 for k in range(n)])
    ax.set_xticklabels([ROT[e] for e in eixos], rotation=40, ha="right")
    ax.set_yticks([n - 0.5 - k for k in range(n)])
    ax.set_yticklabels([ROT[e] for e in eixos])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_aspect("equal")
    fig.tight_layout(pad=0.3)
    fig.savefig(os.path.join(FIG, "fig_coocorrencia.pdf"))
    return eixos, M


def periodos(mapa):
    eixos = ["motor", "atualização", "ajuste", "multimodal", "relevância"]
    marc = ["o", "s", "D", "^", "v"]
    per = list(mapa["periodos"])
    fig, ax = plt.subplots(figsize=(COL, 2.0))
    for k, e in enumerate(eixos):
        ys = [100 * mapa["periodos"][p][e] / mapa["periodos"][p]["n"] for p in per]
        ax.plot(range(len(per)), ys, color=SERIES[k], linewidth=2, marker=marc[k], markersize=4.5,
                markeredgecolor="white", markeredgewidth=0.8, label=ROT[e])
        desloc = {"ajuste": 1.1, "multimodal": -1.1}.get(e, 0)  # evita sobreposição dos rótulos
        ax.text(len(per) - 1 + 0.12, ys[-1] + desloc, f"{ROT[e]} {ys[-1]:.0f}%", va="center", fontsize=7, color=TEXTO)
    ax.set_xticks(range(len(per)))
    ax.set_xticklabels([f"{p}\n(n={mapa['periodos'][p]['n']})" for p in per])
    ax.set_xlim(-0.2, len(per) + 0.95)
    ax.set_ylabel("% dos registros do período")
    ax.yaxis.grid(True, color=GRADE, linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", fontsize=6.5, frameon=False, handlelength=1.6)
    fig.tight_layout(pad=0.3)
    fig.savefig(os.path.join(FIG, "fig_periodos.pdf"))


def main():
    os.makedirs(FIG, exist_ok=True)
    mapa = json.load(open(os.path.join(DADOS, "mapa.json")))
    cod = list(csv.DictReader(open(os.path.join(DADOS, "codificacao.csv"), encoding="utf-8")))
    anos(mapa)
    eixos, M = coocorrencia(cod)
    periodos(mapa)
    print("coocorrência:", json.dumps(dict(zip(eixos, M)), ensure_ascii=False))


if __name__ == "__main__":
    main()
