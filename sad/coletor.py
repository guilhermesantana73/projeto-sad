"""Coleta de posts e comentários do Instagram com o Instaloader.

Uso pela linha de comando:  python -m sad.coletor
(também pode ser disparada pelo botão "Coletar do Instagram" no dashboard)
"""

import random
import time
from datetime import datetime, timedelta, timezone
from itertools import islice
from typing import Callable

import instaloader
from instaloader.exceptions import AbortDownloadException, InstaloaderException

from .config import PASTA_DADOS, carregar_config
from .db import anonimizar, respostas_salvas, salvar_itens

PREFIXO_SESSAO = "sessao-"


def usuario_logado() -> str | None:
    """Usuário da sessão salva por `python -m sad.login`, se houver."""
    sessoes = sorted(PASTA_DADOS.glob(PREFIXO_SESSAO + "*"), key=lambda p: p.stat().st_mtime)
    return sessoes[-1].name.removeprefix(PREFIXO_SESSAO) if sessoes else None


def arquivo_sessao(usuario: str):
    return PASTA_DADOS / f"{PREFIXO_SESSAO}{usuario}"


def criar_loader() -> tuple[instaloader.Instaloader, str | None]:
    loader = instaloader.Instaloader(
        download_pictures=False, download_videos=False, download_video_thumbnails=False,
        download_geotags=False, download_comments=False, save_metadata=False,
        compress_json=False, quiet=True,
    )
    usuario = usuario_logado()
    if usuario:
        loader.load_session_from_file(usuario, str(arquivo_sessao(usuario)))
    return loader, usuario


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _item_post(post: instaloader.Post, origem: str) -> dict:
    return {
        "id": f"post:{post.shortcode}",
        "tipo": "post",
        "origem": origem,
        "texto": post.caption or "",
        "curtidas": max(post.likes or 0, 0),  # -1 quando o autor oculta as curtidas
        "respostas": post.comments or 0,
        "data": post.date_utc.isoformat(),
        "autor_hash": anonimizar(post.owner_username),
        "url": f"https://www.instagram.com/p/{post.shortcode}/",
        "coletado_em": _agora_utc().isoformat(),
    }


def _itens_comentarios(post: instaloader.Post, origem: str, limite: int) -> list[dict]:
    itens = []
    for comentario in islice(post.get_comments(), limite):
        itens.append({
            "id": f"comentario:{comentario.id}",
            "tipo": "comentario",
            "origem": origem,
            "texto": comentario.text or "",
            "curtidas": comentario.likes_count or 0,
            "respostas": sum(1 for _ in comentario.answers),
            "data": comentario.created_at_utc.isoformat(),
            "autor_hash": anonimizar(comentario.owner.username),
            "url": f"https://www.instagram.com/p/{post.shortcode}/",
            "coletado_em": _agora_utc().isoformat(),
        })
    return itens


def coletar(progresso: Callable[[str], None] = print) -> dict:
    """Coleta todos os perfis e hashtags do config.toml. Retorna um resumo."""
    config = carregar_config()["coleta"]
    loader, usuario = criar_loader()
    limite_data = _agora_utc() - timedelta(days=config["dias"])
    max_comentarios = config["max_comentarios"] if usuario else 0
    resumo = {"posts": 0, "comentarios": 0, "erros": []}
    ja_salvos = respostas_salvas()  # id do post -> nº de comentários na última coleta

    if usuario:
        progresso(f"Usando a sessão de @{usuario}.")
    else:
        progresso("Sem login: só posts públicos, sem comentários. Rode `python -m sad.login` para logar.")

    fontes = [("perfil", p.lstrip("@")) for p in config["perfis"]]
    fontes += [("hashtag", h.lstrip("#")) for h in config["hashtags"]]
    if not fontes:
        progresso("Nenhum perfil ou hashtag no config.toml.")
        return resumo

    for tipo, nome in fontes:
        origem = f"@{nome}" if tipo == "perfil" else f"#{nome}"
        progresso(f"Coletando {origem}...")
        try:
            if tipo == "perfil":
                posts = instaloader.Profile.from_username(loader.context, nome).get_posts()
            else:
                posts = instaloader.Hashtag.from_name(loader.context, nome).get_posts_resumable()

            lidos = antigos = 0
            for post in posts:
                if lidos >= config["max_posts"]:
                    break
                if post.date_utc < limite_data:
                    # Perfis vêm em ordem cronológica, mas até 3 posts fixados (antigos) aparecem
                    # antes. Nem sempre vêm marcados como fixados, então só para após 4 antigos seguidos.
                    antigos += 1
                    if tipo == "perfil" and antigos > 3:
                        break
                    continue
                antigos = 0
                itens = [_item_post(post, origem)]
                # Só relê os comentários se o post é novo ou ganhou comentários desde a última coleta.
                if max_comentarios and post.comments and ja_salvos.get(itens[0]["id"]) != post.comments:
                    itens += _itens_comentarios(post, origem, max_comentarios)
                salvar_itens(itens)  # salva a cada post para não perder progresso
                lidos += 1
                resumo["posts"] += 1
                resumo["comentarios"] += len(itens) - 1
                time.sleep(random.uniform(4.0, 9.0))  # ritmo humano, reduz o risco de bloqueio
            progresso(f"{origem}: {lidos} posts.")
        except AbortDownloadException as erro:
            # Ex.: "feedback_required" = o Instagram bloqueou a conta temporariamente.
            # Continuar só prolonga o bloqueio: para tudo e mantém o que já foi salvo.
            resumo["erros"].append(f"{origem}: {erro}")
            progresso(
                f"O Instagram bloqueou a coleta temporariamente ({origem}). O que já foi coletado "
                "está salvo. Espere algumas horas (de preferência 24h) antes de coletar de novo."
            )
            break
        except InstaloaderException as erro:
            mensagem = f"{origem}: {erro}"
            resumo["erros"].append(mensagem)
            progresso(f"Erro em {mensagem}")

    progresso(
        f"Concluído: {resumo['posts']} posts e {resumo['comentarios']} comentários, "
        f"{len(resumo['erros'])} erro(s)."
    )
    return resumo


if __name__ == "__main__":
    coletar()
