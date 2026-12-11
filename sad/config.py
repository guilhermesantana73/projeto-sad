"""Leitura do config.toml e caminhos do projeto."""

import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_CONFIG = RAIZ / "config.toml"
PASTA_DADOS = RAIZ / "dados"
BANCO = PASTA_DADOS / "sad.db"
PASTA_PUBLICADO = RAIZ / "publicado"

# Sem banco local, mas com dados exportados: é o dashboard publicado na nuvem
# (só leitura, sem coleta).
MODO_PUBLICADO = not BANCO.exists() and (PASTA_PUBLICADO / "itens.csv").exists()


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
