from base64 import b64encode
from pathlib import Path

import pandas as pd
import streamlit as st

from dados import (
    CSV,
    FAIXAS,
    FILTROS_TRABALHO,
    ROTULOS,
    carregar_dados,
    comparar_trabalho,
    diagnosticar_dados,
    filtrar_trabalho,
    matriz_correlacao,
    resumir_faixas,
    resumir_grupo,
)
from graficos import boxplot_notas, comparacao_trabalho, dispersao_estudo, mapa_correlacoes


ASSETS = Path(__file__).resolve().parent / "assets"
ICONES = {
    "alunos": (
        '<circle cx="12" cy="8" r="3"/><path d="M5 20v-2a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v2"/>'
        '<path d="M6 7a2.5 2.5 0 0 0 0 5m12-5a2.5 2.5 0 0 1 0 5M2 18v-1a4 4 0 0 1 3-4m17 5v-1a4 4 0 0 0-3-4"/>'
    ),
    "livro": '<path d="M12 5c-3-2-7-2-10-1v14c3-1 7-1 10 1 3-2 7-2 10-1V4c-3-1-7-1-10 1zm0 0v14"/>',
    "nota": '<path d="m2 9 10-5 10 5-10 5-10-5zm4 2v6c4 3 8 3 12 0v-6m4-2v6"/>',
}


def numero_br(valor, casas=0):
    if pd.isna(valor):
        return "—"
    return f"{valor:,.{casas}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def cartao(indicador, valor, detalhe, icone):
    desenho = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5934b4" '
        f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONES[icone]}</svg>'
    )
    icone_base64 = b64encode(desenho.encode()).decode("ascii")
    return f"""
        <div class="indicador">
            <span class="indicador-icone">
                <img src="data:image/svg+xml;base64,{icone_base64}" alt="">
            </span>
            <div>
                <p class="indicador-rotulo">{indicador}</p>
                <p class="indicador-valor">{valor}</p>
                <p class="indicador-detalhe">{detalhe}</p>
            </div>
        </div>
    """


def tabela_faixas(resumo):
    linhas = []
    for faixa, itens in resumo.reindex(FAIXAS).round(1).iterrows():
        linhas.append(f"""
            <tr>
                <th scope="row">{faixa}</th>
                <td>{numero_br(itens["estudantes"]) if pd.notna(itens["estudantes"]) else "0"}</td>
                <td>{numero_br(itens["p25"], 1)}</td>
                <td><strong>{numero_br(itens["mediana"], 1)}</strong></td>
                <td>{numero_br(itens["p75"], 1)}</td>
            </tr>
        """)
    return f"""
        <div class="tabela">
            <table aria-label="Resumo das notas por faixa de estudo">
                <thead>
                    <tr>
                        <th scope="col">Faixa de estudo</th><th scope="col">Alunos</th>
                        <th scope="col">P25</th><th scope="col">Mediana</th><th scope="col">P75</th>
                    </tr>
                </thead>
                <tbody>{''.join(linhas)}</tbody>
            </table>
        </div>
        <p class="nota-tabela">P25 e P75 delimitam a metade central das notas.</p>
    """


def titulo_painel(titulo, descricao):
    st.html(f'<h3 class="titulo-painel">{titulo}</h3><p class="descricao-painel">{descricao}</p>')


def grafico(figura, chave, descricao):
    st.plotly_chart(
        figura,
        theme=None,
        width="stretch",
        key=chave,
        config={"displayModeBar": False, "scrollZoom": False},
        alt=descricao,
    )


def sintese_base(dados):
    resumo = resumir_faixas(dados).reindex([FAIXAS[0], FAIXAS[-1]])
    if resumo["mediana"].isna().any():
        return
    primeira, ultima = resumo["mediana"].map(lambda nota: numero_br(nota, 1))
    estudantes = resumo.loc[FAIXAS[0], "estudantes"]
    percentual = numero_br(estudantes / len(dados) * 100, 1)
    st.html(f"""
        <section class="sintese-base" aria-labelledby="sintese-titulo">
            <h3 id="sintese-titulo">O que os dados mostram</h3>
            <p>A nota mediana é <strong>{primeira}</strong> entre quem estuda menos de 2 h/dia e
            <strong>{ultima}</strong> entre quem estuda 4 h/dia ou mais.</p>
            <p><strong>Uso pedagógico.</strong> A coordenação pode começar por conversas sobre rotina de
            estudo com os {numero_br(estudantes)} estudantes da primeira faixa ({percentual}% da base)
            e oferecer apoio para organizar o tempo de estudo.</p>
        </section>
    """)


def mostrar_grupos(dados):
    genero = resumir_grupo(dados, "gender")
    saude = resumir_grupo(dados, "mental_health_rating")
    rotulos = {"Female": "Feminino", "Male": "Masculino", "Other": "Outro"}
    titulo_painel(
        "Notas por gênero e saúde mental",
        "Cada tabela mostra o número de estudantes e a nota mediana de cada grupo.",
    )
    with st.container(key="grupos"):
        coluna_genero, coluna_saude = st.columns(2)
        with coluna_genero:
            st.markdown("**Gênero registrado**")
            st.table(
                pd.DataFrame({
                    "Gênero": genero.index.map(lambda item: rotulos.get(item, item)),
                    "Alunos": genero["estudantes"].map(numero_br).to_numpy(),
                    "Mediana": genero["mediana"].map(lambda nota: numero_br(nota, 2)).to_numpy(),
                }),
                hide_index=True,
            )
            if len(genero) > 1:
                amplitude = genero["mediana"].max() - genero["mediana"].min()
                st.caption(f"A diferença entre a maior e a menor mediana foi de {numero_br(amplitude, 1)} pontos.")
        with coluna_saude:
            st.markdown("**Avaliação de saúde mental**")
            st.table(
                pd.DataFrame({
                    "Avaliação": saude.index,
                    "Alunos": saude["estudantes"].map(numero_br).to_numpy(),
                    "Mediana": saude["mediana"].map(lambda nota: numero_br(nota, 2)).to_numpy(),
                }),
                hide_index=True,
            )
            if len(saude) > 1:
                inicial, final = saude.index[[0, -1]]
                inicial_mediana, final_mediana = saude["mediana"].iloc[[0, -1]].map(
                    lambda nota: numero_br(nota, 2)
                )
                st.caption(
                    f"A mediana foi de {inicial_mediana} na avaliação {inicial} "
                    f"e {final_mediana} na avaliação {final}."
                )


def evidencias(dados):
    correlacoes = matriz_correlacao(dados)["exam_score"].drop("exam_score")
    comparacao = comparar_trabalho(dados)
    diagnostico = diagnosticar_dados(dados)

    with st.container(key="evidencias", border=True, gap="small"):
        st.html(f"""
            <h2 class="titulo-evidencias">Evidências na base completa</h2>
            <p class="descricao-painel">Os gráficos e as conclusões desta seção usam os
            {numero_br(len(dados))} estudantes da base.</p>
        """)
        sintese_base(dados)
        horas, habitos, trabalho, grupos, qualidade = st.tabs(
            ["Horas e notas", "Correlações", "Trabalho e estudo", "Gênero e saúde mental", "Qualidade dos dados"]
        )

        with horas:
            titulo_painel("Horas de estudo e nota na prova", "Cada ponto representa um estudante.")
            grafico(
                dispersao_estudo(dados),
                "dispersao",
                "Gráfico de dispersão das horas diárias de estudo e das notas individuais.",
            )
            estudo = numero_br(correlacoes["study_hours_per_day"], 3)
            st.markdown(
                f"**Mais horas de estudo acompanham notas mais altas.** A correlação de Pearson "
                f"foi de **{estudo}**. Ainda há variação nas notas entre estudantes com tempos de estudo semelhantes."
            )

        with habitos:
            titulo_painel(
                "Ranking de correlações com a nota",
                "Um valor positivo indica que valores mais altos da variável costumam aparecer com notas mais altas. "
                "Um valor negativo indica o padrão oposto. Quanto mais longe de zero, mais forte é a associação linear.",
            )
            grafico(
                mapa_correlacoes(correlacoes, ROTULOS),
                "correlacoes",
                "Mapa de calor com o coeficiente de Pearson entre cada variável e a nota.",
            )
            saude = numero_br(correlacoes["mental_health_rating"], 3)
            netflix = numero_br(correlacoes["netflix_hours"], 3)
            redes = numero_br(correlacoes["social_media_hours"], 3)
            st.markdown(
                f"**Saúde mental teve a segunda maior associação positiva ({saude}).** "
                f"Netflix ({netflix}) e redes sociais ({redes}) tiveram associações negativas fracas."
            )

        with trabalho:
            titulo_painel(
                "Nota mediana por faixa e trabalho",
                "Comparação entre estudantes com e sem trabalho de meio período, dentro de cada faixa.",
            )
            grafico(
                comparacao_trabalho(comparacao, FAIXAS),
                "comparacao",
                "As linhas comparam as notas medianas dos dois grupos de trabalho nas três faixas de estudo.",
            )
            medianas = (
                comparacao.pivot(index="faixa_estudo", columns="part_time_job", values="mediana")
                .reindex(columns=["Yes", "No"])
                .dropna()
            )
            if not medianas.empty:
                diferencas = medianas["Yes"] - medianas["No"]
                faixa = diferencas.abs().idxmax()
                maior = numero_br(diferencas.abs().loc[faixa], 2)
                if len(medianas) > 1 and (medianas.diff().iloc[1:] > 0).all().all():
                    st.markdown("**Em ambos os grupos, a mediana sobe nas faixas com mais horas de estudo.**")
                sentido = (
                    " O grupo com maior mediana muda de uma faixa para outra."
                    if diferencas.min() < 0 < diferencas.max() else ""
                )
                com_trabalho = numero_br(medianas.loc[faixa, "Yes"], 2)
                sem_trabalho = numero_br(medianas.loc[faixa, "No"], 2)
                st.markdown(
                    f"Nas comparações dentro de cada faixa, a maior diferença foi de **{maior} pontos** "
                    f"em **{faixa}** ({com_trabalho} com trabalho e {sem_trabalho} sem trabalho).{sentido}"
                )
            menor_grupo = comparacao.loc[
                comparacao["faixa_estudo"].eq(FAIXAS[0]) & comparacao["part_time_job"].eq("Yes"),
                "estudantes",
            ].sum()
            if menor_grupo:
                st.caption(
                    f"Na faixa de menos de 2 h/dia, o grupo com trabalho tem {numero_br(menor_grupo)} estudantes."
                )

        with grupos:
            mostrar_grupos(dados)

        with qualidade:
            titulo_painel("Diagnóstico do CSV", "Os totais abaixo se referem às colunas de origem.")
            st.markdown(f"""
| Verificação | Resultado |
| --- | ---: |
| Linhas / colunas de origem | {numero_br(diagnostico["linhas"])} / {numero_br(diagnostico["colunas"])} |
| IDs distintos | {numero_br(diagnostico["ids_distintos"])} |
| Linhas duplicadas | {numero_br(diagnostico["duplicadas"])} |
| Células vazias | {numero_br(diagnostico["celulas_vazias"])} |
| Registros com o valor literal `None` na escolaridade dos pais | {numero_br(diagnostico["valores_none"])} |
""")
            st.markdown(
                "O valor literal `None` foi preservado como veio no CSV. A variável derivada "
                "`faixa_estudo` mantém os cortes da análise exploratória, com 2 h e 4 h incluídas "
                "nas faixas que começam nesses valores."
            )


def analise_filtrada(dados):
    st.html("""
        <h2 class="titulo-evidencias">Análise por recorte</h2>
        <p class="descricao-painel">O filtro de trabalho se aplica aos indicadores, ao gráfico e à tabela deste bloco.</p>
    """)
    with st.container(key="filtro", border=True, horizontal=True, vertical_alignment="center", gap="medium"):
        st.html('<p class="filtro-rotulo">Trabalho de meio período</p>', width="content")
        recorte = st.segmented_control(
            "Trabalho de meio período",
            list(FILTROS_TRABALHO),
            default="Todos",
            key="recorte_trabalho",
            label_visibility="collapsed",
        ) or "Todos"

    selecionados = filtrar_trabalho(dados, recorte)
    if selecionados.empty:
        st.info("Este recorte não tem estudantes na base.")
        return

    resumo = resumir_faixas(selecionados)
    contexto = f"{recorte} · {numero_br(len(selecionados))} estudantes"
    menos_de_duas_horas = selecionados["faixa_estudo"].eq(FAIXAS[0]).sum()
    percentual = 100 * menos_de_duas_horas / len(selecionados)
    nota = numero_br(selecionados["exam_score"].median(), 1)
    indicadores = [
        cartao("Estudantes", numero_br(len(selecionados)), "Total no recorte selecionado", "alunos"),
        cartao(
            "Estudam menos de 2 h/dia",
            f"{numero_br(percentual, 1)}%",
            f"{numero_br(menos_de_duas_horas)} estudantes no recorte",
            "livro",
        ),
        cartao("Nota mediana", nota, f"Metade dos estudantes tirou até {nota}", "nota"),
    ]
    st.html(f'<section class="indicadores" aria-label="Indicadores do recorte">{"".join(indicadores)}</section>')

    with st.container(key="visao", gap="small"):
        esquerda, direita = st.columns([1.46, 1], gap="small")
        with esquerda, st.container(key="distribuicao", border=True, gap="small"):
            st.html(f"""
                <h3 class="titulo-painel">
                    Distribuição das notas <span class="contexto-recorte">{contexto}</span>
                </h3>
            """)
            grafico(
                boxplot_notas(selecionados, FAIXAS, resumo),
                "boxplot",
                "Boxplot das notas no recorte selecionado, agrupadas nas três faixas de estudo.",
            )
            st.html("""
                <dl class="legenda-boxplot" aria-label="Como ler a distribuição das notas">
                    <div>
                        <dt><span class="simbolo-caixa" aria-hidden="true"></span>Caixa</dt>
                        <dd>Metade central das notas (P25 a P75).</dd>
                    </div>
                    <div>
                        <dt><span class="simbolo-mediana" aria-hidden="true"></span>Linha central</dt>
                        <dd>Mediana, o valor do meio das notas ordenadas.</dd>
                    </div>
                    <div>
                        <dt><span class="simbolo-bigodes" aria-hidden="true"></span>Bigodes</dt>
                        <dd>Vão até a menor e a maior nota dentro do limite de 1,5× a altura da caixa além das bordas.</dd>
                    </div>
                    <div>
                        <dt><span class="simbolo-ponto" aria-hidden="true"></span>Pontos isolados</dt>
                        <dd>Notas atípicas, fora dos bigodes.</dd>
                    </div>
                </dl>
            """)
        with direita, st.container(key="resumo", border=True, gap="small"):
            st.html(f"""
                <h3 class="titulo-painel">
                    Resumo por faixa <span class="contexto-recorte">{contexto}</span>
                </h3>
            """)
            st.html(tabela_faixas(resumo))


def main():
    st.set_page_config(page_title="Painel Pedagógico", layout="wide")
    st.html(ASSETS / "painel.css")

    try:
        dados = carregar_dados()
    except FileNotFoundError:
        st.error(f"O painel precisa do arquivo {CSV.name} na raiz do projeto.")
        st.stop()

    imagem = b64encode((ASSETS / "estudo.webp").read_bytes()).decode("ascii")
    st.html(f"""
        <header class="painel-hero">
            <div class="painel-hero-texto">
                <h1>Painel Pedagógico</h1>
                <p>Hábitos de estudo e desempenho na prova</p>
            </div>
            <img class="painel-hero-imagem" src="data:image/webp;base64,{imagem}" alt="">
        </header>
    """)

    with st.container(key="analise_recorte", border=True, gap="small"):
        analise_filtrada(dados)
    evidencias(dados)


if __name__ == "__main__":
    main()
