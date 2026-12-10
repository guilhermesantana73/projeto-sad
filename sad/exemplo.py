"""Gera dados FICTÍCIOS para testar o dashboard sem acessar o Instagram.

Uso:  python -m sad.exemplo
Os itens ficam marcados com exemplo = 1 e podem ser removidos pelo dashboard.
"""

import random
from datetime import datetime, timedelta, timezone

from .db import salvar_itens

# (texto, peso): quanto maior o peso, mais vezes o texto aparece.
FRASES = [
    ("A fila do RU hoje estava enorme, precisa abrir mais um caixa", 9),
    ("O cardápio do RU repetiu a semana toda, dá pra variar?", 7),
    ("RU sem jantar no sábado é complicado pra quem mora longe", 6),
    ("Faltou comida no RU de novo antes das 13h", 6),
    ("Precisamos de mais ônibus no horário das 18h, sempre lotado", 8),
    ("O circular demorou mais de uma hora hoje", 6),
    ("Cadê o ônibus intercampi? Ninguém avisa os horários", 5),
    ("O ar condicionado da sala de aula 105 está quebrado há meses", 5),
    ("Banheiro do didática 2 sem papel e sem água", 6),
    ("Bebedouro do prédio está quebrado, alguém resolve?", 3),
    ("Falta acessibilidade, o elevador está parado de novo", 3),
    ("A saída à noite é muito escura, precisa de iluminação", 6),
    ("Teve outro assalto perto do ponto de ônibus, cadê a segurança?", 5),
    ("Mais vigilantes no estacionamento à noite, por favor", 3),
    ("A biblioteca deveria abrir aos sábados no período de provas", 4),
    ("Faltam livros da bibliografia básica no acervo", 3),
    ("Os computadores do laboratório não ligam, precisamos de equipamento novo", 4),
    ("O projetor da sala travou a aula inteira", 2),
    ("O wi-fi não funciona em nenhum bloco", 7),
    ("Eduroam caindo toda hora, impossível estudar no campus", 4),
    ("O auxílio atrasou de novo, como a gente paga o aluguel?", 6),
    ("Precisamos de mais bolsas de permanência", 4),
    ("A residência universitária precisa de reforma urgente", 3),
    ("Precisamos de apoio psicológico, a ansiedade no fim do período é demais", 5),
    ("Fila de espera para psicólogo de três meses", 3),
    ("Parabéns aos formandos!", 3),
    ("Alguém sabe quando sai o resultado do SISU?", 3),
    ("Que dia lindo no campus", 2),
]

ORIGENS = ["@exemplo_dce", "@exemplo_ca_computacao", "#ufs", "#ufsergipe"]


def gerar(quantidade: int = 400, dias: int = 90, semente: int = 42) -> list[dict]:
    rnd = random.Random(semente)
    textos, pesos = zip(*FRASES)
    agora = datetime.now(timezone.utc).replace(tzinfo=None)
    itens = []
    for i in range(quantidade):
        tipo = "comentario" if rnd.random() < 0.8 else "post"
        data = agora - timedelta(days=rnd.uniform(0, dias))
        itens.append({
            "id": f"exemplo:{i}",
            "tipo": tipo,
            "origem": rnd.choice(ORIGENS),
            "texto": rnd.choices(textos, weights=pesos)[0],
            "curtidas": int(rnd.paretovariate(1.6) * (3 if tipo == "comentario" else 25)),
            "respostas": int(rnd.paretovariate(2.0)) - 1 if tipo == "comentario" else rnd.randint(0, 40),
            "data": data.isoformat(),
            "autor_hash": f"exemplo{rnd.randint(1, 150):03d}",
            "url": None,
            "coletado_em": agora.isoformat(),
            "exemplo": 1,
        })
    return itens


if __name__ == "__main__":
    print(f"{salvar_itens(gerar())} itens de exemplo gravados.")
