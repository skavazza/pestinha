"""
PORQUÊ - de onde veio uma ação: segue na rede, de trás para frente, a ligação que mais empurrou.

A contribuição de uma população é a taxa de disparo dela agora vezes o peso das ligações (com o que ele
aprendeu e com a habituação). É uma leitura da rede no instante da ação, não uma história inventada.
"""

DISPARANDO_HZ = 0.5             # população mais quieta que isso é só ruído: não explica nada
PASSOS_MAXIMOS = 5


def caminho(brain, alvo, contra=False):
    """
    Populações em ordem, do `alvo` até o sentido que começou tudo: ["WANDER", "CURIOUS", "WEB"].
    Para antes se nada relevante empurra. `contra`: o primeiro passo procura o que mais FREOU o alvo.
    """
    trilha = [alvo]
    while len(trilha) < PASSOS_MAXIMOS:
        anterior = _maior_empurrao(brain, trilha, freio=contra and len(trilha) == 1)
        if anterior is None:
            break
        trilha.append(anterior)
        if anterior in brain.sensory_names:
            break
    return trilha


def empurram(brain, alvo, freio=False):
    """As populações que alimentam o alvo agora (com `freio`, as que o seguram): [(nome, contribuição)]."""
    pool = brain.pool(alvo)
    pesos = brain.W[:, pool["start"]:pool["start"] + pool["n"]].sum(1) * brain.pre_gain
    contribuicao = (pesos @ brain.onehot) * brain.pool_rate * (-1.0 if freio else 1.0)
    return [(p["name"], float(valor)) for valor, p, hz in zip(contribuicao, brain.pools, brain.pool_rate)
            if valor > 0 and hz >= DISPARANDO_HZ and p["group"] != "motor"]


def _maior_empurrao(brain, trilha, freio):
    """A população que mais contribui para a última da trilha, sem voltar a uma que já está nela."""
    candidatas = [(valor, nome) for nome, valor in empurram(brain, trilha[-1], freio) if nome not in trilha]
    return max(candidatas)[1] if candidatas else None
