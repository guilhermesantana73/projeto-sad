"""Login no Instagram e gravação da sessão para a coleta.

Uso:  python -m sad.login

A senha é pedida no terminal e NÃO é gravada: só o cookie de sessão fica salvo
em dados/sessao-<usuario>. Use uma conta secundária, não a sua pessoal.
"""

import getpass

import instaloader
from instaloader.exceptions import (
    BadCredentialsException,
    LoginException,
    TwoFactorAuthRequiredException,
)

from .coletor import PREFIXO_SESSAO, arquivo_sessao
from .config import PASTA_DADOS


def main():
    usuario = input("Usuário do Instagram (sem @): ").strip().lstrip("@")
    senha = getpass.getpass("Senha (não aparece enquanto digita): ")
    loader = instaloader.Instaloader(quiet=True)
    try:
        loader.login(usuario, senha)
    except TwoFactorAuthRequiredException:
        codigo = input("Código de verificação em duas etapas: ").strip()
        loader.two_factor_login(codigo)
    except BadCredentialsException:
        print("Usuário ou senha incorretos.")
        return
    except LoginException as erro:
        print(f"O Instagram recusou o login: {erro}")
        print("Se ele pediu verificação, entre na conta pelo navegador, confirme e tente de novo.")
        return

    PASTA_DADOS.mkdir(exist_ok=True)
    for antiga in PASTA_DADOS.glob(PREFIXO_SESSAO + "*"):
        antiga.unlink()
    destino = arquivo_sessao(usuario)
    loader.save_session_to_file(str(destino))
    destino.chmod(0o600)
    print(f"Sessão salva em {destino}. A coleta vai usar @{usuario}.")


if __name__ == "__main__":
    main()
