from base64 import b64encode
from pathlib import Path

import pandas as pd
import streamlit as st

from dados import (
    CSV,
    FAIXAS,
    FILTROS_SAUDE,
    ROTULOS,
    carregar_dados,
    comparar_trabalho,
    diagnosticar_dados,
    filtrar_saude,
    matriz_correlacao,
    resumir_faixas,
    resumir_grupo,
)
from graficos import (
    boxplot_notas,
    comparacao_trabalho,
    dispersao_estudo,
    intensidade_correlacao,
    medianas_saude_mental,
    ranking_correlacoes,
)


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


LIMITE_DIFERENCA_PEQUENA = 3  # pontos de nota mediana


def medianas_trabalho(comparacao):
    """Medianas por faixa (linhas) para quem trabalha (Yes) e quem não trabalha (No)."""
    return (
        comparacao.pivot(index="faixa_estudo", columns="part_time_job", values="mediana")
        .reindex(columns=["Yes", "No"])
        .dropna()
    )


def proporcao_simples(parte, total):
    """Converte uma proporção em "1 em cada N", mais fácil de ler que um percentual."""
    if not parte:
        return None
    return f"cerca de 1 em cada {round(total / parte)}"


def principais_achados(dados, correlacoes, comparacao):
    resumo = resumir_faixas(dados).reindex(FAIXAS)
    if resumo["mediana"].isna().any():
        return
    primeira = numero_br(resumo.loc[FAIXAS[0], "mediana"], 1)
    ultima = numero_br(resumo.loc[FAIXAS[-1], "mediana"], 1)
    estudantes = int(resumo.loc[FAIXAS[0], "estudantes"])
    proporcao = proporcao_simples(estudantes, len(dados))
    estudo = correlacoes["study_hours_per_day"]
    saude = correlacoes["mental_health_rating"]

    itens = [
        f"<li><strong>Tempo de estudo é o hábito mais ligado à nota</strong> (relação "
        f"{intensidade_correlacao(estudo)}). A nota mediana vai de <strong>{primeira}</strong>, entre quem "
        f"estuda menos de 2 h/dia, a <strong>{ultima}</strong>, entre quem estuda 4 h/dia ou mais.</li>",
        f"<li><strong>Saúde mental vem em segundo</strong> (relação {intensidade_correlacao(saude)}): "
        f"quem se avalia melhor tende a ter notas mais altas.</li>",
    ]
    medianas = medianas_trabalho(comparacao)
    if not medianas.empty:
        maior = (medianas["Yes"] - medianas["No"]).abs().max()
        if maior < LIMITE_DIFERENCA_PEQUENA:
            itens.append(
                "<li><strong>Trabalhar meio período não aparece ligado a notas diferentes</strong> "
                "quando se compara quem estuda o mesmo tempo.</li>"
            )

    criticos = filtrar_saude(dados, "Baixa (1 a 3)")
    criticos = criticos.loc[criticos["faixa_estudo"].eq(FAIXAS[0]), "exam_score"]
    grupo_critico = (
        f" Entre eles, os {numero_br(len(criticos))} com saúde mental baixa (1 a 3) têm a menor nota mediana "
        f"({numero_br(criticos.median(), 1)}) e podem precisar também de apoio emocional."
        if len(criticos) else ""
    )

    st.html(f"""
        <details class="sintese-base" open>
            <summary><h2 id="sintese-titulo">O que os dados mostram</h2></summary>
            <ul>{''.join(itens)}</ul>
            <p class="sintese-acao"><strong>Por onde começar.</strong> {numero_br(estudantes)} estudantes
            ({proporcao}) estudam menos de 2 h/dia. Conversas sobre rotina e apoio para organizar o tempo
            de estudo podem priorizar esse grupo.{grupo_critico}</p>
            <p class="sintese-limite">O painel ajuda a dimensionar e priorizar grupos; ele não identifica
            estudantes. As relações descrevem esta base e não provam causa e efeito.</p>
        </details>
    """)


def tabela_simples(rotulo, colunas, linhas):
    cabecalho = "".join(f'<th scope="col">{coluna}</th>' for coluna in colunas)
    corpo = "".join(
        f'<tr><th scope="row">{linha[0]}</th>{"".join(f"<td>{celula}</td>" for celula in linha[1:])}</tr>'
        for linha in linhas
    )
    return f"""
        <div class="tabela">
            <table aria-label="{rotulo}">
                <thead><tr>{cabecalho}</tr></thead>
                <tbody>{corpo}</tbody>
            </table>
        </div>
    """


def mostrar_grupos(dados):
    genero = resumir_grupo(dados, "gender")
    saude = resumir_grupo(dados, "mental_health_rating")
    rotulos = {"Female": "Feminino", "Male": "Masculino", "Other": "Outro"}

    titulo_painel(
        "Saúde mental e nota",
        "Autoavaliação de saúde mental de 1 (pior) a 10 (melhor). Cada barra mostra a nota mediana do nível.",
    )
    if len(saude) > 1:
        inicial, final = saude.index[[0, -1]]
        inicial_mediana, final_mediana = saude["mediana"].iloc[[0, -1]].map(lambda nota: numero_br(nota, 1))
        descricao = (
            f"A nota mediana sobe de {inicial_mediana}, na avaliação {inicial}, "
            f"para {final_mediana}, na avaliação {final}."
        )
    else:
        descricao = "Nota mediana por nível de autoavaliação de saúde mental."
    grafico(medianas_saude_mental(saude), "saude_mental", f"Gráfico de barras. {descricao}")
    st.markdown(f"**{descricao}** Cada nível reúne cerca de 100 estudantes.")
    st.caption(
        "A base não documenta o sentido da escala. Adotamos 10 = melhor, a convenção usual "
        "para autoavaliações e coerente com a relação positiva com a nota."
    )

    st.html('<h3 class="titulo-painel subtitulo-grupo">Gênero e nota</h3>')
    st.html(tabela_simples(
        "Nota mediana por gênero registrado",
        ["Gênero registrado", "Alunos", "Mediana"],
        [
            [rotulos.get(item, item), numero_br(linha["estudantes"]), numero_br(linha["mediana"], 1)]
            for item, linha in genero.iterrows()
        ],
    ))
    if len(genero) > 1:
        amplitude = genero["mediana"].max() - genero["mediana"].min()
        st.markdown(
            f"**As notas são praticamente iguais entre os gêneros** (diferença máxima de "
            f"{numero_br(amplitude, 1)} ponto entre as medianas)."
        )


def evidencias(dados, correlacoes, comparacao):
    diagnostico = diagnosticar_dados(dados)

    with st.container(key="evidencias", border=True, gap="small"):
        st.html(f"""
            <h2 class="titulo-evidencias">Evidências na base completa</h2>
            <p class="descricao-painel">Os gráficos e as conclusões desta seção usam os
            {numero_br(len(dados))} estudantes da base, sem o filtro de saúde mental.</p>
        """)
        horas, habitos, trabalho, grupos, qualidade = st.tabs(
            ["Horas e notas", "Hábitos e nota", "Trabalho e estudo", "Saúde mental e gênero", "Sobre os dados"]
        )

        with horas:
            titulo_painel(
                "Horas de estudo e nota na prova",
                "Cada ponto representa um estudante. As linhas tracejadas marcam os cortes de 2 h e 4 h das faixas.",
            )
            grafico(
                dispersao_estudo(dados),
                "dispersao",
                "Gráfico de dispersão: quanto mais horas de estudo por dia, mais altas tendem a ser as notas.",
            )
            estudo = correlacoes["study_hours_per_day"]
            st.markdown(
                f"**Mais horas de estudo acompanham notas mais altas: uma relação "
                f"{intensidade_correlacao(estudo)}** (correlação de Pearson de {numero_br(estudo, 2)}). "
                "Ainda assim, estudantes com o mesmo tempo de estudo têm notas diferentes, "
                "então o tempo de estudo não explica tudo."
            )

        with habitos:
            titulo_painel(
                "Quais hábitos andam junto com a nota",
                "Barras para a direita: quanto mais desse hábito, maior a nota costuma ser. "
                "Para a esquerda: maior o hábito, menor a nota. Quanto mais longa a barra, mais forte a relação.",
            )
            grafico(
                ranking_correlacoes(correlacoes, ROTULOS),
                "correlacoes",
                "Barras com a correlação de cada hábito com a nota. Estudo tem relação forte e positiva; "
                "saúde mental, moderada; os demais hábitos, fraca ou muito fraca.",
            )
            negativas = correlacoes[correlacoes < 0].sort_values()
            nomes_negativas = [
                ROTULOS[nome] if ROTULOS[nome] == "Netflix" else ROTULOS[nome].lower() for nome in negativas.index
            ]
            texto_negativas = " e ".join(nomes_negativas)
            st.markdown(
                "**Estudo se destaca muito à frente dos demais hábitos.** "
                + (f"Tempo em {texto_negativas} tem relação negativa, mas fraca. " if texto_negativas else "")
                + "Sono, exercício e presença aparecem com relações fracas ou muito fracas."
            )

        with trabalho:
            titulo_painel(
                "Trabalho de meio período e nota",
                "Nota mediana de quem trabalha e de quem não trabalha, comparando estudantes com o mesmo tempo de estudo.",
            )
            medianas = medianas_trabalho(comparacao)
            if not medianas.empty:
                diferencas = medianas["Yes"] - medianas["No"]
                faixa = diferencas.abs().idxmax()
                maior = diferencas.abs().loc[faixa]
                if maior < LIMITE_DIFERENCA_PEQUENA:
                    st.html(
                        '<p class="destaque">Com o mesmo tempo de estudo, quem trabalha e quem não trabalha '
                        "tem notas praticamente iguais.</p>"
                    )
            grafico(
                comparacao_trabalho(comparacao, FAIXAS),
                "comparacao",
                "As linhas de quem trabalha e de quem não trabalha quase se sobrepõem nas três faixas de estudo.",
            )
            if not medianas.empty:
                mediana_geral = dados.groupby("part_time_job")["exam_score"].median().map(
                    lambda nota: numero_br(nota, 1)
                )
                # Arredonda antes de subtrair para o texto bater com os valores exibidos.
                com, sem = medianas.loc[faixa, ["Yes", "No"]].round(1)
                com_trabalho, sem_trabalho = numero_br(com, 1), numero_br(sem, 1)
                st.markdown(
                    f"A maior diferença entre os grupos foi de {numero_br(abs(com - sem), 1)} pontos, na faixa "
                    f"**{faixa}** ({com_trabalho} com trabalho e {sem_trabalho} sem trabalho)"
                    + (", e o grupo à frente muda de uma faixa para outra." if diferencas.min() < 0 < diferencas.max() else ".")
                    + f" Na base toda, a nota mediana é {mediana_geral['Yes']} para quem trabalha e "
                    f"{mediana_geral['No']} para quem não trabalha, também uma diferença pequena. "
                    "Testes estatísticos não indicam que essas diferenças vão além do acaso."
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
            titulo_painel("Sobre os dados", "De onde vêm os números do painel e o que vale saber antes de usá-los.")
            no_teto = int(dados["exam_score"].eq(100).sum())
            st.html(tabela_simples(
                "Verificações da base",
                ["Verificação", "Resultado"],
                [
                    ["Estudantes na base", numero_br(diagnostico["linhas"])],
                    ["Informações por estudante", numero_br(diagnostico["colunas"])],
                    ["Estudantes repetidos", numero_br(diagnostico["duplicadas"])],
                    ["Campos em branco", numero_br(diagnostico["celulas_vazias"])],
                    ["Escolaridade dos pais registrada como “None”", numero_br(diagnostico["valores_none"])],
                    ["Estudantes com a nota máxima (100)", numero_br(no_teto)],
                ],
            ))
            st.markdown(
                "- A base está completa: cada estudante aparece uma vez e não há campos em branco.\n"
                "- Na escolaridade dos pais, “None” foi mantido como veio. Pode significar “sem escolaridade” "
                "ou “não informado”; a fonte não esclarece, e essa variável não entra nas conclusões.\n"
                f"- {numero_br(no_teto)} estudantes tiraram 100. Como a prova não vai além disso, "
                "não dá para diferenciar o desempenho no topo da escala.\n"
                "- As faixas de estudo são: menos de 2 h, de 2 h a menos de 4 h e 4 h ou mais. "
                "Quem estuda exatamente 2 h ou 4 h entra na faixa que começa nesse valor."
            )


def analise_filtrada(dados):
    st.html("""
        <h2 class="titulo-evidencias">Análise por saúde mental</h2>
        <p class="descricao-painel">Escolha um nível de autoavaliação de saúde mental (1 = pior, 10 = melhor).
        O filtro se aplica aos indicadores, ao gráfico e à tabela deste bloco. Compare a mesma faixa de estudo
        entre os níveis para ver quanto a saúde mental acompanha a nota.</p>
    """)
    with st.container(key="filtro", border=True, horizontal=True, vertical_alignment="center", gap="medium"):
        st.html('<p class="filtro-rotulo">Saúde mental</p>', width="content")
        recorte = st.segmented_control(
            "Saúde mental",
            list(FILTROS_SAUDE),
            default="Todos",
            key="recorte_saude",
            label_visibility="collapsed",
        ) or "Todos"

    selecionados = filtrar_saude(dados, recorte)
    if selecionados.empty:
        st.info("Este recorte não tem estudantes na base.")
        return

    resumo = resumir_faixas(selecionados)
    nome_recorte = "Todos os níveis" if recorte == "Todos" else f"Saúde mental {recorte[0].lower()}{recorte[1:]}"
    contexto = f"{nome_recorte} · {numero_br(len(selecionados))} estudantes"
    menos_de_duas_horas = selecionados["faixa_estudo"].eq(FAIXAS[0]).sum()
    percentual = 100 * menos_de_duas_horas / len(selecionados)
    nota = numero_br(selecionados["exam_score"].median(), 1)
    indicadores = [
        cartao("Estudantes", numero_br(len(selecionados)), "Total no recorte selecionado", "alunos"),
        cartao(
            "Estudam menos de 2 h/dia",
            f"{numero_br(percentual, 1)}%",
            f"{numero_br(menos_de_duas_horas)} estudantes, "
            f"{proporcao_simples(menos_de_duas_horas, len(selecionados)) or 'nenhum'}",
            "livro",
        ),
        cartao("Nota mediana", nota, f"Escala de 0 a 100. Metade dos estudantes tirou até {nota}", "nota"),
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

    correlacoes = matriz_correlacao(dados)["exam_score"].drop("exam_score")
    comparacao = comparar_trabalho(dados)
    principais_achados(dados, correlacoes, comparacao)

    with st.container(key="analise_recorte", border=True, gap="small"):
        analise_filtrada(dados)
    evidencias(dados, correlacoes, comparacao)


if __name__ == "__main__":
    main()
