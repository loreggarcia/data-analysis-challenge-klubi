from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from frontend.dados import (
    FILTROS_SAUDE,
    ROTULOS,
    VARIAVEIS,
    carregar_dados,
    comparar_trabalho,
    diagnosticar_dados,
    filtrar_saude,
    filtrar_trabalho,
    matriz_correlacao,
    resumir_faixas,
    resumir_grupo,
)

dados = carregar_dados()
origem = dados.drop(columns="faixa_estudo")
diagnostico = diagnosticar_dados(dados)


# EDA - Análise Exploratória de Dados
# Uma coluna por estudante, para facilitar a leitura
print(origem.head(3).T)
origem.info()
print("IDs distintos:", diagnostico["ids_distintos"])
print("Linhas duplicadas:", diagnostico["duplicadas"])
print("Células vazias:", diagnostico["celulas_vazias"])
print(origem["parental_education_level"].value_counts())
print(f'O valor literal "None" foi preservado em {diagnostico["valores_none"]} registros.')
print(origem[["study_hours_per_day", "exam_score"]].describe())

notas_no_teto = origem["exam_score"].eq(100)
print(f"Estudantes com nota 100: {notas_no_teto.sum()} ({notas_no_teto.mean():.1%})")
print(origem.describe().T[["min", "50%", "max"]])

categoricas = origem.select_dtypes(include=["object", "string"]).drop(columns="student_id")

for coluna in categoricas:
    print(f"\n{coluna}")
    print(origem[coluna].value_counts(dropna=False))

# Variáveis categóricas não entram na correlação de Pearson; compara-se a nota mediana por categoria.
print("\nNota mediana por categoria (estudantes entre parênteses)")
for coluna in categoricas.columns.drop("gender"):
    resumo_categoria = resumir_grupo(origem, coluna)
    texto = ", ".join(
        f"{categoria}: {linha['mediana']:.1f} ({linha['estudantes']:.0f})"
        for categoria, linha in resumo_categoria.iterrows()
    )
    amplitude = resumo_categoria["mediana"].max() - resumo_categoria["mediana"].min()
    print(f"{coluna}: {texto} | maior diferença: {amplitude:.1f}")

# A leitura compartilhada cria a faixa de estudo com cortes em 2 h e 4 h.
print(dados["faixa_estudo"].value_counts(sort=False, dropna=False))

resumo = resumir_faixas(dados)
print(resumo.round(1))

variaveis = VARIAVEIS
matriz = matriz_correlacao(dados)
r = matriz.loc["study_hours_per_day", "exam_score"]
print(f"Correlação entre horas de estudo e nota: {r:.3f}")

correlacoes_com_nota = matriz["exam_score"].drop("exam_score")
print(correlacoes_com_nota.sort_values(ascending=False).round(3))

rotulos = ROTULOS
mapa = matriz.rename(index=rotulos, columns=rotulos)

fig, ax = plt.subplots(figsize=(9, 7), layout="constrained")
imagem = ax.imshow(mapa, cmap="RdBu", vmin=-1, vmax=1)
ax.set_xticks(range(len(mapa)), labels=mapa.columns, rotation=45, ha="right")
ax.set_yticks(range(len(mapa)), labels=mapa.index)

for linha in range(len(mapa)):
    for coluna in range(len(mapa)):
        valor = mapa.iloc[linha, coluna]
        cor = "white" if abs(valor) > 0.6 else "black"
        ax.text(coluna, linha, f"{valor:.2f}", ha="center", va="center", color=cor)

ax.set_title("Correlação entre hábitos, contexto e nota")
fig.colorbar(imagem, ax=ax, label="Correlação de Pearson")

pasta = Path(__file__).resolve().parent / "resultados"
pasta.mkdir(exist_ok=True)
fig.savefig(pasta / "correlacoes.png", dpi=150)
plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")

ax.scatter(
    dados["study_hours_per_day"],
    dados["exam_score"],
    s=20,
    alpha=0.35,
    color="#2166ac",
    edgecolors="none",
)

ax.set(
    title="Notas dos estudantes por tempo diário de estudo",
    xlabel="Horas de estudo por dia",
    ylabel="Nota na prova",
)

fig.savefig(pasta / "estudo_e_nota.png", dpi=150)
plt.close(fig)

faixas = dados["faixa_estudo"].cat.categories
notas_por_faixa = [
    dados.loc[dados["faixa_estudo"] == faixa, "exam_score"]
    for faixa in faixas
]

fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
ax.boxplot(notas_por_faixa)

rotulos = [
    f"{faixa}\n(n = {len(notas)})"
    for faixa, notas in zip(faixas, notas_por_faixa)
]
ax.set_xticks(range(1, len(faixas) + 1), labels=rotulos)
ax.set(
    title="Distribuição das notas por faixa de estudo",
    xlabel="Horas de estudo por dia",
    ylabel="Nota na prova",
)

fig.savefig(pasta / "notas_por_faixa.png", dpi=150)
plt.close(fig)

estudantes_que_trabalham = filtrar_trabalho(dados, "Com trabalho")
resumo_trabalho = resumir_faixas(estudantes_que_trabalham)

print("\nNotas dos estudantes com trabalho de meio período")
print(resumo_trabalho.round(1).to_string())
comparacao = (
    comparar_trabalho(dados)
    .set_index(["faixa_estudo", "part_time_job"])
    .unstack("part_time_job")
    .rename(columns={"Yes": "Trabalha", "No": "Não trabalha"}, level=1)
)

print("\nNotas por faixa de estudo e trabalho de meio período")
print(comparacao.round(2).to_string())


def permutacao_mediana(grupo_a, grupo_b, repeticoes=10_000, semente=42):
    """Teste de permutação bicaudal para a diferença de medianas (a - b)."""
    gerador = np.random.default_rng(semente)
    observada = np.median(grupo_a) - np.median(grupo_b)
    valores = np.concatenate([grupo_a, grupo_b])
    extremos = 0
    for _ in range(repeticoes):
        gerador.shuffle(valores)
        diferenca = np.median(valores[: len(grupo_a)]) - np.median(valores[len(grupo_a):])
        extremos += abs(diferenca) >= abs(observada)
    return observada, (extremos + 1) / (repeticoes + 1)


print("\nTrabalho de meio período: teste de permutação da diferença de medianas (trabalha - não trabalha)")
for nome, grupo in [("Base toda", dados), *dados.groupby("faixa_estudo", observed=True)]:
    trabalha = grupo.loc[grupo["part_time_job"].eq("Yes"), "exam_score"].to_numpy()
    nao_trabalha = grupo.loc[grupo["part_time_job"].eq("No"), "exam_score"].to_numpy()
    diferenca, p_valor = permutacao_mediana(trabalha, nao_trabalha)
    print(f"{nome}: diferença = {diferenca:+.2f}, p = {p_valor:.2f}")

# Agrupamento da saúde mental usado no filtro do painel (1-3, 4-7, 8-10).
niveis_saude = [recorte for recorte in FILTROS_SAUDE if recorte != "Todos"]
saude_por_faixa = pd.concat([filtrar_saude(dados, recorte).assign(saude=recorte) for recorte in niveis_saude])
saude_por_faixa = saude_por_faixa.assign(
    saude=pd.Categorical(saude_por_faixa["saude"], categories=niveis_saude, ordered=True)
)
print("\nNota mediana e número de estudantes por faixa de estudo e saúde mental")
tabela_saude = saude_por_faixa.pivot_table(
    index="faixa_estudo", columns="saude", values="exam_score", aggfunc=["median", "count"], observed=True
)
print(tabela_saude.round(1).to_string())

resumo_genero = resumir_grupo(dados, "gender")
print("\nNotas por gênero informado")
print(resumo_genero.round(2).to_string())

resumo_saude_mental = resumir_grupo(dados, "mental_health_rating")
print("\nNotas por classificação registrada de saúde mental")
print(resumo_saude_mental.round(2).to_string())
