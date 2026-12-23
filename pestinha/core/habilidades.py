"""
HABILIDADES - o que só alguns personagens sabem fazer, e quanto a rede quer cada coisa agora.

Quem tem o quê está em `habilidades`, em pets/<pet>.json. Quem executa é mind/habilidades_ctl.py.
"""

NOMES = {"nadar": "Nadar pela tela", "tinta": "Soltar tinta", "camuflar": "Ficar camuflado",
         "grudar": "Grudar na borda da tela"}


def validas(lista):
    """Só as habilidades que existem, sem repetir, na ordem de NOMES."""
    return tuple(nome for nome in NOMES if nome in lista) if isinstance(lista, (list, tuple)) else ()


def vontade(hz):
    """Hz que viram chance de usar uma habilidade: passear (WANDER) ou estar à vontade (SETTLE)."""
    return hz["WANDER"] + hz["SETTLE"]


def pesos(hz):
    """{habilidade: peso no sorteio}. A tinta fica de fora: é reflexo de susto, e não vontade."""
    return {"nadar": 1.0 + hz["WANDER"],
            "grudar": 1.0 + 0.3 * hz["WANDER"] + 4.0 * hz["WATCH"],       # WATCH dispara pouco: 0 a 3 Hz, medido
            "camuflar": 1.0 + hz["SETTLE"]}


def motor(nome, hz):
    """O motor que explica a escolha, para o monitor."""
    if nome == "camuflar":
        return "SETTLE" if hz["SETTLE"] >= hz["WANDER"] else "WANDER"
    return "WATCH" if nome == "grudar" and hz["WATCH"] >= 1.0 else "WANDER" if hz["WANDER"] >= hz["SETTLE"] else "SETTLE"
