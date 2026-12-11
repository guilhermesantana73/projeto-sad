"""Leitura do config.toml e caminhos do projeto."""

import os
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_CONFIG = RAIZ / "config.toml"
PASTA_DADOS = RAIZ / "dados"
BANCO = PASTA_DADOS / "sad.db"
PASTA_PUBLICADO = RAIZ / "publicado"


def _modo_publicado() -> bool:
    """Dashboard publicado: só leitura, lê publicado/ e não coleta.

    SAD_MODO=publicado ou SAD_MODO=local força o modo. Sem ela, o modo publicado vale
    no Streamlit Community Cloud (que roda o código em /mount/src/) ou quando não há
    banco local mas há dados exportados (ex.: um clone novo do repositório).
    """
    modo = os.environ.get("SAD_MODO")
    if modo:
        return modo == "publicado"
    if str(RAIZ).startswith("/mount/src/"):
        return True
    return not BANCO.exists() and (PASTA_PUBLICADO / "itens.csv").exists()


MODO_PUBLICADO = _modo_publicado()


def carregar_config() -> dict:
    with open(ARQUIVO_CONFIG, "rb") as f:
        config = tomllib.load(f)
    coleta = config.setdefault("coleta", {})
    coleta.setdefault("perfis", [])
    coleta.setdefault("hashtags", [])
    coleta.setdefault("dias", 90)
    coleta.setdefault("max_posts", 30)
    coleta.setdefault("max_comentarios", 50)
    pesos = config.setdefault("pesos", {})
    pesos.setdefault("mencao", 5)
    pesos.setdefault("curtida", 1)
    pesos.setdefault("resposta", 2)
    config.setdefault("categorias", {})
    return config
