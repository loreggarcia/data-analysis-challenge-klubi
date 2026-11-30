from pathlib import Path

import pandas as pd


CSV = Path(__file__).resolve().parents[1] / "habitos_e_desempenho_estudantil.csv"
FAIXAS = ["Menos de 2 h", "De 2 a menos de 4 h", "4 h ou mais"]
FILTROS_TRABALHO = {"Todos": None, "Com trabalho": "Yes", "Sem trabalho": "No"}
# Agrupamento da autoavaliação de saúde mental (1 a 10) definido para o painel;
# não vem da fonte. Os limites são inclusivos.
FILTROS_SAUDE = {"Todos": None, "Baixa (1 a 3)": (1, 3), "Média (4 a 7)": (4, 7), "Alta (8 a 10)": (8, 10)}

VARIAVEIS = [
    "study_hours_per_day",
    "social_media_hours",
    "netflix_hours",
    "attendance_percentage",
    "sleep_hours",
    "exercise_frequency",
    "mental_health_rating",
]
ROTULOS = {
    "study_hours_per_day": "Estudo",
    "social_media_hours": "Redes sociais",
    "netflix_hours": "Netflix",
    "attendance_percentage": "Presença",
    "sleep_hours": "Sono",
    "exercise_frequency": "Exercício",
    "mental_health_rating": "Saúde mental",
    "exam_score": "Nota",
}


def carregar_dados(caminho: str | Path = CSV) -> pd.DataFrame:
    dados = pd.read_csv(caminho, keep_default_na=False)
    return dados.assign(
        faixa_estudo=pd.cut(
            dados["study_hours_per_day"],
            bins=[0, 2, 4, float("inf")],
            labels=FAIXAS,
            right=False,
        )
    )


def filtrar_trabalho(dados: pd.DataFrame, recorte: str) -> pd.DataFrame:
    trabalho = FILTROS_TRABALHO[recorte]
    if trabalho is None:
        return dados
    return dados.loc[dados["part_time_job"].eq(trabalho)]


def filtrar_saude(dados: pd.DataFrame, recorte: str) -> pd.DataFrame:
    limites = FILTROS_SAUDE[recorte]
    if limites is None:
        return dados
    return dados.loc[dados["mental_health_rating"].between(*limites)]


def resumir_grupo(dados: pd.DataFrame, coluna: str) -> pd.DataFrame:
    return dados.groupby(coluna, observed=True)["exam_score"].agg(
        estudantes="count",
        p25=lambda notas: notas.quantile(0.25),
        mediana="median",
        p75=lambda notas: notas.quantile(0.75),
    )


def resumir_faixas(dados: pd.DataFrame) -> pd.DataFrame:
    return resumir_grupo(dados, "faixa_estudo")


def comparar_trabalho(dados: pd.DataFrame) -> pd.DataFrame:
    return (
        dados.groupby(["faixa_estudo", "part_time_job"], observed=True)["exam_score"]
        .agg(estudantes="count", mediana="median")
        .reset_index()
    )


def matriz_correlacao(dados: pd.DataFrame) -> pd.DataFrame:
    return dados[VARIAVEIS + ["exam_score"]].corr(method="pearson")


def diagnosticar_dados(dados: pd.DataFrame) -> dict[str, int]:
    origem = dados.drop(columns="faixa_estudo", errors="ignore")
    return {
        "linhas": len(origem),
        "colunas": len(origem.columns),
        "ids_distintos": int(origem["student_id"].nunique()),
        "duplicadas": int(origem.duplicated().sum()),
        "celulas_vazias": int(origem.eq("").sum().sum()),
        "valores_none": int(origem["parental_education_level"].eq("None").sum()),
    }
