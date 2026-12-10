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

Use uma conta secundária, não a sua pessoal:

```bash
.venv/bin/python -m sad.login
```

A senha é pedida no terminal e não é gravada; só o cookie de sessão fica em
`dados/sessao-<usuario>`. Se o Instagram pedir verificação, entre na conta pelo
navegador, confirme e rode o comando de novo.

A coleta também pode ser disparada pelo terminal: `.venv/bin/python -m sad.coletor`.

## Configuração (`config.toml`)

- `perfis`: perfis monitorados (comentários dos posts deles). **Preencha com os perfis reais.**
- `hashtags`: hashtags monitoradas.
- `dias`, `max_posts`, `max_comentarios`: limites de cada coleta.
- `pesos`: score = mencao × menções + curtida × curtidas + resposta × respostas.
- `categorias`: categorias de demanda e suas palavras-chave (sem acento, minúsculas).

A seção "Manifestações sem categoria" do dashboard ajuda a descobrir palavras-chave que faltam.

## Estrutura

```
app.py            dashboard (Streamlit)
config.toml       perfis, hashtags, pesos e categorias
sad/coletor.py    coleta com Instaloader
sad/login.py      login e gravação da sessão
sad/analise.py    classificação por palavras-chave, ranking e série semanal
sad/db.py         banco SQLite (dados/sad.db) e anonimização dos autores
sad/exemplo.py    gerador de dados fictícios
```

## Observações

- A coleta por scraping vai contra os termos de uso do Instagram e pode levar ao
  bloqueio da conta usada. Por isso a coleta é manual e tem pausas entre os posts.
- Os nomes de usuário são guardados apenas como hash (chave local em `dados/.chave`),
  de acordo com a LGPD: o painel mostra o que foi dito, não quem disse.
