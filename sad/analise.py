"""Classificação por palavras-chave e cálculo do score de popularidade."""

import re
import unicodedata

import pandas as pd


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos, hífens viram espaço."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().replace("-", " ")


def compilar_categorias(categorias: dict[str, list[str]]) -> dict[str, re.Pattern]:
    """Uma regex por categoria; cada palavra-chave casa como palavra inteira, com plural simples."""
    padroes = {}
    for nome, palavras in categorias.items():
        termos = []
        for palavra in palavras:
            termo = re.escape(normalizar(palavra).strip()).replace(r"\ ", r"\s+")
            termos.append(rf"\b{termo}(?:s|es)?\b")
        if termos:
            padroes[nome] = re.compile("|".join(termos))
    return padroes


def classificar(df: pd.DataFrame, categorias: dict[str, list[str]]) -> pd.DataFrame:
    """Retorna uma linha por (item, categoria). Itens sem categoria ficam com categoria = None."""
    padroes = compilar_categorias(categorias)
    textos = df["texto"].map(normalizar)
    df = df.copy()
    df["categorias"] = [
        [nome for nome, padrao in padroes.items() if padrao.search(t)] or [None] for t in textos
    ]
    return df.explode("categorias").rename(columns={"categorias": "categoria"})


def ranking(classificados: pd.DataFrame, pesos: dict, todas: list[str]) -> pd.DataFrame:
    """Menções, curtidas, respostas e score por categoria, do mais ao menos popular."""
    validos = classificados.dropna(subset=["categoria"])
    tabela = (
        validos.groupby("categoria")
        .agg(mencoes=("id", "count"), curtidas=("curtidas", "sum"), respostas=("respostas", "sum"))
        .reindex(todas, fill_value=0)
    )
    tabela["score"] = (
        pesos["mencao"] * tabela["mencoes"]
        + pesos["curtida"] * tabela["curtidas"]
        + pesos["resposta"] * tabela["respostas"]
    )
    total = tabela["score"].sum()
    tabela["participacao"] = tabela["score"] / total if total else 0.0
    return tabela.sort_values("score", ascending=False).reset_index(names="categoria")


def serie_semanal(classificados: pd.DataFrame, todas: list[str]) -> pd.DataFrame:
    """Menções por semana e por categoria (semanas sem menção ficam com zero)."""
    validos = classificados.dropna(subset=["categoria"])
    if validos.empty:
        return pd.DataFrame(columns=["semana", "categoria", "mencoes"])
    semanas = validos["data"].dt.tz_localize(None).dt.to_period("W-SUN").dt.start_time
    contagem = validos.assign(semana=semanas).groupby(["semana", "categoria"]).size()
    todas_semanas = pd.date_range(semanas.min(), semanas.max(), freq="W-MON")
    indice = pd.MultiIndex.from_product([todas_semanas, todas], names=["semana", "categoria"])
    return contagem.reindex(indice, fill_value=0).rename("mencoes").reset_index()
