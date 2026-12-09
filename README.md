# Bancos de dados vetoriais para recuperação multimodal de imagens em larga escala: uma revisão de escopo

Scripts, dados e fonte do artigo do Trabalho Final de PPMEC2108 (Metodologia de Pesquisa e Redação Científica), PPMEC/UnB, 2026.2. Autor: Ronen R. S. Filho.

## Conteúdo
- `scripts/`: etapas 01 a 06 em Python.
- `dados/`: registros, triagem, codificação, validação, verificação manual dos registros de atualização, varredura complementar e auditoria dos números. O cache `cache_openalex.json` não é versionado e é recriado pelo passo 1.
- `artigo/`: fonte LaTeX (modelo IEEE Access), referências, figura PRISMA e PDF.

## Ordem de execução (de dentro de `scripts/`)
1. `01_registros.py`: reúne as três fontes e remove duplicatas (consulta o OpenAlex; aceita `OPENALEX_API_KEY` e `OPENALEX_MAILTO`).
2. `02_triagem.py`: regras de termos e decisões manuais (`dados/triagem_revisao_manual.csv`).
3. `03_mapeamento.py`: codificação dos eixos por dicionários de termos.
4. `04_validacao.py`: kappa de Cohen contra as amostras lidas à mão (`dados/validacao_manual*.csv`).
5. `05_figuras.py`: figuras do artigo.
6. `06_auditoria.py`: recalcula cada número do artigo e compara (`dados/auditoria_numeros.csv`).

Dependências: Python 3, matplotlib e numpy. Os dados do OpenAlex são abertos (CC0).
Coleta: busca estruturada em 29/09/2026; adições dirigidas até 08/12/2026.

## Licenças
Código: MIT (`LICENSE`). Dados e texto do artigo: CC BY 4.0 (`LICENSE-DATA`).
