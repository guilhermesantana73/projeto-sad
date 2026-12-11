# SAD UFS - Demandas Estudantis

Sistema de Apoio à Decisão que coleta posts e comentários do Instagram, classifica
as demandas dos estudantes por categoria (palavras-chave) e mostra num dashboard
quais são as mais populares, para apoiar a priorização de investimentos dos gestores.

## Instalação

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Uso

```bash
.venv/bin/streamlit run app.py        # abre o dashboard em http://localhost:8501
```

Pela barra lateral do dashboard é possível:

- **Coletar do Instagram**: lê os perfis e hashtags do `config.toml`.
- **Gerar / Apagar dados de exemplo**: dados fictícios para testar sem acessar o Instagram.
- Filtrar por período, origem e tipo, e ajustar os pesos do score.

### Login no Instagram (necessário para coletar comentários)

Use uma conta secundária, não a sua pessoal. O jeito mais confiável é entrar
no Instagram pelo Firefox e importar a sessão dele:

```bash
.venv/bin/python -m sad.login --firefox
```

Também dá para logar com usuário (ou e-mail) e senha com `.venv/bin/python -m sad.login`,
mas o Instagram costuma pedir verificação ("checkpoint") nesse caso. A senha nunca é
gravada; só o cookie de sessão fica em `dados/sessao-<usuario>`.

Se a coleta parar com `feedback_required`, o Instagram bloqueou a conta temporariamente:
o que já foi coletado fica salvo, e o ideal é esperar cerca de 24h antes de coletar de novo.

A coleta também pode ser disparada pelo terminal: `.venv/bin/python -m sad.coletor`.

## Dashboard publicado (Streamlit Community Cloud)

A coleta roda sempre no computador local (o Instagram bloqueia acessos vindos de
servidores na nuvem). O dashboard publicado só lê os dados exportados para `publicado/`.

Para atualizar os dados publicados depois de uma coleta:

```bash
.venv/bin/python -m sad.exportar
git add publicado && git commit -m "dados: atualiza coleta" && git push
```

A exportação deixa de fora os dados de exemplo e troca menções a perfis nos textos
(`@fulano`) por `@usuário`. O app publicado detecta sozinho que está na nuvem (não há
`dados/sad.db`) e esconde os botões de coleta.

Configuração inicial, feita uma vez em https://share.streamlit.io com a conta do GitHub:
**Create app** → repositório `projeto-sad`, branch `main`, arquivo `app.py`; em
**Advanced settings**, Python 3.12 ou mais novo. Depois, em **Settings → Sharing**,
deixe o app visível só para os e-mails convidados.

## Configuração (`config.toml`)

- `perfis`: perfis monitorados (posts e comentários).
- `hashtags`: hashtags monitoradas (desativadas: o Instagram passou a responder 404 a essa busca).
- `dias`, `max_posts`, `max_comentarios`: limites de cada coleta.
- `pesos`: score = mencao × menções + curtida × curtidas + resposta × respostas.
- `categorias`: categorias de demanda e suas palavras-chave (sem acento, minúsculas).

A seção "Manifestações sem categoria" do dashboard ajuda a descobrir palavras-chave que faltam.

## Estrutura

```
app.py            dashboard (Streamlit)
config.toml       perfis, hashtags, pesos e categorias
sad/coletor.py    coleta com Instaloader
sad/login.py      login e gravação da sessão (senha ou Firefox)
sad/exportar.py   exporta os dados para publicado/ (dashboard na nuvem)
sad/analise.py    classificação por palavras-chave, ranking e série semanal
sad/db.py         banco SQLite (dados/sad.db) e anonimização dos autores
sad/exemplo.py    gerador de dados fictícios
publicado/        dados exportados, lidos pelo dashboard publicado
```

## Observações

- A coleta por scraping vai contra os termos de uso do Instagram e pode levar ao
  bloqueio da conta usada. Por isso a coleta é manual e tem pausas entre os posts.
- Os nomes de usuário são guardados apenas como hash (chave local em `dados/.chave`),
  de acordo com a LGPD: o painel mostra o que foi dito, não quem disse.
