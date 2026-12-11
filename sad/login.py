"""Login no Instagram e gravação da sessão para a coleta.

Uso:
  python -m sad.login            login com usuário (ou e-mail) e senha
  python -m sad.login --firefox  reaproveita a sessão do Instagram aberta no Firefox
                                 (recomendado: evita a verificação "checkpoint")

A senha é pedida no terminal (ou lida da variável de ambiente SAD_IG_SENHA, com
SAD_IG_LOGIN para o login) e NÃO é gravada: só o cookie de sessão fica salvo em
dados/sessao-<usuario>. Use uma conta secundária, não a sua pessoal.
"""

import getpass
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

import instaloader
from instaloader.exceptions import (
    BadCredentialsException,
    LoginException,
    TwoFactorAuthRequiredException,
)

from .coletor import PREFIXO_SESSAO, arquivo_sessao
from .config import PASTA_DADOS

PASTAS_FIREFOX = [
    "~/.config/mozilla/firefox",
    "~/.mozilla/firefox",
    "~/snap/firefox/common/.mozilla/firefox",
    "~/.var/app/org.mozilla.firefox/.mozilla/firefox",
]


def _cookies_firefox() -> dict[str, str]:
    """Cookies do instagram.com do perfil do Firefox usado mais recentemente."""
    bancos = [b for pasta in PASTAS_FIREFOX for b in Path(pasta).expanduser().glob("*/cookies.sqlite")]
    if not bancos:
        raise SystemExit("Nenhum perfil do Firefox encontrado.")
    banco = max(bancos, key=lambda b: b.stat().st_mtime)
    # O Firefox mantém o banco travado enquanto está aberto: lê uma cópia.
    with tempfile.TemporaryDirectory() as tmp:
        for arquivo in banco.parent.glob("cookies.sqlite*"):  # inclui o -wal com mudanças recentes
            shutil.copy(arquivo, tmp)
        with sqlite3.connect(Path(tmp) / "cookies.sqlite") as conn:
            linhas = conn.execute(
                "SELECT name, value FROM moz_cookies WHERE host LIKE '%instagram.com'"
            ).fetchall()
    return dict(linhas)


def _login_firefox(loader: instaloader.Instaloader) -> str | None:
    loader.context._session.cookies.update(_cookies_firefox())
    usuario = loader.test_login()
    if not usuario:
        print("O Firefox não tem uma sessão ativa do Instagram. Entre em instagram.com nele e tente de novo.")
        return None
    loader.context.username = usuario
    return usuario


def _login_senha(loader: instaloader.Instaloader) -> str | None:
    login = os.environ.get("SAD_IG_LOGIN") or input("Usuário ou e-mail do Instagram: ")
    login = login.strip().lstrip("@")
    senha = os.environ.get("SAD_IG_SENHA") or getpass.getpass("Senha (não aparece enquanto digita): ")
    try:
        loader.login(login, senha)
    except TwoFactorAuthRequiredException:
        codigo = input("Código de verificação em duas etapas: ").strip()
        loader.two_factor_login(codigo)
    except BadCredentialsException:
        print("Usuário ou senha incorretos.")
        return None
    except LoginException as erro:
        print(f"O Instagram recusou o login: {erro}")
        print("Se ele pediu verificação, entre na conta pelo navegador e use: python -m sad.login --firefox")
        return None
    # Com login por e-mail, a sessão precisa ser salva com o nome de usuário real.
    return loader.test_login() or login


def main():
    loader = instaloader.Instaloader(quiet=True)
    usuario = _login_firefox(loader) if "--firefox" in sys.argv else _login_senha(loader)
    if not usuario:
        sys.exit(1)

    PASTA_DADOS.mkdir(exist_ok=True)
    for antiga in PASTA_DADOS.glob(PREFIXO_SESSAO + "*"):
        antiga.unlink()
    destino = arquivo_sessao(usuario)
    loader.save_session_to_file(str(destino))
    destino.chmod(0o600)
    print(f"Sessão salva em {destino}. A coleta vai usar @{usuario}.")


if __name__ == "__main__":
    main()
