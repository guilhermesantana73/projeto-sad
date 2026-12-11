"""Exporta os dados coletados para a pasta publicado/, que vai para o GitHub e
alimenta o dashboard publicado (Streamlit Community Cloud).

Uso:  python -m sad.exportar
Depois:  git add publicado && git commit -m "dados: atualiza coleta" && git push

Dados de exemplo ficam de fora, e menções a perfis dentro dos textos (@fulano)
viram "@usuário", para não expor terceiros.
"""

import re
from datetime import datetime, timezone

from .config import PASTA_PUBLICADO
from .db import carregar_itens

ARQUIVO_ITENS = PASTA_PUBLICADO / "itens.csv"
ARQUIVO_DATA = PASTA_PUBLICADO / "exportado_em.txt"
MENCAO = re.compile(r"@[\w.]+")


def exportar() -> int:
    itens = carregar_itens()
    itens = itens[itens["exemplo"] == 0].drop(columns=["exemplo"])
    itens["texto"] = itens["texto"].str.replace(MENCAO, "@usuário", regex=True)
    PASTA_PUBLICADO.mkdir(exist_ok=True)
    itens.sort_values("data").to_csv(ARQUIVO_ITENS, index=False)
    ARQUIVO_DATA.write_text(datetime.now(timezone.utc).isoformat(timespec="seconds"))
    return len(itens)


if __name__ == "__main__":
    print(f"{exportar()} itens exportados para {ARQUIVO_ITENS}.")
