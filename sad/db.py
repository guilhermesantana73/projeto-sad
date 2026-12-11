"""Armazenamento em SQLite dos posts e comentários coletados."""

import hashlib
import secrets
import sqlite3

import pandas as pd

from .config import BANCO, PASTA_DADOS, PASTA_PUBLICADO

ESQUEMA = """
CREATE TABLE IF NOT EXISTS itens (
    id          TEXT PRIMARY KEY,   -- "post:<shortcode>" ou "comentario:<id>"
    tipo        TEXT NOT NULL,      -- "post" ou "comentario"
    origem      TEXT NOT NULL,      -- "@perfil" ou "#hashtag" de onde veio
    texto       TEXT NOT NULL,
    curtidas    INTEGER NOT NULL DEFAULT 0,
    respostas   INTEGER NOT NULL DEFAULT 0,  -- comentários do post / respostas do comentário
    data        TEXT NOT NULL,      -- ISO 8601, UTC
    autor_hash  TEXT,               -- autor anonimizado
    url         TEXT,
    coletado_em TEXT NOT NULL,
    exemplo     INTEGER NOT NULL DEFAULT 0  -- 1 = dado de exemplo (fictício)
);
"""

COLUNAS = ["id", "tipo", "origem", "texto", "curtidas", "respostas", "data",
           "autor_hash", "url", "coletado_em", "exemplo"]


def conectar() -> sqlite3.Connection:
    PASTA_DADOS.mkdir(exist_ok=True)
    conn = sqlite3.connect(BANCO)
    conn.execute(ESQUEMA)
    return conn


def _chave_anonimizacao() -> bytes:
    """Chave secreta local usada para anonimizar os autores (gerada uma vez)."""
    PASTA_DADOS.mkdir(exist_ok=True)
    arquivo = PASTA_DADOS / ".chave"
    if not arquivo.exists():
        arquivo.write_text(secrets.token_hex(32))
        arquivo.chmod(0o600)
    return arquivo.read_text().strip().encode()


def anonimizar(usuario: str | None) -> str | None:
    """Transforma o nome de usuário num identificador que não revela quem é."""
    if not usuario:
        return None
    return hashlib.sha256(_chave_anonimizacao() + usuario.lower().encode()).hexdigest()[:12]


def salvar_itens(itens: list[dict]) -> int:
    """Insere ou atualiza itens (curtidas/respostas mudam entre coletas)."""
    if not itens:
        return 0
    with conectar() as conn:
        conn.executemany(
            f"INSERT OR REPLACE INTO itens ({', '.join(COLUNAS)}) "
            f"VALUES ({', '.join(':' + c for c in COLUNAS)})",
            [{c: item.get(c) for c in COLUNAS} | {"exemplo": item.get("exemplo", 0)} for item in itens],
        )
    return len(itens)


def carregar_itens() -> pd.DataFrame:
    with conectar() as conn:
        df = pd.read_sql_query("SELECT * FROM itens", conn)
    df["data"] = pd.to_datetime(df["data"], format="ISO8601")
    return df


def carregar_publicado() -> tuple[pd.DataFrame, str]:
    """Dados exportados por `python -m sad.exportar` e a data da exportação."""
    df = pd.read_csv(PASTA_PUBLICADO / "itens.csv", dtype={"texto": str, "url": str})
    df["texto"] = df["texto"].fillna("")
    df["data"] = pd.to_datetime(df["data"], format="ISO8601")
    df["exemplo"] = 0
    exportado_em = (PASTA_PUBLICADO / "exportado_em.txt").read_text().strip()
    return df, exportado_em


def respostas_salvas() -> dict[str, int]:
    """Nº de comentários de cada post na última coleta (para não reler o que não mudou)."""
    with conectar() as conn:
        return dict(conn.execute("SELECT id, respostas FROM itens WHERE tipo = 'post'").fetchall())


def remover_exemplos() -> int:
    with conectar() as conn:
        return conn.execute("DELETE FROM itens WHERE exemplo = 1").rowcount
