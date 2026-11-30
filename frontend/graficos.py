from collections.abc import Iterable, Mapping

import pandas as pd
import plotly.graph_objects as go


TEXTO = "#17263e"
TEXTO_SECUNDARIO = "#52637b"
VIOLETA = "#7555db"
VERDE = "#008778"
GRADE = "#e9edf5"
FONTE = "Inter, system-ui, sans-serif"


def _figura(altura: int) -> go.Figure:
    figura = go.Figure()
    figura.update_layout(
        template="none",
        height=altura,
        margin=dict(l=4, r=12, t=10, b=4),
        font=dict(family=FONTE, size=12, color=TEXTO_SECUNDARIO),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=GRADE, font_color=TEXTO),
        separators=",.",
        showlegend=False,
    )
    figura.update_xaxes(automargin=True, showgrid=False, zeroline=False, fixedrange=True)
    figura.update_yaxes(
        automargin=True, gridcolor=GRADE, showgrid=True, zeroline=False, fixedrange=True
    )
    return figura


def _eixo_faixas(figura: go.Figure, faixas: list[str], rotulos: list[str]) -> None:
    figura.update_xaxes(
        type="category",
        categoryorder="array",
        categoryarray=faixas,
        tickmode="array",
        tickvals=faixas,
        ticktext=rotulos,
        tickangle=0,
        tickfont_size=11,
        range=[-0.5, len(faixas) - 0.5],
    )


def _eixo_nota(figura: go.Figure, titulo: str) -> None:
    figura.update_yaxes(title_text=titulo, range=[-4, 104], tick0=0, dtick=20)


def _nota_formatada(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",")


def boxplot_notas(
    dados: pd.DataFrame, faixas: Iterable[str], resumo: pd.DataFrame
) -> go.Figure:
    """Mostra a distribuição das notas com os mesmos quartis de main.py."""
    faixas = list(faixas)
    figura = _figura(270)
    rotulos = []
    for faixa in faixas:
        notas = dados.loc[dados["faixa_estudo"].eq(faixa), "exam_score"].dropna()
        rotulo = faixa.replace("De 2 a menos", "De 2 a<br>menos")
        rotulos.append(f"{rotulo}<br>n = {len(notas)}")
        if notas.empty:
            continue

        quartis = resumo.loc[faixa, ["p25", "mediana", "p75"]]
        p25, mediana, p75 = quartis
        p25_texto, mediana_texto, p75_texto = quartis.round(1).map(_nota_formatada)
        intervalo = 1.5 * (p75 - p25)
        dentro = notas[notas.between(p25 - intervalo, p75 + intervalo)]
        inferior, superior = dentro.min(), dentro.max()
        figura.add_trace(
            go.Box(
                name=faixa,
                x=[faixa],
                y=[notas.tolist()],
                q1=[p25],
                median=[mediana],
                q3=[p75],
                lowerfence=[inferior],
                upperfence=[superior],
                width=0.44,
                whiskerwidth=0.58,
                boxpoints="outliers",
                hoveron="points",
                hovertemplate="Nota atípica: %{y:.1f}<extra></extra>",
                line=dict(color=VIOLETA, width=2),
                fillcolor="#e8e0ff",
                marker=dict(color=VIOLETA, size=5, opacity=0.7),
            )
        )
        # O Plotly aceita modelos de hover nos pontos, mas usa rótulos fixos nas
        # caixas. A barra transparente oferece a leitura dos quartis em português.
        figura.add_trace(
            go.Bar(
                x=[faixa],
                y=[superior - inferior],
                base=[inferior],
                width=0.44,
                marker=dict(color="rgba(0,0,0,0)", line_width=0),
                hovertemplate=(
                    f"<b>{faixa}</b><br>Estudantes: {len(notas)}"
                    f"<br>P25: {p25_texto}"
                    f"<br>Mediana: {mediana_texto}"
                    f"<br>P75: {p75_texto}<extra></extra>"
                ),
            )
        )

    figura.update_layout(barmode="overlay")
    _eixo_faixas(figura, faixas, rotulos)
    _eixo_nota(figura, "Nota na prova")
    return figura


def dispersao_estudo(dados: pd.DataFrame) -> go.Figure:
    """Mostra a nota de cada estudante, com os cortes das faixas de estudo."""
    figura = _figura(373)
    horas = dados["study_hours_per_day"]
    notas = dados["exam_score"]
    limite = max(float(horas.max()), 4.5) + 0.3

    # Fundo das faixas: liga a nuvem de pontos aos cortes usados no boxplot e na tabela.
    faixas = [(-0.25, 2, "Menos de 2 h"), (2, 4, "2 a 4 h"), (4, limite, "4 h ou mais")]
    for indice, (inicio, fim, rotulo) in enumerate(faixas):
        if indice % 2 == 0:
            figura.add_vrect(x0=inicio, x1=fim, fillcolor="#f3effd", line_width=0, layer="below")
        figura.add_annotation(
            x=(max(inicio, 0) + fim) / 2,
            y=1,
            yref="paper",
            yanchor="bottom",
            text=rotulo,
            showarrow=False,
            font=dict(size=11, color=TEXTO_SECUNDARIO),
        )
    for corte in (2, 4):
        figura.add_vline(x=corte, line=dict(color="#a691e5", width=1.2, dash="dash"))

    figura.add_trace(
        go.Scatter(
            x=horas,
            y=notas,
            mode="markers",
            marker=dict(color=VIOLETA, size=7, opacity=0.34, line_width=0),
            hovertemplate="Estudo: %{x:.1f} h/dia<br>Nota: %{y:.1f}<extra></extra>",
        )
    )

    no_teto = int(notas.eq(100).sum())
    if no_teto:
        figura.add_annotation(
            x=limite - 0.1,
            y=100,
            xanchor="right",
            yanchor="bottom",
            text=f"{no_teto} estudantes com a nota máxima (100)",
            showarrow=False,
            font=dict(size=11, color=TEXTO_SECUNDARIO),
        )

    figura.update_layout(margin=dict(l=4, r=12, t=26, b=4))
    figura.update_xaxes(title_text="Horas de estudo por dia", range=[-0.25, limite], dtick=1)
    _eixo_nota(figura, "Nota na prova")
    figura.update_yaxes(range=[-4, 108])
    return figura


def intensidade_correlacao(valor: float) -> str:
    """Traduz o coeficiente de Pearson para uma palavra de leitura rápida."""
    magnitude = abs(valor)
    if magnitude >= 0.7:
        return "forte"
    if magnitude >= 0.3:
        return "moderada"
    if magnitude >= 0.1:
        return "fraca"
    return "muito fraca"


def ranking_correlacoes(correlacoes: pd.Series, nomes: Mapping[str, str]) -> go.Figure:
    """Barras divergentes: o comprimento mostra a força e o lado mostra o sinal."""
    valores = correlacoes.dropna().sort_values(ascending=False)
    rotulos = [nomes.get(variavel, variavel) for variavel in valores.index]
    textos = [
        f"{valor:+.2f}".replace(".", ",").replace("-", "−") + f" · {intensidade_correlacao(valor)}"
        for valor in valores
    ]
    cores = [VIOLETA if valor >= 0 else "#b0475c" for valor in valores]
    figura = _figura(60 + 42 * len(valores))
    figura.add_trace(
        go.Bar(
            x=valores,
            y=rotulos,
            orientation="h",
            marker=dict(color=cores, line_width=0),
            customdata=textos,
            width=0.62,
            hovertemplate="<b>%{y}</b><br>%{customdata}<extra></extra>",
        )
    )
    # Os rótulos ficam sempre à direita do zero (ou da barra positiva) para não
    # colidirem com os nomes das variáveis em telas estreitas.
    for rotulo, valor, texto in zip(rotulos, valores, textos):
        figura.add_annotation(
            x=max(valor, 0) + 0.03,
            y=rotulo,
            xanchor="left",
            text=texto,
            showarrow=False,
            font=dict(size=12, color=TEXTO),
        )
    figura.add_vline(x=0, line=dict(color=TEXTO_SECUNDARIO, width=1))
    figura.update_layout(margin=dict(l=4, r=12, t=28, b=4))
    for x, texto, ancora in ((-0.02, "← notas mais baixas", "right"), (0.02, "notas mais altas →", "left")):
        figura.add_annotation(
            x=x, y=1, yref="paper", yanchor="bottom", xanchor=ancora, text=texto,
            showarrow=False, font=dict(size=11, color=TEXTO_SECUNDARIO),
        )
    figura.update_xaxes(
        range=[-0.5, 1.55],
        tickvals=[-0.5, 0, 0.5, 1],
        ticktext=["−0,5", "0", "+0,5", "+1"],
        showgrid=True,
        gridcolor=GRADE,
    )
    figura.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=rotulos,
        autorange="reversed",
        showgrid=False,
    )
    return figura


def medianas_saude_mental(resumo: pd.DataFrame) -> go.Figure:
    """Nota mediana em cada nível da autoavaliação de saúde mental."""
    figura = _figura(300)
    niveis = [str(nivel) for nivel in resumo.index]
    textos = [_nota_formatada(valor) for valor in resumo["mediana"].round(1)]
    figura.add_trace(
        go.Bar(
            x=niveis,
            y=resumo["mediana"],
            customdata=resumo["estudantes"],
            text=textos,
            textposition="outside",
            cliponaxis=False,
            textfont=dict(size=11, color=TEXTO),
            marker=dict(color=VIOLETA, opacity=0.85, line_width=0),
            hovertemplate=(
                "Avaliação %{x}<br>Nota mediana: %{text}"
                "<br>Estudantes: %{customdata:.0f}<extra></extra>"
            ),
        )
    )
    figura.update_xaxes(
        type="category",
        title_text="Saúde mental (1 = pior, 10 = melhor)",
    )
    _eixo_nota(figura, "Nota mediana")
    return figura


def comparacao_trabalho(comparacao: pd.DataFrame, faixas: Iterable[str]) -> go.Figure:
    """Compara as medianas das faixas nos dois grupos de trabalho de meio período."""
    faixas = list(faixas)
    figura = _figura(350)
    grupos = [
        ("Yes", "Com trabalho", VIOLETA, "circle", "solid"),
        ("No", "Sem trabalho", VERDE, "diamond-open", "dash"),
    ]
    for categoria, rotulo, cor, simbolo, traco in grupos:
        grupo = comparacao.loc[comparacao["part_time_job"].eq(categoria)]
        resumo = grupo.set_index("faixa_estudo").reindex(faixas)
        figura.add_trace(
            go.Scatter(
                x=faixas,
                y=resumo["mediana"],
                customdata=resumo["estudantes"],
                name=rotulo,
                mode="lines+markers",
                line=dict(color=cor, dash=traco, width=2.5),
                marker=dict(color=cor, symbol=simbolo, size=10),
                hovertemplate=(
                    f"<b>{rotulo}</b><br>Mediana: %{{y:.2f}}"
                    "<br>Estudantes: %{customdata:.0f}<extra></extra>"
                ),
            )
        )

    figura.update_layout(
        showlegend=True,
        legend=dict(orientation="h", x=0.5, xanchor="center", y=1.06, yanchor="bottom"),
        hovermode="x unified",
        margin=dict(l=4, r=12, t=34, b=4),
    )
    rotulos = [faixa.replace("De 2 a menos", "De 2 a<br>menos") for faixa in faixas]
    _eixo_faixas(figura, faixas, rotulos)
    _eixo_nota(figura, "Nota mediana")
    return figura
