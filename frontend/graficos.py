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
    """Mostra a distribuição das notas com os mesmos quartis da EDA."""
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
    """Mostra a nota de cada estudante e suas horas diárias de estudo."""
    figura = _figura(353)
    figura.add_trace(
        go.Scatter(
            x=dados["study_hours_per_day"],
            y=dados["exam_score"],
            mode="markers",
            marker=dict(color=VIOLETA, size=7, opacity=0.34, line_width=0),
            hovertemplate="Estudo: %{x:.1f} h/dia<br>Nota: %{y:.1f}<extra></extra>",
        )
    )
    figura.update_xaxes(title_text="Horas de estudo por dia", rangemode="tozero")
    _eixo_nota(figura, "Nota na prova")
    return figura


def mapa_correlacoes(correlacoes: pd.Series, nomes: Mapping[str, str]) -> go.Figure:
    """Mostra o sinal e a magnitude da correlação de cada variável com a nota."""
    valores = correlacoes.sort_values(ascending=False)
    rotulos = [nomes.get(variavel, variavel) for variavel in valores.index]
    textos = [
        f"{valor:+.3f}".replace(".", ",").replace("-", "−") if pd.notna(valor) else "—"
        for valor in valores
    ]
    figura = _figura(374)
    figura.add_trace(
        go.Heatmap(
            x=["Nota"],
            y=rotulos,
            z=[[valor if pd.notna(valor) else None] for valor in valores],
            text=[[texto] for texto in textos],
            zmin=-1,
            zmax=1,
            ygap=5,
            colorscale=[
                [0, "#943f50"],
                [0.35, "#f1b9c3"],
                [0.5, "#f4f2f8"],
                [0.68, "#ddd2fb"],
                [1, "#5032ad"],
            ],
            colorbar=dict(
                orientation="h",
                x=0.5,
                y=-0.16,
                yanchor="bottom",
                thickness=8,
                len=0.95,
                outlinewidth=0,
                tickvals=[-1, 0, 1],
                ticktext=["−1", "0", "+1"],
            ),
            hovertemplate="<b>%{y}</b><br>Pearson: %{text}<extra></extra>",
        )
    )
    for rotulo, valor, texto in zip(rotulos, valores, textos):
        fundo_escuro = pd.notna(valor) and abs(valor) >= 0.75
        figura.add_annotation(
            x="Nota",
            y=rotulo,
            text=f"<b>{texto}</b>",
            font=dict(color="#ffffff" if fundo_escuro else TEXTO),
            showarrow=False,
        )
    figura.update_layout(margin=dict(l=4, r=12, t=4, b=50))
    figura.update_xaxes(type="category", showticklabels=False)
    figura.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=rotulos,
        autorange="reversed",
        showgrid=False,
    )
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
