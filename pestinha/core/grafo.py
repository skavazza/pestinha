"""
GRAFO - o desenho do cérebro em 3D: quais ligações viram linha e como girar os pontos.

A rede tem 16 mil sinapses; todas juntas viram um borrão. Aqui se escolhem as principais, para o
monitor neural (ui/grafo.py) e para a página docs/cerebro.html. As posições dos neurônios estão
em grafo_posicoes.py, calculadas por ferramentas/gerar_cerebro.py.
"""

import numpy as np

from .nervous_system import CONNECTIONS, INTER_SPEC, LEARN_MAX

GIRO, INCLINA = -1.05, -0.28    # vista inicial, em radianos: meio de lado, um pouco de cima
NASCEU = 0.05 * LEARN_MAX       # peso aprendido a partir do qual uma ligação zerada conta como nascida
CAMERA = 4.0                    # distância da câmera, em raios do cérebro: menor = mais perspectiva

# As áreas do desenho: título, o que há nela e as populações. É uma ilustração: a rede do pet não tem anatomia de verdade.
REGIOES = {
    "frente": ("Frontal", "decisões",
               ("SENTAR", "FUGIR", "CARTAZ", "CANTO", "TRAVESSURA", "PAPEL", "ACEITAR", "COBRAR")),
    "topo": ("Parietal", "jeito do corpo",
             ("STARTLE", "WATCH", "WANDER", "CHEER", "SETTLE", "DROWSE", "ANGRY", "SAD")),
    "centro": ("Centro", "emoções e estados", tuple(nome for nome, *_resto in INTER_SPEC)),
    "fundo": ("Occipital", "o que acontece no computador",
              ("MOTION", "TYPING", "NOVELTY", "SILENCE", "WORK", "PLAY", "SOUND", "SOCIAL", "WEB")),
    "lados": ("Temporal", "você e a bolinha",
              ("POKE", "DRAG", "DISMISS", "CARESS", "TOY_NEAR", "TOY_TAKEN", "THROW", "IMPACT", "INCOMODO",
               "PEDIDO", "RECUSA", "ALIVIO")),
    "cerebelo": ("Cerebelo", "castigo e lembranças",
                 ("PRESO", "LEMBRA_FUGA", "PLACA", "ANTECIPA_PLACA", "VISITA", "RECEIO", "RANCOR", "ANTICIPATE")),
    "tronco": ("Tronco", "necessidades", ("FATIGUE", "LONELY", "BOREDOM", "PENDENCIA")),
}


def projetar(pontos, giro, inclina):
    """Gira pontos N x 3 e projeta na tela: devolve (x e y com y para baixo, aumento pela proximidade, profundidade)."""
    x, y, z = np.asarray(pontos, dtype=float).T
    cg, sg, ci, si = np.cos(giro), np.sin(giro), np.cos(inclina), np.sin(inclina)
    fundo = z * cg - x * sg
    prof = y * si + fundo * ci
    aumento = CAMERA / (CAMERA + prof)
    return np.stack([(x * cg + z * sg) * aumento, -(y * ci - fundo * si) * aumento], 1), aumento, prof


def ligacoes(brain):
    """De cada população que alimenta um neurônio, a sinapse mais forte. Devolve pares (de, para), M x 2."""
    forca = np.abs(brain.W_base).sum(1)
    pares = set()
    for pre, pos, _peso, _densidade in CONNECTIONS:
        a, b = brain.pool(pre), brain.pool(pos)
        bloco = np.abs(brain.W_base[a["start"]:a["start"] + a["n"], b["start"]:b["start"] + b["n"]])
        nota = bloco * forca[a["start"]:a["start"] + a["n"], None]      # favorece os neurônios mais ligados
        for j in range(b["n"]):
            i = int(nota[:, j].argmax())
            if bloco[i, j] > 0:
                pares.add((a["start"] + i, b["start"] + j))
    com_saida = {i for i, _j in pares}
    for i in range(brain.N):
        if i not in com_saida and forca[i] > 0:
            pares.add((i, int(np.abs(brain.W_base[i]).argmax())))
    return np.array(sorted(pares))


def aprendidas(brain, quantas=6):
    """As ligações que o carinho e as broncas mudaram, nas associações mais fortes. Pares (de, para), possivelmente nenhum."""
    pares = []
    for canal, alvo, _peso in brain.learned_summary(quantas):
        a, b = brain.pool(canal), brain.pool(alvo)
        mascara = brain.plastic_masks[(canal, alvo)]
        for j in range(b["n"]):
            i = int(mascara[:, j].argmax())
            if mascara[i, j] > 0:
                pares.append((a["start"] + i, b["start"] + j))
    return np.array(pares, dtype=int).reshape(-1, 2)


def nascidas(brain, quantas=8):
    """
    O que o aprendizado fez na rede: (nasceram, mudaram, pares, puxa). Nasceu a sinapse que valia zero e passou a
    funcionar; mudou a que já existia. `pares` é uma amostra das nascidas para desenhar, nas associações mais
    fortes, e `puxa` diz, de cada par, se ele anima (True) ou freia o neurônio de destino.
    """
    nasceram, mudaram, pares, puxa = 0, 0, [], []
    fortes = [a for a in brain.learned_summary(brain.learned.size) if abs(a[2]) >= NASCEU]
    for k, (canal, alvo, peso) in enumerate(fortes):
        a, b = brain.pool(canal), brain.pool(alvo)
        mascara = brain.plastic_masks[(canal, alvo)]
        existia = brain.W_base[a["start"]:a["start"] + a["n"], b["start"]:b["start"] + b["n"]] != 0
        nova = np.where(existia, 0.0, mascara)
        nasceram += int(np.count_nonzero(nova))
        mudaram += int(np.count_nonzero(mascara) - np.count_nonzero(nova))
        for j in range(b["n"]) if k < quantas else ():
            i = int(nova[:, j].argmax())
            if nova[i, j] > 0:
                pares.append((a["start"] + i, b["start"] + j))
                puxa.append(peso > 0)
    return nasceram, mudaram, np.array(pares, dtype=int).reshape(-1, 2), np.array(puxa, dtype=bool)


def regiao_do_grupo(nome):
    """A chave da área em que a população fica no desenho."""
    return next(chave for chave, (_titulo, _sobre, pops) in REGIOES.items() if nome in pops)


def grupo_de(brain, i):
    """A população do neurônio `i`."""
    return next(p for p in brain.pools if p["start"] <= i < p["start"] + p["n"])


def conversa_com(brain, i, quantas=3):
    """Com quem o neurônio `i` mais conversa: (de quem recebe, para quem manda), cada um [(população, peso somado)]."""
    def maiores(pesos):
        """As populações de maior peso somado; negativo freia."""
        somas = [(p["name"], float(pesos[p["start"]:p["start"] + p["n"]].sum())) for p in brain.pools]
        return sorted((s for s in somas if s[1]), key=lambda s: -abs(s[1]))[:quantas]
    entrada = maiores(brain.W[:, i]) if i >= brain.Ns else []       # os sentidos só recebem do mundo
    return entrada, maiores(brain.W[i])
